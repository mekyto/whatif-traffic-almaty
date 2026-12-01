const state = { roads: [], scenarios: [], baseline: null, live: null, selectedScenarioId: null };
let accessToken = sessionStorage.getItem("whatif_access_token");
let currentUser = null;

function setAuthNotice(text, error = false) {
  const node = document.getElementById("auth-notice");
  node.hidden = false;
  node.className = error ? "notice error" : "notice success";
  node.textContent = text;
}
function showAuth(isLoggedIn) {
  element("auth-panel").hidden = isLoggedIn;
  element("project-nav").hidden = !isLoggedIn;
  element("project-main").hidden = !isLoggedIn;
  element("user-bar").hidden = !isLoggedIn;
  element("admin-col").hidden = currentUser?.role !== "admin";
  if (isLoggedIn && currentUser) {
    element("user-label").textContent = `${currentUser.username} · ${currentUser.role === "admin" ? "Администратор" : "Пользователь"}`;
  }
}
function signOut(note) {
  accessToken = null;
  currentUser = null;
  sessionStorage.removeItem("whatif_access_token");
  state.scenarios = [];
  state.roads = [];
  showAuth(false);
  if (note) setAuthNotice(note, true);
}
async function signIn(event) {
  event.preventDefault();
  const body = new URLSearchParams({
    username: element("login-id").value.trim(),
    password: element("login-password").value,
  });
  try {
    const token = await api("/auth/login", { method:"POST", body });
    accessToken = token.access_token;
    sessionStorage.setItem("whatif_access_token", accessToken);
    currentUser = await api("/auth/me");
    element("login-password").value = "";
    showAuth(true);
    await refresh();
  } catch (error) {
    signOut(error.message);
  }
}
async function signUp(event) {
  event.preventDefault();
  const body = {
    username: element("register-username").value.trim(),
    email: element("register-email").value.trim(),
    password: element("register-password").value,
  };
  try {
    const created = await api("/auth/register", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(body),
    });
    element("register-password").value = "";
    element("login-id").value = created.username;
    setAuthNotice(`Пользователь ${created.username} создан. Теперь войдите.`, false);
  } catch (error) {
    setAuthNotice(error.message, true);
  }
}


const element = (id) => document.getElementById(id);
const number = (value) => Number(value).toLocaleString("ru-RU");
const minutes = (value) => value === null || value === undefined
  ? "нет маршрута" : `${number(value)} мин`;

const types = {
  closure: "Перекрытие",
  bus_lane: "Автобусная полоса",
  traffic_light: "Светофор"
};

const typeDescriptions = {
  closure: "Закрытая дорога будет исключена из маршрутов, и машины поедут по другим улицам.",
  bus_lane: "Одна полоса выделяется автобусам. Система оценивает изменение движения автомобилей, но не движение автобусов.",
  traffic_light: "Меняем долю зелёного сигнала. Система пересчитывает пропускную способность и время поездки."
};

async function api(path, options = {}) {
  let response;
  try {
    const headers = new Headers(options.headers || {});
    if (accessToken && !path.startsWith("/auth/register") && !path.startsWith("/auth/login")) {
      headers.set("Authorization", `Bearer ${accessToken}`);
    }
    response = await fetch(path, { cache: "no-store", ...options, headers });
  } catch (error) {
    throw new Error("Не удаётся связаться с сервером. Проверь, что FastAPI запущен.");
  }
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/auth/")) {
      signOut("Сессия истекла. Войдите снова.");
    }
    let message = `Ошибка HTTP ${response.status}`;
    if (typeof data?.detail === "string") message += `: ${data.detail}`;
    if (Array.isArray(data?.detail)) {
      message += ": " + data.detail.map((item) => item.msg).join("; ");
    }
    throw new Error(message);
  }
  return data;
}

function message(text, kind = "info") {
  const notice = element("notification");
  notice.hidden = false;
  notice.className = `notice ${kind}`;
  notice.textContent = text;
}

function clearTable(id) {
  const body = element(id);
  body.replaceChildren();
  return body;
}

function addRow(tbody, values) {
  const tr = document.createElement("tr");
  for (const value of values) {
    const td = document.createElement("td");
    td.textContent = String(value);
    tr.appendChild(td);
  }
  tbody.appendChild(tr);
  return tr;
}

function fillRoads() {
  const locations = state.live?.intersections || {};
  const current = new Map((state.live?.baseline?.roads || []).map((r) => [r.road_id, r]));
  const statusLabels = { free: "Свободно", busy: "Плотно", congested: "Пробка", closed: "Закрыто" };
  element("stat-roads").textContent = number(state.roads.length);
  const tbody = clearTable("roads-body");
  for (const road of state.roads) {
    const metric = current.get(road.id);
    const load = metric ? `${Math.round(metric.congestion_ratio * 100)}% · ${statusLabels[metric.status] || metric.status}` : "—";
    const row = addRow(tbody, [road.id, road.name,
      `${locations[road.source] || road.source} → ${locations[road.target] || road.target}`,
      road.lanes, number(road.capacity), metric ? number(metric.vehicles) : "—", load]);
    if (metric) row.lastElementChild.className = `load ${metric.status}`;
    // Admin only: button to change lanes/capacity (server also checks role -> 403 for users)
    if (currentUser?.role === "admin") {
      const td = document.createElement("td");
      addActionButton(td, "Изменить", "button-light", () => editRoad(road));
      row.appendChild(td);
    }
  }
  if (state.roads.length === 0) addRow(tbody, ["Нет дорог", "", "", "", "", "", ""]);

  const select = element("road-select");
  const oldValue = Number(select.value) || 4;
  select.replaceChildren();
  for (const road of state.roads) {
    const option = document.createElement("option");
    option.value = String(road.id);
    option.textContent = `${road.id}. ${road.name}`;
    select.appendChild(option);
  }
  if (state.roads.some((road) => road.id === oldValue)) select.value = String(oldValue);
  element("calculate-button").disabled = state.roads.length === 0;
}

function fillBaseline() {
  const metrics = state.baseline.metrics;
  element("stat-cars").textContent = number(metrics.total_demand);
  element("stat-time").textContent = minutes(metrics.average_trip_minutes);
  element("stat-congested").textContent = number(metrics.congested_roads);
}

function addActionButton(td, label, className, callback) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.className = `button button-small ${className}`;
  button.addEventListener("click", callback);
  td.appendChild(button);
}

function fillScenarios() {
  const tbody = clearTable("scenarios-body");
  if (state.scenarios.length === 0) {
    addRow(tbody, ["Сценариев пока нет. Создай первый выше.", "", "", ""]);
  }
  for (const scenario of state.scenarios) {
    const tr = addRow(tbody, [scenario.id, scenario.name, types[scenario.scenario_type] || scenario.scenario_type]);
    const td = document.createElement("td");
    addActionButton(td, "Показать", "button-light", () => showScenario(scenario.id));
    addActionButton(td, "Удалить", "button-danger", () => deleteScenario(scenario));
    tr.appendChild(td);
  }
  element("compare-button").disabled = state.scenarios.length === 0;
}

async function refresh(showNotification = false) {
  const [roads, scenarios, live] = await Promise.all([
    api("/roads"), api("/scenarios"), api("/traffic/live")
  ]);
  state.roads = roads;
  state.scenarios = scenarios;
  state.live = live;
  state.baseline = live.baseline;
  const updatedAt = new Date(live.updated_at);
  const time = updatedAt.toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Almaty" });
  element("demo-updated").textContent = `Демо-трафик Алматы · обновлено: ${time} (время Алматы) · автоматическое обновление 60 сек`;
  fillRoads();
  fillBaseline();
  fillScenarios();
  if (showNotification) message("Данные обновлены.", "success");
}

function updateScenarioForm() {
  const type = element("scenario-type").value;
  element("green-field").hidden = type !== "traffic_light";
  element("scenario-hint").textContent = typeDescriptions[type];
}

async function createScenario(event) {
  event.preventDefault();
  const button = element("calculate-button");
  const roadId = Number(element("road-select").value);
  const road = state.roads.find((item) => item.id === roadId);
  const type = element("scenario-type").value;
  if (!road) return message("Сначала выбери дорогу.", "error");

  // Use a unique timestamp: users see only their own IDs, so nextId from their list
  // would risk colliding with another user's existing scenario name.
  const automaticName = `${types[type]}: ${road.name}`.slice(0, 55) + ` #${Date.now()}`;
  const body = {
    name: element("scenario-name").value.trim() || automaticName,
    scenario_type: type,
    road_id: roadId
  };
  if (type === "traffic_light") body.green_ratio = Number(element("green-ratio").value);

  button.disabled = true;
  button.textContent = "Расчёт…";
  try {
    const scenario = await api("/scenarios", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    });
    await refresh();
    element("comparison").hidden = true;
    await showScenario(scenario.id);
    element("scenario-name").value = "";
    message(`Сценарий №${scenario.id} создан. Расчёт готов.`, "success");
  } catch (error) {
    message(error.message, "error");
  } finally {
    button.disabled = state.roads.length === 0;
    button.textContent = "Рассчитать";
  }
}

async function showScenario(id, scroll = true) {
  try {
    const data = await api(`/scenarios/${id}/analysis?demo_live=true`);
    state.selectedScenarioId = id;
    const scenario = state.scenarios.find((item) => item.id === id);
    const baseline = data.baseline.metrics;
    const changed = data.scenario.metrics;
    const difference = data.difference_trip_minutes;

    element("result-title").textContent = scenario?.name || `№${id}`;
    element("result-before").textContent = minutes(baseline.average_trip_minutes);
    element("result-after").textContent = minutes(changed.average_trip_minutes);
    element("result-delta").textContent = difference === null ? "—"
      : `${difference > 0 ? "+" : ""}${number(difference)} мин`;
    element("result-unserved").textContent = number(changed.unserved_vehicles);

    const deltaNode = element("result-delta");
    deltaNode.className = difference === null ? "" : difference < 0 ? "good" : difference > 0 ? "bad" : "";
    let explanation = "Среднее время не изменилось.";
    if (difference > 0) explanation = "В этом сценарии средняя поездка стала длиннее.";
    if (difference < 0) explanation = "В этом сценарии средняя поездка стала короче.";
    if (changed.unserved_vehicles > 0) {
      explanation += ` Внимание: ${number(changed.unserved_vehicles)} машин/час не смогли найти маршрут.`;
    }
    if (scenario?.scenario_type === "bus_lane") {
      explanation += " Мы измеряем эффект для автомобилей, а не отдельную пользу автобусов.";
    }
    element("result-comment").textContent = explanation;
    const originalRoad = data.baseline.roads.find((road) => road.road_id === scenario?.road_id);
    const modifiedRoad = data.scenario.roads.find((road) => road.road_id === scenario?.road_id);
    element("capacity-change").textContent = originalRoad && modifiedRoad
      ? `Пропускная способность дороги «${originalRoad.road_name}»: ${number(originalRoad.capacity)} → ${number(modifiedRoad.capacity)} машин/час.`
      : "";

    const body = clearTable("changes-body");
    for (const change of data.changes) {
      addRow(body, [change.road_name, number(change.before_vehicles),
        number(change.after_vehicles),
        `${change.difference_vehicles > 0 ? "+" : ""}${number(change.difference_vehicles)}`]);
    }
    if (data.changes.length === 0) addRow(body, ["Потоки не изменились", "—", "—", "—"]);
    element("result").hidden = false;
    if (scroll) element("result").scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    message(error.message, "error");
  }
}

// Admin feature: PATCH /roads/{id}. Simple prompt() form, easy to explain.
async function editRoad(road) {
  const lanes = window.prompt(`Полосы для «${road.name}» (1-8):`, road.lanes);
  if (lanes === null) return;
  const capacity = window.prompt("Пропускная способность, машин/час (100-10000):", road.capacity);
  if (capacity === null) return;
  try {
    await api(`/roads/${road.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lanes: Number(lanes), capacity: Number(capacity) })
    });
    await refresh();
    message(`Дорога №${road.id} обновлена и сохранена в PostgreSQL.`, "success");
  } catch (error) {
    message(error.message, "error");
  }
}

async function deleteScenario(scenario) {
  if (!window.confirm(`Удалить сценарий «${scenario.name}»?`)) return;
  try {
    await api(`/scenarios/${scenario.id}`, { method: "DELETE" });
    await refresh();
    element("result").hidden = true;
    state.selectedScenarioId = null;
    element("comparison").hidden = true;
    message(`Сценарий №${scenario.id} удалён.`, "success");
  } catch (error) {
    message(error.message, "error");
  }
}

async function compareScenarios(scroll = true) {
  const ids = state.scenarios.slice(-10).map((scenario) => scenario.id);
  if (!ids.length) return message("Сначала создай хотя бы один сценарий.", "error");
  const button = element("compare-button");
  button.disabled = true;
  try {
    const query = ids.map((id) => `scenario_ids=${encodeURIComponent(id)}`).join("&");
    const result = await api(`/analysis/compare?${query}&demo_live=true`);
    const body = clearTable("comparison-body");
    for (const entry of result.entries) {
      addRow(body, [entry.scenario_id === null ? "Без изменений" : entry.label,
        minutes(entry.metrics.average_trip_minutes),
        number(entry.metrics.congested_roads),
        number(entry.metrics.unserved_vehicles)]);
    }
    element("best-option").textContent = `Лучший по выбранным показателям: ${result.best_option}. ` +
      "Сначала сравниваем число машин без маршрута, затем время поездки. " +
      (state.scenarios.length > 10 ? "Показаны только последние 10 сценариев." : "");
    element("comparison").hidden = false;
    if (scroll) element("comparison").scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    message(error.message, "error");
  } finally {
    button.disabled = state.scenarios.length === 0;
  }
}

async function start() {
  element("login-form").addEventListener("submit", signIn);
  element("register-form").addEventListener("submit", signUp);
  element("logout-button").addEventListener("click", () => signOut(""));
  showAuth(false);
  element("scenario-type").addEventListener("change", updateScenarioForm);
  element("scenario-form").addEventListener("submit", createScenario);
  element("compare-button").addEventListener("click", () => compareScenarios());
  element("refresh-button").addEventListener("click", async () => {
    try {
      await refresh(true);
      element("result").hidden = true;
      state.selectedScenarioId = null;
      element("comparison").hidden = true;
    } catch (error) {
      message(error.message, "error");
    }
  });
  updateScenarioForm();
  if (accessToken) {
    try {
      currentUser = await api("/auth/me");
      showAuth(true);
      await refresh();
    } catch (_) {
      signOut("Войдите, чтобы продолжить.");
    }
  }
  // Refreshes demo numbers only; never sends data to external services.
  window.setInterval(async () => {
    if (!accessToken || !currentUser) return;
    try {
      await refresh();
      if (state.selectedScenarioId !== null && !element("result").hidden) {
        await showScenario(state.selectedScenarioId, false);
      }
      if (!element("comparison").hidden && state.scenarios.length) {
        await compareScenarios(false);
      }
    } catch (error) {
      message(error.message, "error");
    }
  }, 60000);
}

start();
