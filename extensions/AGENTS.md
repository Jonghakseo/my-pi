# Pi Extensions Codebase

Custom extensions for the pi coding agent. All extensions are written in TypeScript using the `@earendil-works/pi-coding-agent` API.

## Directory Layout

```
├── utils/                 # Shared utility functions and their colocated tests
│   ├── time-utils.ts      #   Time/duration formatting helpers
│   └── status-keys.ts     #   Shared footer status key constants
├── tooling/               # vitest.config.ts (kept out of extension auto-discovery)
├── archive-to-html/       # Auto-archive to-html skill output HTML to ~/Documents
├── bookmark/              # /bookmark add|list — save current session + cwd/branch, restore via switch or Ghostty panel
├── custom-style/          # Footer state/UI modules used by footer/ (not an entrypoint)
├── debug-session/         # /debug-session [html|json] — export the current session to a temp file and open it
├── dynamic-agents-md/     # Dynamic AGENTS.md loading per directory scope
├── edit-tool-override/    # Custom edit tool UI/rendering
├── footer/                # Custom footer UI facade for custom-style/main.ts
├── output-compactor/      # Compress >24KB bash output via GPT-6 Luna; save original to tmp, inject summary+path; footer shows net tokens saved (re-reading the tmp original flips that entry negative)
├── pr-comments/           # /github:get-pr-comments — append unresolved inline review comments
├── read-tool-override/    # Custom read tool UI/rendering
├── to-html/               # /to-html — render the latest answer as an HTML widget (needs the generative-ui npm package)
├── tool-group-renderer/   # Group/collapse related tool output
├── usage-analytics/       # /analytics — subagent and skill usage overlay
├── working-text/          # Spinner working message (tip text + elapsed time)
├── worktree/              # /worktree — list, open, create, delete, sync, clean Git worktrees
│
│   # Disabled in ../settings.json `extensions` (-extensions/<name>/index.ts):
├── diff-overlay/          # /diff — Git diff split-pane overlay (file list + diff viewer)
├── files/                 # /files file picker, Ctrl+Shift+O / Ctrl+Shift+R
├── fork-panel/            # /fork-panel — fork the session into a Ghostty split panel
├── github-pr-merge/       # /github:pr-merge
├── pr-review-re-request/  # /github:pr-review-re-request
└── theme-cycler/          # Ctrl+Shift+X / Ctrl+Q theme cycling, /theme
```

## Moved Out
- **pi-vcc-ko**: maintained in `~/Documents/pi-extension/packages/vcc-ko` and loaded from npm as `@ryan_nookpi/pi-extension-vcc-ko`. Its config stays at `~/.pi/agent/pi-vcc-ko-config.json`. Do not re-add it here; change the monorepo package and publish a new version.
- **subagent**: maintained in `~/Documents/pi-extension/packages/subagent` and published as `@ryan_nookpi/pi-extension-subagent`. It is not in `settings.json` because Picky vendors its own copy; plain pi needs the package. Do not re-add subagent code here; contribute to the monorepo and publish a new package version instead. `custom-style/ui.ts` mirrors its `subagent.symbolMap` setting read-only for editor hints.
- **memory-layer, ask-user-question, bash-async, auto-name**: also provided by Picky and left out of `settings.json`. Add the npm packages back for plain pi.

## Shell Tool Split
- **`bash`**: synchronous commands. A successful result still means the command finished.
- **`bash_async`** (plain pi with `@ryan_nookpi/pi-extension-bash-async`; under Picky use `bash` with `runInBackground`): finite, non-interactive work that can complete later. Use `start`, then rely on the completion follow-up rather than repeated polling. It does not support stdin, REPLs, or TUIs. Closed logs normally retain their paths for 24 hours, but the shared log root prunes its oldest closed logs early once it exceeds 1 GiB. Active and unmarked logs are preserved; concurrently running managers enforce this quota best-effort rather than atomically.
- **`tmux-terminal` skill/helper**: use only for TUI, REPL, stdin, and selection-menu interaction that needs a PTY. Run the helper through short synchronous `bash` calls.
- The native interactive-shell overlay, `interactive_shell` tool, `/attach`, `/dismiss`, widgets, and reattach UI are removed intentionally.

## Key Patterns
- **Extension entry point**: Pi auto-discovers both root `*.ts` files and `directory/index.ts` files, but this repo standardizes on `extensions/<name>/index.ts` only to avoid duplicate loading.
- **New extensions**: Do not add root-level `.ts` entrypoints. Create `extensions/<name>/index.ts` and keep support modules inside that directory or `utils/`.
- **Dependencies**: `@earendil-works/pi-coding-agent`, `@earendil-works/pi-ai`, `@earendil-works/pi-tui`.
- **Themes**: the `theme` key in `../settings.json` picks the theme; `theme-cycler/index.ts` (disabled) adds runtime switching.

## Tooling Standards
- **Package manager**: pnpm
- **Test colocation**: Keep each test in the directory of the module it primarily exercises; keep shared utility tests in `utils/`.
- **Quality checks**:
  - `pnpm run typecheck` — TypeScript 타입 검사 (오류만 출력, 파일 변경 없음)
  - `pnpm test` — `tooling/vitest.config.ts` 기준으로 `extensions/**/*.test.ts` 전체 실행 (`tooling/`에 두어 Pi auto-discovery를 피함)
  - `pnpm run lint` — Biome lint + **자동 수정** (`biome check --write .`). 파일을 직접 고침.
  - `pnpm run format` — Biome 포맷 검사만 (파일 변경 없음)
  - `pnpm run format:write` — Biome 포맷 자동 적용 (파일 변경 있음)
  > **주의:** `pnpm run lint`는 `--write` 옵션으로 실행되므로 파일이 즉시 수정된다. 검사만 원하면 `biome check .`를 직접 실행할 것.
- **Formatter**: Biome 2.x

## Type Contract Guide
- `registerTool.execute` must follow the latest callback signature (include all required parameters).
- `AgentToolResult` must always include the `details` field — never omit it.
- Keep `content.type` as the string literal `"text"` (no widened `string` type).
- Prefer discriminated-union narrowing for `SessionEntry` / `AgentMessage` over forced type casts (`as`).

## New Extension Code Quality Rules

### Priority
When adding new features or refactoring, use this priority order:

- **Accuracy > Consistency > Visibility > Stability > Modifiability > Verifiability**

### Practical checklist (verify each time)
- [ ] **Requirement correctness:** confirm the implementation satisfies user intent and existing contracts first.
- [ ] **Output contract parity:** verify user-facing text, order, format, sorting, and newlines are not unintentionally changed.
- [ ] **Output/error/log policy:** follow existing message formatting rules; changes to user-facing contracts require prior agreement.
- [ ] **Separate pure logic:** extract business rules into pure functions where possible; keep I/O (`fs`/`network`/`spawn`) in boundary layers.
- [ ] **Module-scoped changes:** modify only one module (or a small unit) and avoid touching out-of-scope files.
- [ ] **Respect single-writer boundaries:** in out-of-scope files/owned areas of other modules, allow only strictly minimal edits.
- [ ] **Gate execution:** after changes run `test` → `typecheck` (and `coverage` when feasible) and then complete review before commit.
- [ ] **Runtime load check:** after entrypoint/type-contract changes, run isolated headless Pi loading with a temporary `PI_CODING_AGENT_DIR` and explicit `-e extensions/*/index.ts` list.
- [ ] **Baseline control:** even if known baseline failures exist, do not introduce new failures. (fix only deltas)
- [ ] **Async test boundaries:** update mocks for newly consumed context APIs; observe rejecting promises immediately (e.g. `Promise.allSettled`) and assert their outcomes. Verify completion callbacks, then stop resource owners and await cleanup in `finally`/`afterEach` before deleting test directories. Reproduce ordering bugs with a deferred gate or controlled delay before repeated runs. Passing assertions do not override unhandled errors or a nonzero test exit.

### Execution principles
- Keep user-facing output contracts from breaking unless the change is explicitly intended.
- Break risky work into small increments, and if any unexpected output change is found, immediately apply rollback criteria.
- Fix regressions in the smallest verifiable unit and avoid bundling unrelated format and logic changes in the same patch.
- Integrate and strengthen new rules only when they do not conflict with existing ones.

## Known Issues
- **CJK width overflow in built-in footer**: Pi's built-in `FooterComponent` uses `pwd.length` instead of `visibleWidth()` to check terminal width, causing crashes when the session name contains CJK (Korean/Japanese/Chinese) characters. This surfaces during `/reload` when the custom footer is briefly removed. Workaround: avoid CJK characters in session names (`/name`). Root fix requires a pi core change.
