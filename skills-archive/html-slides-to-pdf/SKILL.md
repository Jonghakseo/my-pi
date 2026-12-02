---
name: html-slides-to-pdf
description: 한 페이지에 한 슬라이드를 담은 가벼운 16:9 PDF로 HTML 슬라이드 덱을 내보낸다. 사용자가 "html 슬라이드 pdf로 만들어줘", "발표자료 pdf로 변환", "슬라이드 sharp pdf 생성", "가벼운 pdf로 내보내", "html-to-pdf 슬라이드", "스크롤 스냅 슬라이드 pdf"처럼 말하면 발동. 100vh / scroll-snap 구조의 슬라이드 HTML(`.slide` 같은 섹션 단위)을 puppeteer 헤드리스 Chrome으로 인쇄하고, PDF 뷰어에서 렉을 유발하는 그라데이션·box-shadow·text-shadow·blur·backdrop-filter·mask-image·animation·transition·transform 같은 무거운 효과를 일괄 제거해 용량과 스크롤 부하를 동시에 낮춘다. 단순 웹페이지 → PDF 변환이나 PPTX 변환에는 사용하지 않는다.
---

# html-slides-to-pdf

`100vh` 슬라이드 섹션으로 구성된 HTML 덱을 한 페이지당 한 슬라이드를 가진 가벼운 16:9 PDF로 내보내는 스킬. PDF 뷰어에서 스크롤·렌더 렉을 일으키는 CSS 효과를 인쇄 직전에 강제로 제거한다.

## 핵심 원칙

- **슬라이드 1개 = PDF 1페이지**: `page-break-after: always`와 명시적 width/height로 보장한다.
- **부하 효과 기본 제거**: 그라데이션·shadow·blur·animation 등을 인쇄 시점에만 끈다. 원본 HTML은 건드리지 않는다.
- **CSS @page size 우선**: `preferCSSPageSize: true`로 PDF 페이지 크기를 정확히 16in × 9in에 맞춘다.
- **결정적 출력**: 같은 HTML이면 항상 같은 페이지 수와 거의 같은 용량이 나와야 한다.

## Setup (1회)

```bash
cd ~/.pi/agent/skills/html-slides-to-pdf
npm install puppeteer
```

`node_modules/puppeteer`가 자리 잡을 때까지 기다린다(번들 Chromium 다운로드 포함). 이후 실행은 빠르다.

## Workflow

### 1. 입력 확인
- 변환할 HTML 경로를 받는다. 상대경로면 cwd 기준으로 확정한다.
- 슬라이드 셀렉터를 확인한다. 기본 `.slide`. 다른 셀렉터를 쓰는 덱이면 `--selector`로 넘긴다.
- 출력 경로가 명시되지 않으면 `<input>-sharp.pdf`로 동일 디렉터리에 저장한다.

### 2. 변환 실행

```bash
node ~/.pi/agent/skills/html-slides-to-pdf/scripts/html-to-pdf.mjs <input.html> [options]
```

자주 쓰는 옵션:

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--out <path>` | `<input>-sharp.pdf` | 출력 PDF 경로 |
| `--selector <css>` | `.slide` | 한 페이지로 잘라낼 슬라이드 셀렉터 |
| `--width <len>` | `16in` | PDF 페이지 가로 (CSS length) |
| `--height <len>` | `9in` | PDF 페이지 세로 (CSS length) |
| `--bg <color>` | (없음) | 단색 배경 강제. 다크 슬라이드면 `#0d1117` 같은 값 권장 |
| `--keep-effects` | off | 그라데이션·shadow·blur 등을 유지(용량↑, 렉↑) |
| `--timeout <ms>` | `60000` | puppeteer `goto` 타임아웃 |

### 3. 검증

스크립트는 마지막에 JSON 한 줄을 찍는다. 그 값과 실제 PDF를 대조한다.

```bash
python3 - <<'PY'
import re, sys
p = sys.argv[1] if len(sys.argv) > 1 else 'out.pdf'
data = open(p, 'rb').read()
print('pages:', len(re.findall(rb'/Type\s*/Page[^s]', data)), 'size:', len(data))
PY
```

`pages` 값이 스크립트가 보고한 `slides`와 같아야 한다. 다르면:
- 슬라이드가 단일 페이지로 합쳐졌으면 `--selector` 또는 원본의 `display`/`scroll-snap` 설정을 확인한다.
- 페이지가 더 많이 나오면 슬라이드 내부에서 `height: 9in` 제약을 넘는 콘텐츠가 있다는 뜻 → 원본 CSS의 overflow 처리 확인.

용량 가이드(16:9, 20슬라이드 기준):
- effects 제거 모드: 보통 500KB ~ 1.5MB
- `--keep-effects`: 2MB ~ 10MB 이상으로 커지고 PDF 뷰어 렉 가능성 증가

## Tool guidance

- 변환 실행은 `bash`로 위 명령을 그대로 호출한다. 결과 JSON을 그대로 사용자에게 요약해 보고한다.
- 페이지 수 검증은 `bash` + 인라인 python으로 한다 (별도 의존성 없음).
- 미리보기가 필요하면 `sips`로 첫 페이지를 PNG로 떨궈 `Read` 도구로 확인한다.
  ```bash
  sips -s format png --resampleHeightWidth 360 640 <out.pdf> --out /tmp/preview.png
  ```
- 원본 HTML은 절대 수정하지 않는다. 모든 변경은 puppeteer의 `addStyleTag`로 인쇄 시점에만 적용한다.

## Output format

사용자 응답은 짧게 정리한다:

```
완료했습니다.
- 입력: <input.html>
- 출력: <out.pdf> (NN페이지, X KB)
- 옵션: selector=..., width×height=..., effects=removed|kept
```

추가 작업이 필요해 보이면 한 줄로만 묻는다. 예: "day4도 같은 옵션으로 돌릴까요?"

## Edge cases

- **puppeteer 미설치**: `Cannot find package 'puppeteer'` 에러가 나면 Setup의 `npm install`을 먼저 실행한다.
- **번들 Chromium 다운로드 실패**: 사내망 등으로 인해 첫 설치 시 다운로드가 막힐 수 있다. 이때는 `PUPPETEER_SKIP_DOWNLOAD=true npm install` 후 `executablePath`로 시스템 Chrome을 지정하도록 스크립트를 수정해야 한다. 기본은 번들 Chromium 사용.
- **셀렉터 미일치(0개)**: 스크립트가 명시적 에러를 던진다. 사용자에게 셀렉터를 묻거나 `grep -nE 'class="[^"]*slide' <input.html>`로 후보를 찾아 제안한다.
- **슬라이드가 9in을 넘는 콘텐츠 보유**: `overflow: hidden`으로 잘려 들어간다. 원본을 손대지 않는 것이 원칙이므로 잘린다는 사실만 사용자에게 알린다.
- **light(흰 배경) 덱**: 효과 제거 후에도 보통 정상 동작하지만, 배경 그라데이션을 단색으로 강제하고 싶으면 `--bg #ffffff`처럼 명시한다.
- **Font 로딩 지연**: `document.fonts.ready`를 기다리도록 처리되어 있지만, 외부 폰트 CDN이 느리면 `--timeout`을 늘리거나 네트워크를 확인한다.
- **사용 범위**: 이 스킬은 *슬라이드 덱* 전용이다. 일반 웹페이지 → PDF, Markdown → PDF, PPTX 변환 요청에는 사용하지 않는다.

## Validation

스킬 자체 점검:

```bash
python3 ~/.pi/agent/skills/skill-creator/scripts/validate_skill.py ~/.pi/agent/skills/html-slides-to-pdf
```

스킬 동작 점검(샘플):

```bash
node ~/.pi/agent/skills/html-slides-to-pdf/scripts/html-to-pdf.mjs \
  ./slides.html \
  --out /tmp/day2-sharp-test.pdf
```

기대 결과: `slides: 21`, 출력 파일 약 700~900KB 수준.
