# blood.sh VERSION TARGET: the official Blood release for this computer
set -euo pipefail
case "$1-$(uname -m)" in
    0.0.25-x86_64) file=blood-0.0.25-linux-x86_64.tar.gz sum=0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84 ;;
    0.0.25-aarch64) file=blood-0.0.25-linux-arm64.tar.gz sum=68a0dd09f4386ee8a39c4120857e015fc94afa1830ca98341bb7a0fb294b2249 ;;
    *) echo "add the SHA-256 of Blood $1 for $(uname -m) to tools/blood.sh" >&2; exit 1 ;;
esac
cd "$2"
curl -fsSLO "https://github.com/anomalyco/blood/releases/download/v$1/$file"
echo "$sum  $file" | sha256sum -c -
tar xzf "$file"
bin=$(dirname "$(find "$PWD" -name blood -type f -perm -u+x | head -1)")
printf 'PATH=%s\nBLOOD_CC=clang\n' "$bin" > env
