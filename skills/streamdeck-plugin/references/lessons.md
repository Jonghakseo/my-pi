# Stream Deck plugin lessons

## Paths and profile structure

- Main config root: `~/Library/Application Support/com.elgato.StreamDeck`
- Plugins: `Plugins/<plugin-uuid>.sdPlugin/manifest.json`, `bin/plugin.js`, optional `assets/`
- Profiles: `ProfilesV3/*.sdProfile/Profiles/*/manifest.json`
- Key grid coordinates are stored as strings like `"1,0"`, `"4,2"` under `Controllers[0].Actions`.
- A 5x3 Stream Deck has columns `0..4` and rows `0..2`.

## Safety

- Always copy `ProfilesV3` before editing.
- Also copy the plugin directory before modifying an existing plugin.
- Quit Stream Deck before direct profile JSON edits; otherwise the app may overwrite changes.
- Profile manifests can include credentials in third-party plugin settings. Do not print tokens in responses or logs.

## Rendering dynamic status

- Render key UI as SVG and send it as a `data:image/svg+xml;base64,...` via `setImage`.
- Set profile state `ShowTitle: false` and send an empty `setTitle` if the SVG already contains text. Otherwise title overlay can duplicate text.
- For compact status buttons, a good layout is:
  - top: status/detail (`FREE`, duration, `MERGED`, `GC...`)
  - center: main value (port/count)
  - bottom: label (`GW GC`, `CHROME`)

## WebSocket robustness

- Stream Deck native plugin runtime communicates by WebSocket.
- Handle incoming ping frames and respond with pong. Otherwise Stream Deck may log `Socket unresponsive` and restart the plugin.
- Keep context-specific intervals and clear them on `willDisappear`.

## macOS process inspection gotchas

- Use `lsof -nP -iTCP:<port> -sTCP:LISTEN -t` for port listener PIDs.
- macOS `ps` may not support `etimes`; use `ps -o pid= -o etime=` and parse `DD-HH:MM:SS`, `HH:MM:SS`, or `MM:SS`.
- For Headless Chrome, avoid matching normal Chrome or the inspection command itself:
  - match the executable path before the first ` --`
  - require `--headless` or `headlesschrome`

## Worktree count button pattern

- The `gw` CLI (`gw list`, `gw gc`) is no longer used. Use standard git only.
- For display count, parse `git worktree list --porcelain` in the intended repo and count worktrees whose branch is merged into `origin/main` (`git merge-base --is-ancestor <branch> origin/main`). This is read-only.
- Do not bind bulk deletion to a click. `git worktree remove <path>` and `git worktree prune` run only after the user confirms the specific targets (see the `gw-worktree-cleanup` skill).
- Use a slower poll interval, e.g. 60 seconds, for GitHub/worktree status checks.

## Validation commands

```bash
node --check "$HOME/Library/Application Support/com.elgato.StreamDeck/Plugins/<plugin>.sdPlugin/bin/plugin.js"
python3 scripts/inspect_streamdeck_grid.py
open -a "Elgato Stream Deck" || open -a "Stream Deck"
rg -n -i '<plugin-uuid>|SyntaxError|TypeError|ReferenceError|Socket unresponsive' \
  "$HOME/Library/Logs/ElgatoStreamDeck/StreamDeck.log" | tail -80
```

## Open 액션과 vnc:// URL

- Stream Deck의 System `Open` 액션은 `vnc://` 같은 URL 스킴을 직접 실행하지 못한다. 로그에 `KA_Execute ... Invalid key press: failed to execute:`가 남고 버튼에 경고 아이콘만 뜬다.
- 해결: `osacompile -o <name>.app -e 'do shell script "open \"vnc://user@[addr]\""'`로 AppleScript 래퍼 앱을 만들어 `~/.pi/apps/`에 두고, Open 액션 path에 앱 경로(따옴표 포함 `"\"/Users/.../x.app\""`)를 지정한다.
- vnc URL에는 반드시 계정명을 포함해야 키체인 자격증명이 매칭된다 (`vnc://<user>@[fd7a:...]`). 계정명이 없으면 매번 사용자/암호 프롬프트가 뜬다. 첫 연결에서 키체인 저장을 확인하면 이후 무프롬프트 연결.
- 화면공유 앱의 저장된 연결(주소·계정명)은 `~/Library/Containers/com.apple.ScreenSharing/Data/Library/Preferences/com.apple.ScreenSharing.plist`의 `connectionsStore`(binary plist blob)에서 디코딩해 확인할 수 있다.
- 화면공유 목록에 보이는 Tailscale IPv6는 `::`가 생략된 축약 표기일 수 있다. `tailscale ip -6 <host>`로 실제 주소를 확정한다.
