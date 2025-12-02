from smarthome_layer.analyzer import Analyzer


def test_overlapping_triggers_detected():
    states = [{"entity_id": "sensor.motion_1"}, {"entity_id": "sensor.motion_2"}]
    services = {"light": {}, "sensor": {}}
    # Two triggers both tied to same entity -> overlapping
    automation = {
        "id": "overlap1",
        "trigger": [
            {"platform": "state", "entity_id": "sensor.motion_1", "to": "on"},
            {"platform": "state", "entity_id": "sensor.motion_1", "to": "on"}
        ],
        "action": [{"service": "light.turn_on", "entity_id": "light.living_room"}]
    }
    a = Analyzer(states, services, {"max_delay_seconds": 300})
    report = a.validate_automation(automation)
    assert any(i for i in report["issues"] if i["type"] == "overlapping_triggers")

