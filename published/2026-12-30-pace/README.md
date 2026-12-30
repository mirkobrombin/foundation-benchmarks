# Foundation and Pace

<!-- charts -->
![Foundation and Pace in 12 small programs, picture 1](results/chart-1.png)
<!-- end -->

[Pace](https://github.com/pace-lang/pace) is a statically typed language that compiles to native code through C. The Pace account asked for this comparison on X. I wrote each of the 12 programs in both languages, with the same algorithm and the same output:

- [Foundation](foundation/), built with Forge, its optional native backend
- [Pace](pace/), built with `pace build`

Both languages check the bounds of lists. Foundation also stops when an integer overflows, while Pace 0.5.0 wraps around, so Foundation does more checks here.

Pace uses GCC on Linux unless `CC` says otherwise. I also tried Clang, in separate runs on the same computer: there Pace is about 5% faster than Foundation in collatz, level with it in vecsum and slower in the other ten programs.

The programs are the same as in the [comparison with Pace 0.4.0](../2026-12-29-pace/).

The time is the one of the whole process.
