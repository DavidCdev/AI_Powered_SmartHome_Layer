from smarthome_layer.analyzer import Analyzer


def test_missing_entity_detection():
    states = [{"entity_id": "lock.front_door"}, {"entity_id": "switch.relay1"}]
    services = {"lock": {}, "switch": {}}
    automation = {"id": "1", "trigger": [{"platform": "state", "entity_id": "sensor.unknown"}], "action": [{"service": "lock.lock", "entity_id": "lock.front_door"}]}
    a = Analyzer(states, services, {"max_delay_seconds": 30})
    report = a.validate_automation(automation)
    assert any(i for i in report["issues"] if i["type"] == "missing_entities")
