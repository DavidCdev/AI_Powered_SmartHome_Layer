import argparse
import yaml
import os
import sys
import requests
from .ha_client import HomeAssistantClient
from .analyzer import Analyzer
from .ai_client import AIClient
from .dashboard import generate_lock_card, generate_relay_card, generate_camera_card
from .changelog import ChangelogManager
from .patcher import generate_patch_from_ai, create_patch, apply_patch_locally
from .git_ops import GitOps


def load_config(path: str = "config.yaml"):
    if not os.path.exists(path):
        raise FileNotFoundError("config.yaml not found. Copy config.example.yaml to config.yaml and edit it.")
    with open(path, "r") as f:
        return yaml.safe_load(f)


def _find_automation(automations, identifier: str):
    for a in automations:
        if str(a.get("id")) == identifier or str(a.get("alias")) == identifier or str(a.get("entity_id", "")).endswith(identifier) or identifier in str(a.get("alias", "")):
            return a
    return None


def cmd_analyze(args):
    cfg = load_config(args.config)
    ha = HomeAssistantClient(cfg["home_assistant"]["base_url"], cfg["home_assistant"]["token"])
    states = ha.get_states()
    services = {d["domain"]: d for d in ha.get_services()}
    automations = ha.get_automations()
    analyzer = Analyzer(states, services, cfg.get("settings", {}))
    report = analyzer.analyze(automations)
    print(yaml.safe_dump(report, sort_keys=False))
    if args.dry_run:
        print("Dry run complete. To generate AI suggestions, run 'smarthome suggest'.")


def cmd_suggest(args):
    cfg = load_config(args.config)
    ai = AIClient(api_key=cfg.get("openai", {}).get("api_key"), model=cfg.get("openai", {}).get("model", "gpt-4o-mini"))
    ha = HomeAssistantClient(cfg["home_assistant"]["base_url"], cfg["home_assistant"]["token"])
    states = ha.get_states()
    services = {d["domain"]: d for d in ha.get_services()}
    automations = ha.get_automations()
    analyzer = Analyzer(states, services, cfg.get("settings", {}))
    report = analyzer.analyze(automations)
    # Pair automations with reports
    suggestions = []
    for a, r in zip(automations, report):
        try:
            s = ai.suggest_optimizations(a, r)
        except Exception as e:
            s = {"error": str(e)}
        suggestions.append({"automation": a, "report": r, "ai": s})
        if args.write_patches and isinstance(s, dict) and s.get("yaml_patch"):
            p = generate_patch_from_ai(a, s, out_dir=args.patch_dir)
            if p:
                print(f"Wrote patch: {p}")
    print(yaml.safe_dump(suggestions, sort_keys=False))


def cmd_patch(args):
    cfg = load_config(args.config)
    ai = AIClient(api_key=cfg.get("openai", {}).get("api_key"), model=cfg.get("openai", {}).get("model", "gpt-4o-mini"))
    ha = HomeAssistantClient(cfg["home_assistant"]["base_url"], cfg["home_assistant"]["token"])
    automations = ha.get_automations()

    targets = []
    if args.automation_id:
        a = _find_automation(automations, args.automation_id)
        if not a:
            print(f"Automation '{args.automation_id}' not found.")
            return
        targets = [a]
    else:
        targets = automations

    created = []
    for a in targets:
        try:
            s = ai.suggest_optimizations(a, {})
        except Exception as e:
            print(f"AI error for automation {a.get('id')}: {e}")
            continue
        p = generate_patch_from_ai(a, s, out_dir=args.patch_dir)
        if p:
            print(f"Created patch: {p}")
            created.append(p)
        else:
            print(f"No yaml_patch suggested for automation {a.get('id')}")

    if not created:
        print("No patches created.")


def cmd_apply(args):
    cfg = load_config(args.config)
    ai = AIClient(api_key=cfg.get("openai", {}).get("api_key"), model=cfg.get("openai", {}).get("model", "gpt-4o-mini"))
    ha = HomeAssistantClient(cfg["home_assistant"]["base_url"], cfg["home_assistant"]["token"])
    automations = ha.get_automations()

    a = _find_automation(automations, args.automation_id)
    if not a:
        print(f"Automation '{args.automation_id}' not found.")
        return

    s = ai.suggest_optimizations(a, {})
    patch_path = generate_patch_from_ai(a, s, out_dir=args.patch_dir)
    if not patch_path:
        print("No yaml_patch available from AI; nothing to apply.")
        return

    diff_text = patch_path.read_text()
    print("--- Proposed Patch ---")
    print(diff_text)

    if not args.yes:
        confirm = input("Apply this patch? (yes/no): ")
        if confirm.lower() not in ("y", "yes"):
            print("Aborted by user.")
            return

    # Apply via requested method
    if args.method == "git":
        ops = GitOps(repo_path=args.repo or ".")
        branch = args.branch or f"smarthome/fix-{a.get('id') or a.get('alias') or 'auto'}"
        try:
            ops.create_branch(branch)
            ops.commit_files([str(patch_path)], message=args.message or f"Apply AI suggestion for {a.get('id')}", branch=branch)
            if args.push:
                ops.push_branch(branch)
            if args.open_pr:
                created = ops.create_pr_with_gh(branch, args.pr_title or f"AI: Fix automation {a.get('id')}")
                print("PR created via gh" if created else "Failed to create PR via gh")
        except Exception as e:
            print(f"Git operation failed: {e}")
            return

    if args.push_to_ha and cfg.get("home_assistant", {}).get("apply_endpoint"):
        url = cfg["home_assistant"]["apply_endpoint"]
        headers = {"Authorization": f"Bearer {cfg['home_assistant'].get('token')}", "Content-Type": "text/plain"}
        resp = requests.post(url, headers=headers, data=diff_text.encode("utf-8"))
        if resp.status_code in (200, 201):
            print("Patch posted to Home Assistant apply endpoint successfully.")
        else:
            print(f"Failed to post patch to Home Assistant: {resp.status_code} {resp.text}")

    # As a last step, try to apply locally with git apply if requested
    if args.apply_local:
        ok = apply_patch_locally(patch_path)
        print("Patch applied locally." if ok else "Failed to apply patch locally - check git apply output.")


def cmd_generate_dashboard(args):
    if args.type == "locks":
        print(generate_lock_card(args.entity, args.title))
    elif args.type == "relays":
        print(generate_relay_card(args.entity, args.title))
    elif args.type == "cameras":
        print(generate_camera_card(args.entity, args.title))


def cmd_changelog(args):
    mgr = ChangelogManager(args.dir)
    entry = mgr.add_entry(args.summary, {"source": args.source or "manual"})
    print(entry)


def main():
    p = argparse.ArgumentParser(prog="smarthome")
    p.add_argument("--config", default="config.yaml")
    sp = p.add_subparsers(dest="cmd")

    a = sp.add_parser("analyze")
    a.add_argument("--dry-run", action="store_true")
    a.set_defaults(func=cmd_analyze)

    s = sp.add_parser("suggest")
    s.add_argument("--write-patches", action="store_true", help="Write patches for automations where AI returns a yaml_patch")
    s.add_argument("--patch-dir", default="patches")
    s.set_defaults(func=cmd_suggest)

    p_patch = sp.add_parser("patch")
    p_patch.add_argument("--automation-id", required=False)
    p_patch.add_argument("--patch-dir", default="patches")
    p_patch.set_defaults(func=cmd_patch)

    p_apply = sp.add_parser("apply")
    p_apply.add_argument("--automation-id", required=True)
    p_apply.add_argument("--repo", required=False)
    p_apply.add_argument("--branch", required=False)
    p_apply.add_argument("--method", choices=["git"], default="git")
    p_apply.add_argument("--message", required=False)
    p_apply.add_argument("--push", action="store_true")
    p_apply.add_argument("--open-pr", action="store_true")
    p_apply.add_argument("--pr-title", required=False)
    p_apply.add_argument("--patch-dir", default="patches")
    p_apply.add_argument("--yes", action="store_true", dest="yes")
    p_apply.add_argument("--apply-local", action="store_true")
    p_apply.add_argument("--push-to-ha", action="store_true")
    p_apply.set_defaults(func=cmd_apply)

    d = sp.add_parser("generate-dashboard")
    d.add_argument("--type", choices=["locks", "relays", "cameras"], required=True)
    d.add_argument("--entity", required=True)
    d.add_argument("--title", required=False)
    d.set_defaults(func=cmd_generate_dashboard)

    c = sp.add_parser("changelog")
    c.add_argument("--summary", required=True)
    c.add_argument("--dir", default="changelogs")
    c.add_argument("--source", required=False)
    c.set_defaults(func=cmd_changelog)

    args = p.parse_args()
    if not hasattr(args, "func"):
        p.print_help()
        return
    args.func(args)


if __name__ == "__main__":
    main()
