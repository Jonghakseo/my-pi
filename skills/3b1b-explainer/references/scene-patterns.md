# 씬 구현 패턴

씬 코드를 쓰거나 워커가 쓴 씬을 고칠 때 읽는다.

## 기본 골격
```python
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import *

class S01_Idea(NScene):
    def construct(self):
        self.chapter()                       # script.CHAPTERS의 번호·제목
        a = chip("입력", BLUE); b = chip("출력", GREEN)
        with self.say("s1_1"):
            self.play(FadeIn(a, shift=UP * 0.2), run_time=0.6)
            self.wait_to("출력")             # tts 텍스트에 있는 문자열
            self.play(TransformFromCopy(a, b.next_to(a, RIGHT, buff=1)), run_time=0.8)
        self.clear_all()
```
- `say` 블록이 끝나면 남은 나레이션 시간 + 0.55초를 자동으로 기다린다. 블록 안 애니메이션 합이 구간 길이를 넘으면 다음 구간이 밀려 자막·음성과 어긋난다 → `check.py`가 잡는다.
- `self.left()`로 구간 남은 시간을 얻어 마지막 애니메이션 길이를 맞출 수 있다: `run_time=min(2.0, max(0.4, self.left() - 0.2))`.

## 자주 쓰는 패턴
- **수식 항 ↔ 도식 대응**: `Mx(r"Q = N\times D + H\times V", cmap={"N": BLUE, "H": ORANGE})` 후 각 항 아래 `SurroundingRectangle`, 도식 쪽 같은 색으로 `Indicate`.
- **축 스케일이 바뀌는 막대**: 값은 고정, `ValueTracker`로 축 최대값을 바꾸고 `always_redraw`로 막대 폭 재계산. 지배 항이 바뀌는 장면에 효과적.
- **실제 계산 데모**: 별도 스크립트로 계산 → `data/<name>.json`(스냅샷 목록) → 씬에서 `load_json`, `ValueTracker(0→N-1)`로 프레임 보간 이동. 고정 좌표계(예: 최종 PCA 축)로 투영해 흔들림을 막는다.
- **표 → 히트맵**: 원문 표 값을 그대로 셀에 적고 값에 비례한 fill opacity, 말에 맞춰 행·열 `SurroundingRectangle`.
- **타임라인/계보**: 가로선 + 점 + 카드. 대상 자료 카드만 KEY_COL, 후속 자료 카드는 FOLLOW_COL.
- **트리·그래프 경로**: 경로 엣지 리스트를 만들어 `Create`를 순서대로, 각 갈림길에 짧은 라벨.

## 함정
- `MathTex` 안에 한글 금지. 라벨은 `KText`로 옆에 둔다. `\text{}` 안도 영문만.
- `Text`는 공백 글리프가 없어 부분 문자열 인덱싱이 어긋난다 → `part(text_mob, full, sub)` 사용.
- `always_redraw`를 많이 쓰면 렌더가 느려진다. 끝나면 `clear_updaters()` 후 정적 객체로 교체.
- 오른쪽 끝 요소, 긴 막대, `DashedVMobject` 박스가 화면 밖으로 잘리기 쉽다. 시트에서 꼭 본다.
- 씬 사이 연결(이전 씬 마지막 요소를 다음 씬에서 이어받기)은 씬이 분리 렌더되므로 불가능하다. 같은 모양을 다음 씬 시작에 다시 만들어 FadeIn한다.
- 렌더는 `--disable_caching`을 붙여 오래된 캐시로 인한 불일치를 피한다.

## 렌더 명령
- 미리보기: `manim -ql --disable_caching scenes/S01_Idea.py S01_Idea` (480p15)
- 병렬 전체: `ls scenes/S*.py | xargs -P 4 -I{} sh -c 'n=$(basename {} .py); manim -ql --disable_caching {} $n > /tmp/r_$n.log 2>&1 && echo OK $n || echo FAIL $n'`
- 최종: 위에서 `-ql`을 `-qh`(1080p60)로. 13분 영상 기준 4병렬로 약 2분~수십 분(장면 복잡도에 따라). 오래 걸리면 백그라운드로 실행한다.
