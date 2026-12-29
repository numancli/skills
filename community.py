#!/usr/bin/env python3
"""Install the third-party Claude Code skills listed in community.json.

  ./community.py              install everything that is not installed yet
  ./community.py --list       show the sources; changes nothing
  ./community.py --dry-run    show what would run; changes nothing
  ./community.py --only NAME  only sources whose repo or pack name contains NAME

Nothing is vendored here: each skill is fetched from its author's repository.
Repositories without a plugin marketplace are wrapped into local plugins under
~/.claude/skill-packs. Plugins you already have are left alone, including
whether you turned them on or off.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = os.environ.get("COMMUNITY_REPO_BASE", "https://github.com")
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
PACKS = CLAUDE / "skill-packs"
IGNORE = shutil.ignore_patterns(".git", "node_modules")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def claude(*args: str) -> None:
    result = subprocess.run(["claude", *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip()[-300:])


def installed() -> dict:
    return read_json(CLAUDE / "settings.json").get("enabledPlugins", {})


def install(plugin: str, marketplace: str, off: bool) -> bool:
    """Install one plugin. Returns False when it was already there."""
    key = f"{plugin}@{marketplace}"
    if key in installed():
        return False
    claude("plugin", "install", key)
    if off:
        claude("plugin", "disable", key)
    return True


def marketplace_for(repo: str) -> tuple[str, Path] | None:
    for name, entry in read_json(CLAUDE / "plugins/known_marketplaces.json").items():
        if entry.get("source", {}).get("repo", "").lower() == repo.lower():
            return name, Path(entry["installLocation"])
    return None


def install_marketplace(item: dict) -> tuple[int, list[str]]:
    if marketplace_for(item["repo"]) is None:
        claude("plugin", "marketplace", "add", item["repo"])
    found = marketplace_for(item["repo"])
    if found is None:
        raise RuntimeError("marketplace was not registered")
    name, location = found
    plugins = [p["name"] for p in read_json(location / ".claude-plugin/marketplace.json")["plugins"]]
    if "only" in item:
        plugins = [p for p in plugins if p in item["only"]]
    off = item.get("off", [])
    added, errors = 0, []
    for plugin in plugins:
        try:
            added += install(plugin, name, "*" in off or plugin in off)
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            errors.append(f"{plugin}: {exc}")
    return added, errors


def build_pack(pack: dict, clones: Path) -> None:
    """Wrap a repository's skills into PACKS/plugins/<name>."""
    checkout = clones / pack["repo"].replace("/", "_")
    if not checkout.exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"{BASE}/{pack['repo']}", str(checkout)], check=True)
    plugins = PACKS / "plugins"
    plugins.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".build-", dir=plugins))
    try:
        if "commands" in pack:
            shutil.copytree(checkout / pack["commands"], staging / "commands", ignore=IGNORE)
        else:
            copy_skills(pack, checkout, staging / "skills")
        for name in ("LICENSE", "LICENSE.md"):
            if (checkout / name).is_file():
                shutil.copy(checkout / name, staging / name)
        (staging / ".claude-plugin").mkdir()
        (staging / ".claude-plugin/plugin.json").write_text(json.dumps(manifest(pack), indent=2) + "\n", encoding="utf-8")
        staging.chmod(0o755)
        staging.rename(plugins / pack["name"])
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def copy_skills(pack: dict, checkout: Path, dest: Path) -> None:
    source = checkout / pack["path"]
    exclude = set(pack.get("exclude", []))
    folders = sorted(
        f.parent
        for f in source.rglob("SKILL.md")
        if not exclude.intersection(f.relative_to(checkout).parts) and ".git" not in f.relative_to(checkout).parts
    )
    for folder in folders:
        name = pack["name"] if folder == checkout else folder.name
        if (dest / name).exists():
            name = f"{folder.parent.name}-{name}"
        shutil.copytree(folder, dest / name, ignore=IGNORE, ignore_dangling_symlinks=True)
    if pack.get("flat"):  # skills stored as <name>.md, with <name>-reference folders
        for file in sorted(source.glob("*.md")):
            if file.stem == "SKILLS_INDEX":
                continue
            (dest / file.stem).mkdir(parents=True, exist_ok=True)
            shutil.copy(file, dest / file.stem / "SKILL.md")
            if (source / f"{file.stem}-reference").is_dir():
                shutil.copytree(source / f"{file.stem}-reference", dest / file.stem / "reference")
    if not dest.is_dir():
        raise RuntimeError(f"no skills found in {pack['repo']}/{pack['path']}")


def manifest(pack: dict) -> dict:
    return {"name": pack["name"], "version": "1.0.0", "description": f"{pack['description']} (from github.com/{pack['repo']})"}


def register_packs(packs: list[dict]) -> None:
    path = PACKS / ".claude-plugin/marketplace.json"
    data = read_json(path) or {"name": "skill-packs", "owner": {"name": "local"}, "plugins": []}
    known = {p["name"] for p in data["plugins"]}
    data["plugins"] += [{**manifest(p), "source": f"./plugins/{p['name']}"} for p in packs if p["name"] not in known]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    if "skill-packs" in read_json(CLAUDE / "plugins/known_marketplaces.json"):
        claude("plugin", "marketplace", "update", "skill-packs")
    else:
        claude("plugin", "marketplace", "add", str(PACKS))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only", metavar="NAME")
    args = parser.parse_args()
    config = read_json(ROOT / "community.json")

    def wanted(item: dict) -> bool:
        text = f"{item.get('repo', '')} {item.get('name', '')}".lower()
        return not args.only or args.only.lower() in text

    markets, packs, servers = ([i for i in config[k] if wanted(i)] for k in ("marketplaces", "packs", "mcp"))
    if not (markets or packs or servers):
        print(f"error: nothing matches '{args.only}'", file=sys.stderr)
        return 2
    if args.list or args.dry_run:
        verb = "would install " if args.dry_run else ""
        for item in markets:
            print(f"{verb}{item['repo']}" + (f"  (off: {', '.join(item['off'])})" if item.get("off") else ""))
        for item in packs:
            print(f"{verb}{item['repo']}  as {item['name']}" + ("  (off)" if item.get("off") else ""))
        for item in servers:
            print(f"{verb}MCP server {item['name']}: {' '.join(item['command'])}")
        return 0
    missing = [c for c in ("claude", "git") if not shutil.which(c)]
    if missing:
        print(f"error: missing {', '.join(missing)}", file=sys.stderr)
        return 1

    failures: list[str] = []
    errors = (RuntimeError, OSError, KeyError, ValueError, subprocess.SubprocessError)
    for item in markets:
        try:
            added, bad = install_marketplace(item)
            print(f"{item['repo']}: {added} added", flush=True)
            failures += [f"{item['repo']} {b}" for b in bad]
        except errors as exc:
            failures.append(f"{item['repo']}: {exc}")
    ready = []
    with tempfile.TemporaryDirectory() as clones:
        for pack in packs:
            try:
                if not (PACKS / "plugins" / pack["name"]).exists():
                    build_pack(pack, Path(clones))
                ready.append(pack)
            except errors as exc:
                failures.append(f"{pack['repo']}: {exc}")
    if ready:
        try:
            register_packs(ready)
        except errors as exc:
            failures.append(f"skill-packs: {exc}")
            ready = []
    for pack in ready:
        try:
            added = install(pack["name"], "skill-packs", pack.get("off", False))
            print(f"{pack['name']}: {'added' if added else 'already installed'}", flush=True)
        except errors as exc:
            failures.append(f"{pack['name']}: {exc}")
    user_config = CLAUDE / ".claude.json" if "CLAUDE_CONFIG_DIR" in os.environ else Path.home() / ".claude.json"
    for server in servers:
        try:
            if server["name"] not in read_json(user_config).get("mcpServers", {}):
                claude("mcp", "add", "-s", "user", server["name"], "--", *server["command"])
            print(f"MCP server {server['name']}: ready")
        except errors as exc:
            failures.append(f"MCP server {server['name']}: {exc}")
    for failure in failures:
        print(f"FAILED {failure}", file=sys.stderr)
    print(f"done, {len(failures)} failed. Restart Claude Code to load new skills.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
