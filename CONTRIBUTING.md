# Propose a benchmark

1. Copy `template` to `community/YYYY-MM-DD-short-name`.
2. Write the same program in two languages or more, one folder for each. The code can also stay in your own repository: see [Code in another repository](#code-in-another-repository).
3. Fill in `bench.json`.
4. Close other programs and run `python3 bench.py run community/YYYY-MM-DD-short-name`. It writes `results/author.json` with every single time, your processor and the compiler versions.
5. Run `python3 bench.py check` and open a pull request.

To make an existing version faster, change its code, run step 4 again and open a pull request with both.

## Rules for the programs

- Every version uses the same algorithm and prints the same output. `bench.py` stops when the output differs.
- Use normal release options, and keep the safety checks the same in all versions. If a language cannot have a check, say so in `about`.
- Only add code you wrote or code whose license allows it. Put its origin in `source`.
- Keep files over 1 MB out of the repository: list them in `data` with an address and a SHA-256.

## Code in another repository

Leave out the folder of a language and add `code` to it in `bench.json`:

```json
"code": {
  "git": "https://github.com/you/your-program",
  "commit": "0123456789abcdef0123456789abcdef01234567",
  "path": "rust"
}
```

`commit` is the full hash, which `git rev-parse HEAD` prints. Branches and tags are refused, because they can move after the times were measured. `path` is the folder where the commands of `build` and `run` start; leave it out when that is the top of the repository. The repository must be public. Submodules are not downloaded.

`bench.py` downloads that commit and writes it into the results. When you change the commit, measure again and send the new results in the same pull request.

## What CI does

CI builds every version, compares the output and measures the times, in random order on one core. The pull request fails when something does not build or the output differs. It does not fail because a time differs from yours: a difference of 25% or more is listed in the report, and we look at it together.

## When CI cannot run it

Some benchmarks need a graphics card, a licensed compiler or an hour of work. Set `ci` in `bench.json` and explain why in `reason`:

- `"build"`: CI only compiles the programs.
- `"none"`: CI only checks the files.

Your times are then accepted, but the table says that they come only from you. Anyone can confirm them by running the benchmark and adding `results/THEIR-GITHUB-NAME.json` with a pull request.

## The chart

`python3 chart.py community/YYYY-MM-DD-short-name` draws `results/chart-1.png` from your results. It needs Chrome or Chromium. More languages or cases than fit in one picture go on `chart-2.png` and the next ones. You can leave this to CI: it draws the charts and updates the README files after the merge.

## Fields of bench.json

| Field | Meaning |
|---|---|
| `clock` | `process` measures the whole run. `program` reads nanoseconds from the first word that the program prints, to leave out the reading of a file. |
| `threads` | With 1, every program runs on the same core. |
| `rounds` | How many times each version runs, 5 or more. One more run at the start is not counted. |
| `cases` | The inputs: `name`, `args`, and a short `note` for the chart if you want one. |
| `note` | One sentence for the bottom of the chart. |
| `image` | A picture for the side of the chart: `file` in your folder, better with a transparent background, and `credit` with its author and license. |
| `data` | Files to download: `file`, `url`, `sha256`, `source`. |
| `languages` | For each one: `code` when the program is in another repository, `name`, `version`, `source`, `build`, `run`, and `show`, the command that prints the compiler version. `bench.py` stops when that is not `version`. If the version is not released yet, add `commit`, the full Git commit, and `tools/LANGUAGE.sh` builds the compiler from its source. `color`, like `#5b8def`, changes the color in the chart. |

`{out}` is the folder for the built programs and `{data}` the one for the downloaded files. To use a compiler that GitHub's computers do not have, add `tools/LANGUAGE.sh`. It gets a version, a folder and, when `bench.json` has one, a commit. It installs the compiler there and writes a file named `env` with the variables to set.
