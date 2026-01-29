# AI-Powered Smart Home Layer 🔧🤖

**AI-Powered Smart Home Layer** is a Python-based toolkit that integrates with Home Assistant to review your automations, validate reliability, suggest optimizations using AI (e.g., OpenAI), and generate enhanced Lovelace dashboard snippets for smart locks, relays, and cameras.

## Features ✅

- Automation analysis and reliability validation (missing entities, suspicious delays, conflicting triggers). ⚠️
- AI-driven optimization suggestions for automations via OpenAI (or compatible APIs). 💡
- Dashboard generator with recommended Lovelace YAML snippets for locks, relays, and cameras. 🖼️
- Auto-generated, versioned changelogs for suggested changes and applied updates. 📜
- CLI for easy auditing, suggestion preview, and changelog generation. 🔧

---

## Quickstart

1. Copy `config.example.yaml` to `config.yaml` and fill in your Home Assistant URL, long-lived access token, and OpenAI API key.

2. Install dependencies:

```bash
pip install -r requirements.txt
# or use poetry
poetry install
```

3. Run a dry analysis:

```bash
smarthome analyze --dry-run
```

4. Generate dashboards for devices:

```bash
smarthome generate-dashboard --type locks
```

---

## Workflow ✨

1. The tool fetches automations and entity states from your Home Assistant instance.
2. It runs deterministic validators to flag missing entities, suspicious configuration, and reliability concerns.
3. It invokes an AI model with automation + context, asking for optimization suggestions (keeps requests minimal and structured).
4. Suggestions are returned as structured recommendations and optional YAML patches.
5. Suggested changes are recorded in versioned changelogs under `changelogs/`.
6. You can review recommendations, export them as patch files, or apply manually via Home Assistant UI.

---

## Security & Safety 🔐
- The tool only reads configuration and states by default; applying changes requires `--apply` and explicit user consent.
- Keep your tokens in `.env` or `config.yaml`; do not commit secrets.

---

## Special Features 💡
- Reliability checks focus on race conditions (overlapping triggers), unreachable entities, and automations that will silently fail in `single` mode.
- AI prompts are trimmed to the minimum context needed to reduce cost while keeping suggestions actionable.

---

## Files of Interest
- `smarthome_layer/ha_client.py` — Home Assistant REST helper
- `smarthome_layer/analyzer.py` — deterministic checks and reliability rules
- `smarthome_layer/ai_client.py` — OpenAI wrapper for suggestions
- `smarthome_layer/dashboard.py` — Lovelace snippet generator
- `smarthome_layer/changelog.py` — versioned changelog helper

---

For more details, see `smarthome_layer/` source files and run `smarthome --help`.


