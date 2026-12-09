#!/usr/bin/env bash
# Build and install the openEMS FDTD solver (GPL-3.0, https://openems.de) from
# source into ~/opt/openEMS (or $PREFIX), solver only (no AppCSXCAD GUI).
#
# cascode only runs openEMS as an external binary (cascode_emc.openems
# finds ~/opt/openEMS/bin/openEMS, PATH, or $CASCODE_OPENEMS); nothing of it is
# vendored or linked. Debian/Ubuntu dependencies are installed with apt when
# APT=1 (needs sudo). See docs/PLATFORM_SUPPORT.md.
#
# Usage: [APT=1] scripts/install_openems.sh [git-revision]
#        (default: the revision cascode was validated against)
set -euo pipefail

REV="${1:-fc5a90b906af01c4d35797fc95751386c8e2ede5}"
PREFIX="${PREFIX:-$HOME/opt/openEMS}"

if [ "${APT:-0}" = 1 ]; then
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y build-essential cmake git \
        libhdf5-dev libvtk9-dev libboost-all-dev libcgal-dev libtinyxml-dev
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
git clone -q https://github.com/thliebig/openEMS-Project.git "$WORK/openEMS-Project"
cd "$WORK/openEMS-Project"
git checkout -q "$REV"
git submodule -q update --init --recursive
./update_openEMS.sh --disable-GUI --skip-dep-check "$PREFIX"
"$PREFIX/bin/openEMS" --help >/dev/null 2>&1 || true
echo "openEMS installed in $PREFIX/bin"
