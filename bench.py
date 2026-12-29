#!/usr/bin/env python3
"""Check, build and measure the benchmarks of this repository. Needs Python 3.11 and Linux, nothing else.

  bench.py check [DIR...]     read bench.json and the results, without running anything
  bench.py tools DIR          download the compilers that DIR names into .tools
  bench.py run DIR [-o FILE]  build every program, compare the output, measure, write the results
  bench.py compare DIR FILE   compare new results with the ones of the author
  bench.py index              write the tables and the charts into the README files
"""
import argparse, datetime, hashlib, json, os, pathlib, platform, random, re, shutil, statistics, subprocess, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
WORK = ROOT / ".work"
TOOLS = ROOT / ".tools"
GROUPS = ("published", "community")
NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*")
CI = ("run", "build", "none")
COMMIT = re.compile("[0-9a-f]{40}")
REPOSITORY = re.compile(r"https://[A-Za-z0-9.-]+(/[A-Za-z0-9_~+][A-Za-z0-9._~+-]*)+")


def benchmarks():
    return [d for g in GROUPS for d in sorted((ROOT / g).glob("*/"), reverse=True) if d.is_dir()]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(directory):
    """Return the problems of one benchmark."""
    wrong = []
    need = lambda ok, text: ok or wrong.append(text)
    try:
        b = load(directory / "bench.json")
    except (OSError, ValueError) as error:
        return [f"bench.json: {error}"]
    known = {"title", "about", "author", "clock", "threads", "rounds", "cases", "data", "languages", "ci", "reason", "note", "image"}
    need(not set(b) - known, f"unknown fields: {sorted(set(b) - known)}")
    for field in ("title", "about", "author"):
        need(isinstance(b.get(field), str) and b[field].strip(), f"{field} is missing")
    if directory.name != "template":
        need(NAME.fullmatch(directory.name), "the folder must be named YYYY-MM-DD-short-name")
    need(b.get("clock", "process") in ("process", "program"), "clock must be process or program")
    need(isinstance(b.get("threads", 1), int) and b.get("threads", 1) > 0, "threads must be a positive number")
    need(isinstance(b.get("rounds", 9), int) and b.get("rounds", 9) >= 5, "rounds must be 5 or more")
    need(b.get("cases") and all({"name", "args"} <= set(c) <= {"name", "args", "note"} for c in b["cases"]), "every case needs a name and args")
    need(b.get("ci", "run") in CI, f"ci must be one of {', '.join(CI)}")
    need(b.get("ci", "run") == "run" or len(b.get("reason", "")) >= 20, "say in reason why CI cannot run this")
    languages = b.get("languages") or {}
    need(len(languages) >= 2, "a comparison needs two languages or more")
    for key, x in languages.items():
        missing = {"name", "version", "build", "run", "source"} - set(x)
        need(not missing, f"{key}: missing {sorted(missing)}")
        need(re.fullmatch("#[0-9a-fA-F]{6}", x.get("color", "#000000")), f"{key}: color must look like #5b8def")
        need(re.fullmatch("[0-9a-f]{40}", x.get("commit", "0" * 40)), f"{key}: commit must be the 40 digits of a Git commit")
        here = (directory / key).is_dir() and any((directory / key).iterdir())
        if "code" in x:
            wrong.extend(f"{key}: {text}" for text in linked(x["code"]))
            need(not here, f"{key}: the code is either in this folder or in the repository that code names, not in both")
        else:
            need(here, f"{key}: the folder with the code is missing, and code does not name a repository")
    if "image" in b:
        image = b["image"]
        need(isinstance(image, dict) and set(image) == {"file", "credit"}, "image needs a file and a credit")
        need(isinstance(image, dict) and re.fullmatch(r"[\w.-]+\.(png|jpg|webp|svg)", str(image.get("file"))) and (directory / image["file"]).is_file(), "the image must be a PNG, JPEG, WebP or SVG in this folder")
    for x in b.get("data", []):
        need({"file", "url", "sha256", "source"} <= set(x), "data needs file, url, sha256 and source")
        need(str(x.get("url", "")).startswith("https://"), "data must come from an https address")
        need(pathlib.PurePath(str(x.get("file", "/"))).name == x.get("file"), "data file must be a plain name")
    try:
        results(b, load(directory / "results" / "author.json"))
    except FileNotFoundError:
        need(directory.name == "template", "results/author.json is missing: write it with bench.py run")
    except (KeyError, TypeError, ValueError) as error:
        wrong.append(f"results/author.json: {error!r}")
    for file in (directory / "results").glob("*.json"):
        try:
            results(b, load(file))
        except (KeyError, TypeError, ValueError) as error:
            need(file.name == "author.json", f"results/{file.name}: {error!r}")
    return wrong


def linked(code):
    """Return the problems of a link to code in another repository."""
    if not isinstance(code, dict) or not {"git", "commit"} <= set(code) <= {"git", "commit", "path"} or not all(isinstance(v, str) for v in code.values()):
        return ["code needs git and commit, and can have a path"]
    wrong = []
    if not REPOSITORY.fullmatch(code["git"]):
        wrong.append("code.git must be the https address of a public repository")
    if not COMMIT.fullmatch(code["commit"]):
        wrong.append("code.commit must be the 40 digits of a commit: a branch or a tag can move")
    path = pathlib.PurePosixPath(code.get("path", "."))
    if path.is_absolute() or ".." in path.parts or ".git" in path.parts:
        wrong.append("code.path must be a folder inside the repository")
    return wrong


def links(b):
    """The code of every language that lives in another repository."""
    return {key: x["code"] for key, x in b["languages"].items() if "code" in x}


def results(b, r):
    """Fail when a results file does not belong to this benchmark."""
    if set(r["cases"]) != {c["name"] for c in b["cases"]}:
        raise ValueError("the cases differ from bench.json")
    for name, case in r["cases"].items():
        if set(case["ms"]) != set(b["languages"]):
            raise ValueError(f"{name}: the languages differ from bench.json")
        if min(map(len, case["ms"].values())) < 5:
            raise ValueError(f"{name}: fewer than 5 runs")
        if not re.fullmatch("[0-9a-f]{64}", case["output"]):
            raise ValueError(f"{name}: output must be a SHA-256")
    if r.get("code", {}) != links(b):
        raise ValueError("the linked commits differ from bench.json: run the benchmark again")
    for field in ("cpu", "system", "date", "versions"):
        if not r["machine" if field in ("cpu", "system") else field]:
            raise ValueError(f"{field} is empty")


def tool(key, x):
    """The folder of a compiler. One built from source has the start of its commit in the name."""
    return TOOLS / "-".join([key, x["version"]] + ([x["commit"][:8]] if "commit" in x else []))


def tool_environment(b):
    env = dict(os.environ)
    for key, x in b["languages"].items():
        file = tool(key, x) / "env"
        if file.exists():
            for line in file.read_text().splitlines():
                k, v = line.split("=", 1)
                env[k] = v + os.pathsep + env["PATH"] if k == "PATH" else v
    return env


def install(directory):
    b = load(directory / "bench.json")
    for key, x in b["languages"].items():
        script, target = ROOT / "tools" / f"{key}.sh", tool(key, x)
        if (target / "env").exists():
            continue
        if not script.exists():
            if "commit" in x:
                sys.exit(f"{key}: a commit needs tools/{key}.sh to build it")
            print(f"{key}: no tools/{key}.sh, the compiler on this computer is used")
            continue
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run(["bash", str(script), x["version"], str(target), *([x["commit"]] if "commit" in x else [])], check=True)


def data(b, folder):
    for x in b.get("data", []):
        file = folder / x["file"]
        if not file.exists():
            print("download", x["url"], flush=True)
            urllib.request.urlretrieve(x["url"], file)
        with open(file, "rb") as f:
            found = hashlib.file_digest(f, "sha256").hexdigest()
        if found != x["sha256"]:
            file.unlink()
            sys.exit(f"{x['file']}: SHA-256 is {found}, expected {x['sha256']}")


def machine():
    cpu = platform.processor()
    try:
        cpu = re.search(r"model name\s*:\s*(.+)", open("/proc/cpuinfo").read())[1]
    except (OSError, TypeError):
        pass
    return {"cpu": cpu, "cores": os.cpu_count(), "system": f"{platform.system()} {platform.machine()}"}


def sources(directory, b):
    """The folder with the code of every language. Linked code is downloaded at its exact commit."""
    folders = {}
    for key, x in b["languages"].items():
        if "code" not in x:
            folders[key] = directory / key
            continue
        wrong = linked(x["code"])
        if wrong:
            sys.exit(f"{key}: {wrong[0]}")
        address, commit = x["code"]["git"], x["code"]["commit"]
        folder = WORK / directory.name / "code" / key
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        print("download", address, commit, flush=True)

        def git(*words, **options):
            return subprocess.run(["git", "-C", str(folder), *words], env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), stdin=subprocess.DEVNULL, **options)

        git("init", "-q", check=True)
        # Some servers only give branches and tags, so the second try looks for the commit in all of them.
        if git("fetch", "-q", "--depth", "1", address, commit, stderr=subprocess.DEVNULL).returncode:
            if git("fetch", "-q", address, "+refs/heads/*:refs/remotes/all/*", "+refs/tags/*:refs/tags/*").returncode:
                sys.exit(f"{key}: cannot download {address}")
        if git("checkout", "-q", "--detach", commit).returncode:
            sys.exit(f"{key}: {address} has no commit {commit}")
        found = (folder / x["code"].get("path", ".")).resolve()
        if not found.is_dir() or not found.is_relative_to(folder.resolve()):
            sys.exit(f"{key}: {address} has no folder {x['code']['path']} at that commit")
        folders[key] = found
    return folders


def build(directory, b, env):
    out, stock = WORK / directory.name / "out", WORK / directory.name / "data"
    out.mkdir(parents=True, exist_ok=True)
    stock.mkdir(parents=True, exist_ok=True)
    data(b, stock)
    places = {"{out}": str(out), "{data}": str(stock)}

    def fill(words):
        for a, z in places.items():
            words = [w.replace(a, z) for w in words]
        return words

    versions, folders = {}, sources(directory, b)
    for key, x in b["languages"].items():
        for command in x["build"]:
            print(key, " ".join(command), flush=True)
            subprocess.run(fill(command), cwd=folders[key], env=env, check=True, stdin=subprocess.DEVNULL)
        shown = x["version"]
        if "show" in x:
            shown = subprocess.run(x["show"], env=env, check=True, capture_output=True, text=True).stdout.strip().splitlines()[0]
            if x["version"] not in shown:
                sys.exit(f"{key}: bench.json says {x['version']}, the compiler says {shown}")
        versions[key] = shown + (f", commit {x['commit'][:8]}" if "commit" in x else "")
    return fill, versions, folders


def fastest_core():
    """A processor can mix fast and slow cores: take one of the fast ones."""
    def speed(core):
        try:
            return int(open(f"/sys/devices/system/cpu/cpu{core}/cpufreq/cpuinfo_max_freq").read())
        except (OSError, ValueError):
            return 0
    return max(sorted(os.sched_getaffinity(0), reverse=True), key=speed)


def measure(directory, rounds, core):
    b = load(directory / "bench.json")
    env = tool_environment(b)
    fill, versions, folders = build(directory, b, env)
    if b.get("threads", 1) == 1 and hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {fastest_core() if core is None else core})
    rounds = rounds or b.get("rounds", 9)
    cases, order = {}, random.Random(1)
    for case in b["cases"]:
        ms, seen = {k: [] for k in b["languages"]}, {}
        for turn in range(rounds + 1):
            for key in order.sample(list(ms), len(ms)):
                command = fill(b["languages"][key]["run"] + case["args"])
                start = time.perf_counter_ns()
                done = subprocess.run(command, cwd=folders[key], env=env, capture_output=True, stdin=subprocess.DEVNULL)
                spent = time.perf_counter_ns() - start
                if done.returncode:
                    sys.exit(f"{key}, {case['name']}: exit code {done.returncode}\n{done.stderr.decode(errors='replace')[-2000:]}")
                output = done.stdout
                if b.get("clock", "process") == "program":
                    first, output = output.split(None, 1)
                    spent = int(first)
                seen.setdefault(output.strip(), key)
                if len(seen) > 1:
                    sys.exit(f"{case['name']}: the output of {key} is different:\n" + "\n".join(f"{k}: {o[:300]!r}" for o, k in seen.items()))
                if turn:
                    ms[key].append(round(spent / 1e6, 3))
        cases[case["name"]] = {"output": hashlib.sha256(next(iter(seen))).hexdigest(), "ms": ms}
    code = {"code": links(b)} if links(b) else {}
    return {"date": datetime.date.today().isoformat(), "machine": machine(), "versions": versions, **code, "cases": cases}


def table(b, r):
    names = list(b["languages"])
    lines = ["| | " + " | ".join(b["languages"][k]["name"] for k in names) + " |", "|---|" + "---:|" * len(names)]
    for name, case in r["cases"].items():
        lines.append(f"| {name} | " + " | ".join(f"{statistics.median(case['ms'][k]):.1f} ms" for k in names) + " |")
    return "\n".join(lines)


def compare(directory, file):
    """The output must match. Speed differences are shown, because two computers never agree."""
    b, ours, new = load(directory / "bench.json"), load(directory / "results" / "author.json"), load(file)
    results(b, new)
    same, notes = True, []
    base = next(iter(b["languages"]))
    for name, case in new["cases"].items():
        old = ours["cases"][name]
        if old["output"] != case["output"]:
            same = False
            notes.append(f"- **{name}: the output is not the one of the author.**")
        for key in b["languages"]:
            ratio = lambda c: statistics.median(c["ms"][key]) / statistics.median(c["ms"][base])
            if key != base and not 0.8 < ratio(case) / ratio(old) < 1.25:
                notes.append(f"- {name}: {b['languages'][key]['name']} takes {ratio(old):.2f} times {b['languages'][base]['name']} for the author, {ratio(case):.2f} times here.")
    print(f"## {b['title']}\n\nMedian on this machine ({new['machine']['cpu']}):\n\n{table(b, new)}\n\nMedian of the author ({ours['machine']['cpu']}):\n\n{table(b, ours)}\n")
    print("\n".join(notes) if notes else "The output is the same, and the proportions are within 25%.")
    return same


def state(directory):
    b = load(directory / "bench.json")
    others = [f for f in sorted((directory / "results").glob("*.json")) if f.stem not in ("author", "ci")]
    if (directory / "results" / "ci.json").exists():
        return "run by CI"
    if others:
        return f"repeated by {len(others)}"
    return {"run": "waiting for CI", "build": "built by CI, times by the author", "none": "author only"}[b.get("ci", "run")]


def pictures(d):
    """The charts of one benchmark, in order."""
    return sorted((d / "results").glob("chart-*.png"), key=lambda f: int(f.stem[6:]))


def address(code):
    """Where a reader sees the linked code."""
    if not code["git"].startswith("https://github.com/"):
        return code["git"]
    return "/".join([code["git"].removesuffix(".git"), "tree", code["commit"], *pathlib.PurePosixPath(code.get("path", ".")).parts])


def fill(text, name, body):
    return re.sub(f"(<!-- {name} -->\n).*?(<!-- end -->)", lambda m: m[1] + body + m[2], text, count=1, flags=re.S)


def index():
    """Write the tables and the charts into the README files."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for group in GROUPS:
        rows = [d for d in benchmarks() if d.parent.name == group]
        body = "Nothing here yet."
        if rows:
            body = "| Date | Benchmark | Languages | Checked |\n|---|---|---|---|\n" + "\n".join(
                f"| {d.name[:10]} | [{b['title']}]({group}/{d.name}/) | {', '.join(x['name'] for x in b['languages'].values())} | {state(d)} |"
                for d in rows for b in [load(d / "bench.json")])
        for d in rows[:3]:
            shown = pictures(d)[:1]
            body += "".join(f"\n\n[![{load(d / 'bench.json')['title']}]({f.relative_to(ROOT)})]({group}/{d.name}/)" for f in shown)
        text = fill(text, group, body + "\n")
    (ROOT / "README.md").write_text(text, encoding="utf-8")
    for d in benchmarks():
        file = d / "README.md"
        old = file.read_text(encoding="utf-8") if file.exists() else ""
        title = load(d / "bench.json")["title"]
        if "<!-- charts -->" not in old:
            old = (old.rstrip() or f"# {title}\n\n{load(d / 'bench.json')['about']}") + "\n\n<!-- charts -->\n<!-- end -->\n"
        body = "\n".join(f"![{title}, picture {f.stem[6:]}](results/{f.name})\n" for f in pictures(d))
        b = load(d / "bench.json")
        if links(b) and "<!-- code -->" not in old:
            old = old.rstrip() + "\n\n## Code in other repositories\n\n<!-- code -->\n<!-- end -->\n"
        rows = "".join(f"- {b['languages'][key]['name']}: [{code['git'].removeprefix('https://')} at {code['commit'][:8]}]({address(code)})\n" for key, code in links(b).items())
        file.write_text(fill(fill(old, "charts", body), "code", rows), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="do", required=True)
    s.add_parser("check").add_argument("dirs", nargs="*", type=pathlib.Path)
    for name in ("tools", "build"):
        s.add_parser(name).add_argument("dir", type=pathlib.Path)
    r = s.add_parser("run")
    r.add_argument("dir", type=pathlib.Path)
    r.add_argument("-o", "--output", type=pathlib.Path)
    r.add_argument("--rounds", type=int)
    r.add_argument("--core", type=int, help="run on this core instead of the fastest one")
    c = s.add_parser("compare")
    c.add_argument("dir", type=pathlib.Path)
    c.add_argument("file", type=pathlib.Path)
    s.add_parser("index")
    a = p.parse_args()
    if a.do == "check":
        bad = 0
        for d in [x.resolve() for x in a.dirs] or [ROOT / "template", *benchmarks()]:
            wrong = check(d)
            bad += len(wrong)
            print(f"{d.name}: " + ("ok" if not wrong else "\n  " + "\n  ".join(wrong)))
        return bool(bad)
    if a.do == "tools":
        install(a.dir.resolve())
    if a.do == "build":
        d = a.dir.resolve()
        b = load(d / "bench.json")
        build(d, b, tool_environment(b))
    if a.do == "run":
        d = a.dir.resolve()
        found = measure(d, a.rounds, a.core)
        file = a.output or d / "results" / "author.json"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
        print(table(load(d / "bench.json"), found))
    if a.do == "compare":
        return not compare(a.dir.resolve(), a.file)
    if a.do == "index":
        index()
    return 0


if __name__ == "__main__":
    sys.exit(main())
