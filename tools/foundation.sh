# foundation.sh VERSION TARGET: the official SDK for this computer
set -euo pipefail
name=foundation-$1-linux-$(uname -m)
cd "$2"
for file in "$name.tar.gz" "$name.tar.gz.sha256"; do
    curl -fsSLO "https://github.com/mirkobrombin/foundation-lang/releases/download/v$1/$file"
done
sha256sum -c "$name.tar.gz.sha256"
tar xzf "$name.tar.gz"
root=$(dirname "$(dirname "$(find "$PWD" -path '*/bin/foundationc' | head -1)")")
printf 'PATH=%s/bin\nFOUNDATION_SDK_ROOT=%s\n' "$root" "$root" > env
