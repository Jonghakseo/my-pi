"""모든 씬이 공유하는 스타일, 나레이션 동기화, 범용 도식 헬퍼.

- audio/<sid>.json(실제 TTS 정렬)이 있으면 그 길이·글자별 시각으로 연출을 맞춘다.
  없으면 대본 글자 수(초당 RATE자)로 추정해 무음 미리보기를 만든다. TTS 후 재렌더하면 그대로 맞춰진다.
- 화면 아래 SUB_BAND(y < -3.0)는 자막 자리라 비워 둔다.
- 프로젝트 전용 색은 이 파일 아래 "프로젝트 색" 블록에서 의미 이름으로 정의한다.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path

from manim import *  # noqa: F401,F403

from script import CHAPTERS, segments

ROOT = Path(__file__).parent
AUDIO = ROOT / "audio"
TIMINGS = ROOT / "timings"
DATA = ROOT / "data"
TIMINGS.mkdir(exist_ok=True)

# ---------------------------------------------------------------- 기본 팔레트(3b1b 계열)
BG = "#0B0E14"
FG = "#ECEFF4"
DIM = "#7A8394"
BLUE = "#58C4DD"
YELLOW = "#FFD166"
ORANGE = "#F0A35E"
GREEN = "#83C167"
TEAL = "#5CD0B3"
RED = "#FC6255"
PURPLE = "#B189F5"
PINK = "#FF6FB5"
BOX_FILL = "#151A24"
SUB_BAND = -3.0          # 이 아래는 자막 영역

# ---------------------------------------------------------------- 프로젝트 색(의미 이름으로 고정해 씬 전체에서 재사용)
# 예) INPUT_COL = BLUE; OUTPUT_COL = GREEN; KEY_COL = YELLOW; COST_COL = RED; FOLLOW_COL = PINK
KEY_COL = YELLOW         # 강조·정답
COST_COL = RED           # 비용·오류·주의
FOLLOW_COL = PINK        # 원문이 아닌 후속·외부 내용
POS_COL, NEG_COL = BLUE, RED

FONT = "Pretendard"
MONO = "JetBrains Mono"
RATE = 6.9               # 추정 말 속도(Eleven v4 한국어 실측, 초당 글자)


def KText(s: str, size: float = 34, color=FG, weight=NORMAL, **kw) -> Text:
    return Text(s, font=FONT, font_size=size, color=color, weight=weight, **kw)


def Code_(s: str, size: float = 24, color=FG, **kw) -> Text:
    return Text(s, font=MONO, font_size=size, color=color, **kw)


def Mx(*tex: str, size: float = 44, color=FG, cmap: dict | None = None, **kw) -> MathTex:
    """수식. 한글은 넣지 않는다(LaTeX 한글 미지원). 라벨은 KText로 따로 붙인다."""
    m = MathTex(*tex, font_size=size, color=color, **kw)
    if cmap:
        for k, v in cmap.items():
            m.set_color_by_tex(k, v)
    return m


# ---------------------------------------------------------------- 구간 메타(실제 또는 추정)
_SEGS = {sid: (scene, text, tts) for scene, sid, text, tts in segments()}


def seg(sid: str) -> dict:
    p = AUDIO / f"{sid}.json"
    if p.exists():
        m = json.loads(p.read_text())
        m["estimated"] = False
        return m
    scene, text, tts = _SEGS[sid]
    speech = len(tts) / RATE
    n = len(tts)
    return {"sid": sid, "scene": scene, "text": text, "tts": tts, "duration": speech + 0.3,
            "chars": list(tts), "starts": [speech * i / n for i in range(n)],
            "ends": [speech * (i + 1) / n for i in range(n)], "estimated": True}


# ---------------------------------------------------------------- base scene
class NScene(Scene):
    """나레이션 구간에 애니메이션을 맞추는 씬.

    with self.say("s1_2"):
        self.play(...)              # 구간이 끝날 때까지 남은 시간은 자동으로 wait
        self.wait_to("핵심 단어")    # tts 텍스트에서 그 단어가 발음되는 시점까지 대기
        self.play(...)
    """

    GAP = 0.55

    def setup(self):
        self.camera.background_color = BG
        self._timeline: list[dict] = []
        self._cur = None

    @contextmanager
    def say(self, sid: str, gap: float | None = None):
        m = seg(sid)
        start = self.time
        self._timeline.append({"sid": sid, "start": start, "duration": m["duration"], "estimated": m["estimated"]})
        self._cur = (m, start)
        try:
            yield m
        finally:
            end = start + m["duration"] + (self.GAP if gap is None else gap)
            if self.time < end - 1e-3:
                self.wait(end - self.time)
            self._timeline[-1]["actual_end"] = self.time
            self._cur = None

    def t_of(self, phrase: str, nth: int = 0) -> float:
        m, _ = self._cur
        tts = m["tts"]
        idx = -1
        for _ in range(nth + 1):
            idx = tts.find(phrase, idx + 1)
            if idx < 0:
                raise ValueError(f"'{phrase}' not in tts of {m['sid']}: {tts}")
        return m["starts"][min(idx, len(m["starts"]) - 1)]

    def wait_to(self, phrase: str, offset: float = 0.0, nth: int = 0):
        m, start = self._cur
        target = start + self.t_of(phrase, nth) + offset
        if target > self.time + 1e-3:
            self.wait(target - self.time)

    def left(self) -> float:
        m, start = self._cur
        return max(0.0, start + m["duration"] - self.time)

    def chapter(self, num: int | None = None, title: str | None = None, sub: str | None = None, hold: float = 1.6):
        """3b1b 스타일 챕터 카드(나레이션 없음, 약 4초). 인자 생략 시 script.CHAPTERS 사용."""
        if num is None:
            num, title = CHAPTERS[type(self).__name__]
        n = KText(f"{num:02d}", size=30, color=DIM)
        t = KText(title, size=54, weight=BOLD)
        if t.width > 12.5:
            t.scale_to_fit_width(12.5)
        g = VGroup(n, t).arrange(DOWN, buff=0.3)
        if sub:
            g.add(KText(sub, size=28, color=DIM).next_to(t, DOWN, buff=0.3))
        line = Line(LEFT * 3, RIGHT * 3, stroke_width=2, color=DIM).next_to(g, DOWN, buff=0.4)
        self.play(FadeIn(n, shift=UP * 0.2), Write(t), Create(line), run_time=1.2)
        if sub:
            self.play(FadeIn(g[2]), run_time=0.5)
        self.wait(hold)
        self.play(FadeOut(g), FadeOut(line), run_time=0.7)

    def clear_all(self, run_time=0.8):
        if self.mobjects:
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=run_time)

    def tear_down(self):
        out = {"scene": type(self).__name__, "total": self.time, "segments": self._timeline}
        (TIMINGS / f"{type(self).__name__}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- 범용 헬퍼
def flow(path: VMobject, color=FG, width=8, time_width=0.5, run_time=1.2) -> Animation:
    """선 위로 신호가 흘러가는 효과."""
    return ShowPassingFlash(path.copy().set_stroke(color=color, width=width), time_width=time_width, run_time=run_time)


def cite(s: str, color=DIM) -> Text:
    """화면 우상단 작은 원문 위치 표시(예: '원문 §3.1 · 식 (4)')."""
    return KText(s, size=20, color=color).to_corner(UR, buff=0.35)


def title_tag(s: str, color=DIM) -> Text:
    """화면 좌상단 작은 챕터 표시."""
    return KText(s, size=24, color=color).to_corner(UL, buff=0.4)


def part(text_mob: Text, full: str, sub: str, nth: int = 0) -> VGroup:
    """Text 안 부분 문자열의 글리프 묶음(Text는 공백 글리프가 없어 인덱스 보정)."""
    idx = -1
    for _ in range(nth + 1):
        idx = full.find(sub, idx + 1)
        if idx < 0:
            raise ValueError(f"{sub!r} not in {full!r}")
    start = len(full[:idx].replace(" ", "").replace("\n", ""))
    n = len(sub.replace(" ", ""))
    return VGroup(*text_mob[start:start + n])


def chip(w: str, color=FG, size=28, fill=0.12, w_min=1.3, h=0.6) -> VGroup:
    """둥근 사각형 라벨 카드(단어·개념·토큰)."""
    t = KText(w, size=size, color=FG)
    r = RoundedRectangle(corner_radius=0.12, width=max(w_min, t.width + 0.4), height=h,
                         stroke_color=color, stroke_width=2.5).set_fill(color, fill)
    t.move_to(r)
    return VGroup(r, t)


def chip_row(words, color=DIM, size=26, buff=0.15) -> VGroup:
    return VGroup(*[chip(w, color, size=size, fill=0.05, w_min=1.0, h=0.55) for w in words]).arrange(RIGHT, buff=buff)


def heat_cells(values, cell=0.34, buff=0.05, vertical=False) -> VGroup:
    """값 벡터를 칸으로. 양수=파랑, 음수=빨강, 크기=불투명도."""
    g = VGroup()
    for v in values:
        sq = Square(side_length=cell, stroke_width=1, stroke_color=DIM)
        sq.set_fill(POS_COL if v >= 0 else NEG_COL, 0.12 + 0.85 * min(1.0, abs(v)))
        g.add(sq)
    g.arrange(DOWN if vertical else RIGHT, buff=buff)
    return g


def num_vector(values, color=FG, size=30, decimals=1) -> Matrix:
    """3b1b식 대괄호 열벡터."""
    m = DecimalMatrix([[v] for v in values], element_to_mobject_config={"num_decimal_places": decimals, "font_size": size},
                      v_buff=0.6, bracket_h_buff=0.15)
    m.get_entries().set_color(color)
    return m


def layer_nodes(n: int, color=FG, r=0.16, buff=0.22, fill=0.0) -> VGroup:
    """신경망 층 노드 열."""
    return VGroup(*[Circle(radius=r, stroke_color=color, stroke_width=2.5).set_fill(color, fill) for _ in range(n)]).arrange(DOWN, buff=buff)


def bar_chart(values: dict[str, float], color=BLUE, max_w=6.0, h=0.42, size=24, fmt="{:,.0f}") -> VGroup:
    """가로 막대 그래프(라벨, 막대, 값). 값은 표에서 옮긴 그대로 쓴다."""
    vmax = max(values.values()) or 1
    rows = VGroup()
    for k, v in values.items():
        lab = KText(k, size, color=FG)
        bar = Rectangle(width=max(0.03, max_w * v / vmax), height=h, stroke_width=0).set_fill(color, 0.9)
        val = KText(fmt.format(v), size - 4, color=DIM)
        rows.add(VGroup(lab, bar, val))
    for i, r in enumerate(rows):
        r[0].move_to([0, -i * (h + 0.35), 0], aligned_edge=RIGHT)
        r[1].move_to([0.25, -i * (h + 0.35), 0], aligned_edge=LEFT)
        r[2].next_to(r[1], RIGHT, buff=0.15)
    return rows


def load_json(name: str):
    """data/<name>.json (사전 계산한 데모 데이터)."""
    return json.loads((DATA / name).read_text())
