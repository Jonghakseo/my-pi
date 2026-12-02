---
name: sentry-cli
description: "Sentry 이슈·이벤트를 조회하거나 resolve·mute할 때 사용한다."
---

# sentry-cli

`sentry-cli`로 Sentry를 터미널에서 조회·트리아지한다. 네이티브 서브커맨드로 부족한 심층 조사(이벤트 시그니처, 시계열, `extra.errorResponses`)는 **`~/.sentryclirc`에 저장된 토큰을 재사용해 REST API**로 확장한다.

## 핵심 원칙

- **읽기 우선, 쓰기는 확인 후**: `info`/`list`/조회는 자유롭게. `issues resolve`·`issues mute`·`send-event`·`releases new/finalize`·`deploys`는 공유 상태를 바꾸므로 **실행 전 사용자 확인**.
- **토큰은 민감정보**: 토큰 값을 출력/로그/커밋하지 않는다. 표시할 때는 마스킹한다. 토큰은 사용자 소유 자격증명이다.
- **네이티브가 부족하면 REST로**: sentry-cli는 sourcemap/release/issue 관리용이라 per-issue 이벤트 상세·시계열·시그니처 분해가 약하다. 그 경우 같은 토큰으로 `https://sentry.io/api/0/`를 친다.
- **크로스체크**: "에러가 사라졌다"를 곧바로 "고쳤다"로 단정하지 않는다. 마지막 발생 시각 vs 배포 시각을 대조하고, 같은 부하가 다른 시그니처(타임아웃 등)로 옮겨가지 않았는지 확인한다.

## 1. 설치 & 인증 확인

```bash
command -v sentry-cli || npm install -g @sentry/cli   # brew install getsentry/tools/sentry-cli 도 가능
sentry-cli --version
sentry-cli info --no-defaults          # 인증/스코프 확인 (config 토큰 사용)
```

미인증이면 (`Method: Unauthorized`):

```bash
# 비대화형: 발급한 토큰을 직접 등록 (sentry-cli login 단독은 브라우저 붙여넣기라 비대화형 불가)
sentry-cli login --auth-token '<TOKEN>' --global    # ~/.sentryclirc 에 저장
```

- 토큰 발급: `https://<org>.sentry.io/settings/auth-tokens/` → 읽기 조사에는 `org:read project:read event:read`(있으면 `alerts:read`)면 충분.
- 토큰이 없으면 `ask_user_question`(text) 으로 발급 URL을 안내하고 받아서 등록한다.
- 등록 위치: `~/.sentryclirc` = `[auth]\ntoken=...`. 이후 모든 명령이 `--auth-token` 없이 동작한다.

## 2. 네이티브 서브커맨드 (조회/트리아지)

조직/프로젝트는 `-o <org>` `-p <project>`로 지정한다(예: `-o my-org -p web`).

| 목적 | 명령 |
|---|---|
| 인증/스코프 확인 | `sentry-cli info --no-defaults` |
| 프로젝트 목록 | `sentry-cli projects list -o <org>` |
| 조직 목록 | `sentry-cli organizations list` |
| 이슈 검색 | `sentry-cli issues list -o <org> -p <project> --query "is:unresolved" --max-rows 20` |
| 특정 이슈 | `sentry-cli issues list -o <org> -p <project> -i <ISSUE_ID>` |
| 이슈 resolve(쓰기) | `sentry-cli issues resolve -o <org> -p <project> -i <ID>` ⚠️확인 후 |
| 이슈 mute(쓰기) | `sentry-cli issues mute -o <org> -p <project> -i <ID>` ⚠️확인 후 |
| 이벤트 목록 | `sentry-cli events list -o <org> -p <project> -T -U --max-rows 20` |
| 릴리즈 목록/정보 | `sentry-cli releases list -o <org> -p <project>` / `releases info <ver>` |

- `--query`는 Sentry 검색 문법을 그대로 쓴다: `is:unresolved`, `transaction:/users/[id]`, `"Queue limit" `, `firstSeen:-24h` 등.
- `--pages N`(기본 5, 100건/page), `--max-rows`로 출력량 조절.
- 출력은 표(파이프). 파싱이 필요하면 REST(JSON)로 가는 게 낫다.

## 3. REST API 확장 (심층 조사 — 이 스킬의 핵심)

네이티브로 안 되는 것: per-issue 이벤트의 `transaction`/`operationName`/`extra.errorResponses`, 시그니처 분해, 일/시간별 시계열. 저장된 토큰을 재사용한다.

```bash
TOKEN=$(grep -E '^token' ~/.sentryclirc | sed 's/.*= *//')
api() { curl -s -H "Authorization: Bearer $TOKEN" "https://sentry.io$1"; }
```

자주 쓰는 엔드포인트:

```bash
# 이슈 메타 (status/count/firstSeen/lastSeen/culprit/stats.24h/stats.30d)
api "/api/0/organizations/<org>/issues/<ID>/"

# 이슈의 최근 이벤트 (full=true 면 tags/context/extra 포함, 최대 100/page)
api "/api/0/organizations/<org>/issues/<ID>/events/?full=true&limit=100"

# 프로젝트 이슈 검색 (statsPeriod 유효값: '', '24h', '14d'; sort=date|freq|new|priority)
api "/api/0/projects/<org>/<project>/issues/?query=is%3Aunresolved&statsPeriod=14d&sort=freq&limit=15"
api "/api/0/projects/<org>/<project>/issues/?query=Queue+limit&statsPeriod=14d"
```

상세 레시피(시계열 추출, 시그니처 분해, 배포 검증)는 `references/rest-recipes.md` 참고.

### 시그니처 분해 (재사용 스크립트)

이슈 events JSON(`...issues/<ID>/events/?full=true&limit=100`)을 stdin으로 받아 `operationName + errorResponses[0].message`로 묶고, 특정 메시지의 마지막 발생 시각을 찾는다.

```bash
api "/api/0/organizations/<org>/issues/<ID>/events/?full=true&limit=100" \
  | python3 ~/.pi/agent/skills/sentry-cli/scripts/event_signatures.py --since 2026-06-28T05:00:00Z --match "Queue limit reached."
```

## 4. 대표 워크플로우: "배포가 이슈를 고쳤나" 검증

1. 이슈 메타로 `lastSeen`, `count`, `stats.30d`(일별) 확보.
2. `events/?full=true&limit=100` → `event_signatures.py`로 시그니처 분해 + 타깃 메시지의 **마지막 발생 시각** 추출.
3. 배포/머지 시각 확보(예: `git show -s --format=%cI <merge-sha>`), **마지막 발생 vs 배포 시각** 대조.
4. 교란요인 점검: 같은 부하가 다른 시그니처(ETIMEDOUT, slow query, gRPC UNAVAILABLE)로 옮겨갔는지 백엔드 프로젝트(`-p <backend>`)에서 확인.
5. generic 버킷이면(한 이슈에 여러 root cause) 시그니처별로 분리 판단하고, fingerprint 분리를 권고.

## Tool guidance

- 조회/검색은 `bash`로 직접 실행. JSON 파싱은 `python3 -c`/스크립트.
- 토큰이 없거나 만료면 `ask_user_question`(text)로 새 토큰을 받는다. 절대 추측하지 않는다.
- 장시간/연속 조회는 한 `bash` 호출에 묶어 라운드트립을 줄인다.
- 쓰기 명령(resolve/mute/send-event/deploys/releases new) 전에는 영향 범위를 한 줄로 알리고 확인받는다.

## Validation

- `sentry-cli info --no-defaults` 가 `Method: Auth Token`을 보이면 인증 OK.
- REST 호출이 `{"detail": "..."}`(예: `Invalid stats_period`)를 주면 파라미터를 교정(예: statsPeriod는 ''/24h/14d).
- 결론을 낼 때는 숫자(이벤트 수/마지막 발생)와 출처(엔드포인트)를 함께 제시한다.

## Edge cases

- **403/Permission**: 토큰 스코프 부족. 읽기엔 `event:read project:read org:read`. 쓰기엔 `event:write`/`project:write` 필요.
- **`sentry-cli login` 무한 대기**: 단독 login은 브라우저 토큰 붙여넣기라 비대화형 셸에서 막힌다. 항상 `--auth-token`으로 등록.
- **시계열이 비어 보임**: 이슈 `stats`의 `24h`는 lastSeen 기준으로 버킷될 수 있다. 정확한 기간은 `statsPeriod`를 명시한 events/issues 조회로 교차확인.
- **self-hosted Sentry**: `--url https://sentry.example.com/` 또는 `SENTRY_URL` 사용. 본 스킬 예시는 SaaS(`sentry.io`) 기준.
- **MCP 우선**: Sentry MCP가 살아있고 더 적합하면 그쪽을 쓴다. 이 스킬은 MCP 부재/브라우저 불안정/스크립트 파싱이 필요할 때 강하다.
