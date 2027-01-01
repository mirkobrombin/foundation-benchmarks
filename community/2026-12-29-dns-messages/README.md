# Reading DNS messages

<!-- charts -->
![Reading DNS messages, picture 1](results/chart-1.png)
<!-- end -->

A DNS server or a resolver reads thousands of small messages from other computers. It can trust none of them, so every length and every place in a message has to be tested. This compares how fast that goes.

The program first makes the messages with a fixed generator, always the same ones. Then it reads them all, and only that part is timed:

- names, whose end can point back to an earlier name, with a hash in which large and small letters count the same
- records of type A, AAAA, MX and TXT
- every 64th message has lost its last quarter and must be refused

The versions in [Foundation](foundation/main.fn), [Rust](rust/main.rs) and [C](c/main.c) follow the same steps and print the same counts and the same check sum. Bounds and overflow checks are on everywhere. C has none of its own: the source tests every index, and Clang stops the program on overflow.

## What comes next

The chart shows Foundation 1.7.8. Two changes to the compiler, merged after 1.7.11, make this program faster:

- [24](https://github.com/mirkobrombin/foundation-lang/pull/24) tests for a number between two literals with one comparison, which the program does for every letter of a name.
- [28](https://github.com/mirkobrombin/foundation-lang/pull/28) drops more overflow and bounds tests that cannot fail. It gains only together with 24.

On the same computer, median of 15 in milliseconds:

| | 1.7.8 | with 24 | with 24 and 28 | Rust | C |
|---|---:|---:|---:|---:|---:|
| short answers | 48.6 | 38.1 | 36.4 | 33.7 | 34.0 |
| long answers | 72.4 | 62.4 | 59.6 | 58.0 | 58.3 |

## Run it

    python3 bench.py run community/2026-12-29-dns-messages
