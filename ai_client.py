from typing import Dict, Any, Optional
import os
import openai


class AIClient:
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("OpenAI API key is not configured. Set OPENAI_API_KEY or pass api_key")
        openai.api_key = self.api_key
        self.model = model

    def suggest_optimizations(self, automation: Dict[str, Any], findings: Dict[str, Any]) -> Dict[str, Any]:
        """Call OpenAI ChatCompletion to get structured suggestions.

        Returns a dict with keys:
        - summary: short text
        - suggestions: list of suggested edits (strings or YAML snippets)
        - severity: low/medium/high
        """
        prompt = (
            "You are an assistant that suggests improvements to Home Assistant automations. "
            "Given the automation configuration (in YAML or JSON) and deterministic findings, provide a concise set of suggestions. "
            "Return JSON only with fields: summary, severity (low|medium|high), suggestions (list of strings), and optional yaml_patch (string) that is a proposed updated automation YAML.\n\n"
            f"Automation:\n{automation}\n\nFindings:\n{findings}\n\nSuggestions:"
        )

        resp = openai.ChatCompletion.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=600,
            temperature=0.0,
        )
        text = resp["choices"][0]["message"]["content"].strip()
        # Try to parse as JSON; if not possible, return as free text
        import json

        try:
            return json.loads(text)
        except Exception:
            return {"summary": text.splitlines()[0] if text else "", "suggestions": [text], "severity": "medium"}


