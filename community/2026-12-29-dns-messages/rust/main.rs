use std::time::Instant;

struct Name {
    next: usize,
    hash: u64,
}

struct Tally {
    messages: u64,
    refused: u64,
    records: u64,
    texts: u64,
    check: u64,
}

struct Dice {
    state: u64,
}

impl Dice {
    fn roll(&mut self, sides: u64) -> u64 {
        self.state = self.state * 48271 % 2147483647;
        self.state % sides
    }
}

fn push(out: &mut Vec<u8>, value: u64, size: u64) {
    let mut left = size;
    while left > 0 {
        left -= 1;
        out.push(u8::try_from(value >> (left * 8) & 255).unwrap());
    }
}

fn push_label(out: &mut Vec<u8>, dice: &mut Dice) {
    let mut left = dice.roll(10) + 3;
    push(out, left, 1);
    while left > 0 {
        let first = if dice.roll(8) == 0 { 65 } else { 97 };
        push(out, first + dice.roll(26), 1);
        left -= 1;
    }
}

// A record starts with the name of the question, or with a label in front of it.
fn push_record(out: &mut Vec<u8>, dice: &mut Dice) {
    if dice.roll(3) == 0 {
        push_label(out, dice);
    }
    push(out, 49164, 2);
    let kind = dice.roll(4);
    if kind == 0 {
        push(out, 1, 2);
    }
    if kind == 1 {
        push(out, 28, 2);
    }
    if kind == 2 {
        push(out, 15, 2);
    }
    if kind == 3 {
        push(out, 16, 2);
    }
    push(out, 1, 2);
    push(out, dice.roll(86400), 4);
    if kind == 0 {
        push(out, 4, 2);
        push(out, dice.roll(1000000000), 4);
    }
    if kind == 1 {
        push(out, 16, 2);
        for _ in 0..4 {
            push(out, dice.roll(1000000000), 4);
        }
    }
    if kind == 2 {
        push(out, 4, 2);
        push(out, dice.roll(100), 2);
        push(out, 49164, 2);
    }
    if kind == 3 {
        let mut left = dice.roll(40) + 5;
        push(out, left + 1, 2);
        push(out, left, 1);
        while left > 0 {
            push(out, 32 + dice.roll(90), 1);
            left -= 1;
        }
    }
}

fn push_message(out: &mut Vec<u8>, dice: &mut Dice, records: u64) {
    push(out, dice.roll(65536), 2);
    push(out, 33152, 2);
    push(out, 1, 2);
    push(out, records, 2);
    push(out, 0, 4);
    push_label(out, dice);
    push_label(out, dice);
    push_label(out, dice);
    push(out, 0, 1);
    push(out, 1, 2);
    push(out, 1, 2);
    for _ in 0..records {
        push_record(out, dice);
    }
}

fn short(data: &[u8], at: usize) -> u64 {
    u64::from(data[at]) << 8 | u64::from(data[at + 1])
}

fn long(data: &[u8], at: usize) -> u64 {
    short(data, at) << 16 | short(data, at + 2)
}

fn mix(hash: u64, value: u64) -> u64 {
    (hash ^ value) * 16777619 & 4294967295
}

// Letters count as small ones. A name can end with the place of an earlier one.
fn read_name(data: &[u8], start: usize) -> Option<Name> {
    let mut at = start;
    let mut next = 0;
    let mut hash = 2166136261;
    loop {
        if at >= data.len() {
            return None;
        }
        let size = usize::from(data[at]);
        if size >= 192 {
            if at + 2 > data.len() {
                return None;
            }
            let target = (size - 192) * 256 + usize::from(data[at + 1]);
            if target >= at {
                return None;
            }
            if next == 0 {
                next = at + 2;
            }
            at = target;
            continue;
        }
        if size > 63 {
            return None;
        }
        at += 1;
        if size == 0 {
            break;
        }
        if at + size > data.len() {
            return None;
        }
        let end = at + size;
        while at < end {
            let letter = u64::from(data[at]);
            let small = if letter >= 65 && letter <= 90 { letter + 32 } else { letter };
            hash = mix(hash, small);
            at += 1;
        }
        hash = mix(hash, 46);
    }
    Some(Name { next: if next == 0 { at } else { next }, hash })
}

fn note(tally: &mut Tally, value: u64) {
    tally.check = tally.check * 31 + value & 281474976710655;
}

fn read_record(data: &[u8], start: usize, tally: &mut Tally) -> Option<usize> {
    let name = read_name(data, start)?;
    let at = name.next;
    if at + 10 > data.len() {
        return None;
    }
    let kind = short(data, at);
    let life = long(data, at + 4);
    let size = short(data, at + 8) as usize;
    let body = at + 10;
    let end = body + size;
    if end > data.len() {
        return None;
    }
    note(tally, name.hash + life);
    if kind == 1 {
        if size != 4 {
            return None;
        }
        note(tally, long(data, body));
    }
    if kind == 28 {
        if size != 16 {
            return None;
        }
        note(tally, long(data, body) + long(data, body + 4));
        note(tally, long(data, body + 8) + long(data, body + 12));
    }
    if kind == 15 {
        if size < 3 {
            return None;
        }
        let host = read_name(data, body + 2)?;
        note(tally, host.hash + short(data, body));
    }
    if kind == 16 {
        let mut part = body;
        while part < end {
            let length = usize::from(data[part]);
            part += 1 + length;
            tally.texts += length as u64;
        }
        if part != end {
            return None;
        }
    }
    tally.records += 1;
    Some(end)
}

fn read_message(data: &[u8], tally: &mut Tally) -> bool {
    if data.len() < 12 {
        return false;
    }
    let flags = short(data, 2);
    if flags >> 15 != 1 {
        return false;
    }
    let mut questions = short(data, 4);
    let mut records = short(data, 6);
    note(tally, short(data, 0));
    let mut at = 12;
    while questions > 0 {
        let Some(name) = read_name(data, at) else { return false };
        at = name.next + 4;
        if at > data.len() {
            return false;
        }
        note(tally, name.hash);
        questions -= 1;
    }
    while records > 0 {
        let Some(next) = read_record(data, at, tally) else { return false };
        at = next;
        records -= 1;
    }
    true
}

fn main() {
    let args: Vec<u64> = std::env::args().skip(1).map(|a| a.parse().unwrap()).collect();
    let (count, records) = (args[0], args[1]);
    let mut dice = Dice { state: 2026 };
    let mut data = Vec::new();
    let mut ends = Vec::new();
    for made in 0..count {
        let start = data.len();
        push_message(&mut data, &mut dice, records);
        // Some messages arrive without their end.
        if made % 64 == 63 {
            data.truncate(start + (data.len() - start) * 3 / 4);
        }
        ends.push(data.len());
    }
    let mut tally = Tally { messages: 0, refused: 0, records: 0, texts: 0, check: 7 };
    let begin = Instant::now();
    let mut start = 0;
    for &end in &ends {
        if read_message(&data[start..end], &mut tally) {
            tally.messages += 1;
        } else {
            tally.refused += 1;
        }
        start = end;
    }
    let spent = begin.elapsed().as_nanos();
    let Tally { messages, refused, records, texts, check } = tally;
    println!("{spent} {messages} {refused} {records} {texts} {check}");
}
