"""Count the CPU instructions that Forge and Clang need to turn the same program into an object.

usage: python3 count.py [CLANG]

Needs Linux on x86-64, foundationc, Clang with llvm-as beside it, and a C compiler. Writes counts.json.
Forge: from the checked program to the object, inside foundationc. It includes making the generic functions, which Clang gets ready made.
Clang: reads the same program as LLVM bitcode, which foundationc emit-llvm writes, and makes the object. What Clang needs for an empty
program is taken away.
Memory: the most that the whole process had, foundationc with its front end and Clang with its start-up.
Programs: what the programs built by Forge and by LLVM run themselves. Run bench.py first, which builds them.
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BUILT = HERE.parents[2] / ".work" / HERE.parent.name
PROGRAMS = sorted((HERE.parent / "forge").glob("*.fn"))
CLANG = pathlib.Path(shutil.which(sys.argv[1] if len(sys.argv) > 1 else "clang")).resolve()


def written(value):
    return json.dumps(value, indent=1) + "\n"


def lines(counter, *command, **more):
    done = subprocess.run([counter, *map(str, command)], env=dict(os.environ, **more), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if done.returncode:
        sys.exit(f"{command}: {done.stdout[-500:]}")
    return [line.split(" ", 1) for line in done.stdout.splitlines()]


with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
    work = pathlib.Path(folder)
    counter = work / "count"
    subprocess.run([os.environ.get("CC", "cc"), "-O2", HERE / "count.c", "-o", counter], check=True)
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})

    def clang(level, bitcode):
        count, end = lines(counter, CLANG, level, "-w", "-c", bitcode, "-o", work / "clang.o")[-1]
        return int(count), int(end.split()[1])

    def bitcode(name):
        subprocess.run([CLANG.parent / "llvm-as", work / f"{name}.ll", "-o", work / f"{name}.bc"], check=True)
        return work / f"{name}.bc"

    (work / "empty.ll").write_text("define i32 @main() {\n  ret i32 0\n}\n")
    empty = bitcode("empty")
    start = {level: clang(level, empty)[0] for level in ("-O0", "-O2")}
    counts, memory, programs = {}, {}, {}
    for program in PROGRAMS:
        name = program.stem
        found = lines(counter, "foundationc", "build", program, "--backend", "forge", "-o", work / name, FOUNDATION_BUILD_TIMINGS="1")
        seen = {text.removeprefix("foundationc: ").rsplit(" ", 2)[0]: int(n) for n, text in found[:-1]}
        subprocess.run(["foundationc", "emit-llvm", program, "-o", work / f"{name}.ll"], check=True)
        made = {level: clang(level, code) for code in [bitcode(name)] for level in start}
        counts[name] = {"forge": seen["emit"] - seen["load/check/lower"], **{"clang" + level: one[0] - start[level] for level, one in made.items()}}
        memory[name] = {"forge": int(found[-1][1].split()[1]), **{"clang" + level: one[1] for level, one in made.items()}}
        words = [BUILT / "data" / "statue.stl", "200", "1"] if name == "slicer" else []
        programs[name] = {key: int(lines(counter, BUILT / "out" / f"{key}-{name}", *words)[-1][0]) for key in ("forge", "llvm")}
        print(name, counts[name], memory[name], programs[name], flush=True)

version = lambda *command: subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()[0]
total = {key: sum(c[key] for c in counts.values()) for key in ("forge", "clang-O0", "clang-O2")}
(HERE / "counts.json").write_text(written({"versions": {"foundation": version("foundationc", "--version"), "clang": version(str(CLANG), "--version")}, "start-up of Clang, taken away": start, "instructions": counts, "together": total, "memory in KB": memory, "instructions of the programs": programs}))
print("together", total, f"Clang -O2 needs {total['clang-O2'] / total['forge']:.1f} times Forge")
