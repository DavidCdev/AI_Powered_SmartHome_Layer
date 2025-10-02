from typing import Dict, List, Any
import yaml


class Analyzer:
    def __init__(self, states: List[Dict[str, Any]], services: Dict[str, Any], settings: Dict[str, Any] | None = None):
        self.states = states
        self.entity_ids = {s["entity_id"] for s in states}
        self.services = services
        self.settings = settings or {}

    def _extract_entity_refs(self, automation: Dict[str, Any]) -> List[str]:
        refs = []
        # Basic probe through triggers, conditions, actions for `entity_id` mentions
        for key in ("trigger", "triggeres", "condition", "action", "actiones"):
            part = automation.get(key)
            if not part:
                continue
            text = yaml.safe_dump(part)
            for e in self.entity_ids:
                if e in text:
                    refs.append(e)
        return list(set(refs))

    def _detect_overlapping_triggers(self, automation: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect simple overlapping triggers (same entity, same platform repeated)."""
        triggers = automation.get("trigger") or []
        if not isinstance(triggers, list):
            triggers = [triggers]
        seen = {}
        overlaps = []
        for t in triggers:
            entity = t.get("entity_id") or t.get("device_id")
            platform = t.get("platform")
            key = (platform, entity)
            if entity and key in seen:
                overlaps.append({"platform": platform, "entity": entity, "count": 2})
            elif entity:
                seen[key] = 1
        return overlaps

    def _detect_race_conditions(self, automation: Dict[str, Any]) -> List[Dict[str, Any]]:
        issues = []
        mode = automation.get("mode")
        yaml_text = yaml.safe_dump(automation)
        if mode == "single":
            # single mode + delays or repeated fast actions is risky
            if "delay" in yaml_text:
                issues.append({"type": "race_condition", "reason": "single_mode_with_delay"})
            # repeated service calls to same entity
            actions = automation.get("action") or []
            if not isinstance(actions, list):
                actions = [actions]
            targets = []
            for a in actions:
                if isinstance(a, dict) and a.get("service"):
                    # entity_id may be under data or top-level
                    eid = a.get("entity_id") or (a.get("data") or {}).get("entity_id")
                    if eid:
                        targets.append(eid)
            dupes = {t for t in targets if targets.count(t) > 1}
            if dupes:
                issues.append({"type": "race_condition", "reason": "repeated_actions_on_same_entity", "entities": list(dupes)})
        return issues

    def validate_automation(self, automation: Dict[str, Any]) -> Dict[str, Any]:
        """Run rule-based checks and return a report dict."""
        report = {"id": automation.get("id") or automation.get("alias") or automation.get("entity_id"), "issues": []}

        # 1) Check entity references exist
        refs = self._extract_entity_refs(automation)
        missing = [r for r in refs if r not in self.entity_ids]
        if missing:
            report["issues"].append({"type": "missing_entities", "missing": missing})

        # 2) Check for long delays
        yaml_text = yaml.safe_dump(automation)
        if "delay" in yaml_text:
            # crude check for suspiciously large delays (> configured limit)
            limit = self.settings.get("max_delay_seconds", 300)
            import re

            matches = re.findall(r"delay:.*?(\d+)", yaml_text)
            for m in matches:
                try:
                    if int(m) > limit:
                        report["issues"].append({"type": "long_delay", "seconds": int(m)})
                except Exception:
                    pass

        # 3) Mode warnings
        mode = automation.get("mode")
        if mode in (None, "single"):
            report["issues"].append({"type": "mode_risk", "mode": mode})

        # 3b) Race conditions (single mode + delays or repeated actions)
        race_issues = self._detect_race_conditions(automation)
        for ri in race_issues:
            report["issues"].append(ri)

        # 4) Overlapping triggers
        overlaps = self._detect_overlapping_triggers(automation)
        if overlaps:
            report["issues"].append({"type": "overlapping_triggers", "details": overlaps})

        # 5) Basic action/service checks
        # detect service calls not in available services
        if "action" in automation:
            actions = automation["action"] if isinstance(automation["action"], list) else [automation["action"]]
            missing_services = []
            for a in actions:
                service = a.get("service") if isinstance(a, dict) else None
                if service and "." in service:
                    domain = service.split(".")[0]
                    if domain not in self.services:
                        missing_services.append(service)
            if missing_services:
                report["issues"].append({"type": "missing_services", "services": missing_services})

        return report

    def analyze(self, automations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        for a in automations:
            results.append(self.validate_automation(a))
        return results
