#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

// Every read is checked, as Foundation and Rust do it. The compiler checks the arithmetic.
typedef struct { const uint8_t *items; size_t count; } View;
typedef struct { uint8_t *items; size_t count, room; } Bytes;
typedef struct { size_t next; uint64_t hash; } Name;
typedef struct { uint64_t messages, refused, records, texts, check; } Tally;

static _Noreturn void stop(const char *why) {
    fprintf(stderr, "%s\n", why);
    exit(1);
}

static inline uint64_t get(View data, size_t at) {
    if (__builtin_expect(at >= data.count, 0)) stop("index out of bounds");
    return data.items[at];
}

static uint64_t roll(uint64_t *dice, uint64_t sides) {
    *dice = *dice * 48271 % 2147483647;
    return *dice % sides;
}

static void push(Bytes *out, uint64_t value, uint64_t size) {
    while (size > 0) {
        size -= 1;
        if (out->count == out->room) {
            out->room = out->room ? out->room * 2 : 64;
            out->items = realloc(out->items, out->room);
            if (!out->items) stop("out of memory");
        }
        out->items[out->count++] = (uint8_t)(value >> (size * 8) & 255);
    }
}

static void push_label(Bytes *out, uint64_t *dice) {
    uint64_t left = roll(dice, 10) + 3;
    push(out, left, 1);
    while (left > 0) {
        uint64_t first = roll(dice, 8) == 0 ? 65 : 97;
        push(out, first + roll(dice, 26), 1);
        left -= 1;
    }
}

// A record starts with the name of the question, or with a label in front of it.
static void push_record(Bytes *out, uint64_t *dice) {
    static const uint64_t kinds[] = {1, 28, 15, 16};
    if (roll(dice, 3) == 0) push_label(out, dice);
    push(out, 49164, 2);
    uint64_t kind = roll(dice, 4);
    push(out, kinds[kind], 2);
    push(out, 1, 2);
    push(out, roll(dice, 86400), 4);
    if (kind == 0) {
        push(out, 4, 2);
        push(out, roll(dice, 1000000000), 4);
    }
    if (kind == 1) {
        push(out, 16, 2);
        for (int words = 0; words < 4; words++) push(out, roll(dice, 1000000000), 4);
    }
    if (kind == 2) {
        push(out, 4, 2);
        push(out, roll(dice, 100), 2);
        push(out, 49164, 2);
    }
    if (kind == 3) {
        uint64_t left = roll(dice, 40) + 5;
        push(out, left + 1, 2);
        push(out, left, 1);
        while (left > 0) {
            push(out, 32 + roll(dice, 90), 1);
            left -= 1;
        }
    }
}

static void push_message(Bytes *out, uint64_t *dice, uint64_t records) {
    push(out, roll(dice, 65536), 2);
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
    for (uint64_t made = 0; made < records; made++) push_record(out, dice);
}

static inline uint64_t get_short(View data, size_t at) { return get(data, at) << 8 | get(data, at + 1); }

static inline uint64_t get_long(View data, size_t at) { return get_short(data, at) << 16 | get_short(data, at + 2); }

static inline uint64_t mix(uint64_t hash, uint64_t value) { return (hash ^ value) * 16777619 & 4294967295; }

// Letters count as small ones. A name can end with the place of an earlier one.
static bool read_name(View data, size_t at, Name *name) {
    size_t next = 0;
    uint64_t hash = 2166136261;
    while (true) {
        if (at >= data.count) return false;
        size_t size = get(data, at);
        if (size >= 192) {
            if (at + 2 > data.count) return false;
            size_t target = (size - 192) * 256 + get(data, at + 1);
            if (target >= at) return false;
            if (next == 0) next = at + 2;
            at = target;
            continue;
        }
        if (size > 63) return false;
        at += 1;
        if (size == 0) break;
        if (at + size > data.count) return false;
        size_t end = at + size;
        while (at < end) {
            uint64_t letter = get(data, at);
            hash = mix(hash, letter >= 65 && letter <= 90 ? letter + 32 : letter);
            at += 1;
        }
        hash = mix(hash, 46);
    }
    *name = (Name){next == 0 ? at : next, hash};
    return true;
}

static inline void note(Tally *tally, uint64_t value) { tally->check = (tally->check * 31 + value) & 281474976710655; }

static bool read_record(View data, size_t *place, Tally *tally) {
    Name name;
    if (!read_name(data, *place, &name)) return false;
    size_t at = name.next;
    if (at + 10 > data.count) return false;
    uint64_t kind = get_short(data, at);
    uint64_t life = get_long(data, at + 4);
    size_t size = get_short(data, at + 8), body = at + 10, end = body + size;
    if (end > data.count) return false;
    note(tally, name.hash + life);
    if (kind == 1) {
        if (size != 4) return false;
        note(tally, get_long(data, body));
    }
    if (kind == 28) {
        if (size != 16) return false;
        note(tally, get_long(data, body) + get_long(data, body + 4));
        note(tally, get_long(data, body + 8) + get_long(data, body + 12));
    }
    if (kind == 15) {
        Name host;
        if (size < 3 || !read_name(data, body + 2, &host)) return false;
        note(tally, host.hash + get_short(data, body));
    }
    if (kind == 16) {
        size_t part = body;
        while (part < end) {
            size_t length = get(data, part);
            part += 1 + length;
            tally->texts += length;
        }
        if (part != end) return false;
    }
    tally->records += 1;
    *place = end;
    return true;
}

static bool read_message(View data, Tally *tally) {
    if (data.count < 12) return false;
    if (get_short(data, 2) >> 15 != 1) return false;
    uint64_t questions = get_short(data, 4), records = get_short(data, 6);
    note(tally, get_short(data, 0));
    size_t at = 12;
    while (questions > 0) {
        Name name;
        if (!read_name(data, at, &name)) return false;
        at = name.next + 4;
        if (at > data.count) return false;
        note(tally, name.hash);
        questions -= 1;
    }
    while (records > 0) {
        if (!read_record(data, &at, tally)) return false;
        records -= 1;
    }
    return true;
}

static uint64_t now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + (uint64_t)t.tv_nsec;
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    uint64_t count = strtoull(argv[1], NULL, 10), records = strtoull(argv[2], NULL, 10), dice = 2026;
    Bytes data = {0};
    size_t *ends = malloc((count + 1) * sizeof *ends);
    if (!ends) stop("out of memory");
    for (uint64_t made = 0; made < count; made++) {
        size_t start = data.count;
        push_message(&data, &dice, records);
        // Some messages arrive without their end.
        if (made % 64 == 63) data.count = start + (data.count - start) * 3 / 4;
        ends[made] = data.count;
    }
    Tally tally = {.check = 7};
    uint64_t begin = now();
    size_t start = 0;
    for (uint64_t i = 0; i < count; i++) {
        size_t end = ends[i];
        if (read_message((View){data.items + start, end - start}, &tally)) tally.messages += 1;
        else tally.refused += 1;
        start = end;
    }
    uint64_t spent = now() - begin;
    printf("%llu %llu %llu %llu %llu %llu\n", (unsigned long long)spent, (unsigned long long)tally.messages,
        (unsigned long long)tally.refused, (unsigned long long)tally.records, (unsigned long long)tally.texts,
        (unsigned long long)tally.check);
    return 0;
}
