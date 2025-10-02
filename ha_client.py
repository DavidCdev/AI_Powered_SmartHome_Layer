import requests
from typing import List, Dict, Any


class HomeAssistantClient:
    """Simple Home Assistant REST client.

    Uses Long-Lived Access Token for authorization. This is intentionally small and
    focused on read-only operations for analysis and dashboard generation.
    """

    def __init__(self, base_url: str, token: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        self.timeout = timeout

    def _get(self, path: str) -> Any:
        url = f"{self.base_url}{path}"
        r = requests.get(url, headers=self.headers, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def get_automations(self) -> List[Dict[str, Any]]:
        """Return configuration-level automation list if available, otherwise fall back to states."""
        try:
            return self._get("/api/config/automation")
        except Exception:
            # Fallback: use states of `automation` domain
            states = self._get("/api/states")
            return [s for s in states if s.get("entity_id", "").startswith("automation.")]

    def get_states(self) -> List[Dict[str, Any]]:
        return self._get("/api/states")

    def get_services(self) -> Dict[str, Any]:
        return self._get("/api/services")

    # Note: write operations are intentionally not added by default. If you need
    # to apply changes remotely, do so through a safe, opt-in method (not implemented here).