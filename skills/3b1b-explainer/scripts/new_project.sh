#!/usr/bin/env bash
# 새 설명 영상 프로젝트를 템플릿에서 만든다. usage: new_project.sh <대상 폴더>
set -euo pipefail
[ $# -eq 1 ] || { echo "usage: $0 <대상 폴더>"; exit 1; }
DEST="$1"
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if [ -e "$DEST" ] && [ -n "$(ls -A "$DEST" 2>/dev/null)" ]; then
  echo "대상 폴더가 비어 있지 않습니다: $DEST"; exit 1
fi
mkdir -p "$DEST"
cp -R "$SKILL_DIR/assets/template/." "$DEST/"
chmod +x "$DEST/setup.sh"
find "$DEST" -name .keep -delete
sed -i '' "s#<PROJECT_DIR>#$(cd "$DEST" && pwd)#g" "$DEST/WORKER_BRIEF.md" 2>/dev/null || sed -i "s#<PROJECT_DIR>#$(cd "$DEST" && pwd)#g" "$DEST/WORKER_BRIEF.md"
echo "생성: $(cd "$DEST" && pwd)"
echo "다음: cd \"$DEST\" && ./setup.sh"
