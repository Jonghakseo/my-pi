---
name: close-resolved-issues
description: "이미 해결된 열린 GitHub 이슈를 골라 닫을 때 사용한다."
---

# close-resolved-issues

열린 이슈 전체를 배치로 쪼개 `searcher` 서브에이전트에 병렬로 넘기고, 각 이슈가 요구한 상태가 **현재 기본 브랜치 코드에서 실제로 충족되는지**를 확인한 뒤, 충족된 것만 근거 코멘트와 함께 닫는다.

핵심은 정리 속도가 아니라 오판 방지다. 이슈를 잘못 닫으면 그 맥락은 사실상 사라진다. 그래서 판정은 항상 보수적으로, "머지된 PR이 이슈를 언급했다"가 아니라 "코드가 지금 그렇게 되어 있다"를 근거로 삼는다.

## Workflow

### 1. 집계

```bash
gh issue list --limit 300 --state open --json number,title,createdAt,labels,assignees \
  --jq '.[] | "\(.number)\t\(.createdAt[0:10])\t\(.title)"' > "$WORK/all.tsv"
wc -l < "$WORK/all.tsv"
```

`WORK`는 `mktemp -d` 결과를 쓴다. 이슈가 200건을 넘으면 라벨이나 기간으로 범위를 좁힐지 사용자에게 먼저 확인한다.

### 2. 배치 분할

이슈 10~12건이 searcher 하나의 적정량이다. 그보다 많으면 조사 깊이가 떨어지고, 적으면 에이전트 기동 오버헤드가 커진다.

```bash
split -l 12 -d "$WORK/all.tsv" "$WORK/batch-"
```

배치가 8개를 넘으면 4개씩 나눠 `subagent batch`를 두 번 호출한다. 한 번에 너무 많이 띄우면 rate limit과 컨텍스트 경합이 생긴다.

### 3. 조사 지시서 작성

`assets/investigate-instructions.md`를 `$WORK/INSTRUCTIONS.md`로 복사하고, 레포 slug와 cwd를 실제 값으로 치환한다. 이 파일이 판정 기준의 단일 소스이므로 배치마다 다르게 쓰지 않는다.

### 4. 병렬 조사

```
subagent batch --main \
  --agent searcher --task "Read <WORK>/INSTRUCTIONS.md and follow it exactly. Your BATCH_FILE is <WORK>/batch-00" \
  --agent searcher --task "... batch-01" \
  --agent searcher --task "... batch-02" \
  --agent searcher --task "... batch-03"
```

- task 본문에 apostrophe를 넣지 않는다. CLI 파싱이 깨진다.
- launch 후 polling 하지 않는다. 결과는 follow-up으로 온다. 배치를 2회 나눠 띄웠다면 두 결과를 모두 받은 뒤 다음 단계로 간다.
- searcher는 조사 전용이다. 지시서에 쓰기 금지를 명시했는지 확인한다.

### 5. 판정 취합

CLOSE는 **확신도 high** 만 채택한다. medium 이하는 KEEP으로 내린다.

취합 시 다음을 직접 눈으로 검토한다:

- 근거에 파일:라인, PR 번호, 커밋 해시 같은 구체 사실이 있는가. "구현된 것으로 보임"류는 KEEP으로 돌린다.
- 구현 커밋이 기본 브랜치에 있는가, 아니면 feature 브랜치에만 있는가. 후자는 KEEP이고, 머지만 하면 닫힌다는 점을 보고에 적는다.
- 이슈 요구가 여러 항목이면 전부 충족됐는가. 부분 구현은 KEEP이다.

### 6. 종료

이슈마다 근거 코멘트를 먼저 남기고 닫는다. 코멘트 없는 close는 나중에 재확인할 방법을 없앤다.

`gh issue close`/`gh issue comment` 대신 REST API를 쓴다. gh 상위 명령은 Projects deprecation 경고와 함께 조용히 실패하는 경우가 있다.

```bash
gh api -X POST "repos/$REPO/issues/$N/comments" -f body="$BODY" --jq '.html_url'
gh api -X PATCH "repos/$REPO/issues/$N" -f state=closed -f state_reason=completed \
  --jq '"#\(.number) -> \(.state)/\(.state_reason)"'
```

- `state_reason`은 해결된 경우 `completed`, 무의미해진 경우 `not_planned`를 쓴다.
- 종료 후 `gh issue list --state open --json number --jq 'length'`로 감소분을 확인한다.

## 종료 권한

사용자가 "다 닫아줘"처럼 종료를 명시적으로 위임했으면 확신도 high 후보를 바로 닫고 결과를 보고한다. 그런 위임이 없으면 후보 표를 먼저 보여주고 승인을 받는다.

다음 경우는 위임이 있어도 닫기 전에 확인한다:

- 다른 사람이 assignee이고 최근 코멘트로 진행 중임이 드러나는 이슈
- 이슈 하나에 여러 하위 작업이 묶인 epic/roadmap
- 라벨이 `security`, `incident`, `postmortem` 계열인 이슈

## 종료 코멘트 형식

한국어 2~4줄. 무엇이 어디서 해결됐는지가 링크 없이도 읽히게 쓴다.

```markdown
PR #5192(커밋 `ad44a11db34`)로 해결되어 종료합니다.

- `member.entity.ts:395-401`에서 `releaseLoginIdentifiers()`가 `socialInfo.email`에도 삭제 suffix를 태깅합니다.
- `member.service.spec.ts:262-280`에 회귀 테스트가 있습니다.
```

이슈가 후속 이슈로 쪼개져 종료되는 경우에는 승계 이슈 번호를 반드시 적는다.

## Output format

최종 보고는 종료한 이슈 표와 총계 변화만 담는다.

```markdown
열린 이슈 N건을 조사해 M건을 닫았습니다 (N → N-M).

| 이슈 | 종료 근거 |
|---|---|
| #5091 | PR #5192, `member.entity.ts:395-401` + 회귀 테스트 |

나머지 K건은 KEEP입니다. <주목할 만한 KEEP 사유 1~2개>
```

KEEP 전체를 나열하지 않는다. 대신 사용자가 바로 조치할 수 있는 것(브랜치에만 있는 구현, 백필만 남은 이슈)만 골라 언급한다.

## Edge cases

- **searcher가 CLOSE를 남발한다**: 지시서의 "확신도 high만 CLOSE" 문구가 유지됐는지 확인하고, 근거에 코드 확인이 없는 판정은 메인이 직접 재검증한다.
- **이슈가 300건을 넘는다**: `--limit`을 올리기 전에 라벨/기간으로 범위를 나눠 여러 회차로 진행한다.
- **동일 PR이 여러 이슈를 닫는다**: 각 이슈의 요구 조건이 개별로 충족됐는지 따로 확인한다. `Closes #N` 나열은 근거가 아니다.
- **오래된 이슈**: 경과 기간은 판정 근거가 아니다. 대상 코드나 기능 자체가 삭제되어 무의미해진 경우에만 `not_planned`로 닫는다.
- **조사 산출물**: `$WORK`는 임시 디렉터리다. 정리는 사용자에게 맡기고 스킬이 `rm -rf`를 실행하지 않는다.
