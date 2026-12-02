# <제목>: 씬 구현 명세

3Blue1Brown 스타일 한국어 설명 영상. Manim CE 0.21, 1920x1080. 대본 `script.py`, 공통 모듈 `common.py`, 원문 사본 `research/`.

## 필수 규칙
- 파일 `scenes/<Scene>.py`, 첫 줄 `import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))`, `from common import *`, `class <Scene>(NScene)`.
- 모든 나레이션 구간은 `with self.say("sN_k"):` 안에서 연출. 블록 안 애니메이션 합이 구간 길이(`seg(sid)['duration']`)를 넘지 않게.
- 말에 맞춘 등장은 `self.wait_to("단어")`. 단어는 tts 텍스트(script.py 세 번째 필드, 없으면 두 번째)에 실제로 있는 문자열.
- 챕터 씬은 시작에 `self.chapter()` 한 번(0번 씬은 생략). 씬 끝에 `self.clear_all()`.
- 한글은 `KText`, 수식은 `Mx`(한글 금지). 화면 아래 y < -3.0(SUB_BAND)은 자막 자리라 비운다. 가로 ±7.1.
- 색은 common.py의 의미 이름 상수만 쓴다: <여기에 프로젝트 색 체계를 적는다. 예: 입력=BLUE, 출력=GREEN, 강조=KEY_COL, 비용=COST_COL, 후속 연구=FOLLOW_COL>.
- 수치·식은 원문 그대로. 원문에 없는 예시 값은 화면에 "예시 값", 후속 자료 내용은 FOLLOW_COL + "후속" 표시. 우상단 `cite("원문 §x")`로 출처 위치.
- 화면 글자는 짧은 키워드. 나레이션 문장을 화면에 옮겨 적지 않는다.

## 씬별 연출
### S00_Intro (챕터 카드 없음)
- s0_1: ...
- s0_2: ...

### S01_<Name> 챕터 1 "<제목>"
- s1_1: ...
