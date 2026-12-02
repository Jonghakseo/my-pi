"""렌더 결과 검수: 구간 넘침 + 구간별 프레임 시트.

usage: python check.py [quality_dir] [--sheets]
  - timings/*.json에서 애니메이션이 나레이션 구간보다 길어진 곳(넘침)을 보고한다.
    넘침 = actual_end - (start + duration) - GAP. 0.15초를 넘으면 자막·음성과 어긋나므로 고친다.
  - --sheets: 씬마다 각 구간 끝 직전(-0.2초) 프레임을 모은 시트를 /tmp/<scene>_sheet.png로 만든다.
    시트 이미지를 직접 열어 겹침·잘림·빈 화면·자막 영역(y < -3.0) 침범을 확인한다.
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent
GAP, LIMIT = 0.55, 0.15
q = next((a for a in sys.argv[1:] if not a.startswith("--")), "480p15")
sheets = "--sheets" in sys.argv

bad, total = [], 0.0
for p in sorted((ROOT / "timings").glob("S*.json")):
    d = json.loads(p.read_text())
    total += d["total"]
    est = any(s.get("estimated") for s in d["segments"])
    over = [(s["sid"], round(s["actual_end"] - (s["start"] + s["duration"]) - GAP, 2)) for s in d["segments"]]
    worst = max((o for _, o in over), default=0)
    flag = [o for o in over if o[1] > LIMIT]
    bad += flag
    print(f"{d['scene']:18s} {d['total']:6.1f}s {'추정' if est else '음성'}  최대넘침 {worst:+.2f}s {'OVER ' + str(flag) if flag else ''}")
    if sheets:
        mp4 = ROOT / "media" / "videos" / d["scene"] / q / f"{d['scene']}.mp4"
        if mp4.exists():
            ts = [str(round(max(0, s["start"] + s["duration"] - 0.2), 2)) for s in d["segments"]]
            out = f"/tmp/{d['scene']}_sheet.png"
            subprocess.run([sys.executable, str(ROOT / "sheet.py"), str(mp4), out, *ts], check=True)
            print("   sheet:", out)
print(f"총 {total / 60:.1f}분 · 넘침 {len(bad)}곳")
sys.exit(1 if bad else 0)
