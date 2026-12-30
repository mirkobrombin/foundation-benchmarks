# 3D printing slicer

<!-- charts -->
![The same 3D printing slicer in three languages, picture 1](results/chart-1.png)
<!-- end -->

A slicer turns a 3D model into the outlines that a printer follows, one layer at a time. This one reads a statue of 840,200 triangles, cuts every triangle with the planes of the layers and joins the pieces into closed outlines. It prints how many layers, pieces and outlines it found, and a checksum, so the three versions can be compared.

- [Foundation](foundation/main.fn), built with Forge, its optional native backend
- [Blood](blood/main.blood)
- [Rust](rust/main.rs), with `opt-level=3` and overflow checks

The time leaves out the reading of the file. All three use one thread, with bounds and overflow checks on.

[The picture I posted](picture.png) shows my first run. The one above is a later run on the same computer with Foundation 1.7.7, and `results/author.json` has every single time of it.

The model is [Su Laegildah](https://www.printables.com/model/57506-su-laegildah) by Ben Dansie, CC0. `bench.py` downloads it.
