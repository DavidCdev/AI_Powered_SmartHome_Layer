from typing import Dict
import yaml


def generate_lock_card(entity_id: str, title: str | None = None) -> str:
    card = {
        "type": "entities",
        "title": title or "Smart Locks",
        "entities": [
            {"entity": entity_id, "name": title or entity_id}
        ],
    }
    return yaml.safe_dump(card)


def generate_relay_card(entity_id: str, title: str | None = None) -> str:
    card = {
        "type": "entities",
        "title": title or "Relays",
        "entities": [{"entity": entity_id, "type": "custom:toggle-entity-row"}],
    }
    return yaml.safe_dump(card)


def generate_camera_card(entity_id: str, title: str | None = None) -> str:
    card = {
        "type": "picture-entity",
        "entity": entity_id,
        "show_state": True,
        "camera_view": "live",
        "name": title or entity_id,
    }
    return yaml.safe_dump(card)
