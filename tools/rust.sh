# rust.sh VERSION TARGET: a Rust toolchain, installed with rustup
set -euo pipefail
rustup toolchain install "$1" --profile minimal --no-self-update
printf 'PATH=%s\n' "$(dirname "$(rustup which --toolchain "$1" rustc)")" > "$2/env"
