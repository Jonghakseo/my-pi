"""씬 영상 이어 붙이기 + (있으면) 내레이션 배치 + SRT/VTT 자막 + 최종 mp4 + 플레이어 데이터.

usage: python assemble.py [quality_dir]   # 기본 1080p60, 미리보기는 480p15

나레이션 음성(audio/<sid>.mp3 + .json)이 없으면 무음 트랙을 넣고, 자막 타이밍은 대본 글자 수 추정값을 쓴다.
나중에 tts.py로 음성을 만든 뒤 씬을 다시 렌더하고 이 스크립트를 다시 돌리면 실제 음성 정렬로 바뀐다.

산출물(out/), 파일명은 script.OUT_NAME:
  <OUT_NAME>.mp4            영상 + 오디오 + 자막 트랙(mov_text, 플레이어에서 켜고 끔)
  <OUT_NAME>_자막합성.mp4    자막을 화면에 합성한 버전
  <OUT_NAME>.srt / .vtt     자막 파일
  player-data.js             HTML 플레이어용 챕터·자막 데이터
  narration_script.md        녹음용 대본(구간 id, 시작 시각, 자막/발음 텍스트)
"""
import json, re, subprocess, sys
from pathlib import Path

from common import seg
import script
from script import CHAPTERS, SCRIPT

ROOT = Path(__file__).parent
Q = sys.argv[1] if len(sys.argv) > 1 else "1080p60"
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
SCENES = [s for s, _ in SCRIPT]
NAME = script.OUT_NAME


def probe(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode())


def ts(t, sep=","):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600_000); m, ms = divmod(ms, 60_000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


SPLIT = re.compile(r"(?<=[.?!])\s+")


def chunks(disp, tts, starts, ends, base):
    """구간을 문장 단위 자막으로. tts 문장 경계의 (실제 또는 추정) 시각을 쓴다."""
    d_sent, t_sent = SPLIT.split(disp.strip()), SPLIT.split(tts.strip())
    if len(d_sent) != len(t_sent):
        return [(base + starts[0], base + ends[-1], disp)]
    out, pos = [], 0
    for d, t in zip(d_sent, t_sent):
        i = tts.find(t, pos); j = i + len(t) - 1; pos = j + 1
        if len(d) > 46 and d.count(", ") == t.count(", ") and d.count(", ") >= 1:
            dp, tp = d.split(", "), t.split(", ")
            k = min(range(1, len(dp)), key=lambda k: abs(len(", ".join(dp[:k])) - len(d) / 2))
            d1, d2 = ", ".join(dp[:k]) + ",", ", ".join(dp[k:])
            t1 = ", ".join(tp[:k]) + ","
            m = i + len(t1) - 1
            out.append((base + starts[i], base + ends[m], d1))
            out.append((base + starts[min(m + 2, j)], base + ends[j], d2))
        else:
            out.append((base + starts[i], base + ends[j], d))
    return out


def wrap(s, n=34):
    if len(s) <= n:
        return s
    sp = [m.start() for m in re.finditer(" ", s)]
    if not sp:
        return s
    k = min(sp, key=lambda p: abs(p - len(s) / 2))
    return s[:k] + "\n" + s[k + 1:]


videos, offset, subs, placements, chapters, script_rows = [], 0.0, [], [], [], []
estimated = False
for sc in SCENES:
    mp4 = ROOT / "media" / "videos" / sc / Q / f"{sc}.mp4"
    tm = json.loads((ROOT / "timings" / f"{sc}.json").read_text())
    dur = probe(mp4)
    num, title = CHAPTERS[sc]
    chapters.append({"scene": sc, "num": num, "title": title, "start": round(offset, 3), "end": round(offset + dur, 3)})
    for sg in tm["segments"]:
        meta = seg(sg["sid"])
        estimated |= meta["estimated"]
        t0 = offset + sg["start"]
        if not meta["estimated"]:
            placements.append((t0, ROOT / "audio" / f"{sg['sid']}.mp3"))
        subs += chunks(meta["text"], meta["tts"], meta["starts"], meta["ends"], t0)
        script_rows.append((sg["sid"], t0, meta["duration"], meta["text"], meta["tts"]))
    videos.append(mp4)
    print(f"{sc:14s} offset={offset:7.2f}  dur={dur:6.2f}")
    offset += dur
total = offset

# 오디오: 내레이션이 있으면 배치, 없으면 무음
wav = OUT / "voice.wav"
if placements:
    from pydub import AudioSegment
    track = AudioSegment.silent(duration=int(total * 1000) + 500, frame_rate=44100)
    for t0, mp3 in placements:
        track = track.overlay(AudioSegment.from_mp3(mp3), position=int(t0 * 1000))
    track.export(wav, format="wav")
else:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{total + 0.5:.3f}", str(wav)], check=True)

lst = OUT / "concat.txt"
lst.write_text("".join(f"file '{v}'\n" for v in videos))
video = OUT / f"video_{Q}.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)], check=True)

subs = [(a, max(b, a + 0.8), t) for a, b, t in subs]
# 다음 자막과 겹치지 않게 끝을 자른다
subs = [(a, min(b, subs[i + 1][0] - 0.05) if i + 1 < len(subs) else b, t) for i, (a, b, t) in enumerate(subs)]
srt = OUT / f"{NAME}.srt"
srt.write_text("\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{wrap(t)}\n" for i, (a, b, t) in enumerate(subs, 1)), encoding="utf-8")
vtt = OUT / f"{NAME}.vtt"
vtt.write_text("WEBVTT\n\n" + "\n".join(f"{i}\n{ts(a, '.')} --> {ts(b, '.')}\n{wrap(t)}\n" for i, (a, b, t) in enumerate(subs, 1)), encoding="utf-8")

suffix = "" if Q == "1080p60" else f"_{Q}"
final = OUT / f"{NAME}{suffix}.mp4"
audio_filter = ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"] if placements else []
subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(wav), "-i", str(srt),
    "-map", "0:v", "-map", "1:a", "-map", "2:s",
    "-c:v", "copy", *audio_filter, "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
    "-c:s", "mov_text", "-metadata:s:s:0", "language=kor", "-disposition:s:0", "default",
    "-metadata", f"title={script.TITLE}", "-t", f"{total:.3f}", "-movflags", "+faststart", str(final)], check=True)

# 자막 합성본: 하단 자막 영역(y < -3.0)에 맞춘 스타일
burn = OUT / f"{NAME}_자막합성{suffix}.mp4"
style = f"FontName=Pretendard,FontSize=13,PrimaryColour=&H00F4EFEC,OutlineColour=&H90000000,BackColour=&H90000000,BorderStyle=4,Outline=1,Shadow=0,MarginV=8,Alignment=2"
srt_esc = str(srt).replace(":", r"\:").replace("'", r"\'")
subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-i", str(final),
    "-vf", f"subtitles='{srt_esc}':force_style='{style}'",
    "-map", "0:v", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
    "-c:a", "copy", "-movflags", "+faststart", str(burn)], check=True)

# 플레이어 데이터(파일로 열어도 동작하도록 JS로 내보냄)
pdata = {"title": script.TITLE, "subtitle": script.SUBTITLE, "sources": script.SOURCES,
         "video": final.name, "total": round(total, 3), "estimated": estimated, "chapters": chapters,
         "cues": [{"start": round(a, 3), "end": round(b, 3), "text": t} for a, b, t in subs]}
(OUT / "player-data.js").write_text("window.EXPLAINER_DATA = " + json.dumps(pdata, ensure_ascii=False, indent=0) + ";\n", encoding="utf-8")

# 녹음용 대본
lines = [f"# {script.TITLE} 녹음 대본", "",
         f"총 길이 {total / 60:.1f}분 · 구간 {len(script_rows)}개 · 타이밍 {'대본 글자 수 추정' if estimated else '실제 음성 정렬'}", "",
         "TTS로 만들 때는 '발음' 줄을 읽힌다. 음성을 넣은 뒤 씬을 다시 렌더하면 연출이 음성 길이에 맞춰진다.", ""]
cur = None
for sid, t0, d, text, tts in script_rows:
    sc = next(s for s, segs in SCRIPT if any(x[0] == sid for x in segs))
    if sc != cur:
        cur = sc
        num, title = CHAPTERS[sc]
        lines += [f"## {num:02d}. {title} ({sc})", ""]
    lines += [f"**{sid}** `{ts(t0)[:-4]}` · {d:.1f}초", "", f"- 자막: {text}"]
    if tts != text:
        lines.append(f"- 발음: {tts}")
    lines.append("")
(ROOT / "narration_script.md").write_text("\n".join(lines), encoding="utf-8")

print(f"total {total / 60:.2f} min, subs {len(subs)}, estimated={estimated} -> {final}, {burn}")

# 중간 산출물 정리
for f in (wav, lst, video):
    f.unlink(missing_ok=True)
