#!/usr/bin/env bash
# Run from a checkout. Use --no-apt only on a pre-provisioned Linux host.
set -Eeuo pipefail
trap 'echo "Eidos setup failed at line $LINENO" >&2' ERR
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
if (( $# > 1 )) || [[ $# == 1 && $1 != --no-apt ]]; then
    echo "Usage: bash scripts/bootstrap.sh [--no-apt]" >&2
    exit 2
fi
if (( $# == 0 )); then
    . /etc/os-release
    if [[ $ID != ubuntu || $VERSION_ID != 24.04 ]]; then
        echo "Automatic package setup requires Ubuntu 24.04. See README for --no-apt." >&2
        exit 1
    fi
    elevate=()
    if (( EUID != 0 )); then
        command -v sudo >/dev/null || { echo 'Need sudo for apt.' >&2; exit 1; }
        elevate=(sudo)
    fi
    "${elevate[@]}" apt-get update
    "${elevate[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates curl git build-essential pkg-config python3.12-dev python3.12-venv
fi
export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$HOME/.local/bin:$PATH"
export RUSTUP_TOOLCHAIN=stable
if ! command -v rustup >/dev/null; then
    curl -fsSL --proto '=https' https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable
elif ! rustup run stable rustc -V >/dev/null 2>&1; then
    rustup toolchain install stable --profile minimal
fi
if ! command -v uv >/dev/null; then
    curl -fsSL --proto '=https' https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="$HOME/.local/bin" sh
fi
rustc -V
uv --version
if [[ ! -x .venv/bin/python ]]; then
    uv venv --python "${EIDOS_PYTHON:-python3.12}" .venv
fi
source .venv/bin/activate
python -c 'import sys; print(sys.version); sys.exit("Expected Python 3.12 in .venv") if sys.version_info[:2] != (3, 12) else None'
uv pip install --python "$VIRTUAL_ENV/bin/python" maturin==1.9.6
cargo test --locked -p eidos-core
maturin develop --locked --uv -m adapters/python/Cargo.toml
python runtime/smoke.py
echo "Eidos ready. Run: source .venv/bin/activate"
