# 워커 공통 지시

작업 폴더: `<PROJECT_DIR>`. 3Blue1Brown 스타일 설명 영상(Manim)의 씬 일부를 구현한다.

1. 먼저 읽을 것: `SCENE_SPEC.md`(규칙 + 씬별 연출), `common.py`, `script.py`(대본), `research/`의 원문 사본, 예시 `scenes/S00_Intro.py`.
2. 환경: 모든 명령 전에 `cd <PROJECT_DIR> && source env.sh`.
3. 수정 금지: `common.py`, `script.py`, `SCENE_SPEC.md`, `data/`, `audio/`, 다른 담당 씬 파일. 필요한 헬퍼는 자기 씬 파일 안에 정의한다. 대본이 연출과 안 맞으면 고치지 말고 보고한다. ElevenLabs API를 호출하지 않는다.
4. 구간 길이: `python -c "from common import seg; print(seg('s1_1')['duration'])"`. `say` 블록 안 애니메이션 합이 그 길이를 넘지 않게 한다. `wait_to` 문구는 tts 텍스트에 실제로 있어야 한다.
5. 검증(필수):
   - `manim -ql --disable_caching scenes/<S>.py <S>` 끝까지 렌더 성공.
   - `python check.py --sheets` 에서 담당 씬의 넘침 0, 시트 이미지 `/tmp/<S>_sheet.png`를 직접 열어 겹침·잘림·빈 화면·자막 영역 침범이 없는지 확인 후 고친다.
6. 스타일: 차분하고 의미가 이어지는 모션. 요소는 말에 맞춰 하나씩, Transform으로 연결. 화면 글자는 짧은 키워드. 수치는 원문 그대로.
7. 최종 보고(짧게): 담당 씬별 렌더 성공 여부, 씬 길이, 넘침 유무, 확인한 시트 경로, 남은 아쉬운 점.
