# -*- coding: utf-8 -*-
"""설명 영상 대본(자막 = 나레이션 원고)과 프로젝트 설정.

SCRIPT의 각 구간: (id, 자막 텍스트, TTS용 텍스트 또는 None)
- TTS용 텍스트는 숫자·연도·기호를 소리 나는 대로 적은 버전이다(예: "2013년" -> "이천십삼 년").
  Eleven v4는 한국어 문장 속 영어 단어를 자연스럽게 읽으므로 영어 단어는 그대로 둔다.
- None이면 자막 텍스트를 그대로 읽는다.
- 구간 id 규칙: s<씬번호>_<순번>. 씬 클래스 이름은 SCRIPT의 첫 원소와 같아야 한다.
"""

# ---------------------------------------------------------------- 프로젝트 설정
TITLE = "제목"                      # 영상·플레이어 제목
SUBTITLE = "부제 · 출처 한 줄"        # 플레이어 헤더 보조 문구
OUT_NAME = "설명영상"                # out/<OUT_NAME>.mp4 등 산출물 파일명
SOURCES = [                         # 플레이어 하단 출처 (텍스트, URL 또는 None)
    ("원문 제목", "https://example.org"),
]

# ElevenLabs (키는 환경변수 ELEVENLABS_API_KEY에서만 읽는다)
VOICE_ID = ""                       # python tts.py --find-voice "이름" 으로 찾는다
VOICE_NAME = ""
MODEL = "eleven_v4"
SEED = 7

# ---------------------------------------------------------------- 대본
SCRIPT = [
    ("S00_Intro", [
        ("s0_1", "첫 문장입니다. 핵심 질문을 던집니다.", None),
        ("s0_2", "2024년에 나온 이 자료가 무엇을 바꿨는지 따라가 보겠습니다.",
         "이천이십사 년에 나온 이 자료가 무엇을 바꿨는지 따라가 보겠습니다."),
    ]),
]

CHAPTERS = {  # 씬 -> (챕터 번호, 제목). 0번 씬은 챕터 카드 없이 시작한다
    "S00_Intro": (0, "도입"),
}


def segments():
    for scene, segs in SCRIPT:
        for sid, text, tts in segs:
            yield scene, sid, text, (tts or text)


if __name__ == "__main__":
    RATE = 6.9  # Eleven v4 한국어 실측 초당 글자 수(공백·문장부호 포함)
    total = 0
    for scene, segs in SCRIPT:
        t = sum(len(tt or tx) for _, tx, tt in segs)
        total += t
        print(f"{scene:16s} segs={len(segs):2d} tts={t:5d}  ≈{t / RATE:6.1f}s")
    print(f"TOTAL tts {total} chars ≈ speech {total / RATE / 60:.1f} min · TTS 크레딧 ≈ {total}")
