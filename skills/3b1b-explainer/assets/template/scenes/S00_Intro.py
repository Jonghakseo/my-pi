import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import *


class S00_Intro(NScene):
    """예시 씬: 말에 맞춰 하나씩 등장 → Transform으로 의미 연결 → 화면 비우고 종료."""

    def construct(self):
        q = KText("핵심 질문", 54, weight=BOLD).shift(UP * 0.8)
        a, b = chip("입력", BLUE), chip("출력", GREEN)
        row = VGroup(a, Arrow(LEFT, RIGHT, color=DIM), b).arrange(RIGHT, buff=0.4).shift(DOWN * 0.8)

        with self.say("s0_1"):
            self.play(Write(q), run_time=1.0)
            self.wait_to("핵심 질문")
            self.play(FadeIn(row, shift=UP * 0.2), run_time=0.8)

        year = KText("2024", 84, color=KEY_COL, weight=BOLD)
        with self.say("s0_2"):
            self.play(FadeOut(row), ReplacementTransform(q, year), run_time=0.9)
            self.wait_to("무엇을 바꿨는지")
            self.play(Indicate(year, color=KEY_COL), run_time=0.8)
        self.clear_all()
