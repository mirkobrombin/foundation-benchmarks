# pace.sh VERSION TARGET: the official Pace release for this computer
set -euo pipefail
case "$1-$(uname -m)" in
    0.4.0-x86_64) sum=f77dd70bd687a06adbf87e1851d70c21046a34f8da409eab6f04eba25bae5b02 ;;
    0.4.0-aarch64) sum=17a9f667c946d6bc421633b538a06897088ad48078bca5f929b14fc0ba98500b ;;
    0.5.0-x86_64) sum=af998c3881627ca1dcc540886c7dbc32c693c3936ccbca58a4999df7d16178ca ;;
    0.5.0-aarch64) sum=9e32507a94791f7b56fac4f6d5b9034043bb16b6f716bf7ced09a7edf8dae6d5 ;;
    *) echo "add the SHA-256 of Pace $1 for $(uname -m) to tools/pace.sh" >&2; exit 1 ;;
esac
mkdir -p "$2/bin"
curl -fsSL "https://github.com/pace-lang/pace/releases/download/v$1/pace-v$1-linux-$(uname -m)" -o "$2/bin/pace"
echo "$sum  $2/bin/pace" | sha256sum -c -
chmod +x "$2/bin/pace"
printf 'PATH=%s\n' "$2/bin" > "$2/env"
