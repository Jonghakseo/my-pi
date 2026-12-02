#!/usr/bin/env python3
"""TLC 실행 도우미. 표준 라이브러리만 사용한다.

  tlc.py setup
      고정 버전 tla2tools.jar를 캐시에 받고 SHA-256을 검증한다. 이미 있으면 건너뛴다.

  tlc.py check SPEC.tla --inv A --inv B [--const K=V ...] [--matrix K=v1,v2 ...]
               [--trace] [--vars x,y] [--deadlock-check] [--workers N]
      불변식마다 따로 TLC를 돌린다(TLC는 첫 위반에서 멈추기 때문).
      --matrix를 주면 상수 조합마다 반복해 표로 요약한다.
      --trace는 위반 시 반례 상태열을 출력한다(--vars로 변수 필터).
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

VERSION = "1.7.4"
URL = f"https://github.com/tlaplus/tlaplus/releases/download/v{VERSION}/tla2tools.jar"
SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
CACHE = Path(os.environ.get("TLA_CACHE_DIR", Path.home() / ".cache" / "tla"))
JAR = CACHE / f"tla2tools-{VERSION}.jar"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_java() -> None:
    if shutil.which("java") is None:
        sys.exit("java가 없다. macOS: `brew install openjdk@17` 후 PATH에 추가한다 (Java 11+ 필요).")


def ensure_jar(quiet: bool = False) -> Path:
    ensure_java()
    if JAR.exists() and sha256(JAR) == SHA256:
        if not quiet:
            print(f"OK (cached) {JAR}")
        return JAR
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = JAR.with_suffix(".part")
    print(f"downloading {URL}", file=sys.stderr)
    urllib.request.urlretrieve(URL, tmp)
    actual = sha256(tmp)
    if actual != SHA256:
        tmp.unlink(missing_ok=True)
        sys.exit(f"체크섬 불일치: expected {SHA256}, got {actual}. 받은 파일을 버렸다.")
    tmp.replace(JAR)
    if not quiet:
        print(f"OK (installed) {JAR}")
    return JAR


def parse_kv(items: list[str]) -> list[tuple[str, str]]:
    out = []
    for item in items:
        if "=" not in item:
            sys.exit(f"K=V 형식이 아니다: {item}")
        k, v = item.split("=", 1)
        out.append((k.strip(), v.strip()))
    return out


def tla_value(v: str) -> str:
    """숫자·TRUE/FALSE·이미 따옴표/집합/모델값이면 그대로, 아니면 문자열로 감싼다."""
    if re.fullmatch(r"-?\d+|TRUE|FALSE", v) or v[:1] in "\"{<[":
        return v
    return f'"{v}"'


def run_one(jar: Path, spec: Path, consts: dict[str, str], inv: str, extra_inv: list[str],
            args, workdir: Path) -> tuple[str, str, str]:
    cfg = workdir / "MC.cfg"
    lines = ["CONSTANTS"] + [f"  {k} = {tla_value(v)}" for k, v in consts.items()]
    lines += [f"SPECIFICATION {args.spec_name}", "INVARIANTS"] + [f"  {i}" for i in extra_inv + [inv]]
    cfg.write_text("\n".join(lines) + "\n")
    # metadir 하위 폴더 이름이 초 단위 시각이라, 같은 초에 연달아 돌리면 충돌한다. 실행마다 새로 만든다.
    metadir = tempfile.mkdtemp(prefix="states-", dir=workdir)
    cmd = ["java", "-XX:+UseParallelGC", "-cp", str(jar), "tlc2.TLC", "-config", str(cfg),
           "-workers", str(args.workers), "-metadir", metadir]
    if not args.deadlock_check:
        cmd.append("-deadlock")  # 상한(MAX_*)으로 멈춘 상태를 교착으로 오판하지 않게 한다
    cmd.append(spec.name)
    proc = subprocess.run(cmd, cwd=spec.parent, capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    states = re.search(r"(\d+) distinct states found", out)
    states_s = states.group(1) if states else "?"
    if "No error has been found" in out:
        return "PASS", states_s, ""
    if re.search(rf"Invariant {re.escape(inv)} is violated", out):
        return "FAIL", states_s, out
    for extra in extra_inv:
        if re.search(rf"Invariant {re.escape(extra)} is violated", out):
            return f"FAIL({extra})", states_s, out
    if "Deadlock reached" in out:
        return "DEADLOCK", states_s, out
    return "ERROR", states_s, out


def print_trace(out: str, var_filter: set[str]) -> None:
    """TLC 반례를 출력한다.

    - 긴 값은 TLC가 다음 줄에 이어 쓴다. `/\\ var =` 다음의 들여쓴 줄을 같은 변수 값으로 묶는다.
    - 초기 상태 위반은 `State 1:` 머리줄 없이 `/\\ var = ...`로 바로 나온다.
    """
    current: str | None = None  # 이어 쓰는 줄을 붙일 변수(필터로 숨긴 변수면 None)
    for line in out.splitlines():
        if re.match(r"^State \d+:", line):
            label = re.sub(r" line \d+, col \d+ to line \d+, col \d+ of module \w+", "", line)
            print(f"    {label}")
            current = None
        elif re.search(r"is violated by the initial state", line):
            print("    State 1: <Initial predicate>")
            current = None
        elif m := re.match(r"^/\\ (\w+) = (.*)$", line):
            shown = not var_filter or m.group(1) in var_filter
            current = m.group(1) if shown else None
            if shown:
                print(f"        {m.group(1)} = {m.group(2)}")
        elif current and line.startswith(" ") and line.strip():
            print(f"        {' ' * (len(current) + 3)}{line.strip()}")
        else:
            current = None


def cmd_check(args) -> int:
    jar = ensure_jar(quiet=True)
    spec = Path(args.spec).resolve()
    if not spec.exists():
        sys.exit(f"명세가 없다: {spec}")
    module = re.search(r"^-{4,}\s*MODULE\s+(\w+)", spec.read_text(), re.M)
    if not module or module.group(1) != spec.stem:
        sys.exit(f"파일명({spec.stem})과 MODULE 이름({module.group(1) if module else '없음'})이 같아야 한다.")
    args.spec_name = args.spec_def
    base = dict(parse_kv(args.const))
    matrix = parse_kv(args.matrix)
    axes = [(k, v.split(",")) for k, v in matrix]
    combos = [dict(zip([k for k, _ in axes], vals)) for vals in itertools.product(*[v for _, v in axes])] or [{}]
    var_filter = set(filter(None, args.vars.split(","))) if args.vars else set()
    failed = False
    with tempfile.TemporaryDirectory(prefix="tlc-") as d:
        workdir = Path(d)
        header = [k for k, _ in axes] + ["invariant", "result", "distinct states"]
        print(" | ".join(header))
        for combo in combos:
            consts = {**base, **combo}
            for inv in args.inv:
                res, states, out = run_one(jar, spec, consts, inv, args.always_inv, args, workdir)
                print(" | ".join([combo[k] for k, _ in axes] + [inv, res, states]))
                if res != "PASS":
                    failed = True
                    if args.trace and out:
                        print_trace(out, var_filter)
                    if res in ("ERROR", "DEADLOCK") and not args.trace:
                        print("\n".join(out.splitlines()[-25:]))
    return 1 if failed else 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="tla2tools.jar 설치/검증")
    sub.add_parser("jar", help="jar 경로 출력 (설치 포함)")
    c = sub.add_parser("check", help="불변식별 모델 검사")
    c.add_argument("spec")
    c.add_argument("--inv", action="append", required=True, help="따로 검사할 불변식 (반복)")
    c.add_argument("--always-inv", action="append", default=[], help="모든 실행에 함께 넣을 불변식 (예: TypeOK)")
    c.add_argument("--const", action="append", default=[], help="고정 상수 K=V (반복)")
    c.add_argument("--matrix", action="append", default=[], help="조합할 상수 K=v1,v2 (반복)")
    c.add_argument("--spec-def", default="Spec", help="SPECIFICATION 이름 (기본 Spec)")
    c.add_argument("--trace", action="store_true", help="위반 시 반례 출력")
    c.add_argument("--vars", default="", help="반례에 보일 변수 (쉼표 구분)")
    c.add_argument("--deadlock-check", action="store_true", help="교착 검사 켜기 (기본 끔)")
    c.add_argument("--workers", default="auto")
    args = p.parse_args()
    if args.cmd == "setup":
        ensure_jar()
        return 0
    if args.cmd == "jar":
        print(ensure_jar(quiet=True))
        return 0
    return cmd_check(args)


if __name__ == "__main__":
    sys.exit(main())
