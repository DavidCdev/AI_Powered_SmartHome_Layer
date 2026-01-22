from pathlib import Path
from datetime import datetime
import difflib
import yaml
from typing import Dict, Any, Optional


def format_automation_yaml(automation: Dict[str, Any]) -> str:
    # Ensure consistent YAML formatting for diffs
    return yaml.safe_dump(automation, sort_keys=False)


def create_patch(original_yaml: str, suggested_yaml: str, out_dir: str = "patches") -> Path:
    """Create a unified diff patch between two YAML strings and save it to out_dir."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    t = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    patch_name = out / f"automation-change-{t}.patch"

    orig_lines = original_yaml.splitlines(keepends=True)
    new_lines = suggested_yaml.splitlines(keepends=True)
    diff = difflib.unified_diff(orig_lines, new_lines, fromfile="original.yaml", tofile="suggested.yaml")
    diff_text = "".join(diff)
    patch_name.write_text(diff_text)
    return patch_name


def generate_patch_from_ai(automation: Dict[str, Any], ai_result: Dict[str, Any], out_dir: str = "patches") -> Optional[Path]:
    # Prefer an explicit yaml_patch provided by the AI response
    yaml_patch = ai_result.get("yaml_patch") if isinstance(ai_result, dict) else None
    if not yaml_patch:
        return None

    original = format_automation_yaml(automation)
    # If AI returned JSON-like string representing YAML, try loading then dumping to normalize
    try:
        suggested_obj = yaml.safe_load(yaml_patch)
        suggested = yaml.safe_dump(suggested_obj, sort_keys=False)
    except Exception:
        suggested = yaml_patch

    return create_patch(original, suggested, out_dir=out_dir)


def apply_patch_locally(patch_path: Path) -> bool:
    """Try to apply a patch using `git apply`. Returns True on success."""
    import subprocess

    try:
        subprocess.run(["git", "apply", str(patch_path)], check=True)
        return True
    except Exception:
        return False


