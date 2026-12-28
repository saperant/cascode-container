# cascode-container

Container images with the open tools of electronics design, verified at
build time. They are the bases of
[cascode](https://github.com/saperant/cascode)'s own images, and they work
for any electronics project, with or without cascode.

| Image | Built on | What it carries |
|---|---|---|
| `cascode-tools-base` | `ubuntu:24.04` | ngspice-47 as a shared library built from the sources of [saperant/ngspice](https://github.com/saperant/ngspice) (ngspice-47 with defect fixes, tag `ngspice-47-fixes.3`; `/opt/ngspice`, without the GPL-2+ `table.cm` and `ivlng.vpi`), the distribution's ngspice 42 (the CLI, and the system `libngspice`), KiCad 10 (`kicad-cli`, the symbol and footprint libraries), the openEMS FDTD solver (`/opt/openEMS`), the OpenVAF-Reloaded Verilog-A compiler (`/opt/openvaf`), the fastroute autorouter, the analog-IC tools KLayout 0.28.15, Magic 8.3.105 and Xschem 3.4.4, and a Python 3.12 venv (`/opt/cascode-py`) |
| `cascode-dev-base` | `cascode-tools-base` | the pinned Python packages cascode is developed with (`images/dev-base/requirements.txt`): InSpice, SKiDL, SciPy, matplotlib, h5py, the MCP SDK, pytest, ruff, mypy and others; graphviz |

`$CASCODE_OPENEMS` and `$CASCODE_OPENVAF` point at the tools, and
`$CASCODE_SIM_NGSPICE` at the ngspice-47 install. `klayout`, `magic` and
`xschem` are on `PATH` for batch DRC/LVS, layout/extraction and schematic
capture/netlisting respectively. They are tools only: no foundry PDK,
technology file or rule deck is included, and foundry signoff remains with
the PDK and its own flow.

## Using the images

They are in GitHub's container registry:

```bash
podman pull ghcr.io/saperant/cascode-tools-base:latest
podman run -it -v "$PWD":/work -w /work ghcr.io/saperant/cascode-tools-base:latest
```

or as the base of an image of your own: `FROM ghcr.io/saperant/cascode-tools-base:<tag>`.

Each image is pushed under three tags: the tag of what it is built from
(`./build.sh tag IMAGE`: a digest of its Containerfile, the files it copies
and its base's tag, so the same tree gives the same tag everywhere),
`latest`, and the date of the build (`YYYYMMDD`). Pin the first.

## Building

```bash
./build.sh                     # both, in layer order
./build.sh cascode-dev-base    # one image (its base is pulled when this host lacks it)
```

`ENGINE` picks the tool (default `podman`, or `podman --remote` when
`CONTAINER_HOST` is set, or `docker` on a host without podman), `REGISTRY`
the name the images are built under (default `ghcr.io/saperant`). Every
image proves its tools at build time: a broken image fails at build, never
at first use. The openEMS step compiles from source, so the tools base takes
a while. `.github/workflows/build.yml` builds and pushes an image when the
registry lacks its tag.

`scripts/` holds the installers the tools base runs. They are cascode's own
(`scripts/install_*.sh` and `cascode-sim/build_ngspice.py` there) and are
copied here when they change; the pins of `requirements.txt` are printed by
cascode's `cascode-container/build.sh pins`.

## Licences

The files of this repository are under the licence in `LICENSE`. The tools
in the images are other people's work and keep their own licences: ngspice
is Modified BSD with LGPL and MPL parts (its `COPYING` is in the image, at
`/opt/ngspice/share/doc/ngspice/`), KiCad, openEMS, OpenVAF-Reloaded and
fastroute are GPL-3.0. KLayout and Xschem are GPL-2+ (Xschem also carries
LGPL-2+ scconfig), and Magic is BSD-style with Juniper-licensed components.
The images carry them unchanged, from the distribution's packages, from their
releases, or built from the upstream sources at the versions and commits the
Containerfiles and `scripts/` name. The analog-IC tools are the exact Ubuntu
24.04 universe packages named in `images/tools-base/Containerfile`; apt
verifies the distribution's signed package metadata. No CMC Verilog-A model
source is in any image.
