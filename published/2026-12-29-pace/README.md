# Foundation and Pace

<!-- charts -->
![Foundation and Pace in 12 small programs, picture 1](results/chart-1.png)
<!-- end -->

[Pace](https://github.com/pace-lang/pace) is a statically typed language that compiles to native code through C. The Pace account asked for this comparison on X. I wrote each of the 12 programs in both languages, with the same algorithm and the same output:

- [Foundation](foundation/), built with Forge, its optional native backend
- [Pace](pace/), built with `pace build`

Both languages check the bounds of lists. Foundation also stops when an integer overflows, while Pace 0.4.0 wraps around, so Foundation does more checks here.

Pace uses GCC on Linux unless `CC` says otherwise. I also tried Clang: collatz drops to about 149 ms, faster than Foundation, and loop to about 14 ms. The other programs change by 12% or less.

The time is the one of the whole process.
