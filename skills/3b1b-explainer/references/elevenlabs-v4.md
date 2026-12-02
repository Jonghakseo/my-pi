# ElevenLabs Eleven v4 나레이션

TTS를 생성·재생성하거나 비용을 안내할 때 읽는다. 공식 문서: https://elevenlabs.io/docs (llms.txt 색인 제공)

## API 키
- 환경변수 `ELEVENLABS_API_KEY`에서만 읽는다. 프로젝트 파일·로그·대화에 키를 쓰지 않는다.
- 없으면 사용자에게 셸 secrets 파일(권한 600, 셸 설정에서 source)에 `export ELEVENLABS_API_KEY=...`로 넣도록 안내한다. 사용자가 키를 대화로 주면 그 파일에 추가하고 권한을 확인한 뒤, 값을 출력하지 않고 길이·존재만 확인한다.
- 에이전트 셸에 아직 반영되지 않았으면 해당 명령만 `(source <secrets 파일> && python tts.py ...)`로 실행한다.

## 호출 방식(tts.py가 구현)
- Eleven v4(`eleven_v4`)는 Text to Dialogue API로 제공된다.
  `POST /v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_128`
  body: `{"inputs": [{"text": ..., "voice_id": ...}], "model_id": "eleven_v4", "seed": 7}`
- 응답 `alignment.characters`를 이어 붙이면 요청 텍스트와 1:1로 같다(검증됨). tts.py는 다르면 중단한다. `wait_to`와 자막 타이밍이 이 시각을 쓰기 때문이다.
- 요청당 2,000자 이하 권장(문서). 구간 단위로 보내므로 보통 문제없다.
- Starter 플랜 동시 요청 2개. 429/5xx는 tts.py가 재시도한다.
- 텍스트·목소리·모델 해시가 같은 구간은 다시 생성하지 않는다(크레딧 절약).

## 목소리
- `python tts.py --find-voice "이름"`: 내 계정 목소리 검색(무료). 공유 라이브러리 목소리는 먼저 계정에 추가해야 이 검색에 나온다.
- 한국어 나레이션이면 목소리 라벨 language가 ko인지 확인한다. 사용자가 목소리를 지정하지 않았으면 후보 2~3개를 제시하고 고르게 한다.

## 비용
- 정가 기준 v4는 1자 = 1크레딧(공백·문장부호 포함). `python tts.py --estimate`로 생성 대상 글자 수를 미리 본다(무료, API 미호출).
- `python tts.py --credits`로 남은 크레딧 조회(무료).
- 할인 프로모션이 있을 수 있으나 구독 크레딧 차감에 적용되는지는 문서에 명시되지 않을 수 있다. 정가 기준으로 안내하고 재생성 여유(1.2~1.5배)를 더한다.

## 발음
- Multilingual v2는 한글 조사가 바로 붙은 영어(`car는`, `dog는`)를 한국어식으로 읽는 경향이 있었다. v4는 같은 대본에서 자연스럽게 읽었다. 기본 모델은 v4.
- v4에서 특정 단어가 여전히 어색하면 순서대로 시도: (1) TTS 필드에서 해당 단어를 한글 발음으로 치환, (2) 따옴표·쉼표로 경계 분리, (3) v4가 지원하는 `/IPA/` 표기(`"/kɑːr/"`). IPA는 결과가 목소리마다 다를 수 있어 샘플로 확인한다.
- `language_code`는 v2에서 지원되지 않는다. v4는 `language_code`(ISO 639-1)를 받지만 한국어·영어 혼합 문장에서는 지정하지 않는 편이 안전하다(테스트 후 결정).

## 진행 순서
1. `--estimate`, `--credits`로 예상 크레딧과 잔여량을 사용자에게 알린다.
2. 영어·숫자가 많은 구간 1~2개를 `--sample`로 만들고 `audio_test/compare.html`을 열어 사용자가 듣게 한다. 로컬 음성 인식 도구가 없으면 발음은 사용자 확인에 맡긴다.
3. 승인 후 전체 생성(`python tts.py`). 생성 후 무음·끝 잘림 점검:
   - 1초 이상 무음: `ffmpeg -i audio/<sid>.mp3 -af silencedetect=noise=-40dB:d=1.0 -f null -`
   - 길이 이상치: 구간별 `len(tts)/duration`이 4.5~9.5 밖이면 들어 본다.
4. 씬 재렌더 → `check.py`로 넘침 수정 → 1080p 렌더 → `assemble.py`.
