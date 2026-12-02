---
name: streamdeck-plugin
description: "Stream Deck 플러그인이나 버튼을 만들거나 수정할 때 사용한다."
compatibility: macOS with Elgato Stream Deck app installed; examples assume local config under ~/Library/Application Support/com.elgato.StreamDeck.
---

# streamdeck-plugin

Elgato Stream Deck의 로컬 플러그인과 프로필 JSON을 백업 → 수정 → 재시작 → 검증하는 절차를 표준화한다.

## 공식 근거

- Elgato SDK: plugin `manifest.json` defines plugin metadata/actions; actions live under `Actions`; plugins can update key images/titles with `setImage`/`setTitle`; profiles are shareable layouts with actions, icons, and settings. See:
  - <https://docs.elgato.com/streamdeck/sdk/references/manifest>
  - <https://docs.elgato.com/streamdeck/sdk/guides/actions>
  - <https://docs.elgato.com/streamdeck/sdk/guides/keys>
  - <https://docs.elgato.com/streamdeck/sdk/guides/profiles/>

## 핵심 원칙

- 먼저 현재 프로필/플러그인 구조를 읽고, 좌표와 기존 액션을 확인한다.
- 프로필/플러그인 수정 전에는 반드시 `BackupV3/pi-<task>-before-<timestamp>` 아래에 백업한다.
- 프로필 manifest에는 Jira token 등 민감 정보가 섞일 수 있다. 토큰/쿠키/API key를 출력하거나 최종 응답에 노출하지 않는다.
- 클릭 시 프로세스 종료, worktree 삭제, 파일 삭제처럼 파괴적 동작을 하는 버튼은 사용자의 명시 요청 또는 `ask_user_question` 확인 후 만든다.
- Stream Deck 앱이 실행 중이면 프로필 JSON 수정이 덮어써질 수 있다. 백업 후 앱 종료 → 수정 → 재시작 순서를 기본으로 한다.
- 버튼 이미지는 SVG data URL로 그리고, Stream Deck 기본 title overlay는 끄는 편이 겹침이 적다.

## Workflow

### 1. 현재 상태 조사

1. Stream Deck config 경로와 플러그인 존재 여부 확인:

```bash
base="$HOME/Library/Application Support/com.elgato.StreamDeck"
ls "$base/ProfilesV3" "$base/Plugins" 2>/dev/null
```

2. 프로필 grid 확인. 헬퍼 스크립트 사용:

```bash
python3 scripts/inspect_streamdeck_grid.py
```

3. 기존 관련 플러그인/버튼 검색:

```bash
rg -n 'port-killer|<keyword>|<port>|<label>' \
  "$HOME/Library/Application Support/com.elgato.StreamDeck/ProfilesV3" \
  "$HOME/Library/Application Support/com.elgato.StreamDeck/Plugins" \
  --glob 'manifest.json' --glob '*.js'
```

### 2. 설계 정렬

짧게 정리하고, 모호하면 `ask_user_question`으로 확인한다.

- 좌표: 예 `4,0`, `2,2` 등. Stream Deck 좌표는 일반적으로 `x,y`다.
- 표시값: 숫자, 상태 문자열, 실행시간, 후보 개수 등.
- 클릭 동작: read-only, `SIGTERM`→`SIGKILL`, URL 열기 등. worktree 삭제(`git worktree remove`/`prune`)는 버튼에 묶지 않는다(사용자 확인 후에만 실행).
- 갱신 주기: 2초(포트/프로세스), 60초(worktree/PR count)처럼 비용에 맞춘다.
- 실패 표시: `ERR`, `KILL`, `FREE` 등.

### 3. 백업 및 앱 종료

```bash
base="$HOME/Library/Application Support/com.elgato.StreamDeck"
ts=$(date +%Y%m%d-%H%M%S)
backup="$base/BackupV3/pi-streamdeck-before-$ts"
mkdir -p "$backup"
cp -R "$base/ProfilesV3" "$backup/ProfilesV3"
# 수정할 플러그인이 있으면 같이 백업
cp -R "$base/Plugins/<plugin>.sdPlugin" "$backup/<plugin>.sdPlugin" 2>/dev/null || true
osascript -e 'tell application "Stream Deck" to quit' 2>/dev/null \
  || osascript -e 'tell application "Elgato Stream Deck" to quit' 2>/dev/null || true
```

앱이 완전히 내려가지 않으면 `pgrep -x "Stream Deck"`로 확인 후 잠시 대기한다. 필요할 때만 `killall "Stream Deck"`를 사용한다.

### 4. 플러그인 작성/수정

권장 구조:

```text
~/Library/Application Support/com.elgato.StreamDeck/Plugins/<uuid>.sdPlugin/
├── manifest.json
├── bin/plugin.js
└── assets/
```

`manifest.json` 체크포인트:

- `UUID`: 플러그인 UUID, 예 `com.example.port-killer`
- `Actions[].UUID`: 액션 UUID, 예 `com.example.port-killer.status`
- `CodePath`: `bin/plugin.js`
- `Nodejs.Version`: Stream Deck이 지원하는 Node 버전
- `States[].ShowTitle`: 동적 이미지에 텍스트를 직접 그릴 때 `false`

`plugin.js` 체크포인트:

- Stream Deck WebSocket에 `registerPlugin`으로 등록한다.
- `willAppear`/`didReceiveSettings`에서 context별 state와 interval을 만든다.
- `willDisappear`에서 interval을 정리한다.
- `keyUp`에서 클릭 동작을 실행한다.
- `setImage`로 SVG data URL을 보낸다.
- `setTitle`은 빈 문자열로 보내거나, title overlay가 필요한 경우에만 사용한다.
- WebSocket ping frame에 pong으로 응답하지 않으면 `Socket unresponsive`로 재시작될 수 있다.

세부 구현 패턴과 실패 대응은 `references/lessons.md`를 확인한다.

### 5. 프로필 manifest에 버튼 주입

프로필 manifest 경로 패턴:

```text
~/Library/Application Support/com.elgato.StreamDeck/ProfilesV3/*.sdProfile/Profiles/*/manifest.json
```

액션 삽입 예시의 핵심 필드:

```json
{
  "ActionID": "<uuid-v4>",
  "LinkedTitle": false,
  "Name": "My Action",
  "Plugin": {"Name": "My Plugin", "UUID": "com.example.plugin", "Version": "0.1.0.0"},
  "Resources": null,
  "Settings": {"mode": "example", "pollIntervalMs": 2000},
  "State": 0,
  "States": [{"ShowTitle": false, "Title": "", "TitleAlignment": "bottom", "TitleColor": "#ffffff"}],
  "UUID": "com.example.plugin.action"
}
```

좌표가 이미 차 있으면 덮어쓰기 전에 사용자 확인을 받는다.

### 6. 검증

수정 직후:

```bash
node --check "$HOME/Library/Application Support/com.elgato.StreamDeck/Plugins/<plugin>.sdPlugin/bin/plugin.js"
python3 - <<'PY'
import json, pathlib
p = pathlib.Path('PROFILE_MANIFEST_PATH')
json.loads(p.read_text())
print('profile json ok')
PY
```

재시작 후:

```bash
open -a "Elgato Stream Deck" || open -a "Stream Deck"
sleep 10
pgrep -afil '<plugin-uuid>|<plugin-name>' || true
rg -n -i '<plugin-uuid>|SyntaxError|TypeError|ReferenceError|Socket unresponsive' \
  "$HOME/Library/Logs/ElgatoStreamDeck/StreamDeck.log" | tail -80
```

검증할 때는 파괴적 버튼을 실제 클릭하지 않는다. 표시값은 버튼이 쓰는 read-only 명령과 같은 조건으로 따로 확인한다.

## Output format

최종 보고는 짧게:

```markdown
완료했습니다.
- 추가 위치: `x,y` — <label>
- 동작: 표시값 / 클릭 동작 / 갱신 주기
- 백업: `~/Library/Application Support/com.elgato.StreamDeck/BackupV3/...`
- 검증: `node --check`, Stream Deck 재시작, 플러그인 connected 확인
```

## Edge cases

- CLI에 JSON 옵션이 있어도 현재 버전이 table을 출력할 수 있다. 실제 출력 구조를 먼저 확인한다. worktree 목록은 `git worktree list --porcelain`을 파싱한다(`gw` CLI는 더 이상 쓰지 않는다).
- macOS `ps`에는 Linux식 `etimes`가 없을 수 있다. `etime`을 파싱한다.
- 검사 명령 자체가 필터 문자열을 포함해 false positive가 될 수 있다. 실행 파일 경로와 옵션을 분리해 필터링한다.
- Stream Deck 재시작 후 plugin process가 안 보이면 앱이 현재 프로필에 해당 액션을 로드하지 않은 것일 수 있다. 프로필 경로와 좌표를 다시 확인한다.
- 로그의 오래된 `Socket unresponsive`와 현재 오류를 구분하기 위해 `StreamDeck.log` 최신 파일과 timestamp를 본다.
