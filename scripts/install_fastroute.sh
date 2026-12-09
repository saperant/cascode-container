#!/usr/bin/env bash
# Install the fastroute PCB autorouter (GPL-3.0, https://github.com/parisxmas/fastroute)
# from its GitHub release, checksum-verified, into ~/.local/bin (or $PREFIX/bin).
#
# cascode only invokes fastroute as an external binary (subprocess), like
# ngspice; nothing of it is vendored or linked. See docs/PLATFORM_SUPPORT.md.
#
# Usage: scripts/install_fastroute.sh [version]     (default: the pinned version)
set -euo pipefail

VERSION="${1:-0.1.12}"
PREFIX="${PREFIX:-$HOME/.local}"
REPO="parisxmas/fastroute"

case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) TARGET=linux-x64 ;;
    Linux-aarch64 | Linux-arm64) TARGET=linux-arm64 ;;
    Darwin-x86_64) TARGET=macos-x64 ;;
    Darwin-arm64) TARGET=macos-arm64 ;;
    *) echo "unsupported platform $(uname -s)-$(uname -m); on Windows unzip" \
        "fastroute-${VERSION}-windows-x64.zip from the release page" >&2; exit 1 ;;
esac

ARCHIVE="fastroute-${VERSION}-${TARGET}.tar.gz"
BASE="https://github.com/${REPO}/releases/download/v${VERSION}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

curl -fsSL -o "$WORK/$ARCHIVE" "$BASE/$ARCHIVE"
curl -fsSL -o "$WORK/SHA256SUMS.txt" "$BASE/SHA256SUMS.txt"
if command -v sha256sum >/dev/null; then SHA=(sha256sum); else SHA=(shasum -a 256); fi
(cd "$WORK" && grep " ${ARCHIVE}\$" SHA256SUMS.txt | "${SHA[@]}" -c -)

# The archives carry macOS xattr headers; GNU tar warns about them harmlessly.
tar xzf "$WORK/$ARCHIVE" -C "$WORK" 2>/dev/null || tar xzf "$WORK/$ARCHIVE" -C "$WORK"
mkdir -p "$PREFIX/bin"
install -m 0755 "$WORK/fastroute-${VERSION}-${TARGET}/fastroute" "$PREFIX/bin/fastroute"

echo "installed $PREFIX/bin/fastroute"
"$PREFIX/bin/fastroute" --version
case ":$PATH:" in
    *":$PREFIX/bin:"*) ;;
    *) echo "note: $PREFIX/bin is not on PATH; cascode still finds fastroute there" >&2 ;;
esac
