"""Print dirs=[...]: the benchmarks that this change touches, or the template when the tools change."""
import json, os, re, subprocess

FOLDER = re.compile(r"(published|community)/[a-z0-9-]+")
asked, base = os.environ.get("ASKED", ""), os.environ.get("BASE", "")
if asked:
    found = [asked.rstrip("/")]
else:
    known = base.strip("0") and not subprocess.run(["git", "cat-file", "-e", base + "^{commit}"]).returncode
    changed = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"] if known else ["git", "ls-files"],
                             check=True, capture_output=True, text=True).stdout.splitlines()
    found = {m[0] for f in changed if (m := FOLDER.match(f)) and not f.endswith("results/ci.json")}
    if any(f.startswith(("template/", "tools/", ".github/")) or f == "bench.py" for f in changed):
        found.add("template")
found = [d for d in sorted(found) if (d == "template" or FOLDER.fullmatch(d)) and os.path.exists(d + "/bench.json")]
if asked and not found:
    raise SystemExit(f"{asked} is not a benchmark")
print("dirs=" + json.dumps(found))
