from smarthome_layer.changelog import ChangelogManager
import json
import shutil
from pathlib import Path


def test_changelog_add_entry_creates_files(tmp_path):
    d = tmp_path / "chlogs"
    mgr = ChangelogManager(str(d))
    entry = mgr.add_entry("Test change", {"source": "test"})
    assert entry["id"].startswith("release-")
    # index file exists and contains release
    idx = d / "index.json"
    data = json.loads(idx.read_text())
    assert len(data["releases"]) >= 1
    # file named with id exists
    files = list(d.iterdir())
    assert any(str(entry["id"]) in f.name for f in files)