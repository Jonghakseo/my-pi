"""ElevenLabs Eleven v4로 구간별 나레이션 + 글자별 타임스탬프 생성.

API 키는 환경변수 ELEVENLABS_API_KEY에서만 읽는다(파일·코드에 쓰지 않는다).
v4는 Text to Dialogue API(/v1/text-to-dialogue/with-timestamps)로 제공된다.

usage:
  python tts.py --estimate                 # API 호출 없이 생성할 글자 수(≈크레딧) 계산
  python tts.py --find-voice "Cha Woo"     # 내 계정 목소리 검색(무료 GET)
  python tts.py --credits                  # 남은 크레딧 조회(무료 GET)
  python tts.py --sample s1_1 [s1_3 ...]   # 시험 생성 -> audio_test/ + compare.html (크레딧 사용)
  python tts.py [sid ...]                  # 전체(또는 지정 구간) 생성. 텍스트·목소리·모델이 같은 구간은 건너뜀
"""
import argparse, base64, hashlib, json, os, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import script
from script import segments

ROOT = Path(__file__).parent
OUT = ROOT / "audio"
API = "https://api.elevenlabs.io"


def key() -> str:
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not k:
        sys.exit("ELEVENLABS_API_KEY 환경변수가 없습니다. 셸 secrets 파일(권한 600)에 export 하고 새 셸에서 다시 실행하세요.")
    return k


def get(path):
    req = urllib.request.Request(API + path, headers={"xi-api-key": key()})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def synth(text: str) -> dict:
    body = {"inputs": [{"text": text, "voice_id": script.VOICE_ID}], "model_id": script.MODEL, "seed": script.SEED}
    req = urllib.request.Request(API + "/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_128",
                                 data=json.dumps(body).encode(),
                                 headers={"xi-api-key": key(), "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(4 * (attempt + 1))
                continue
            raise SystemExit(f"HTTP {e.code}: {msg}")


def probe(p) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode())


def text_hash(tts: str) -> str:
    return hashlib.sha1((script.VOICE_ID + script.MODEL + tts).encode()).hexdigest()[:12]


def pending(only):
    out = []
    for scene, sid, text, tts in segments():
        if only and sid not in only:
            continue
        p = OUT / f"{sid}.json"
        if p.exists() and json.loads(p.read_text()).get("hash") == text_hash(tts):
            continue
        out.append((scene, sid, text, tts))
    return out


def save(dst: Path, scene, sid, text, tts, d):
    mp3 = dst / f"{sid}.mp3"
    mp3.write_bytes(base64.b64decode(d["audio_base64"]))
    al = d["alignment"]
    if "".join(al["characters"]) != tts:
        raise SystemExit(f"{sid}: alignment 문자열이 tts와 다릅니다. wait_to 동기화가 깨지므로 중단합니다.")
    meta = {"sid": sid, "scene": scene, "hash": text_hash(tts), "voice": script.VOICE_ID, "model": script.MODEL,
            "text": text, "tts": tts, "duration": probe(mp3), "chars": al["characters"],
            "starts": al["character_start_times_seconds"], "ends": al["character_end_times_seconds"]}
    (dst / f"{sid}.json").write_text(json.dumps(meta, ensure_ascii=False))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sids", nargs="*")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--find-voice")
    ap.add_argument("--credits", action="store_true")
    ap.add_argument("--sample", action="store_true", help="sids를 audio_test/에 시험 생성하고 비교 페이지를 만든다")
    a = ap.parse_args()

    if a.estimate:
        todo = pending(set(a.sids))
        n = sum(len(t) for *_, t in todo)
        print(f"생성 대상 {len(todo)}개 구간 · {n}자 ≈ 크레딧 {n} (v4 정가 1자=1크레딧 기준, 재생성 여유는 별도)")
        return
    if a.find_voice:
        q = urllib.parse.urlencode({"search": a.find_voice, "page_size": 20})
        for v in get(f"/v2/voices?{q}").get("voices", []):
            print(v["voice_id"], "|", v["name"], "|", v.get("category"), "|", (v.get("labels") or {}).get("language", ""))
        return
    if a.credits:
        s = get("/v1/user/subscription")
        print(f"tier={s.get('tier')} used={s.get('character_count')} limit={s.get('character_limit')} "
              f"left={s.get('character_limit', 0) - s.get('character_count', 0)}")
        return
    if not script.VOICE_ID:
        sys.exit("script.py의 VOICE_ID가 비었습니다. --find-voice로 찾아 넣으세요.")

    if a.sample:
        dst = ROOT / "audio_test"
        dst.mkdir(exist_ok=True)
        rows = []
        for scene, sid, text, tts in segments():
            if sid in a.sids:
                m = save(dst, scene, sid, text, tts, synth(tts))
                print(f"sample {sid} {m['duration']:.2f}s {len(tts)}자")
                cur = f"<audio controls src='../audio/{sid}.mp3'></audio>" if (OUT / f"{sid}.mp3").exists() else "-"
                rows.append(f"<tr><td>{sid}</td><td>{cur}</td><td><audio controls src='{sid}.mp3'></audio></td><td>{tts}</td></tr>")
        (dst / "compare.html").write_text(
            "<!doctype html><meta charset=utf-8><title>TTS 시험</title><style>body{font-family:Pretendard,sans-serif;background:#0B0E14;"
            "color:#ECEFF4;padding:20px}td{padding:8px;border-bottom:1px solid #2A3345}</style>"
            f"<h2>{script.VOICE_NAME} · {script.MODEL}</h2><table><tr><th>구간</th><th>현재 audio/</th><th>시험</th><th>텍스트</th></tr>"
            + "".join(rows) + "</table>", encoding="utf-8")
        print("비교 페이지:", dst / "compare.html")
        return

    OUT.mkdir(exist_ok=True)
    todo = pending(set(a.sids))
    print(f"생성 {len(todo)}개 구간 · {sum(len(t) for *_, t in todo)}자")

    def job(item):
        scene, sid, text, tts = item
        m = save(OUT, scene, sid, text, tts, synth(tts))
        print(f"{sid:7s} {m['duration']:6.2f}s {len(tts)}자", flush=True)

    with ThreadPoolExecutor(2) as ex:  # Starter 플랜 동시 요청 한도
        list(ex.map(job, todo))
    print("done")


if __name__ == "__main__":
    main()
