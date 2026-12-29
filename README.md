# skills

Every numancli agent skill, installed from one clone.

```bash
git clone https://github.com/numancli/skills
cd skills
./install.sh
```

Run it again any time to update. Each skill lives in its own repository; the script clones it into `repos/` (or pulls it) and runs that repository's own installer. A skill whose requirements are missing is skipped with the reason, and the rest still install.

## What you get

| Skill | Needs | What it does |
|---|---|---|
| [nummode](https://github.com/numancli/nummode) | git, python3 | Routes installed skills for big prompts; relays work to other agent CLIs |
| [deep-research](https://github.com/numancli/deep-research) | git, python3 | Research skill and agent with a verified source ledger |
| [copycat](https://github.com/numancli/Copycat) | git, node 20+, npm | Inspects a UI in a real browser and rebuilds it in your stack |
| [terminal-linux](https://github.com/numancli/terminal-linux) | git, uv | A separate Linux desktop that agents can see and control |
| [devops](https://github.com/numancli/devops-agent) | git, python3 | Deploy, debug and roll back apps from a coding agent |
| [quranflow](https://github.com/numancli/quranflow) | git, python3 (mpv to play) | Qur'an recitation in the background while you code |
| [product-video](https://github.com/numancli/claude-video-skill) | claude CLI | Claude Code plugin: product or game to a QA-gated promo video |
| [bite-watch](https://github.com/numancli/bite-watch) | git | Gets you from "what should I watch?" to watching it |
| [makeup-guide](https://github.com/numancli/Claude-makeup-skill) | git | Interview first, then researched makeup recommendations |

## Options

| Command | Effect |
|---|---|
| `./install.sh --list` | Show the skills and which requirements are missing on this machine |
| `./install.sh nummode copycat` | Install only these |
| `./install.sh --skip copycat,quranflow` | Install everything except these |
| `./install.sh --dry-run` | Show what would run; change nothing |
| `./install.sh --with-browser` | Also download Chromium for Copycat (about 150 MB) |

The script ends with a summary. Each skill's full output is in `logs/<skill>.log`. The exit code is 1 when any skill failed.

Restart Claude Code, Cursor or Codex after installing so it loads the new skills.

## Community skills

`community.py` installs a set of third-party design, video, engineering and security skills into Claude Code:

```bash
./community.py --list      # see every source
./community.py --dry-run   # see what would run
./community.py             # install what is missing
./community.py --only threejs
```

The sources are in [`community.json`](community.json). Nothing is copied into this repository: each skill is fetched from its author's repository, under that author's license. Repositories that are not Claude Code plugins are wrapped into local plugins in `~/.claude/skill-packs`. The Playwright MCP server is added too.

These are other people's skills, taken from the latest version of each repository, and they can run commands on your machine. Read a source before you install it.

Very large packs, duplicates and plugins that change every session are installed but turned off. Turn one on with `claude plugin enable NAME@MARKETPLACE`. Running the script again keeps your on/off choices.

Related tools to install yourself: [Manim](https://github.com/ManimCommunity/manim), [Penpot](https://github.com/penpot/penpot), [Blender](https://www.blender.org/download/) (for `mcp-for-blender`) and [Poster Maker](https://github.com/dabodamjan/poster-maker).

More skill directories: [awesome-claude-design-skills](https://github.com/zhuyansen/awesome-claude-design-skills), [awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills), [awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code), [sollexia/agent-skills](https://github.com/sollexia/agent-skills).

## Install from local checkouts

Run `./install.sh --local .. bite-watch makeup-guide` when the repositories are sibling folders. Use only a trusted directory because the installer executes scripts from those folders. Add `--dry-run` to check paths first. A missing folder fails that skill without fetching it. The marketplace-only video plugin is skipped. Individual installers may still download dependencies.

## Test

```bash
bash tests/test_install.sh /path/to/a/folder/of/skill/checkouts
bash tests/test_community.sh
```

Both run in a throwaway home directory against local repositories, with no network.

## License

MIT. Each skill keeps its own license in its repository.
