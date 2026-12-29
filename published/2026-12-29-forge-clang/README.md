# Forge and LLVM

<!-- charts -->
![Forge and LLVM on the same 13 programs, picture 1](results/chart-1.png)

![Forge and LLVM on the same 13 programs, picture 2](results/chart-2.png)
<!-- end -->

Foundation has two backends, the part of a compiler that turns a checked program into machine code: LLVM, the default, and Forge, its own, which is optional. This compares them on the 13 Foundation programs that I had already used for [the 3D printing slicer](../2026-12-29-slicer/) and for [Foundation and Pace](../2026-12-29-pace/). The source is the same for both, in [forge](forge/), and so are the output and the checks: list bounds and integer overflow.

Foundation 1.7.7 is not released yet. I will run this again with the released compiler.

## Instructions

![Instructions that Forge and Clang need to compile the programs, and that the programs run](forge-instructions.png)

[count.py](compile/count.py) counts the CPU instructions with the counter of the processor. All the counts are in [counts.json](compile/counts.json).

- **Compiling:** Clang gets the program as LLVM bitcode, written by `foundationc emit-llvm`, and makes an object. What Clang needs for an empty program, about 38 million instructions, is taken away. For Forge it is the step from the checked program to the object. That step also makes the copies of generic functions, which Clang gets ready made.
- **8.9x** is the sum of the 13 programs. **11.9x** is the geometric mean of the 13 ratios. Against Clang -O0 the sum is 2.2 times smaller.
- **Memory:** the most that the whole process had, `foundationc` with its front end and Clang with its start-up. 4.7x is a geometric mean too.
- **Generated code:** the instructions that each program runs when Forge or LLVM builds it.

Fewer instructions do not always mean less time. Mandelbrot runs 27% more of them with Forge and takes 32% less time, because Forge computes two points together there.

## Time

![Time to build the programs and to run them](forge-time.png)

[time.py](compile/time.py) measures the whole build with `foundationc build`, from the source to the program, with each backend. Every time is in [times.json](compile/times.json). The times of the programs are in `results/author.json`.

## Run it

    python3 bench.py run published/2026-12-29-forge-clang
    cd published/2026-12-29-forge-clang/compile
    python3 count.py
    python3 time.py

`count.py` needs Linux on x86-64 and a computer that lets programs read the counters of the processor. Most virtual machines do not.

The model of the slicer is [Su Laegildah](https://www.printables.com/model/57506-su-laegildah) by Ben Dansie, CC0. `bench.py` downloads it.
