"""Build ngspice (the ``ngspice`` submodule) as a shared library, and stage what cascode ships.

Issue #138, from the #93 study (docs/NGSPICE_WRAPPER_STUDY.md, section 4)::

    python build_ngspice.py build SOURCE BUILD PREFIX   # autogen, configure out of tree, make, install
    python build_ngspice.py prune PREFIX                # drop the GPL-2+ modules from an install
    python build_ngspice.py stage PREFIX DEST           # copy what a wheel carries into DEST
    python build_ngspice.py into-site PREFIX            # stage into the installed cascode_sim

``setup.py`` uses it for the wheels and the sdist; the tools-base image uses
``build`` and ``prune`` for its ``/opt/ngspice`` layer, and the images that
install cascode's (pure) wheels ``into-site``, so they run the packaged library
as a platform wheel would. Standard library only:
it runs before anything is installed.

What is shipped: ``libngspice.so``, the code models in :data:`SHIPPED_CODE_MODELS`,
ngspice's ``COPYING`` and a ``NOTICE``. What is not (#93 decision (c)):
``table.cm`` (``table2D``/``table3D``, GPL-2+) and ``ivlng.vpi``/``ivlng.so``
(the ``d_cosim`` bridge, GPL-2+).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

#: The options of the #93 study (section 4).
CONFIGURE_OPTIONS = (
    "--with-ngshared",
    "--enable-xspice",
    "--enable-osdi",
    "--enable-klu",
    "--disable-debug",
    "--without-x",
    "--without-readline",
    "--disable-openmp",
)

#: The XSPICE code models cascode ships (public domain).
SHIPPED_CODE_MODELS = (
    "analog.cm",
    "digital.cm",
    "spice2poly.cm",
    "xtradev.cm",
    "xtraevt.cm",
    "tlines.cm",
)

#: Modules of an ngspice install that are GPL-2+ and are never shipped (#93 (c)).
UNSHIPPED_MODULES = ("table.cm", "ivlng.vpi", "ivlng.so")

NOTICE = """\
ngspice, built from the sources of ngspice-47 with the defect fixes of
https://github.com/saperant/ngspice (the cascode-sim/ngspice submodule)
with: {options}

libngspice.so is Modified BSD (BSD-3-Clause), except: src/maths/sparse (MIT),
src/maths/KLU (LGPL-2, colamd LGPL-2.1), src/frontend/numparam (LGPL-2+),
src/osdi (MPL-2.0). The XSPICE code models shipped here ({models}) are public
domain. See COPYING. The sources are those of the cascode-sim sdist and of
https://github.com/saperant/ngspice (upstream: https://sourceforge.net/projects/ngspice/).

Not shipped (GPL-2+): table.cm (table2D, table3D) and ivlng.vpi (d_cosim).
A deck that needs them runs only on an ngspice of your own
($NGSPICE_LIBRARY_PATH).
"""


def _run(cmd: list[str], cwd: Path, log: Path) -> None:
    with log.open("w") as out:
        result = subprocess.run(cmd, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, check=False)  # noqa: S603
    if result.returncode != 0:
        tail = log.read_text(errors="replace").splitlines()[-30:]
        raise RuntimeError(
            f"{' '.join(cmd)} failed ({result.returncode}), {log}:\n" + "\n".join(tail)
        )


class SourcesMissingError(FileNotFoundError):
    """The ngspice source directory is empty: the submodule is not checked out."""


def check_sources(source: Path) -> None:
    """Raise :class:`SourcesMissingError`, naming the submodule, unless ``source`` has ngspice's sources.

    A clone without ``--recurse-submodules`` has an empty ``cascode-sim/ngspice``.
    """
    if not (source / "configure.ac").is_file() and not (source / "configure").is_file():
        raise SourcesMissingError(
            f"{source}: no ngspice sources (configure.ac). The cascode-sim/ngspice submodule"
            " is not checked out: run `git submodule update --init cascode-sim/ngspice`,"
            " or give the directory of an ngspice-47 source tree"
        )


def build(source: Path, build_dir: Path, prefix: Path, jobs: int | None = None) -> None:
    """autogen (when the tree has no ``configure``), configure out of tree, make, make install.

    ``source`` is the ``ngspice`` submodule, or any ngspice source tree.

    Raises:
        SourcesMissingError: When ``source`` has no ngspice sources (the
            submodule is not checked out), before anything is written.
        RuntimeError: When a step fails (with the tail of its log).
    """
    check_sources(source)
    source, prefix = source.resolve(), prefix.resolve()
    build_dir.mkdir(parents=True, exist_ok=True)
    build_dir = build_dir.resolve()
    if not (source / "configure").is_file():
        _run(["./autogen.sh"], source, build_dir / "autogen.log")
    configure = [str(source / "configure"), f"--prefix={prefix}", *CONFIGURE_OPTIONS]
    _run(configure, build_dir, build_dir / "configure.log")
    _run(["make", f"-j{jobs or os.cpu_count() or 1}"], build_dir, build_dir / "make.log")
    _run(["make", "install"], build_dir, build_dir / "install.log")
    doc = prefix / "share" / "doc" / "ngspice"
    doc.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / "COPYING", doc / "COPYING")  # stage() ships it


def _code_model_dir(prefix: Path) -> Path:
    return prefix / "lib" / "ngspice"


def _spinit(prefix: Path) -> Path:
    return prefix / "share" / "ngspice" / "scripts" / "spinit"


def _without_codemodels(text: str, names: tuple[str, ...] | None = None) -> str:
    """spinit without its ``codemodel`` lines (all, or those loading ``names``)."""
    kept = []
    for line in text.splitlines(keepends=True):
        words = line.split()
        if words and words[0] == "codemodel":
            if names is None or Path(words[-1]).name in names:
                continue
        kept.append(line)
    return "".join(kept)


def prune(prefix: Path) -> list[str]:
    """Remove the unshipped GPL-2+ modules from an install, and their ``spinit`` lines.

    Returns:
        The names removed.
    """
    removed = []
    for name in UNSHIPPED_MODULES:
        path = _code_model_dir(prefix) / name
        if path.exists():
            path.unlink()
            removed.append(name)
    spinit = _spinit(prefix)
    if spinit.is_file():
        spinit.write_text(_without_codemodels(spinit.read_text(), UNSHIPPED_MODULES))
    return removed


def _library(prefix: Path) -> Path:
    lib = prefix / "lib"
    for name in ("libngspice.so", "libngspice.dylib"):
        if (lib / name).exists():
            return (lib / name).resolve()
    found = sorted(lib.glob("libngspice.so.*")) + sorted(lib.glob("libngspice.*.dylib"))
    if not found:
        raise FileNotFoundError(f"no libngspice in {lib}")
    return found[0].resolve()


def stage(prefix: Path, dest: Path, source: Path | None = None) -> list[str]:
    """Copy what a wheel carries from an install into ``dest`` (``cascode_sim/_ngspice``).

    ``dest`` gets ``lib/libngspice.so`` (or ``.dylib``), ``lib/ngspice/<model>.cm``,
    ``share/ngspice/scripts/spinit`` without ``codemodel`` lines (the loader
    loads the shipped models by path: the install's paths are not the
    wheel's), ``COPYING`` and ``NOTICE``.

    Raises:
        FileNotFoundError: When the install lacks the library or a shipped model.

    Returns:
        The files written, relative to ``dest``.
    """
    if dest.exists():
        shutil.rmtree(dest)
    library = _library(prefix)
    written = []

    def put(src: Path, rel: str) -> None:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        written.append(rel)

    put(library, "lib/libngspice" + (".dylib" if library.suffix == ".dylib" else ".so"))
    for name in SHIPPED_CODE_MODELS:
        model = _code_model_dir(prefix) / name
        if not model.is_file():
            raise FileNotFoundError(f"{model}: a shipped code model is missing")
        put(model, f"lib/ngspice/{name}")
    spinit = _spinit(prefix)
    if spinit.is_file():
        target = dest / "share/ngspice/scripts/spinit"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(_without_codemodels(spinit.read_text()))
        written.append("share/ngspice/scripts/spinit")
    for copying in (source / "COPYING" if source else None, prefix / "share/doc/ngspice/COPYING"):
        if copying is not None and copying.is_file():
            put(copying, "COPYING")
            break
    (dest / "NOTICE").write_text(
        NOTICE.format(options=" ".join(CONFIGURE_OPTIONS), models=", ".join(SHIPPED_CODE_MODELS))
    )
    written.append("NOTICE")
    return written


def into_site(prefix: Path) -> Path:
    """Stage an install into the installed ``cascode_sim`` package (its ``_ngspice``).

    Returns:
        The directory written.
    """
    from importlib.util import find_spec

    spec = find_spec("cascode_sim")
    if spec is None or not spec.submodule_search_locations:
        raise FileNotFoundError("cascode_sim is not installed")
    dest = Path(next(iter(spec.submodule_search_locations))) / "_ngspice"
    stage(prefix, dest)
    return dest


def main(argv: list[str]) -> int:
    usage = (
        "usage: build_ngspice.py build SOURCE BUILD PREFIX | prune PREFIX"
        " | stage PREFIX DEST [SOURCE] | into-site PREFIX"
    )
    if len(argv) == 4 and argv[0] == "build":
        try:
            build(Path(argv[1]), Path(argv[2]), Path(argv[3]))
        except SourcesMissingError as exc:
            print(f"build_ngspice.py: {exc}", file=sys.stderr)
            return 1
    elif len(argv) == 2 and argv[0] == "prune":
        print("removed:", " ".join(prune(Path(argv[1]))) or "nothing")
    elif len(argv) in (3, 4) and argv[0] == "stage":
        source = Path(argv[3]) if len(argv) == 4 else None
        print("\n".join(stage(Path(argv[1]), Path(argv[2]), source)))
    elif len(argv) == 2 and argv[0] == "into-site":
        print(into_site(Path(argv[1])))
    else:
        print(usage, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
