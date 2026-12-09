const state = { roads: [], scenarios: [], baseline: null, live: null, selectedScenarioId: null, result: null, mapMode: "baseline", mode: "fixed" };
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
    element("user-label").textContent = `${currentUser.username} · ${currentUser.role === "admin" ? "Administrator" : "User"}`;
  }
}
function signOut(note) {
  accessToken = null;
  currentUser = null;
  sessionStorage.removeItem("whatif_access_token");
  state.scenarios = [];
  state.roads = [];
  state.baseline = null; state.live = null; state.result = null; state.selectedScenarioId = null; state.mapMode = "baseline";
  element("result").hidden = true; element("comparison").hidden = true; element("notification").hidden = true;
  element("network-map").replaceChildren(); element("flow-chart").replaceChildren(); element("compare-chart").replaceChildren();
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
    setAuthNotice(`Account ${created.username} created. You can now sign in.`, false);
  } catch (error) {
    setAuthNotice(error.message, true);
  }
}


const element = (id) => document.getElementById(id);
const number = (value) => Number(value).toLocaleString("en-GB");
const minutes = (value) => value === null || value === undefined
  ? "No route" : `${number(value)} min`;


const nameTranslations = [
  ["пр. Абая", "Abay Ave."], ["пр. Сейфуллина", "Seifullin Ave."],
  ["ул. Байтурсынова", "Baitursynov St."], ["ул. Ауэзова", "Auezov St."],
  ["ул. Сатпаева", "Satpayev St."], ["ул. Толе би", "Tole Bi St."],
  ["Байтурсынова", "Baitursynov"], ["Сейфуллина", "Seifullin"],
  ["Ауэзова", "Auezov"], ["Абая", "Abay"], ["Сатпаева", "Satpayev"],
  ["Толе би", "Tole Bi"], ["Перекрытие:", "Road closure:"],
  ["Автобусная полоса:", "Bus lane:"], ["Светофор:", "Traffic signal:"]
];
function displayName(value) {
  return nameTranslations.reduce((text, [from, to]) => text.replaceAll(from, to), String(value ?? ""));
}

const types = {
  closure: "Road closure",
  bus_lane: "Bus lane",
  traffic_light: "Traffic signal"
};

const typeDescriptions = {
  closure: "The closed road is excluded from routes, redirecting vehicles to other streets.",
  bus_lane: "One lane is reserved for buses. The model estimates the impact on cars, not bus operations.",
  traffic_light: "Adjust the green signal ratio. The model recalculates road capacity and trip time."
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
    throw new Error("Cannot connect to the server. Check whether FastAPI is running.");
  }
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/auth/")) {
      signOut("Your session has expired. Please sign in again.");
    }
    let message = `HTTP error ${response.status}`;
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
  if (kind === "error") notice.scrollIntoView({behavior:"smooth",block:"nearest"});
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
  const statusLabels = { free: "Free flow", busy: "Busy", congested: "Congested", closed: "Closed" };
  element("stat-roads").textContent = number(state.roads.length);
  const tbody = clearTable("roads-body");
  const query = element("road-search").value.trim().toLowerCase();
  const filter = element("road-filter").value;
  let displayed = 0;
  for (const road of state.roads) {
    const metric = current.get(road.id);
    if (query && !`${road.id} ${road.name} ${displayName(road.name)}`.toLowerCase().includes(query)) continue;
    if (filter !== "all" && metric?.status !== filter) continue;
    displayed++;
    const rc = state.live?.road_conditions?.[road.id];
    const load = metric ? `${Math.round(metric.congestion_ratio * 100)}% · ${statusLabels[metric.status] || metric.status}` : "—";
    const row = addRow(tbody, [road.id, displayName(road.name),
      `${displayName(locations[road.source] || road.source)} → ${displayName(locations[road.target] || road.target)}`,
      road.lanes, number(road.capacity), metric ? number(metric.vehicles) : "—", load,
      rc ? `${rc.speed_kmh} km/h · ${Math.round(rc.duration_s / 60)} min` : "—"]);
    if (metric) row.children[6].className = `load ${metric.status}`;
  
    if (currentUser?.role === "admin") {
      const td = document.createElement("td");
      addActionButton(td, "Edit", "button-light", () => editRoad(road));
      row.appendChild(td);
    }
  }
  if (!displayed) addRow(tbody, ["No matching roads", "", "", "", "", "", "", ""]);
  element("road-count").textContent = `${displayed} / ${state.roads.length}`;

  const select = element("road-select");
  const oldValue = Number(select.value) || 4;
  select.replaceChildren();
  for (const road of state.roads) {
    const option = document.createElement("option");
    option.value = String(road.id);
    option.textContent = `${road.id}. ${displayName(road.name)}`;
    select.appendChild(option);
  }
  if (state.roads.some((road) => road.id === oldValue)) select.value = String(oldValue);
  element("calculate-button").disabled = state.roads.length === 0;
  renderMap();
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
    addRow(tbody, ["No scenarios yet. Create your first scenario above.", "", "", ""]);
  }
  for (const scenario of state.scenarios) {
    const tr = addRow(tbody, [scenario.id, displayName(scenario.name), types[scenario.scenario_type] || scenario.scenario_type]);
    const td = document.createElement("td");
    addActionButton(td, "View", "button-light", () => showScenario(scenario.id));
    addActionButton(td, "Delete", "button-danger", () => deleteScenario(scenario));
    tr.appendChild(td);
  }
  element("compare-button").disabled = state.scenarios.length === 0;
}

async function refresh(showNotification = false) {
  const [roads, scenarios, live] = await Promise.all([
    api("/roads"), api("/scenarios"), api(`/traffic/live?demo_live=${state.mode === "live"}`)
  ]);
  state.roads = roads;
  state.scenarios = scenarios;
  state.live = live;
  state.baseline = live.baseline;
  const updatedAt = new Date(live.updated_at);
  const time = updatedAt.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Almaty" });
  const status = element("demo-updated");
  status.classList.toggle("live-2gis", Boolean(live.is_real_time_data));
  status.textContent = live.is_real_time_data
    ? `● LIVE · data from 2GIS Routing API (traffic jams) · ${time} (Almaty) · refresh every 60 sec`
    : state.mode === "live" ? `Dynamic model · synthetic (2GIS unavailable) · ${time} (Almaty)` : "Fixed model · constant baseline demand · presentation mode";
  fillRoads();
  fillBaseline();
  fillScenarios();
  if (showNotification) message("Data refreshed.", "success");
}

function updateScenarioForm() {
  const type = element("scenario-type").value;
  element("green-field").hidden = type !== "traffic_light";
  element("scenario-hint").textContent = typeDescriptions[type];
  document.querySelectorAll(".preset").forEach(b => b.classList.toggle("active", b.dataset.preset === type));
}

async function createScenario(event) {
  event.preventDefault();
  const button = element("calculate-button");
  const roadId = Number(element("road-select").value);
  const road = state.roads.find((item) => item.id === roadId);
  const type = element("scenario-type").value;
  if (!road) return message("Select a road first.", "error");


  const automaticName = `${types[type]}: ${displayName(road.name)}`.slice(0, 55) + ` #${Date.now()}`;
  const body = {
    name: element("scenario-name").value.trim() || automaticName,
    scenario_type: type,
    road_id: roadId
  };
  if (type === "traffic_light") body.green_ratio = Number(element("green-ratio").value);

  button.disabled = true;
  button.textContent = "Calculating…";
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
    message(`Scenario #${scenario.id} created. Simulation complete.`, "success");
  } catch (error) {
    message(error.message, "error");
  } finally {
    button.disabled = state.roads.length === 0;
    button.textContent = "Run simulation";
  }
}

async function showScenario(id, scroll = true) {
  try {
    const data = await api(`/scenarios/${id}/analysis?demo_live=${state.mode === "live"}`);
    state.selectedScenarioId = id;
    state.result = data; if (scroll) state.mapMode = "after";
    const scenario = state.scenarios.find((item) => item.id === id);
    if (scroll && scenario) element("road-select").value = String(scenario.road_id);
    renderMap(); renderFlows(data);
    const baseline = data.baseline.metrics;
    const changed = data.scenario.metrics;
    const difference = data.difference_trip_minutes;

    element("result-title").textContent = displayName(scenario?.name) || `#${id}`;
    element("result-before").textContent = minutes(baseline.average_trip_minutes);
    element("result-after").textContent = minutes(changed.average_trip_minutes);
    element("result-delta").textContent = difference === null ? "—"
      : `${difference > 0 ? "+" : ""}${number(difference)} min`;
    element("result-unserved").textContent = number(changed.unserved_vehicles);

    const deltaNode = element("result-delta");
    deltaNode.className = difference === null ? "" : difference < 0 ? "good" : difference > 0 ? "bad" : "";
    let explanation = "Average trip time is unchanged.";
    if (difference > 0) explanation = "Average trip time increased in this scenario.";
    if (difference < 0) explanation = "Average trip time decreased in this scenario.";
    if (changed.unserved_vehicles > 0) {
      explanation += ` Warning: ${number(changed.unserved_vehicles)} vehicles per hour could not find a route.`;
    }
    if (scenario?.scenario_type === "bus_lane") {
      explanation += " The model measures the impact on cars, not benefits to bus passengers.";
    }
    element("result-comment").textContent = explanation;
    const originalRoad = data.baseline.roads.find((road) => road.road_id === scenario?.road_id);
    const modifiedRoad = data.scenario.roads.find((road) => road.road_id === scenario?.road_id);
    element("capacity-change").textContent = originalRoad && modifiedRoad
      ? `Capacity of “${displayName(originalRoad.road_name)}”: ${number(originalRoad.capacity)} → ${number(modifiedRoad.capacity)} veh/h.`
      : "";

    const body = clearTable("changes-body");
    for (const change of data.changes) {
      addRow(body, [displayName(change.road_name), number(change.before_vehicles),
        number(change.after_vehicles),
        `${change.difference_vehicles > 0 ? "+" : ""}${number(change.difference_vehicles)}`]);
    }
    if (data.changes.length === 0) addRow(body, ["Traffic flows are unchanged", "—", "—", "—"]);
    element("result").hidden = false;
    if (scroll) element("result").scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    message(error.message, "error");
  }
}

// Admin feature: PATCH /roads/{id}. Simple prompt() form, easy to explain.
async function editRoad(road) {
  const lanes = window.prompt(`Lanes for “${displayName(road.name)}” (1–8):`, road.lanes);
  if (lanes === null) return;
  const capacity = window.prompt("Capacity, veh/h (100–10000):", road.capacity);
  if (capacity === null) return;
  try {
    await api(`/roads/${road.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lanes: Number(lanes), capacity: Number(capacity) })
    });
    await refresh();
    clearResult(); element("comparison").hidden = true;
    message(`Road #${road.id} updated and saved to the database.`, "success");
  } catch (error) {
    message(error.message, "error");
  }
}

async function deleteScenario(scenario) {
  if (!window.confirm(`Delete scenario “${displayName(scenario.name)}”?`)) return;
  try {
    await api(`/scenarios/${scenario.id}`, { method: "DELETE" });
    await refresh();
    if (state.selectedScenarioId === scenario.id) clearResult();
    element("comparison").hidden = true;
    message(`Scenario #${scenario.id} deleted.`, "success");
  } catch (error) {
    message(error.message, "error");
  }
}

async function compareScenarios(scroll = true) {
  const ids = state.scenarios.slice(-10).map((scenario) => scenario.id);
  if (!ids.length) return message("Create at least one scenario first.", "error");
  const button = element("compare-button");
  button.disabled = true;
  try {
    const query = ids.map((id) => `scenario_ids=${encodeURIComponent(id)}`).join("&");
    const result = await api(`/analysis/compare?${query}&demo_live=${state.mode === "live"}`);
    const body = clearTable("comparison-body");
    for (const entry of result.entries) {
      addRow(body, [entry.scenario_id === null ? "Baseline (no changes)" : displayName(entry.label),
        minutes(entry.metrics.average_trip_minutes),
        number(entry.metrics.congested_roads),
        number(entry.metrics.unserved_vehicles)]);
    }
    element("best-option").textContent = `Best option by selected metrics: ${displayName(result.best_option)}. ` +
      "Options are ranked first by unserved vehicles, then by trip time. " +
      (state.scenarios.length > 10 ? "Only the 10 most recent scenarios are shown." : "");
    renderComparison(result.entries);
    element("comparison").hidden = false;
    if (scroll) element("comparison").scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    message(error.message, "error");
  } finally {
    button.disabled = state.scenarios.length === 0;
  }
}

async function start() {
  setupVisuals();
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
      clearResult();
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
      signOut("Sign in to continue.");
    }
  }
 
  window.setInterval(async () => {
    if (!accessToken || !currentUser || state.mode !== "live") return;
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

// UI visualizations use only metrics returned by FastAPI; no separate traffic calculation.
const SVG_NS = "http://www.w3.org/2000/svg";
const colors = {free:"#50e3bb",busy:"#f5bd70",congested:"#ff8288",closed:"#84939f"};
function svgNode(tag, attrs = {}, text = "") {
  const node = document.createElementNS(SVG_NS, tag);
  Object.entries(attrs).forEach(([k,v]) => node.setAttribute(k,String(v)));
  if (text) node.textContent = text;
  return node;
}
function networkPositions(codes) {
  const layout = {A:[520,70],B:[330,70],C:[140,70],D:[520,180],E:[330,180],F:[140,180],G:[520,290],H:[330,290],I:[140,290]};
  const standard = codes.every(code => layout[code]);
  if (standard) return layout;
  const cols = Math.max(2,Math.ceil(Math.sqrt(codes.length))), rows = Math.ceil(codes.length/cols);
  return Object.fromEntries(codes.map((code,i)=>[code,[75+(i%cols)*510/Math.max(1,cols-1),60+Math.floor(i/cols)*245/Math.max(1,rows-1)]]));
}
function renderMap() {
  const svg = element("network-map"); svg.replaceChildren();
  const analysis = state.mapMode === "after" && state.result ? state.result.scenario : state.baseline;
  element("map-after").disabled = !state.result;
  for (const mode of ["baseline","after"]) {
    const b=element(`map-${mode}`), active=state.mapMode===mode;
    b.classList.toggle("active",active); b.setAttribute("aria-pressed",String(active));
  }
  if (!analysis) return;
  const codes = [...new Set(analysis.roads.flatMap(r=>[r.source,r.target]))].sort();
  const pos=networkPositions(codes), selected=Number(element("road-select").value);
  const standard=codes.length===9 && codes.join("")==="ABCDEFGHI";
  if (standard) {
    [["Auezov St.",140],["Baitursynov St.",330],["Seifullin Ave.",520]].forEach(([name,x])=>svg.append(svgNode("text",{x,y:28,fill:"#a0b8c5","font-size":12,"text-anchor":"middle"},name)));
    [["Abay",70],["Satpayev",180],["Tole Bi",290]].forEach(([name,y])=>svg.append(svgNode("text",{x:14,y:y+4,fill:"#a0b8c5","font-size":12},name)));
  }
  for (const road of analysis.roads) {
    const a=pos[road.source], b=pos[road.target]; if(!a||!b)continue;
    const attrs={x1:a[0],y1:a[1],x2:b[0],y2:b[1]};
    const g=svgNode("g",{class:`road-edge${selected===road.road_id?" selected":""}`,tabindex:0,role:"button","aria-label":`${displayName(road.road_name)}: ${road.status=== "closed" ? "closed" : Math.round(road.congestion_ratio*100)+"%"}`,"aria-pressed":String(selected===road.road_id),"data-road-id":road.road_id});
    g.append(svgNode("title",{},`${displayName(road.road_name)} · ${number(road.vehicles)} veh/h`));
    g.append(svgNode("line",{...attrs,class:"edge-halo"}),svgNode("line",{...attrs,class:"edge-line",stroke:colors[road.status]||colors.free,...(road.status==="closed"?{"stroke-dasharray":"9 10"}:{})}),svgNode("line",{...attrs,class:"edge-hit"}));
    const x=(a[0]+b[0])/2,y=(a[1]+b[1])/2;
    g.append(svgNode("rect",{x:x-25,y:y-11,width:50,height:22,rx:7,fill:"#102b37",stroke:"#385564"}),svgNode("text",{x,y:y+4,fill:colors[road.status]||colors.free,"font-size":11,"font-weight":700,"text-anchor":"middle","pointer-events":"none"},road.status==="closed"?"×":`${Math.round(road.congestion_ratio*100)}%`));
    const choose=()=>{element("road-select").value=String(road.road_id);renderMap();};
    g.addEventListener("click",choose);g.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();choose();svg.querySelector(`[data-road-id="${road.road_id}"]`)?.focus();}});svg.append(g);
  }
  for(const code of codes){const [x,y]=pos[code];const node=svgNode("g",{"pointer-events":"none"});node.append(svgNode("title",{},displayName(state.live?.intersections[code]||code)),svgNode("circle",{cx:x,cy:y,r:12,fill:"#0d2330",stroke:"#afc9d1","stroke-width":2}),svgNode("text",{x,y:y+4,fill:"#e9f4f3","font-size":11,"font-weight":700,"text-anchor":"middle"},code));svg.append(node);}
  const road=analysis.roads.find(r=>r.road_id===selected); const details=element("inspector-stats");details.replaceChildren();
  element("inspector-name").textContent=displayName(road?.road_name)||"Select a road";
  if(road) for(const [label,val] of [["Map view",state.mapMode==="after"?"After":"Before"],["Traffic flow",`${number(road.vehicles)} veh/h`],["Capacity",`${number(road.capacity)} veh/h`],["Utilization",road.status==="closed"?"Closed":`${Math.round(road.congestion_ratio*100)}%`],["Segment travel time",minutes(road.travel_minutes)],...(state.live?.road_conditions?.[road.road_id]?[["2GIS live speed",`${state.live.road_conditions[road.road_id].speed_kmh} km/h`],["2GIS travel time",`${Math.round(state.live.road_conditions[road.road_id].duration_s/60)} min`]]:[])]){const row=document.createElement("div"),span=document.createElement("span"),b=document.createElement("b");span.textContent=label;b.textContent=val;row.append(span,b);details.append(row);}
}
function chartRow(target,label,values,max,suffix=""){
  const row=document.createElement("div"),name=document.createElement("div"),pair=document.createElement("div");row.className="chart-row";name.className="chart-label";name.textContent=label;pair.className="chart-pair";
  values.forEach((value,i)=>{const track=document.createElement("div"),bar=document.createElement("div"),num=document.createElement("span");track.className="chart-track";bar.className=`chart-fill${i?" after":""}`;bar.style.width=`${value===null?0:Math.max(0,value)/max*78}%`;num.className="chart-value";num.textContent=value===null?"No route":`${number(value)}${suffix}`;track.append(bar,num);pair.append(track);});row.append(name,pair);target.append(row);
}
function renderFlows(data){const target=element("flow-chart");target.replaceChildren();const changes=data.changes.slice(0,6);if(!changes.length){target.textContent="No traffic redistribution.";return;}const max=Math.max(1,...changes.flatMap(r=>[r.before_vehicles,r.after_vehicles]));changes.forEach(r=>chartRow(target,displayName(r.road_name),[r.before_vehicles,r.after_vehicles],max));}
function renderComparison(entries){const target=element("compare-chart");target.replaceChildren();const max=Math.max(1,...entries.map(e=>e.metrics.average_trip_minutes||0));entries.forEach(e=>chartRow(target,e.scenario_id===null?"Baseline (no changes)":displayName(e.label),[e.metrics.average_trip_minutes],max," min"));}
function clearResult(){state.result=null;state.selectedScenarioId=null;state.mapMode="baseline";element("result").hidden=true;renderMap();}
function exportCSV(){if(!state.result)return;const data=state.result;const esc=v=>'"'+String(v??"").replaceAll('"','""')+'"';const rows=[["mode",state.mode],["scenario",displayName(data.scenario.label)],["road_id","road_name","before_vehicles","after_vehicles","difference_vehicles"],...data.scenario.roads.map(r=>{const before=data.baseline.roads.find(b=>b.road_id===r.road_id);return [r.road_id,displayName(r.road_name),before.vehicles,r.vehicles,r.vehicles-before.vehicles]})];const blob=new Blob(["\ufeff"+rows.map(row=>row.map(v=>esc(typeof v==="string"&&/^[=+@-]/.test(v)?"'"+v:v)).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"});const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=`whatif-scenario-${state.selectedScenarioId}.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function setupVisuals(){
  element("road-search").addEventListener("input",fillRoads);element("road-filter").addEventListener("change",fillRoads);element("road-select").addEventListener("change",renderMap);
  document.querySelectorAll(".preset").forEach(b=>b.addEventListener("click",()=>{element("scenario-type").value=b.dataset.preset;updateScenarioForm();}));
  element("map-baseline").addEventListener("click",()=>{state.mapMode="baseline";renderMap();});element("map-after").addEventListener("click",()=>{if(state.result){state.mapMode="after";renderMap();}});
  element("export-button").addEventListener("click",exportCSV);
  element("traffic-mode").value=state.mode;
  element("traffic-mode").addEventListener("change",async()=>{const previous=state.mode;state.mode=element("traffic-mode").value;clearResult();element("comparison").hidden=true;try{await refresh(true);}catch(error){state.mode=previous;element("traffic-mode").value=previous;message(error.message,"error");}});
}
start();
