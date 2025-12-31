from pathlib import Path
from datetime import datetime
import json
from typing import Dict, Any


class ChangelogManager:
    def __init__(self, changelog_dir: str = "changelogs"):
        self.dir = Path(changelog_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.dir / "index.json"
        if not self.index_file.exists():
            self.index_file.write_text(json.dumps({"releases": []}, indent=2))

    def add_entry(self, summary: str, details: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.utcnow().isoformat() + "Z"
        data = json.loads(self.index_file.read_text())
        release_number = len(data.get("releases", [])) + 1
        entry_id = f"release-{release_number}"
        entry = {"id": entry_id, "timestamp": now, "summary": summary, "details": details}
        data["releases"].append(entry)
        self.index_file.write_text(json.dumps(data, indent=2))
        # Also create a human-readable file with sanitized timestamp
        safe_time = now.replace(":", "-")
        file_path = self.dir / f"{entry_id}-{safe_time}.json"
        file_path.write_text(json.dumps(entry, indent=2))
        return entry


