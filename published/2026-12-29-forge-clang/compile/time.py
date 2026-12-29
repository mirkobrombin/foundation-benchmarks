"""Measure how long foundationc needs to build the programs, with Forge and with LLVM.

usage: python3 time.py

From the source to the program that runs, five times each, one core. Writes times.json.
"""
import json, os, pathlib, statistics, subprocess, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
if hasattr(os, "sched_setaffinity"):
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
times = {program.stem: {"forge": [], "llvm": []} for program in sorted((HERE.parent / "forge").glob("*.fn"))}
with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
    for turn in range(6):
        for name, ms in times.items():
            for backend in sorted(ms, reverse=turn % 2 == 1):
                start = time.perf_counter()
                subprocess.run(["foundationc", "build", HERE.parent / "forge" / f"{name}.fn", "--backend", backend, "-o", f"{folder}/{name}"], check=True, stderr=subprocess.DEVNULL)
                if turn:
                    ms[backend].append(round((time.perf_counter() - start) * 1000, 2))
(HERE / "times.json").write_text(json.dumps(times, indent=1) + "\n")
total = {backend: sum(statistics.median(ms[backend]) for ms in times.values()) for backend in ("forge", "llvm")}
print(f"all {len(times)} programs: Forge {total['forge']:.0f} ms, LLVM {total['llvm']:.0f} ms, {total['llvm'] / total['forge']:.1f} times")
for name, ms in times.items():
    print(name, *(f"{backend} {statistics.median(v):.1f}" for backend, v in ms.items()))
