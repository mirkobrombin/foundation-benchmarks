#!/usr/bin/env bash
# repeat-forge-clang.sh FOLDER get|measure: repeats published/2026-12-29-forge-clang with a released Foundation (VERSION=1.7.8).
set -euo pipefail
self=$(realpath "$0"); version=${VERSION:-1.7.8}
commit=0d7d7013311c504af288d99bec35cd4df71afd1b
mkdir -p "$1"; cd "$1"; top=$PWD; bench=$top/bench/published/2026-12-29-forge-clang

if [ "$2" = get ]; then
    git init -q bench
    git -C bench fetch -q --depth 1 https://github.com/mirkobrombin/foundation-benchmarks.git "$commit"
    git -C bench checkout -q "$commit"
    sed -i "s/\"version\": \"1.7.7\"/\"version\": \"$version\"/" "$bench/bench.json"
    # The release, checked against its SHA-256.
    mkdir -p sdk
    [ -f sdk/env ] || bash bench/tools/foundation.sh "$version" "$top/sdk"
    # The model that the slicer reads, checked against the SHA-256 in bench.json.
    mkdir -p bench/.work/2026-12-29-forge-clang/data
    curl -fsSL -o bench/.work/2026-12-29-forge-clang/data/statue.stl \
        https://github.com/mirkobrombin/foundation-benchmarks/releases/download/data/statue.stl
    exit
fi

# Where the system allows it without sudo, the measurements run in a network of their own, which is empty.
if [ -z "${ALONE:-}" ] && unshare -rn true 2>/dev/null; then
    ALONE=1 exec unshare -rn bash "$self" "$top" measure
fi
FOUNDATION_SDK_ROOT=$(sed -n 's/^FOUNDATION_SDK_ROOT=//p' sdk/env)
export FOUNDATION_SDK_ROOT PATH="$FOUNDATION_SDK_ROOT/bin:$PATH" TMPDIR="$top/tmp"
mkdir -p tmp results
foundationc --version | tee results/versions.txt
"${CLANG:-clang}" --version | head -1 | tee -a results/versions.txt
grep -m1 "model name" /proc/cpuinfo | tee -a results/versions.txt

# How long the programs run: one round to warm up, then nine, in a random order, on one fast core.
python3 bench/bench.py run "$bench" --rounds "${ROUNDS:-9}" -o results/programs.json
# How long foundationc needs to build them, five times each.
python3 "$bench/compile/time.py" | tee results/builds.txt
cp "$bench/compile/times.json" results/builds.json
# How many instructions Forge and Clang need. This step needs the counters of the processor.
if python3 "$bench/compile/count.py" "${CLANG:-clang}" > results/counts.txt 2>&1; then
    cp "$bench/compile/counts.json" results/counts.json
else
    rm -f results/counts.json
    echo "no counters: see results/counts.txt" >&2
fi
ls -l results
