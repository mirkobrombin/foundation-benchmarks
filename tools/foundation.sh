# foundation.sh VERSION TARGET [COMMIT]: the official SDK for this computer, or one built from the source of COMMIT
set -euo pipefail
script=$(realpath "$0")
cd "$2"
if [ $# -gt 2 ]; then
    # Building needs CMake 3.25, Ninja and compilers for C11 and C++20. LLVM is left out: these programs use Forge.
    # The compiler is written in Foundation, so the last release builds the new one.
    old=1.7.5
    bash "$(dirname "$script")/foundation.sh" "$old" "$PWD"
    seed=$(find "$PWD" -path '*/bin/foundationc' | head -1)
    git init -q source
    git -C source fetch -q --depth 1 https://github.com/mirkobrombin/foundation-lang "$3"
    git -C source checkout -q FETCH_HEAD
    cmake -S source -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF \
        -DFOUNDATION_WITH_LLVM=OFF "-DFOUNDATION_BOOTSTRAP_COMPILER=$seed"
    cmake --build build
    cmake --install build --prefix "$PWD/sdk"
    rm -rf "foundation-$old"-*
    rm -rf source build
else
    name=foundation-$1-linux-$(uname -m)
    for file in "$name.tar.gz" "$name.tar.gz.sha256"; do
        curl -fsSLO "https://github.com/mirkobrombin/foundation-lang/releases/download/v$1/$file"
    done
    sha256sum -c "$name.tar.gz.sha256"
    tar xzf "$name.tar.gz"
fi
root=$(dirname "$(dirname "$(find "$PWD" -path '*/bin/foundationc' | head -1)")")
printf 'PATH=%s/bin\nFOUNDATION_SDK_ROOT=%s\n' "$root" "$root" > env
