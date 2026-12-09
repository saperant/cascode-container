#!/usr/bin/env bash
# Install the OpenVAF-Reloaded Verilog-A compiler (GPL-3.0, OSDI 0.3 build) into
# ~/opt/openvaf (or $PREFIX), checksum-verified. It compiles compact models
# (BSIM4, BSIM-CMG, PSP, HiSIM ...) to OSDI libraries that ngspice loads
# (pre_osdi); cascode only runs it as an external program
# (cascode_sim.openvaf.compile_va). Linux x86-64 only; see
# https://fides.fe.uni-lj.si/openvaf/ for other platforms.
#
# Usage: scripts/install_openvaf.sh
set -euo pipefail

BUILD="openvaf-reloaded-osdi_0.3-31-gf47d557-linux_x64.tar.gz"
SHA256="9bc343d52e00529ddba452b90358cdd14da14ec7437d75dec2dbd621eda54bc8"
PREFIX="${PREFIX:-$HOME/opt/openvaf}"

[ "$(uname -s)-$(uname -m)" = "Linux-x86_64" ] || { echo "Linux x86-64 only" >&2; exit 1; }
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
curl -fsSL -o "$WORK/$BUILD" "https://fides.fe.uni-lj.si/openvaf/download/$BUILD"
echo "$SHA256  $WORK/$BUILD" | sha256sum -c -
mkdir -p "$PREFIX"
tar xzf "$WORK/$BUILD" -C "$PREFIX"
"$PREFIX/openvaf" --version || true
echo "OpenVAF installed in $PREFIX"
