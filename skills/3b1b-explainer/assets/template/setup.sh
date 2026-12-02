#!/usr/bin/env bash
# 렌더 환경 준비: 프로젝트 전용 .venv(Manim CE 0.21) + 의존 도구 확인. 한 번만 실행한다.
set -euo pipefail
cd "$(dirname "$0")"

need() { command -v "$1" >/dev/null 2>&1 || { echo "필요: $1 ($2)"; exit 1; }; }
need ffmpeg "brew install ffmpeg"
need ffprobe "brew install ffmpeg"
need uv "brew install uv"

PY="${PYTHON:-$(command -v python3.12 || ls /opt/homebrew/opt/python@3.12/bin/python3.12 2>/dev/null || true)}"
[ -n "$PY" ] || { echo "필요: Python 3.12 (brew install python@3.12)"; exit 1; }

if [ ! -x .venv/bin/python ]; then
  uv venv -q --python "$PY" .venv
  uv pip install -q --python .venv/bin/python "manim==0.21.0" pydub
fi

TEX="$(ls -d "$HOME"/Library/TinyTeX/bin/* 2>/dev/null | head -1 || true)"
if ! command -v latex >/dev/null 2>&1 && [ -z "$TEX" ]; then
  echo "경고: LaTeX가 없습니다. MathTex를 쓰려면 TinyTeX 또는 MacTeX를 설치하세요."
fi
fc-list 2>/dev/null | grep -qi pretendard || ls ~/Library/Fonts /Library/Fonts 2>/dev/null | grep -qi pretendard \
  || echo "경고: Pretendard 폰트가 없습니다(한글 텍스트용). 설치하거나 common.py의 FONT를 바꾸세요."
.venv/bin/python -c "import manim; print('manim', manim.__version__, 'ok')"
