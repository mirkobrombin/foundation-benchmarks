fn steps(start: u64) -> u64 {
    let mut value = start;
    let mut count = 1;
    while value != 1 {
        value = if value % 2 == 0 { value / 2 } else { value * 3 + 1 };
        count += 1;
    }
    count
}

fn main() {
    let limit: u64 = std::env::args().nth(1).and_then(|x| x.parse().ok()).expect("a limit");
    let (mut best, mut longest) = (1, 1);
    for start in 1..limit {
        let found = steps(start);
        if found > longest {
            (best, longest) = (start, found);
        }
    }
    println!("{best} {longest}");
}
