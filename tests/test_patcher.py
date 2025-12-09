from smarthome_layer.patcher import create_patch


def test_create_patch_contains_diff():
    original = "alias: Test\ntrigger:\n  - platform: state\n    entity_id: sensor.temp\naction:\n  - service: switch.turn_on\n"
    suggested = "alias: Test\ntrigger:\n  - platform: state\n    entity_id: sensor.temp\naction:\n  - service: switch.turn_off\n"
    patch_path = create_patch(original, suggested, out_dir="tests/patches")
    text = patch_path.read_text()
    assert "--- original.yaml" in text or "diff --git" in text
    assert "switch.turn_on" in text and "switch.turn_off" in text

