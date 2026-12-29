# 3D printing slicer

![Times of the slicer in Foundation, Blood and Rust](picture.png)

A slicer turns a 3D model into the outlines that a printer follows, one layer at a time. This one reads a statue of 840,200 triangles, cuts every triangle with the planes of the layers and joins the pieces into closed outlines. It prints how many layers, pieces and outlines it found, and a checksum, so the three versions can be compared.

- [Foundation](foundation/main.fn), built with Forge, its optional native backend
- [Blood](blood/main.blood)
- [Rust](rust/main.rs), with `opt-level=3` and overflow checks

The time leaves out the reading of the file. All three use one thread, with bounds and overflow checks on.

The picture shows the medians of my first run. `results/author.json` is a second run of the same programs on the same computer, with every single time, so its medians differ by a few milliseconds.

The model is [Su Laegildah](https://www.printables.com/model/57506-su-laegildah) by Ben Dansie, CC0. `bench.py` downloads it.
