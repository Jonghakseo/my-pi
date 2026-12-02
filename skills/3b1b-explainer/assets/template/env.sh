# 렌더 환경: 프로젝트 전용 .venv + TinyTeX + macOS SDK. 사용: source env.sh
cd "$(dirname "${BASH_SOURCE[0]:-$0}")"
[ -d /Applications/Xcode.app ] && export SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
for d in "$HOME"/Library/TinyTeX/bin/*; do [ -d "$d" ] && export PATH="$d:$PATH"; done
[ -x .venv/bin/python ] || { echo "먼저 ./setup.sh 를 실행하세요"; return 1 2>/dev/null || exit 1; }
source .venv/bin/activate
