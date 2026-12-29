use std::time::Instant;

#[derive(Clone, Copy)]
struct Point { x: i64, y: i64, z: i64 }

#[derive(Clone, Copy)]
struct Segment { ax: i64, ay: i64, bx: i64, by: i64 }

struct Report { layers: usize, segments: usize, loops: usize, open: usize, area: i64, check: i64 }

fn number(data: &[u8], at: usize) -> u32 {
    u32::from_le_bytes(data[at..at + 4].try_into().unwrap())
}

// Micrometres, moved by a metre so that nothing is negative.
fn place(data: &[u8], at: usize) -> i64 {
    (f32::from_bits(number(data, at)) as f64 * 1000.0 + 1000000.5) as i64
}

fn load(data: &[u8]) -> Vec<Point> {
    let count = number(data, 80) as usize;
    let mut points = vec![Point { x: 0, y: 0, z: 0 }; count * 3];
    let mut low = i64::MAX;
    for t in 0..count {
        for v in 0..3 {
            let at = 96 + t * 50 + v * 12;
            let z = place(data, at + 8);
            if z < low { low = z; }
            points[t * 3 + v] = Point { x: place(data, at), y: place(data, at + 4), z };
        }
    }
    // Heights count half micrometres: points are even, planes are odd, so they never meet.
    for p in points.iter_mut() { p.z = (p.z - low) * 2; }
    points
}

fn first_plane(z: i64, start: i64, step: i64) -> usize {
    if z <= start { 0 } else { ((z - start + step - 1) / step) as usize }
}

// Where the edge meets the plane. Both triangles of an edge ask in the same order, so they agree.
fn cross(p: Point, q: Point, plane: i64) -> (i64, i64) {
    let (a, b) = if p.z < q.z { (p, q) } else { (q, p) };
    let part = plane - a.z;
    let whole = b.z - a.z;
    (a.x + (b.x - a.x) * part / whole, a.y + (b.y - a.y) * part / whole)
}

fn cut(a: Point, b: Point, c: Point, plane: i64) -> Segment {
    let mut s = Segment { ax: 0, ay: 0, bx: 0, by: 0 };
    for (p, q) in [(a, b), (b, c), (c, a)] {
        if p.z < plane && q.z > plane { (s.ax, s.ay) = cross(p, q, plane); }
        if p.z > plane && q.z < plane { (s.bx, s.by) = cross(p, q, plane); }
    }
    s
}

fn spot(x: i64, y: i64, mask: usize) -> usize {
    let h = (x * 73856093 + y * 19349663) as usize;
    (h ^ (h >> 17)) & mask
}

fn join(lines: &[Segment], table: &mut [usize], used: &mut [bool], report: &mut Report) {
    let n = lines.len();
    let mut size = 16;
    while size < n * 2 { size *= 2; }
    let mask = size - 1;
    for i in 0..size { table[i] = 0; }
    for i in 0..n {
        used[i] = false;
        let mut at = spot(lines[i].ax, lines[i].ay, mask);
        while table[at] != 0 { at = (at + 1) & mask; }
        table[at] = i + 1;
    }
    for first in 0..n {
        if used[first] { continue; }
        let (sx, sy) = (lines[first].ax, lines[first].ay);
        let mut current = first;
        let mut area = 0i64;
        let mut count = 0i64;
        loop {
            let s = lines[current];
            used[current] = true;
            area += s.ax * s.by - s.bx * s.ay;
            count += 1;
            if s.bx == sx && s.by == sy { break; }
            let mut at = spot(s.bx, s.by, mask);
            let mut next = 0;
            while table[at] != 0 {
                let i = table[at] - 1;
                if !used[i] && lines[i].ax == s.bx && lines[i].ay == s.by { next = i + 1; break; }
                at = (at + 1) & mask;
            }
            if next == 0 { report.open += 1; break; }
            current = next - 1;
        }
        report.loops += 1;
        report.area += area / 2;
        if area < 0 { area = -area; }
        report.check = (report.check * 31 + area % 1000003 + count) % 2147483648;
    }
}

fn slice(data: &[u8], height: i64) -> Report {
    let points = load(data);
    let step = height * 2;
    let start = height + 1 - height % 2;
    let mut top = 0;
    for p in points.iter() { if p.z > top { top = p.z; } }
    let layers = first_plane(top, start, step);
    let mut starts = vec![0usize; layers + 1];
    let count = points.len() / 3;
    for t in 0..count {
        let (a, b, c) = (points[t * 3].z, points[t * 3 + 1].z, points[t * 3 + 2].z);
        let mut k = first_plane(a.min(b).min(c), start, step);
        let end = first_plane(a.max(b).max(c), start, step);
        while k < end { starts[k + 1] += 1; k += 1; }
    }
    let mut most = 0;
    for k in 0..layers {
        if starts[k + 1] > most { most = starts[k + 1]; }
        starts[k + 1] += starts[k];
    }
    let mut lines = vec![Segment { ax: 0, ay: 0, bx: 0, by: 0 }; starts[layers]];
    let mut fill = vec![0usize; layers];
    for t in 0..count {
        let (a, b, c) = (points[t * 3], points[t * 3 + 1], points[t * 3 + 2]);
        let mut k = first_plane(a.z.min(b.z).min(c.z), start, step);
        let end = first_plane(a.z.max(b.z).max(c.z), start, step);
        let mut plane = start + k as i64 * step;
        while k < end {
            lines[starts[k] + fill[k]] = cut(a, b, c, plane);
            fill[k] += 1;
            plane += step;
            k += 1;
        }
    }
    let mut report = Report { layers, segments: starts[layers], loops: 0, open: 0, area: 0, check: 7 };
    let mut table = vec![0usize; most * 4 + 16];
    let mut used = vec![false; most];
    for k in 0..layers { join(&lines[starts[k]..starts[k + 1]], &mut table, &mut used, &mut report); }
    report
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let data = std::fs::read(&args[1]).unwrap();
    let height: i64 = args[2].parse().unwrap();
    let rounds: u64 = args[3].parse().unwrap();
    for _ in 0..rounds {
        let begin = Instant::now();
        let r = slice(&data, height);
        let spent = begin.elapsed().as_nanos();
        println!("{} {} {} {} {} {} {}", spent, r.layers, r.segments, r.loops, r.open, r.area, r.check);
    }
}
