"""3D and SPICE models of a new FireFli part (19 Nov 2026).

PCBs go into Fusion for enclosure design, so every part needs a 3D body; and circuits are
simulated, so a part needs the maker's SPICE model where the maker publishes one.

- 3D: the maker's STEP (from a maker or SamacSys download in Parts-Inbox), its size checked
  against the datasheet; a file in the library's 3dmodels folder, which the footprint names as
  the FireFli resistors and capacitors do. A box drawn from the datasheet size is not a model
  (Friedl, 1 Dec 2026): the part waits for the maker's STEP.
- SPICE: the maker's model file goes in the library and the symbol names it (KiCad's
  Sim.* fields); ngspice must load it before the part counts as done.

Everything here has one correct result (Law 2); which file, which model and which pins
is AL/X's reading of the download and the datasheet (Law 1).
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

MODEL_SUFFIXES = (".stp", ".step")
SPICE_SUFFIXES = (".lib", ".cir", ".mod", ".sp", ".spi", ".spice", ".txt", ".sub", ".ckt")
MAX_FILE = 50_000_000


# ---------------------------------------------------------------- STEP

def step_extent(step: bytes) -> tuple[tuple[float, float, float], tuple[float, float, float]] | None:
    """The bounding box of a STEP model's points, in the file's own axes (mm)."""
    source = step.decode("latin-1", "replace")
    if "MILLI" not in source.upper():
        return None
    points = [tuple(float(v) for v in m) for m in re.findall(
        r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-\d.E+]+)\s*,\s*([-\d.E+]+)\s*,\s*([-\d.E+]+)\s*\)", source)]
    if not points:
        return None
    return (tuple(min(p[i] for p in points) for i in range(3)),
            tuple(max(p[i] for p in points) for i in range(3)))


def plain_boxes(step: bytes) -> bool:
    """Whether a STEP model is nothing but plain boxes: every solid six flat faces and no curved
    surface anywhere. A maker's model has leads, radii and an actuator; a box drawn from the
    datasheet size is only a placeholder (Friedl, 1 Dec 2026: the back-hinge FPC came in as one)."""
    source = step.decode("latin-1", "replace").upper()
    faces = len(re.findall(r"\bADVANCED_FACE\s*\(", source))
    shells = len(re.findall(r"\b(?:CLOSED|OPEN)_SHELL\s*\(", source))
    curved = re.search(r"\b(?:CYLINDRICAL|CONICAL|SPHERICAL|TOROIDAL|B_SPLINE|SURFACE_OF_)", source)
    return curved is None and shells > 0 and faces == 6 * shells


def _without_models(footprint: str) -> str:
    """The footprint with every (model ...) entry removed, on one line or several: the
    parentheses are counted, outside quoted strings (1 Dec: a one-line model was kept)."""
    out, at = [], 0
    for found in re.finditer(r'[ \t]*\(model\s', footprint):
        if found.start() < at:
            continue
        depth, i, quoted = 0, footprint.index('(', found.start()), False
        while i < len(footprint):
            char = footprint[i]
            if quoted:
                if char == '\\':
                    i += 1
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        end = i + 1
        if footprint[end:end + 1] == '\n':
            end += 1
        start = found.start()
        if start > 0 and footprint[start - 1] != '\n':
            # On the same line as something else: take only the entry.
            start = footprint.index('(', found.start())
            end = i + 1
        out.append(footprint[at:start])
        at = end
    out.append(footprint[at:])
    return ''.join(out)


def with_model(footprint: str, path: str, offset=(0.0, 0.0, 0.0), rotate=(0.0, 0.0, 0.0)) -> str:
    """The footprint with one 3D model at path, placed; any model it had is replaced. Models are
    files in the library, named by path as the FireFli resistors and capacitors are: a model
    embedded in a footprint does not reach a board placed through KiCad's Python."""
    def n(v):
        return ("%.6f" % v).rstrip("0").rstrip(".") or "0"
    block = ('\t(model "%s"\n\t\t(offset\n\t\t\t(xyz %s %s %s)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n'
             '\t\t(rotate\n\t\t\t(xyz %s %s %s)\n\t\t)\n\t)\n'
             % (path, *(n(v) for v in offset), *(n(v) for v in rotate)))
    stripped = _without_models(footprint)
    end = stripped.rstrip().rindex(")")
    return stripped[:end].rstrip("\n") + "\n" + block + stripped[end:]


# ---------------------------------------------------------------- downloads

def package_files(source: Path) -> dict[str, dict[str, bytes]]:
    """The KiCad footprint, 3D models and SPICE files in a maker or SamacSys download (a zip or
    folder), by kind and name. Nothing in it is run; other formats are left alone."""
    found: dict[str, dict[str, bytes]] = {"footprint": {}, "model": {}, "spice": {}}

    def take(name: str, read) -> None:
        path = PurePosixPath(name.replace("\\", "/"))
        suffix = path.suffix.lower()
        if ".." in path.parts or path.name.startswith("."):
            return
        if suffix == ".kicad_mod":
            found["footprint"][path.name] = read()
        elif suffix in MODEL_SUFFIXES:
            found["model"][path.name] = read()
        elif suffix in SPICE_SUFFIXES and not path.name.lower().startswith(("license", "readme", "part_info")):
            found["spice"][path.name] = read()
    if source.is_file() and zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as bundle:
            for entry in bundle.infolist():
                if not entry.is_dir() and entry.file_size <= MAX_FILE:
                    take(entry.filename, lambda entry=entry: bundle.read(entry))
    elif source.is_dir():
        for path in sorted(source.rglob("*")):
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_FILE:
                take(str(path.relative_to(source)), path.read_bytes)
    elif source.is_file():
        take(source.name, source.read_bytes)
    return found


def model_placement(footprint: str) -> tuple[tuple[float, ...], tuple[float, ...]] | None:
    """The offset (mm) and rotation of the first 3D model in a footprint, current format
    (offset in mm) or legacy (at in inches, as SamacSys still writes)."""
    model = re.search(r'\(model\s+"?[^\s"()]+"?(.*?)\n\s*\)\s*(?:\n|$)', footprint, re.S) or \
        re.search(r'\(model\s+"?[^\s"()]+"?(.*)', footprint, re.S)
    if not model:
        return None

    def triple(key):
        found = re.search(r"\(%s\s*\(xyz\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)" % key, model.group(1))
        return tuple(float(v) for v in found.groups()) if found else None
    offset = triple("offset")
    if offset is None:
        at = triple("at")
        offset = tuple(v * 25.4 for v in at) if at else (0.0, 0.0, 0.0)
    return offset, triple("rotate") or (0.0, 0.0, 0.0)


# ---------------------------------------------------------------- SPICE

def spice_models(source: str) -> dict[str, dict[str, Any]]:
    """The models and subcircuits a SPICE file defines: name -> {kind, nodes}."""
    found = {}
    joined = re.sub(r"\n\+", " ", source.replace("\r", ""))
    for line in joined.split("\n"):
        words = line.strip().split()
        if len(words) >= 2 and words[0].lower() == ".subckt":
            nodes = [w for w in words[2:] if "=" not in w and w.lower() not in ("params:", "optional:")]
            found[words[1]] = {"kind": "subckt", "nodes": nodes}
        elif len(words) >= 3 and words[0].lower() == ".model":
            kind = re.split(r"[\s(]", words[2])[0].lower()
            found[words[1]] = {"kind": kind, "nodes": []}
    return found


# KiCad's model pin names for a built-in device (Sim.Pins "1=A 2=K"; checked with kicad-cli on
# 19 Nov 2026 for the diode), and the order ngspice takes the nodes in.
DEVICE_NODES = {"d": ("A", "K"), "nmos": ("D", "G", "S"), "pmos": ("D", "G", "S"), "npn": ("C", "B", "E"),
                "pnp": ("C", "B", "E"), "njf": ("D", "G", "S"), "pjf": ("D", "G", "S")}
DEVICE_LETTER = {"d": "D", "nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "njf": "J", "pjf": "J"}
KICAD_DEVICE = {"d": "D", "nmos": "NMOS", "pmos": "PMOS", "npn": "NPN", "pnp": "PNP", "njf": "NJFET",
                "pjf": "PJFET", "subckt": "SUBCKT"}


def check_deck(library_name: str, model: dict[str, Any], name: str) -> str:
    """An ngspice deck that loads the model and places one of it, each node to its own resistor:
    it runs only if the file and model are sound."""
    nodes = model["nodes"] if model["kind"] == "subckt" else list(DEVICE_NODES.get(model["kind"], ()))
    if not nodes:
        raise ValueError("ngspice cannot place a %s model on its own" % model["kind"])
    wires = ["n%d" % i for i in range(len(nodes))]
    if model["kind"] == "subckt":
        part = "X1 %s %s" % (" ".join(wires), name)
    elif model["kind"] in ("nmos", "pmos"):
        part = "M1 %s %s %s" % (wires[0], wires[1], wires[2]) + " %s %s" % (wires[2], name)
    else:
        part = "%s1 %s %s" % (DEVICE_LETTER[model["kind"]], " ".join(wires), name)
    loads = "\n".join("R%d %s 0 1k" % (i, w) for i, w in enumerate(wires))
    return ("* FireFli model check\n.include %s\n%s\n%s\nV1 n0 0 0.1\n.op\n.end\n"
            % (library_name, part, loads))


__all__ = ["DEVICE_NODES", "KICAD_DEVICE", "check_deck", "model_placement", "package_files", "plain_boxes",
           "spice_models", "step_extent", "with_model"]
