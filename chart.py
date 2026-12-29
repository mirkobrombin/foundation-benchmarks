#!/usr/bin/env python3
"""Draw the results of a benchmark: chart.py DIR [--results FILE] [--to FOLDER]

Writes chart-1.png, chart-2.png and so on: more languages or cases than fit in one picture go on the next one.
Needs Chrome or Chromium. Set CHROME to choose the program.
"""
import argparse, base64, html, json, mimetypes, os, pathlib, re, shutil, statistics, subprocess, sys, tempfile

import bench

STYLE = bench.ROOT / "style"
OWN = "foundation"
COLORS = {"foundation": "#ff397e", "blood": "#c98500", "rust": "#5b8def"}
OTHERS = ["#2f9e86", "#9b6ddb", "#d9653b", "#4fa3c4", "#8f9a35", "#c05fa8", "#8c8592"]


def colors(languages):
    """Known languages keep their colour everywhere. The others take the first free one."""
    taken, chosen = {x["color"].lower() for x in languages.values() if "color" in x}, {}
    for key, x in languages.items():
        chosen[key] = x.get("color") or COLORS.get(key)
        taken.add(chosen[key])
    for key in languages:
        if not chosen[key]:
            chosen[key] = next((c for c in OTHERS if c not in taken), OTHERS[-1])
            taken.add(chosen[key])
    return chosen


def number(ms):
    return f"{ms:,.0f}" if ms >= 9.5 else f"{ms:.1f}" if ms >= 0.095 else f"{ms:.3f}"


def describe(b, r, directory):
    own = b["languages"].get(OWN)
    keys, paint = list(b["languages"]), colors(b["languages"])
    cases = []
    for case in b["cases"]:
        middle = [statistics.median(r["cases"][case["name"]]["ms"][k]) for k in keys]
        cases.append({"name": case["name"], "note": case.get("note", ""), "bars": [
            {"language": i, "share": ms / (max(middle) or 1), "text": number(ms)} for i, ms in enumerate(middle)]})
    runs = min(len(v) for c in r["cases"].values() for v in c["ms"].values())
    versions = ", ".join(f"{x['name']} {x['version']}" for x in b["languages"].values())
    threads = b.get("threads", 1)
    foot = [f"{versions}. Same output in all versions, {'one thread' if threads == 1 else f'{threads} threads'}.", b.get("note", ""),
            f"Medians of {runs} runs by {b['author']} on {re.sub(r'[(]R[)]|[(]TM[)]', '', r['machine']['cpu'])}, {r['machine']['system'].split()[0]}."]
    if (directory / "results" / "ci.json").exists():
        foot.append("Run again by CI.")
    image = None
    if b.get("image"):
        file = directory / b["image"]["file"]
        image = f"data:{mimetypes.guess_type(file.name)[0]};base64," + base64.b64encode(file.read_bytes()).decode()
        foot.append(b["image"]["credit"])
    return {"title": b["title"], "brand": f"Foundation {own['version']}" if own else "Foundation benchmarks", "logo": (STYLE / "logo.svg").read_text(),
            "image": image, "cases": cases, "foot": " ".join(filter(None, foot)),
            "languages": [{"name": b["languages"][k]["name"], "color": paint[k], "own": k == OWN} for k in keys]}


def browser():
    names = [os.environ.get("CHROME", ""), "google-chrome", "chromium", "chromium-browser", "chrome-headless-shell"]
    found = next((p for p in map(shutil.which, filter(None, names)) if p), None)
    return found or sys.exit("Chrome or Chromium is missing. Set CHROME to its path.")


def draw(directory, results=None, target=None):
    b = bench.load(directory / "bench.json")
    r = bench.load(results or directory / "results" / "author.json")
    bench.results(b, r)
    target = target or directory / "results"
    target.mkdir(parents=True, exist_ok=True)
    data = json.dumps(describe(b, r, directory)).replace("<", "\\u003c")
    text = (STYLE / "chart.html").read_text(encoding="utf-8")
    text = text.replace("FONT", base64.b64encode((STYLE / "outfit.woff2").read_bytes()).decode(), 1).replace("DATA", data, 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page = pathlib.Path(folder) / "chart.html"
        page.write_text(text, encoding="utf-8")
        run = lambda *words: subprocess.run([browser(), "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=1600,1100",
                                             "--virtual-time-budget=5000", f"--user-data-dir={folder}/profile", *words], check=True, capture_output=True, text=True, timeout=90).stdout
        new, count, at = [], 1, 1
        while at <= count:
            address = f"{page.as_uri()}#{at}"
            body = re.search(r"<body[^>]*>", run("--dump-dom", address))
            state = dict(re.findall(r'data-(pages|wrong)="([^"]*)"', body[0] if body else ""))
            if state.get("wrong", "not drawn") or "pages" not in state:
                sys.exit(f"{directory.name}, picture {at}: {html.unescape(state.get('wrong', 'not drawn'))}")
            count = int(state["pages"])
            shot = pathlib.Path(folder) / f"chart-{at}.png"
            run(f"--screenshot={shot}", address)
            new.append(shot)
            at += 1
        for old in target.glob("chart-*.png"):
            old.unlink()
        for shot in new:
            shutil.copyfile(shot, target / shot.name)
    print(f"{directory.name}: {count} picture{'s' * (count > 1)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dir", type=pathlib.Path)
    p.add_argument("--results", type=pathlib.Path)
    p.add_argument("--to", type=pathlib.Path)
    a = p.parse_args()
    draw(a.dir.resolve(), a.results, a.to)
