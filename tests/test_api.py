
def create_scenario(client, scenario_type, road_id=4, green_ratio=None, name=None):
    body = {
        "name": name or f"Try {scenario_type}",
        "scenario_type": scenario_type,
        "road_id": road_id,
    }
    if green_ratio is not None:
        body["green_ratio"] = green_ratio
    return client.post("/scenarios", json=body)


def test_health_and_documentation(client):
    home = client.get("/")
    assert home.status_code == 200
    assert "text/html" in home.headers["content-type"]
    assert "WhatIf Traffic" in home.text
    assert "Version 5" in home.text
    assert '<html lang="en">' in home.text
    assert "Run simulation" in home.text
    assert "Access your workspace" in home.text
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_baseline_exists_and_conserves_demand(client):
    result = client.get("/analysis/baseline")
    assert result.status_code == 200
    data = result.json()
    assert len(data["roads"]) == 12
    metrics = data["metrics"]
    assert metrics["total_demand"] == 4330
    assert metrics["served_vehicles"] + metrics["unserved_vehicles"] == 4330
    assert metrics["unserved_vehicles"] == 0


def test_create_and_analyze_closure(client):
    response = create_scenario(client, "closure")
    assert response.status_code == 201
    item = response.json()
    assert item["id"] == 1
    analysis = client.get("/scenarios/1/analysis")
    assert analysis.status_code == 200
    data = analysis.json()
    road = next(r for r in data["scenario"]["roads"] if r["road_id"] == 4)
    assert road["status"] == "closed"
    assert road["vehicles"] == 0
    assert road["capacity"] == 0
    assert data["changes"]
    assert data["scenario"]["metrics"]["served_vehicles"] == 4330


def test_create_and_analyze_bus_lane(client):
    assert create_scenario(client, "bus_lane").status_code == 201
    data = client.get("/scenarios/1/analysis").json()
    road = next(r for r in data["scenario"]["roads"] if r["road_id"] == 4)
    assert road["capacity"] == 500
    assert "Bus benefits" in data["scenario"]["warnings"][0]


def test_create_and_analyze_traffic_light(client):
    response = create_scenario(client, "traffic_light", green_ratio=0.8)
    assert response.status_code == 201
    data = client.get("/scenarios/1/analysis").json()
    road = next(r for r in data["scenario"]["roads"] if r["road_id"] == 4)
    assert road["capacity"] == round(1000 * .8 / .6)


def test_compare_scenarios(client):
    create_scenario(client, "closure", name="Close Main")
    create_scenario(client, "traffic_light", green_ratio=0.8, name="Longer Green")
    response = client.get("/analysis/compare?scenario_ids=1&scenario_ids=2")
    assert response.status_code == 200
    assert len(response.json()["entries"]) == 3
    assert response.json()["best_option"]


def test_scenario_update_and_delete(client):
    create_scenario(client, "traffic_light", green_ratio=0.8)
    response = client.patch("/scenarios/1", json={"name": "Green 70", "green_ratio": 0.7})
    assert response.status_code == 200
    assert response.json()["green_ratio"] == 0.7
    assert client.delete("/scenarios/1").status_code == 204
    assert client.get("/scenarios/1").status_code == 404


def test_road_crud_and_filter(client):
    new = {"name": "Bypass Road", "source": "A", "target": "F", "length_km": 2.1,
           "speed_kmh": 50, "lanes": 2, "capacity": 800, "green_ratio": .6}
    response = client.post("/roads", json=new)
    assert response.status_code == 201
    road_id = response.json()["id"]
    assert client.get(f"/roads/{road_id}").status_code == 200
    assert any(r["id"] == road_id for r in client.get("/roads?source=F").json())
    assert client.patch(f"/roads/{road_id}", json={"speed_kmh": 55}).json()["speed_kmh"] == 55
    assert client.delete(f"/roads/{road_id}").status_code == 204
    assert client.get(f"/roads/{road_id}").status_code == 404


def test_demand_crud(client):
    response = client.post("/demands", json={"origin": "A", "destination": "C", "vehicles": 90})
    assert response.status_code == 201
    item_id = response.json()["id"]
    assert client.get(f"/demands/{item_id}").status_code == 200
    assert client.patch(f"/demands/{item_id}", json={"vehicles": 120}).json()["vehicles"] == 120
    assert client.get("/analysis/baseline").json()["metrics"]["total_demand"] == 4450
    assert client.delete(f"/demands/{item_id}").status_code == 204
    assert client.get(f"/demands/{item_id}").status_code == 404


def test_invalid_input_422(client):
    response = client.post("/roads", json={"name": "Too small"})
    assert response.status_code == 422
    assert "detail" in response.json()
    assert create_scenario(client, "traffic_light").status_code == 422
    assert create_scenario(client, "closure", green_ratio=0.5).status_code == 422
    assert client.post("/demands", json={"origin": "A", "destination": "A", "vehicles": 2}).status_code == 422
    assert client.post("/demands", json={"origin": "X", "destination": "A", "vehicles": 2}).status_code == 400
    assert client.patch("/roads/1", json={"unknown_field": 42}).status_code == 422
    assert client.patch("/roads/1", json={}).status_code == 400
    assert client.patch("/roads/1", json={"capacity": None}).status_code == 422
    assert client.patch("/roads/1", json={"target": "A"}).status_code == 422


def test_conflicts_409(client):
    assert client.post("/roads", json={
        "name": "Duplicate", "source": "B", "target": "A", "length_km": 1,
        "speed_kmh": 40, "lanes": 2, "capacity": 1000, "green_ratio": .6,
    }).status_code == 409
    create_scenario(client, "closure")
    assert client.delete("/roads/4").status_code == 409
    assert create_scenario(client, "closure", name="Try closure").status_code == 409
    assert create_scenario(client, "traffic_light", green_ratio=.6).status_code == 409
    assert client.patch("/scenarios/1", json={"green_ratio": .8}).status_code == 400


def test_bus_lane_needs_two_lanes(client):
    assert client.patch("/roads/4", json={"lanes": 1}).status_code == 200
    assert create_scenario(client, "bus_lane").status_code == 409


def test_missing_objects_404(client):
    assert client.get("/roads/999").status_code == 404
    assert client.get("/demands/999").status_code == 404
    assert client.get("/scenarios/999/analysis").status_code == 404
    assert client.get("/analysis/compare?scenario_ids=999").status_code == 404


def test_compare_rejects_duplicate_ids(client):
    create_scenario(client, "closure")
    assert client.get("/analysis/compare?scenario_ids=1&scenario_ids=1").status_code == 400


def test_deleting_node_used_in_demands_is_blocked(client):
    assert client.delete("/roads/8").status_code == 204
    assert client.delete("/roads/11").status_code == 409


def test_disconnect_scenario_warns_when_route_missing(client):
    assert client.delete("/roads/8").status_code == 204
    result = create_scenario(client, "closure", road_id=11)
    assert result.status_code == 201
    metrics = client.get("/scenarios/1/analysis").json()["scenario"]["metrics"]
    assert metrics["unserved_vehicles"] > 0
    assert metrics["served_vehicles"] + metrics["unserved_vehicles"] == metrics["total_demand"]


def test_road_patch_cannot_break_bus_lane_scenario(client):
    create_scenario(client, "bus_lane")
    assert client.patch("/roads/4", json={"lanes": 1}).status_code == 409


def test_scenario_filter(client):
    create_scenario(client, "closure", name="Close road")
    create_scenario(client, "traffic_light", name="Change signal", green_ratio=.8)
    result = client.get("/scenarios?scenario_type=closure")
    assert result.status_code == 200
    assert len(result.json()) == 1
    assert result.json()[0]["scenario_type"] == "closure"


def test_all_three_workflows_can_be_compared_end_to_end(client):
    cases = [
        {"name": "Road closure demo", "scenario_type": "closure", "road_id": 4},
        {"name": "Bus lane demo", "scenario_type": "bus_lane", "road_id": 4},
        {"name": "Signal timing demo", "scenario_type": "traffic_light", "road_id": 4,
         "green_ratio": 0.8},
    ]
    for case in cases:
        response = client.post("/scenarios", json=case)
        assert response.status_code == 201, response.text
        assert client.get(f"/scenarios/{response.json()['id']}/analysis").status_code == 200
    compare = client.get("/analysis/compare?scenario_ids=1&scenario_ids=2&scenario_ids=3")
    assert compare.status_code == 200
    assert len(compare.json()["entries"]) == 4
    assert compare.json()["best_option"]


def test_frontend_contains_working_api_integration(client):
    js = client.get("/static/app.js").text
    assert 'api("/roads")' in js
    assert 'api("/scenarios")' in js
    assert '/traffic/live?demo_live=' in js
    assert 'method: "POST"' in js
    assert 'method: "DELETE"' in js
    assert 'scenario_ids=' in js


def test_almaty_demo_snapshot_and_real_street_names(client):
    response = client.get("/traffic/live")
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "Алматы"
    assert data["is_real_time_data"] is False
    assert data["data_source"] == "synthetic_simulation_not_city_sensors"
    assert data["refresh_seconds"] == 60
    assert len(data["intersections"]) == 9
    assert len(data["baseline"]["roads"]) == 12
    names = " ".join(r["name"] for r in client.get("/roads").json())
    for street in ("Абая", "Сатпаева", "Толе би", "Сейфуллина", "Байтурсынова", "Ауэзова"):
        assert street in names
    assert data["baseline"]["metrics"]["served_vehicles"] + data["baseline"]["metrics"]["unserved_vehicles"] == data["baseline"]["metrics"]["total_demand"]


def test_live_mode_matches_scenarios(client):
    assert create_scenario(client, "closure").status_code == 201
    assert create_scenario(client, "bus_lane").status_code == 201
    assert create_scenario(client, "traffic_light", green_ratio=.8).status_code == 201
    baseline = client.get("/analysis/baseline?demo_live=true")
    assert baseline.status_code == 200
    metrics = baseline.json()["metrics"]
    scenario = client.get("/scenarios/1/analysis?demo_live=true")
    assert scenario.status_code == 200
    assert scenario.json()["baseline"]["metrics"]["total_demand"] == metrics["total_demand"]
    assert client.get("/analysis/compare?scenario_ids=1&scenario_ids=2&scenario_ids=3&demo_live=true").status_code == 200


def test_synthetic_demand_varies_by_hour_but_not_within_minute(client):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from database.snapshot import get_snapshot
    from database.session import get_db
    from services.demo_traffic import synthetic_demands
    # use the database dependency supplied by the fixture
    generator = client.app.dependency_overrides[get_db]()
    try:
        _, demands, _ = get_snapshot(next(generator))
    finally:
        generator.close()
    zone = ZoneInfo("Asia/Almaty")
    morning = datetime(2026, 11, 11, 8, 0, 10, tzinfo=zone)
    night = datetime(2026, 11, 11, 2, 0, 10, tzinfo=zone)
    same_minute = datetime(2026, 11, 11, 8, 0, 58, tzinfo=zone)
    morning_demands = synthetic_demands(demands, morning)
    night_demands = synthetic_demands(demands, night)
    assert sum(d.vehicles for d in morning_demands.values()) > sum(d.vehicles for d in night_demands.values())
    assert morning_demands == synthetic_demands(demands, same_minute)


def test_fixed_snapshot_matches_baseline(client):
    fixed = client.get("/traffic/live?demo_live=false").json()
    assert fixed["is_real_time_data"] is False
    assert fixed["baseline"] == client.get("/analysis/baseline").json()
    assert fixed["baseline"] == client.get("/traffic/live?demo_live=false").json()["baseline"]
