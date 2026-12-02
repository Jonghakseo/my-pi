---
name: 3b1b-explainer
description: 논문·문서 같은 자료를 ElevenLabs v4 나레이션과 자막이 들어간 3Blue1Brown 스타일 Manim 설명 영상으로 만들 때 사용한다.
compatibility: macOS 기준. ffmpeg, uv, Python 3.12, LaTeX(TinyTeX 등), Pretendard 폰트, 환경변수 ELEVENLABS_API_KEY가 필요하다. Manim CE 0.21은 setup.sh가 프로젝트 .venv에 설치한다.
---

# 3b1b-explainer

대상 자료를 원문 근거에 맞게 읽고, 대본(자막 = 나레이션 원고) → Manim 씬 → Eleven v4 음성 → 음성에 맞춘 재렌더 → 자막 포함 mp4와 학습용 HTML 플레이어로 만든다. 템플릿 프로젝트(`assets/template/`)에 동기화·검수·조립 도구가 들어 있다.

## 핵심 원칙
- **원문이 기준**: 수치·식·표는 원문 그대로, 위치(§·식·표 번호)를 남긴다. 예시 값과 후속 자료 내용은 화면에서 구분한다. 확인하지 않은 사실은 대본에 넣지 않는다.
- **말과 화면을 묶는다**: 모든 연출은 `with self.say(sid)` 구간 안에서 `wait_to("단어")`로 발음 시점에 맞춘다. 음성이 없을 때는 글자 수로 추정하고, 음성을 만든 뒤 같은 코드를 재렌더하면 실제 정렬로 맞춰진다.
- **비용은 확인 후**: TTS는 크레딧을 쓴다. 예상 크레딧을 먼저 알리고, 샘플을 들려준 뒤 전체 생성한다. API 키는 환경변수로만 다룬다.
- **보고 고친다**: 렌더 후 `check.py`의 넘침 수치와 프레임 시트 이미지를 직접 확인한다. 빌드 성공만으로 완료 처리하지 않는다.

## Workflow

### 1. 범위 확인
- 대상 자료(URL·PDF·파일), 결과물 위치(기본 `~/Documents/learning-materials/<slug>-video/`), 목표 길이(기본 10~15분), 언어(기본 한국어), 목소리를 대화에서 확인한다. 자료가 없을 때만 묻는다. 목소리는 TTS 단계에서 정해도 된다.

### 2. 원문 확보
- 원문을 받아 `research/`에 텍스트 사본으로 둔다(PDF는 텍스트 추출). 끝까지 읽고 핵심 주장, 식, 표 수치, 실험 설정을 위치와 함께 메모한다.
- 이 자료의 기여와 선행·후속 연구의 기여를 구분한다(흔히 섞여서 알려진 내용이 있으면 영상에서 짚는다).

### 3. 프로젝트 생성
```bash
SKILL=<이 스킬 디렉터리>
bash "$SKILL/scripts/new_project.sh" <대상 폴더>
cd <대상 폴더> && ./setup.sh && source env.sh
```

### 4. 대본 `script.py`
- `TITLE`, `SUBTITLE`, `OUT_NAME`, `SOURCES`, `CHAPTERS`, `SCRIPT`를 채운다. 도입(챕터 없음) + 챕터 6~9개 + 정리가 기본 골격.
- 자막 필드는 자연스러운 표기, TTS 필드는 숫자·기호를 소리 나는 대로. 규칙은 [references/style-guide.md](references/style-guide.md)의 "대본" 절.
- `python script.py`로 길이·예상 크레딧을 본다.

### 5. 연출 명세
- `common.py`의 "프로젝트 색" 블록에 의미 이름 색을 정하고, `SCENE_SPEC.md`에 씬·구간별 연출을 쓴다. 스타일은 [references/style-guide.md](references/style-guide.md).
- 실제 계산 데모가 있으면 별도 스크립트로 `data/*.json`을 먼저 만든다.

### 6. 씬 구현
- 도입 씬(S00)을 직접 구현해 기준으로 삼는다. 코드 패턴과 함정은 [references/scene-patterns.md](references/scene-patterns.md).
- 씬이 많으면 서브에이전트에 2~3개씩 병렬로 맡긴다. 지시는 `WORKER_BRIEF.md` 경로와 담당 씬 이름만 주면 된다. 서브에이전트가 없으면 순서대로 구현한다.
- 돌아온 씬은 시트 이미지를 직접 보고 겹침·잘림을 고친다.

### 7. 무음 미리보기 검수
```bash
ls scenes/S*.py | xargs -P 4 -I{} sh -c 'n=$(basename {} .py); manim -ql --disable_caching {} $n > /tmp/r_$n.log 2>&1 && echo OK $n || echo FAIL $n'
python check.py --sheets      # 넘침 0 확인, /tmp/<Scene>_sheet.png 직접 열람
```

### 8. 나레이션(Eleven v4)
[references/elevenlabs-v4.md](references/elevenlabs-v4.md)를 따른다.
```bash
python tts.py --find-voice "목소리 이름"   # script.py VOICE_ID/VOICE_NAME에 기입
python tts.py --estimate && python tts.py --credits
python tts.py --sample s1_1 s3_2          # audio_test/compare.html을 열어 사용자가 듣게 함
python tts.py                              # 승인 후 전체 생성
```

### 9. 재렌더·조립
```bash
# 7번 명령으로 -ql 재렌더 → python check.py --sheets → 넘친 구간은 run_time을 줄여 수정
# 같은 명령에서 -ql을 -qh로 바꿔 1080p60 렌더(오래 걸리면 백그라운드)
python assemble.py                        # out/에 mp4·자막합성 mp4·srt·vtt·player-data.js, narration_script.md
open index.html
```

## Validation
- `python check.py` 종료 코드 0(모든 구간 넘침 ≤ 0.15초), 씬별 시트 이미지 직접 확인.
- `ffprobe -show_entries stream=codec_type,codec_name out/<OUT_NAME>.mp4`에 video·audio·subtitle 세 트랙.
- 음량: `ffmpeg -i out/<OUT_NAME>.mp4 -map 0:a -af ebur128 -f null -` 통합 음량 약 -16 LUFS.
- 자막 정렬: 무작위 자막 몇 개의 시작 0.1~0.6초 구간 `volumedetect` 평균 음량이 무음(-60 dB 이하)이 아님.
- 플레이어: 로컬 HTTP 서버(Range 요청 지원)로 열어 재생·챕터 이동·챕터 반복·속도·자막 토글과 콘솔 오류 0 확인. `file://`에서는 사용자가 그대로 열면 된다.

## Output format
최종 보고는 짧게:
- 결과 경로(`index.html`, `out/<OUT_NAME>.mp4`, 자막합성본, srt/vtt), 길이·해상도
- 사용 크레딧과 남은 크레딧, 목소리·모델
- 실제로 확인한 항목(넘침, 트랙, 음량, 자막 정렬, 플레이어)과 사람이 들어 봐야 하는 부분(발음 등)

## Edge cases
- `ELEVENLABS_API_KEY` 없음: tts.py가 안내하고 종료한다. 키를 대화로 받으면 셸 secrets 파일(권한 600)에 export로 추가하고 값은 출력하지 않는다.
- 특정 영어 단어 발음이 어색함: 그 구간 TTS 필드만 고쳐 `python tts.py <sid>`로 재생성(해시가 바뀐 구간만 생성됨).
- 정렬 문자열 불일치: tts.py가 중단한다. 텍스트 정규화가 끼어든 경우이므로 해당 구간 TTS 필드의 특수문자를 단순화한다.
- LaTeX·폰트 없음: setup.sh 경고를 사용자에게 전하고 설치 방법을 안내한다.
- 다른 프로젝트의 venv에 의존하지 않는다. 폴더가 옮겨지면 깨진다. 프로젝트마다 setup.sh로 `.venv`를 만든다.
