---
name: frontend-slides
description: >-
  애니메이션이 풍부한 zero-dependency HTML 프레젠테이션을 처음부터 만들거나 PowerPoint(.pptx)를 웹 슬라이드로 변환할 때 사용한다.
  사용자가 "슬라이드 만들어줘", "발표자료 HTML로", "피치덱 만들어줘", "PPT를 웹으로 변환", "pptx 변환", "강연 슬라이드", "deck 만들어", "프레젠테이션 디자인", "frontend slides"처럼 말하면 발동.
  디자인 감각이 없어도 시각 프리뷰를 보고 고르는 "show, don't tell" 방식으로 스타일을 정한 뒤 단일 HTML 파일을 생성한다.
  원본 https://github.com/zarazhangrui/frontend-slides (pi 포팅).
disable-model-invocation: false
---

# Frontend Slides

브라우저에서 바로 돌아가는 zero-dependency, 애니메이션이 풍부한 HTML 프레젠테이션을 만든다. 원본 Claude Code 스킬을 pi 환경에 맞게 포팅한 것이다.

## 핵심 원칙

1. **Zero Dependencies** — CSS/JS를 inline으로 가진 단일 HTML 파일. npm·빌드 도구 없음.
2. **Show, Don't Tell** — 추상적 질문 대신 시각 프리뷰로 보여주고 고르게 한다. 사람은 보고 나서 무엇을 좋아하는지 안다.
3. **Distinctive Design** — 흔한 "AI slop" 금지. 모든 프레젠테이션은 맞춤 제작된 느낌이어야 한다.
4. **Viewport Fitting (NON-NEGOTIABLE)** — 모든 슬라이드는 정확히 100vh 안에 들어와야 한다. 슬라이드 내부 스크롤 절대 금지. 내용이 넘치면 슬라이드를 쪼갠다.

## Design Aesthetics

LLM은 generic, "on-distribution" 결과로 수렴하는 경향이 있어 사용자가 "AI slop"이라고 부르는 미감을 만든다. 이걸 피하고 놀라움·기쁨을 주는 distinctive한 프론트엔드를 만든다.

집중할 것:

- **Typography**: Arial·Inter 같은 generic 폰트 대신 미적 격을 올려주는 distinctive한 선택을 한다.
- **Color & Theme**: 일관된 미감에 commit한다. CSS 변수로 일관성을 유지하고, 평준화된 팔레트보다 강한 dominant color + sharp accent가 낫다. IDE 테마·문화적 미감에서 영감을 가져온다.
- **Motion**: 마이크로 인터랙션과 효과에 애니메이션을 쓴다. HTML은 CSS-only 솔루션을 우선. 산발적인 마이크로 인터랙션보다 page load 한 번에 staggered reveal(animation-delay)을 잘 짠 것이 더 강한 인상을 준다.
- **Backgrounds**: 단색 배경에 기대지 말고 CSS gradient·기하학 패턴·맥락적 효과로 분위기와 깊이를 만든다.

피할 것 — generic AI-generated 미감:

- 흔한 폰트 패밀리(Inter, Roboto, Arial, system fonts)
- 흔한 컬러(특히 흰 배경 위 purple gradient)
- 뻔한 레이아웃·컴포넌트 패턴
- 맥락 없는 cookie-cutter 디자인

자주 같은 선택(예: Space Grotesk)으로 수렴하므로, 의식적으로 box 밖에서 다양한 라이트/다크, 폰트, 미감을 선택한다.

## Viewport Fitting Rules

모든 슬라이드에 적용되는 invariant:

- 모든 `.slide`는 `height: 100vh; height: 100dvh; overflow: hidden;`
- 모든 폰트 크기·간격은 `clamp(min, preferred, max)` 사용 — 고정 px/rem 금지
- 컨텐츠 컨테이너에 `max-height` 제약
- 이미지: `max-height: min(50vh, 400px)`
- 높이 breakpoint 필수: 700px, 600px, 500px
- `prefers-reduced-motion` 지원
- CSS 함수에 leading minus 금지(`-clamp()`, `-min()`, `-max()`는 조용히 무시됨). `calc(-1 * clamp(...))`을 쓴다.

**생성 시 `viewport-base.css`를 `read` 도구로 읽어 전체 내용을 그대로 모든 프레젠테이션의 `<style>` 블록에 포함한다.**

### 슬라이드당 컨텐츠 밀도 제한

| 슬라이드 유형 | 최대 컨텐츠                                |
| ------------ | ----------------------------------------- |
| Title        | heading 1 + subtitle 1 + (선택) tagline 1 |
| Content      | heading 1 + 불릿 4-6개 OR 문단 2개        |
| Feature grid | heading 1 + 카드 최대 6개 (2x3 or 3x2)    |
| Code         | heading 1 + 코드 8-10줄                   |
| Quote        | 인용 1개(최대 3줄) + attribution          |
| Image        | heading 1 + 이미지 1개(최대 60vh)         |

**한도 초과 시 슬라이드 분할. 절대 밀어넣거나 스크롤하게 만들지 않는다.**

---

## Phase 0: Detect Mode

사용자가 원하는 것을 판단한다:

- **Mode A: 새 프레젠테이션** — 처음부터 생성. Phase 1로.
- **Mode B: PPT 변환** — .pptx 파일을 변환. Phase 4로.
- **Mode C: 기존 HTML 개선** — 기존 프레젠테이션을 읽고 이해한 뒤 향상. **아래 Mode C 규칙을 따른다.**

### Mode C: 수정 규칙

기존 프레젠테이션 향상 시 viewport fitting이 가장 큰 리스크다.

1. **컨텐츠 추가 전:** 기존 요소 수를 세고 밀도 제한과 대조
2. **이미지 추가:** `max-height: min(50vh, 400px)` 필수. 슬라이드가 이미 가득 차 있으면 분할
3. **텍스트 추가:** 슬라이드당 4-6개 불릿 최대. 초과 시 continuation 슬라이드로 분할
4. **수정 후 검증:** `.slide`에 `overflow: hidden`, 새 요소가 `clamp()` 사용, 이미지에 viewport-relative max-height, 1280x720에서 내용이 잘 맞는지
5. **사전 재조직:** 수정이 overflow를 유발할 것 같으면 자동으로 컨텐츠를 나누고 사용자에게 알린다. 요청 기다리지 말 것

**기존 슬라이드에 이미지 추가 시:** 이미지를 새 슬라이드로 옮기거나 다른 컨텐츠를 먼저 줄인다. 기존 컨텐츠가 이미 viewport를 채웠다면 검사 없이 이미지를 추가하지 않는다.

---

## Phase 1: Content Discovery (새 프레젠테이션)

**`ask_user_question`을 한 번만 호출해 모든 질문을 동시에 물어본다** (사용자가 한 번에 다 답할 수 있도록).

**Q1 — Purpose**:
무엇을 위한 프레젠테이션입니까? Options: Pitch deck / Teaching-Tutorial / Conference talk / Internal presentation

**Q2 — Length**:
대략 몇 장? Options: Short 5-10 / Medium 10-20 / Long 20+

**Q3 — Content**:
컨텐츠가 준비되어 있나요? Options: All content ready / Rough notes / Topic only

**Q4 — Inline Editing**:
생성 후 브라우저에서 텍스트를 직접 편집해야 하나요? Options:
- "Yes (Recommended)" — 브라우저에서 인라인 편집, localStorage 자동 저장, 파일 export
- "No" — 발표 전용, 파일 크기 작음

**사용자의 편집 선택을 기억한다 — Phase 3에서 edit 관련 코드 포함 여부를 결정한다.**

컨텐츠가 있으면 공유 요청.

### Step 1.2: 이미지 평가 (이미지 제공 시)

"No images" 선택 → Phase 2로 건너뜀.

이미지 폴더 제공 시:

1. **스캔** — 모든 이미지 파일(.png/.jpg/.svg/.webp 등) 나열 (`bash` ls·find 사용)
2. **각 이미지 확인** — `read` 도구로 이미지를 본다 (pi는 이미지를 첨부로 처리)
3. **평가** — 각각 무엇을 보여주는지, USABLE / NOT USABLE(이유), 표현하는 개념, dominant color
4. **개요 공동 설계** — 큐레이션된 이미지가 텍스트와 함께 슬라이드 구조를 만든다. "슬라이드 짜놓고 이미지 끼우기"가 아니라 처음부터 둘 다 고려해 설계(예: 스크린샷 3개 → 기능 슬라이드 3개)
5. **`ask_user_question`으로 확인**: "이 슬라이드 개요와 이미지 선택이 맞나요?" Options: Looks good / Adjust images / Adjust outline

**프리뷰에 로고:** usable 로고가 있다면 Phase 2 각 스타일 프리뷰에 base64로 임베드한다 — 사용자가 자기 브랜드가 3가지 스타일로 입혀진 모습을 본다.

---

## Phase 2: Style Discovery

**"Show, don't tell" 단계.** 대부분 사람은 디자인 선호를 말로 표현하지 못한다.

### Step 2.0: Style Path

`ask_user_question`으로 선택 방식 묻기:
- "Show me options" (권장) — 무드 기반 프리뷰 3개 생성
- "I know what I want" — preset 목록에서 직접 선택

**직접 선택 시:** preset picker 표시 후 Phase 3로. preset은 [STYLE_PRESETS.md](STYLE_PRESETS.md)에 정의되어 있다 — 먼저 `read`로 읽는다.

### Step 2.1: Mood Selection (가이드 디스커버리)

`ask_user_question` (checkbox, 최대 2개): 청중이 어떤 느낌을 받기 원하나요?
- Impressed/Confident — Professional, trustworthy
- Excited/Energized — Innovative, bold
- Calm/Focused — Clear, thoughtful
- Inspired/Moved — Emotional, memorable

### Step 2.2: 3개 스타일 프리뷰 생성

무드 기반으로 distinct한 단일 슬라이드 HTML 프리뷰 3개를 생성. 폰트, 컬러, 애니메이션, 전반적 미감을 보여준다. preset 사양은 [STYLE_PRESETS.md](STYLE_PRESETS.md)에서 `read`로 확인.

| Mood                | 추천 Presets                                        |
| ------------------- | -------------------------------------------------- |
| Impressed/Confident | Bold Signal, Electric Studio, Dark Botanical       |
| Excited/Energized   | Creative Voltage, Neon Cyber, Split Pastel         |
| Calm/Focused        | Notebook Tabs, Paper & Ink, Swiss Modern           |
| Inspired/Moved     | Dark Botanical, Vintage Editorial, Pastel Geometry |

프리뷰는 `.pi-design/slide-previews/` 아래 `style-a.html`, `style-b.html`, `style-c.html`로 `write`한다. 각각 self-contained, ~50–100줄, 애니메이션 타이틀 슬라이드 한 장.

생성 직후 자동으로 사용자가 볼 수 있게 `bash`로 `open` 명령을 사용해 각 프리뷰를 연다.

### Step 2.3: 사용자 선택

`ask_user_question`: 어느 스타일이 마음에 드나요? Options: Style A: [Name] / Style B: [Name] / Style C: [Name] / Mix elements

"Mix elements" 선택 시 구체 요청을 받는다.

---

## Phase 3: Generate Presentation

Phase 1의 컨텐츠와 Phase 2의 스타일로 전체 프레젠테이션을 생성한다.

이미지가 있었다면 Step 1.2에서 슬라이드 개요에 이미 반영되어 있다. 없으면 CSS-generated visual(gradient·shape·pattern)이 시각적 흥미를 만든다 — 정식 first-class 경로다.

**생성 전에 반드시 `read`로 읽을 파일들:**

- [html-template.md](html-template.md) — HTML 구조·JS 기능
- [viewport-base.css](viewport-base.css) — 필수 CSS (전체 포함)
- [animation-patterns.md](animation-patterns.md) — 선택된 무드에 맞는 애니메이션 레퍼런스

**핵심 요구사항:**

- 단일 self-contained HTML 파일, 모든 CSS/JS inline
- `<style>` 블록에 `viewport-base.css`의 **전체 내용**을 포함
- Fontshare 또는 Google Fonts 사용 — system font 금지
- 각 섹션에 무엇·왜·어떻게 수정하는지 상세 코멘트
- 모든 섹션은 `/* === SECTION NAME === */` 코멘트 블록을 가진다

`write` 도구로 결과 HTML 파일을 생성한다.

---

## Phase 4: PPT Conversion

PowerPoint 파일 변환 시:

1. **컨텐츠 추출** — `bash`로 `python3 scripts/extract-pptx.py <input.pptx> <output_dir>` 실행. `python-pptx` 미설치 시 `pip install python-pptx`로 설치
2. **사용자 확인** — 추출된 슬라이드 타이틀, 컨텐츠 요약, 이미지 수를 보여주고 `ask_user_question`로 확인
3. **스타일 선택** — Phase 2로
4. **HTML 생성** — 선택한 스타일로 변환. 모든 텍스트, 이미지(assets/에서), 슬라이드 순서, speaker notes(HTML 코멘트로) 보존

---

## Phase 5: Delivery

1. **정리** — `.pi/design/slide-previews/`가 있으면 `bash rm -rf`
2. **열기** — `bash open [filename].html`로 브라우저에서 실행
3. **요약** — 사용자에게 알림:
   - 파일 위치, 스타일 이름, 슬라이드 수
   - 내비게이션: 화살표키, Space, 스크롤/스와이프, nav dot 클릭
   - 커스터마이즈 방법: `:root` CSS 변수로 컬러, font link로 타이포, `.reveal` 클래스로 애니메이션
   - 인라인 편집 활성화된 경우: top-left 코너 hover 또는 E 키로 편집 모드, 텍스트 클릭해 편집, Ctrl+S로 저장

---

## Phase 6: Share & Export (선택)

Delivery 후 `ask_user_question`: "이 프레젠테이션을 공유하시겠어요? 라이브 URL로 배포하거나 PDF로 export 할 수 있어요."

Options:
- **Deploy to URL** — 어느 디바이스에서나 열리는 공유 링크
- **Export to PDF** — 이메일/Slack/인쇄용 범용 파일
- **Both**
- **No thanks**

거절하면 종료. 선택 시 아래 진행.

### 6A: Vercel로 라이브 URL 배포

Vercel(무료)에 배포해 어느 디바이스에서나 열리는 영구 링크 생성.

**사용자가 한 번도 배포해본 적 없으면 단계별로 안내:**

1. **Vercel CLI 확인** — `bash npx vercel --version`. 없으면 Node.js 설치 안내(`brew install node` 또는 https://nodejs.org)
2. **로그인 상태 확인** — `bash npx vercel whoami`
   - 미로그인이면: 사용자에게 https://vercel.com/signup 안내 → GitHub/Google/email 가입 → `vercel login` 실행 → `vercel whoami`로 확인. 사용자가 로그인 확인 후 진행
3. **배포** — `bash scripts/deploy.sh <path-to-presentation>` (폴더든 단일 HTML이든 받음)
4. **URL 공유** — 출력된 라이브 URL, 어느 디바이스에서나 동작, 내릴 때는 https://vercel.com/dashboard 에서 프로젝트 삭제

**⚠ 배포 주의사항:**
- 로컬 이미지/비디오는 HTML과 함께 가야 한다. 스크립트가 `src="..."` 자동 감지하지만 CSS `background-image`나 특이 경로는 놓칠 수 있음. 배포 후 URL 열어 이미지 로딩 확인. 깨지면 HTML+에셋을 한 폴더에 넣고 폴더 배포가 가장 안전.
- 에셋 많으면 폴더 배포 선호 (`bash scripts/deploy.sh ./my-deck/`).
- 파일명에 공백 가능하지만 URL `%20` 인코딩됨. 깨지면 하이픈으로 rename.
- 재배포는 같은 URL 덮어씀.

### 6B: PDF Export

각 슬라이드를 스크린샷으로 캡처해 PDF로 결합. 이메일/문서 임베드/인쇄용.

**주의:** 애니메이션·인터랙티비티는 보존 안 됨(static snapshot). 사용자에게 미리 알려야 놀라지 않음.

1. **실행**: `bash scripts/export-pdf.sh <path-to-html> [output.pdf]`. output 경로 생략 시 HTML 옆에 저장
2. **내부 동작 (사용자에게 간략 설명)**:
   - Headless 브라우저가 1920×1080(표준 widescreen)으로 슬라이드 오픈
   - 슬라이드 하나씩 스크린샷
   - 모두 합쳐 단일 PDF로
   - Playwright 필요 — 없으면 자동 설치
3. **Playwright 설치 실패 시**: `npx playwright install chromium` 수동 실행. 그래도 실패하면 네트워크/방화벽 문제 가능 — 다른 네트워크 시도 안내
4. **PDF 전달**: 스크립트가 자동 오픈. 파일 위치·크기 안내, 어디서나 동작, 애니메이션은 최종 상태로 대체

**⚠ PDF export 주의사항:**
- 첫 실행은 느리다 (Playwright + Chromium ~150MB 다운로드, 30–60초). 사전 안내
- 슬라이드는 `class="slide"` 사용해야 함. 다른 클래스명이면 "0 slides found"
- 로컬 이미지는 HTTP로 로드되어야 함 — 상대 경로 사용 (`src="photo.png"`). 절대 경로(`/Users/...`)는 동작 안 함
- 큰 프레젠테이션은 PDF 크기 커짐 (18장 ~ 20MB). 10MB 초과 시 사용자에게 `--compact`(1280×720, 50–70% 작아짐) 제안

---

## Tool guidance (pi 도구 매핑)

| 원본 (Claude Code)   | pi 도구                                |
| -------------------- | -------------------------------------- |
| Read 도구            | `read`                                 |
| Write 도구           | `write`                                |
| Edit 도구            | `edit`                                 |
| AskUserQuestion      | `ask_user_question`                    |
| Bash 도구            | `bash`                                 |
| 임시 작업 디렉터리    | `.pi-design/` (사용자 cwd 기준)         |

## Validation

생성 후 확인:
- `.slide` 마다 `overflow: hidden`
- 모든 폰트 크기/spacing이 `clamp()` 사용
- 이미지에 viewport-relative max-height
- 1280×720에서 모든 슬라이드가 viewport 안에 fit
- system font(Inter/Roboto/Arial) 미사용
- `prefers-reduced-motion` 처리됨

## Edge cases

- 사용자가 컨텐츠 없이 "그냥 만들어줘"라고 하면 → 주제를 한 줄로 물은 뒤 placeholder 컨텐츠로 진행하되 명확히 안내
- 이미지 폴더가 비어있거나 모두 NOT USABLE → "No images" 경로로 자동 전환하고 사용자에게 알림
- `.pptx`가 아닌 `.ppt` 제공 → LibreOffice·Keynote로 `.pptx` 변환 안내
- Phase 6에서 Vercel 계정 없음 → 배포 건너뛰고 PDF 또는 로컬 파일 전달만 진행

## Supporting Files

| 파일                                               | 용도                                                              | 읽는 시점                |
| -------------------------------------------------- | ----------------------------------------------------------------- | ------------------------ |
| [STYLE_PRESETS.md](STYLE_PRESETS.md)               | 12개 큐레이트된 시각 preset(컬러·폰트·시그니처 요소)              | Phase 2 (스타일 선택)    |
| [viewport-base.css](viewport-base.css)             | 필수 반응형 CSS — 모든 프레젠테이션에 그대로 포함                  | Phase 3 (생성)            |
| [html-template.md](html-template.md)               | HTML 구조·JS 기능·코드 품질 표준                                  | Phase 3 (생성)            |
| [animation-patterns.md](animation-patterns.md)     | CSS/JS 애니메이션 스니펫·효과-감정 매핑                            | Phase 3 (생성)            |
| [scripts/extract-pptx.py](scripts/extract-pptx.py) | PPT 컨텐츠 추출 Python 스크립트                                    | Phase 4 (변환)            |
| [scripts/deploy.sh](scripts/deploy.sh)             | Vercel 배포로 즉시 공유                                            | Phase 6 (공유)            |
| [scripts/export-pdf.sh](scripts/export-pdf.sh)     | 슬라이드를 PDF로 export                                            | Phase 6 (공유)            |

## Output format

최종 응답은 간단히:

```markdown
완료했습니다.
- 생성: `path/to/presentation.html` (스타일: [name], 슬라이드 N개)
- 열기: `open path/to/presentation.html`
- 다음 행동: 공유 링크 배포 / PDF export 가 필요하면 알려주세요.
```

## Credits

원본: [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides) (MIT). pi 도구 호출 매핑·트리거 한글화만 추가했고, STYLE_PRESETS / viewport-base.css / html-template / animation-patterns / scripts 는 원본 그대로 사용한다.
