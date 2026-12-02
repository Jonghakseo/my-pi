# Installation

This guide reproduces the **`Jonghakseo/my-pi`** environment on a fresh macOS machine.
After completing it, you should have the same `pi` TUI, the same 8 agents, all
remote-tracked skills, the local extension workspace, and pi's built-in MCP setup.

> Linux works too if you skip macOS-specific items (Ghostty, AppleScript-based skills,
> Peekaboo). Windows is not supported.

---

## 1. Prerequisites

Install these **before** cloning. Versions below are what the repo is developed against.

### Runtimes

| Tool | Version | Install |
|---|---|---|
| **Node.js** | `>=22.19` (tested on `22.19.0`) | `brew install node@22` or `mise use -g node@22` |
| **pnpm** | `>=10.24` (pinned via `packageManager`) | `corepack enable && corepack prepare pnpm@10.24.0 --activate` |
| **Python** | `>=3.10` | skill scripts: `skill-creator`'s `validate_skill.py`, `slack-masking`, `sentry-cli`, `tla-model-check`, `3b1b-explainer` |
| **Git** | any recent | `brew install git` |

### Required CLIs

```bash
# pi itself (the TUI this repo configures)
npm i -g @earendil-works/pi-coding-agent

# GitHub CLI (used by agents, the pr-comments and worktree extensions, and the ship/gh-attach skills)
brew install gh && gh auth login
```

### Recommended / skill-specific CLIs

Skip any you don't use; the matching skill will simply no-op.

| CLI | Used by | Install |
|---|---|---|
| `ctx7` (Context7) | `skills/context7-cli` | `npm i -g @upstash/context7-mcp` (see skill) |
| `ffmpeg`, `yt-dlp` | `fetch_content` video frames | `brew install ffmpeg yt-dlp` |
| `peekaboo` | `skills/peekaboo` | `brew install steipete/tap/peekaboo` |
| `sentry-cli` | `skills/sentry-cli` | `brew install getsentry/tools/sentry-cli` |
| Java 11+ | `skills/tla-model-check` (TLC) | `brew install openjdk` |
| Claude Code | `claude-hooks-bridge` (`.claude/settings.json` hooks), `cross-agent` (`.claude` agents/commands) | https://docs.claude.com/claude-code |
| Ghostty | `bookmark` extension panel | https://ghostty.org |

---

## 2. Clone into the canonical path

pi reads its configuration from **`~/.pi/agent`**. The repo must live there.

```bash
# Back up an existing setup first if you have one.
mv ~/.pi/agent ~/.pi/agent.bak.$(date +%s) 2>/dev/null || true

git clone https://github.com/Jonghakseo/my-pi.git ~/.pi/agent
cd ~/.pi/agent
```

---

## 3. Run the bootstrap script

The script checks required CLI availability, installs dependencies, syncs agents, and scaffolds the root `.env` file.

```bash
./scripts/bootstrap.sh
```

It will:

1. Check that Node, pnpm, Git, GitHub CLI, and pi are available.
2. `pnpm install` at the repo root **and** inside `extensions/`.
3. Run `scripts/sync-agents.mjs` to sync `agents/*.md` into `~/.pi/agent/agents/` and remove retired bundled agent definitions.
4. Create `.env` from the template if missing.
5. Print a checklist of any missing optional CLIs from §1.

Re-run it anytime; it is idempotent.

---

## 4. Secrets and per-user files

These are git-ignored — fill them in manually after bootstrap.

### `auth.json`
Created the first time you launch `pi` and pick a provider (Anthropic / OpenAI / Ollama).
You normally don't edit it by hand.

### `.env` (repo root)
Currently empty by default; add only what your own extensions need.

### `agents/.env.browser` (optional)
Only needed if you use the `browser` agent with persistent cookies.

---

## 5. MCP servers (built-in)

pi ships built-in MCP support (`builtin:mcp`). Servers live in
`~/.pi/agent/mcp.json` (global) or `.pi/mcp.json` (trusted projects), and tools
are exposed as `mcp__<server>__<tool>`.

1. Add a server: `pi mcp add my-mcp --url https://<your-mcp-host>/api/mcp/sse`
   (or edit `mcp.json` directly).
2. Check it: `pi mcp list`. Sign in with `pi mcp login <server>` if needed.
3. Inside a session, `/mcp` manages servers (state, tools, exposure, sign-in).

---

## 6. Launch

```bash
cd ~/.pi/agent
pi
```

First launch will prompt you to sign in to the default provider
(`anthropic` per `settings.json`). After that the TUI should look identical to
the screenshot in the [README](./README.md#usage-example).

> [!NOTE]
> This setup normally runs inside [Picky](https://picky.day/), which provides subagents,
> memory, `ask_user_question`, background `bash`, and session naming. In plain pi, add
> these to `packages` in `settings.json` so the 8 agents and those tools work:
> `npm:@ryan_nookpi/pi-extension-subagent`, `npm:@ryan_nookpi/pi-extension-memory-layer`,
> `npm:@ryan_nookpi/pi-extension-ask-user-question`, `npm:@ryan_nookpi/pi-extension-bash-async`,
> `npm:@ryan_nookpi/pi-extension-auto-name`.

---

## 7. What is *not* shipped in the repo

These are intentionally git-ignored — recreate or substitute if you want parity:

| Path | Why ignored | What to do |
|---|---|---|
| `auth.json` | provider tokens | created on first launch |
| `.env`, `agents/.env.browser` | secrets | bootstrap copies `.env` from `.env.example`; write `agents/.env.browser` by hand if needed |
| `sessions/`, `.data/`, `state/`, `.context/`, `cron/` | per-machine runtime data | left empty; pi recreates |
| `bin/`, `local-scripts/` | personal scripts | not portable |
| Daily/weekly retro logs and stamp files | local cron output | safe to skip |

**Skills**: `.gitignore` excludes `skills/*` and `skills-archive/*` except the
folders allowlisted with `!skills/<name>/` and `!skills-archive/<name>/`.
Cloning gives you exactly the public skill set, no extra steps. To publish a new
local skill, add its `!skills/<name>/` line. Skills installed by Picky (`picky-*`)
are not part of the repo.

---

## 8. Troubleshooting

- **`pi` not found** → re-run `npm i -g @earendil-works/pi-coding-agent` and
  check `npm bin -g` is on your `PATH`.
- **`pnpm install` fails on `peerDependencies`** → make sure the global `pi`
  package is installed first; the root `package.json` declares
  `@earendil-works/pi-coding-agent` as a peer.
- **Agents missing in TUI** → run `node scripts/sync-agents.mjs --force`.
- **MCP tools missing** → run `pi mcp list` and fix the failing entry in
  `mcp.json`, or `/mcp reconnect <server>` inside a session.
- **`extensions/` typecheck errors** → `cd extensions && pnpm typecheck`.
