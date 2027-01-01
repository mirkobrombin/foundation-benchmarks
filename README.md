# Foundation benchmarks

The code and the raw times behind the speed comparisons I post about [Foundation](https://lang.foundation), my programming language. Each benchmark is one program written in several languages, so you can read every version, run them on your computer and propose a faster one.

## Benchmarks I posted

<!-- published -->
| Date | Benchmark | Languages | Checked |
|---|---|---|---|
| 2026-12-30 | [Foundation and Pace in 12 small programs](published/2026-12-30-pace/) | Foundation, Pace | run by CI |
| 2026-12-29 | [The same 3D printing slicer in three languages](published/2026-12-29-slicer/) | Foundation, Blood, Rust | run by CI |
| 2026-12-29 | [Foundation and Pace in 12 small programs](published/2026-12-29-pace/) | Foundation, Pace | run by CI |
| 2026-12-29 | [Forge and LLVM on the same 13 programs](published/2026-12-29-forge-clang/) | Forge, LLVM | author only |

[![Foundation and Pace in 12 small programs](published/2026-12-30-pace/results/chart-1.png)](published/2026-12-30-pace/)

[![The same 3D printing slicer in three languages](published/2026-12-29-slicer/results/chart-1.png)](published/2026-12-29-slicer/)

[![Foundation and Pace in 12 small programs](published/2026-12-29-pace/results/chart-1.png)](published/2026-12-29-pace/)
<!-- end -->

## Benchmarks from other people

<!-- community -->
| Date | Benchmark | Languages | Checked |
|---|---|---|---|
| 2026-12-29 | [Reading DNS messages](community/2026-12-29-dns-messages/) | Foundation, Rust, C | run by CI |

[![Reading DNS messages](community/2026-12-29-dns-messages/results/chart-1.png)](community/2026-12-29-dns-messages/)
<!-- end -->

The **Checked** column of these tables says who has run the benchmark:

- **run by CI**: GitHub built every version, got the same output from all of them and measured the times again. They are in `results/ci.json`.
- **repeated by N**: CI cannot run it, but N other people did, and their results are in the folder.
- **built by CI, times by the author**: the code compiles on GitHub, the times come only from the author.
- **author only**: nobody else has run it yet.

GitHub's computers are shared, so times in CI move from run to run. Use them to compare languages with each other. The times of the author are in `results/author.json`.

## Run one yourself

You need Linux and Python 3.11. This downloads the compilers into `.tools`, builds the programs and measures them:

```sh
python3 bench.py tools template
python3 bench.py run template -o mine.json
```

Replace `template` with the folder of a benchmark from the tables above. The Rust versions need `rustup`, and the ones in [Blood](https://github.com/anomalyco/blood) need `clang`. When a benchmark names a `commit`, the compiler is built from source, which needs CMake, Ninja and a C++ compiler.

## Propose a benchmark

Copy `template`, write your programs and open a pull request. The code can stay in your own repository: `bench.json` then links it at an exact commit. [CONTRIBUTING.md](CONTRIBUTING.md) has the steps and the rules. Foundation does not have to win.

The code is under the MIT license, except for files that name another one.
