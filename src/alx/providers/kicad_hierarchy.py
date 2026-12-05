"""Separate top-level sheets made into one hierarchical design (2026-11-13).

KiCad 10 imports each Altium sheet as a top-level sheet. The editor reads
them all, but KiCad's command-line check of the board against its
schematic reads only the first, so on P0020 a swapped antenna pin went
unseen. One top sheet that places every other sheet is KiCad's standard
structure and every KiCad tool reads it whole.

This works on a work copy only, on the files as text, in KiCad 10's own
format (taken from a hierarchical KiCad 10 project): a new top sheet with
one sheet box per former top-level sheet, keeping each sheet's identifier;
each placed symbol's instance path gains the new top sheet in front; each
board footprint's link gains its sheet. Connections are unchanged: labels
keep their scope and global labels connect across sheets as before. The
caller compares KiCad's netlist before and after.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

from alx.providers.kicad_top_layout import A3, GRID, MARGIN, TITLE_BLOCK, layout


class HierarchyError(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(code)
        self.code, self.detail = code, detail


def _quoted(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _file_name(name: str, taken: set[str]) -> str:
    stem = re.sub(r"[^A-Za-z0-9_&-]+", "_", name).strip("_") or "Sheet"
    candidate, number = stem + ".kicad_sch", 2
    while candidate in taken:
        candidate, number = f"{stem}_{number}.kicad_sch", number + 1
    return candidate


def _top_sheet(root_uuid: str, project: str, sheets: list[dict[str, Any]], header: str) -> str:
    blocks = []
    rectangles, _, _, _, _, extent, _ = layout(len(sheets), {}, A3)
    for index, sheet in enumerate(sheets):
        x, y, width, height = (v * GRID for v in rectangles[index])
        blocks.append(f"""	(sheet
		(at {x:.2f} {y:.2f})
		(size {width:.2f} {height:.2f})
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(stroke (width 0.1524) (type solid))
		(fill (color 0 0 0 0.0000))
		(uuid {_quoted(sheet["uuid"])})
		(property "Sheetname" {_quoted(sheet["name"])}
			(at {x:.2f} {y - 0.71:.2f} 0)
			(effects (font (size 1.524 1.524) (bold yes)) (justify left bottom))
		)
		(property "Sheetfile" {_quoted(sheet["filename"])}
			(at {x:.2f} {y + height + 0.64:.2f} 0)
			(effects (font (size 1.27 1.27)) (justify left top))
		)
		(instances
			(project {_quoted(project)}
				(path {_quoted("/" + root_uuid)}
					(page {_quoted(str(index + 2))})
				)
			)
		)
	)
""")
    # A3 when the drawing fits above its title block; otherwise a page made to fit.
    fits = extent[0] + MARGIN <= A3[0] and extent[1] + MARGIN <= A3[1] - TITLE_BLOCK
    paper = '(paper "A3")' if fits else f'(paper "User" {(extent[0] + 12) * GRID:.2f} {(extent[1] + 20) * GRID:.2f})'
    return (f"""(kicad_sch
	(version 20260306)
	(generator "eeschema")
	(generator_version "10.0")
	(uuid {_quoted(root_uuid)})
	{paper}
{header}	(lib_symbols)
""" + "".join(blocks) + """	(sheet_instances
		(path "/"
			(page "1")
		)
	)
	(embedded_fonts no)
)
""")


def _title_block(schematic: str) -> str:
    """The former top file's title block, kept on the new top sheet."""
    match = re.search(r"\n(\t\(title_block\n.*?\n\t\)\n)", schematic, re.S)
    return match.group(1) if match else ""


def _without_sheet_instances(schematic: str) -> str:
    """A placed sheet has no sheet_instances of its own; only the top sheet does."""
    return re.sub(r"\n\t\(sheet_instances\n.*?\n\t\)(?=\n)", "", schematic, flags=re.S)


def _alias_without_spaces(project: Path, settings: dict) -> dict[str, str]:
    """A bus alias named with a space (an Altium import's "RFID Control") renamed with an
    underscore, in the project and every label that names it: inside braces KiCad reads a
    space as two members, so the bus carried none of its signals (16 Nov). Returns renames."""
    aliases = settings.get("schematic", {}).get("bus_aliases") or {}
    renames = {name: re.sub(r"\s+", "_", name.strip()) for name in aliases if re.search(r"\s", name)}
    renames = {old: new for old, new in renames.items() if new not in aliases}
    if not renames:
        return {}
    settings["schematic"]["bus_aliases"] = {renames.get(name, name): members for name, members in aliases.items()}
    for path in project.glob("*.kicad_sch"):
        text = path.read_text()
        changed = text
        for old, new in renames.items():
            changed = changed.replace("{%s}" % old, "{%s}" % new)
        if changed != text:
            path.write_text(changed)
    return renames


def make_hierarchical(project: Path) -> dict[str, Any]:
    """Convert the project in `project` (a work copy folder) in place; report what changed."""
    pro_files = sorted(project.glob("*.kicad_pro"))
    if len(pro_files) != 1:
        raise HierarchyError("unsupported_project", "the copy needs exactly one .kicad_pro")
    pro_path = pro_files[0]
    settings = json.loads(pro_path.read_text())
    alias_renames = _alias_without_spaces(project, settings)
    if alias_renames:
        pro_path.write_text(json.dumps(settings, indent=2) + "\n")
    sheets = [dict(item) for item in (settings.get("schematic", {}).get("top_level_sheets") or ())]
    if len(sheets) < 2:
        return {"converted": False, "reason": "already one top sheet", "sheets": [s.get("name", "") for s in sheets],
                "renamed": {}, "footprints_relinked": 0, "footprints_not_found": []}
    project_name = pro_path.stem
    root_file = project_name + ".kicad_sch"
    taken = {path.name for path in project.glob("*.kicad_sch")}
    renamed = {}
    for sheet in sheets:
        name = sheet.get("filename")
        # Only a file of this folder: never a path that leads outside the copy (review of #239).
        if (not isinstance(name, str) or Path(name).name != name or name in ("", ".", "..")
                or not name.endswith(".kicad_sch")):
            raise HierarchyError("unsupported_project", f"sheet file {name!r} is not a schematic in this folder")
        target = project / name
        if target.is_symlink() or not target.is_file() or target.resolve().parent != project.resolve():
            raise HierarchyError("unsupported_project", f"sheet file {name} is missing")
        if not isinstance(sheet.get("uuid"), str) or not re.fullmatch(r"[0-9A-Za-z-]{1,64}", sheet["uuid"]):
            raise HierarchyError("unsupported_project", f"sheet {name} has no usable identifier")
    old_root = (project / root_file).read_text() if (project / root_file).is_file() else ""
    for sheet in sheets:
        if sheet["filename"] == root_file:
            # The top file becomes the new top sheet; its own content moves out.
            new_name = _file_name(sheet["name"], taken)
            taken.add(new_name)
            renamed[root_file] = new_name
            sheet["filename"] = new_name
    root_uuid = str(uuid.uuid4())
    symbol_sheet = {}
    for sheet in sheets:
        source_name = next((old for old, new in renamed.items() if new == sheet["filename"]), sheet["filename"])
        schematic = (project / source_name).read_text()
        before = '(path "/%s"' % sheet["uuid"]
        schematic = schematic.replace(before, '(path "/%s/%s"' % (root_uuid, sheet["uuid"]))
        schematic = _without_sheet_instances(schematic)
        (project / sheet["filename"]).write_text(schematic)
        from alx.providers.kicad import sexpr
        for symbol in sexpr(schematic).named('symbol'):
            for identifier in symbol.named('uuid')[:1]:
                symbol_sheet[str(identifier.children[1])] = sheet
    (project / root_file).write_text(_top_sheet(root_uuid, project_name, sheets, _title_block(old_root)))
    settings.setdefault("schematic", {})["top_level_sheets"] = [
        {"filename": root_file, "name": "Root", "uuid": root_uuid}]
    settings["sheets"] = [[root_uuid, "Root"], *[[sheet["uuid"], sheet["name"]] for sheet in sheets]]
    pro_path.write_text(json.dumps(settings, indent=2) + "\n")
    relinked, not_found = 0, []
    for board_path in project.glob("*.kicad_pcb"):
        board = board_path.read_text()

        def relink(match: re.Match) -> str:
            nonlocal relinked
            block = match.group(0)
            path = re.search(r'\n\t\t\(path "/([^"/]+)"\)', block)
            if not path:
                return block
            sheet = symbol_sheet.get(path.group(1))
            if sheet is None:
                reference = re.search(r'\(property "Reference" "([^"]+)"', block)
                not_found.append(reference.group(1) if reference else path.group(1))
                return block
            relinked += 1
            block = block.replace(path.group(0), '\n\t\t(path "/%s/%s")' % (sheet["uuid"], path.group(1)), 1)
            block = re.sub(r'\n\t\t\(sheetname "[^"]*"\)', '\n\t\t(sheetname %s)' % _quoted("/" + sheet["name"] + "/"),
                           block, count=1)
            return re.sub(r'\n\t\t\(sheetfile "[^"]*"\)', '\n\t\t(sheetfile %s)' % _quoted(sheet["filename"]),
                          block, count=1)
        board = re.sub(r"\n\t\(footprint .*?\n\t\)(?=\n)", relink, board, flags=re.S)
        board_path.write_text(board)
    return {"converted": True, "reason": "", "sheets": [sheet["name"] for sheet in sheets], "renamed": renamed,
            "footprints_relinked": relinked, "footprints_not_found": not_found[:40], "bus_aliases_renamed": alias_renames}


_SHEET_BLOCK = re.compile(r'^\t\(sheet\n.*?^\t\)\n', re.M | re.S)


def adopt_root(project: Path, board_stem: str) -> dict[str, Any]:
    """Make an import's root sheet the project's root with its pages as children, in place.

    An Altium import (P0026, 4 Dec 2026) can arrive with one page holding sheet symbols whose links
    still name Altium's .SchDoc files, and the other pages saved side by side; make_hierarchical,
    for pages with no root, would nest that root page under a new one. Returns what was done.
    Raises HierarchyError import_needs_friedl when the pages have no root sheet joining
    them (side by side, the KiCad 10 same-file-name bug), or a link names a page that is not
    there: those need the KiCad window (procedure step 1)."""
    pro_path = project / (board_stem + '.kicad_pro')
    pro = json.loads(pro_path.read_text())
    top = (pro.get('schematic') or {}).get('top_level_sheets') or []
    files = [entry.get('filename') for entry in top]
    if len(set(files)) != len(files):
        raise HierarchyError('import_needs_friedl', 'two top-level pages share one file name (KiCad 10 import bug): save each '
                                'page with Save Current Sheet Copy As in the KiCad window first')
    by_name = {entry.get('name'): entry for entry in top}
    by_file = {entry.get('filename'): entry for entry in top}
    roots = []
    for entry in top:
        body = (project / entry['filename']).read_text()
        if _SHEET_BLOCK.search(body):
            roots.append(entry)
    if not roots:
        if len(top) <= 1:
            return {'repaired': False, 'reason': 'already one root sheet'}
        raise HierarchyError('import_needs_friedl', 'the pages sit side by side with no root sheet joining them: KiCad joins '
                                'them only in its window (procedure step 1)')
    if len(roots) > 1:
        raise HierarchyError('import_needs_friedl', 'more than one page holds sheet symbols: %s' % ', '.join(e['filename'] for e in roots))
    root_entry = roots[0]
    root_text = (project / root_entry['filename']).read_text()
    root_uuid = re.search(r'^\t\(uuid "([^"]+)"\)', root_text, re.M).group(1)
    blocks = _SHEET_BLOCK.findall(root_text)
    children, page = [], 2
    used = {root_entry['filename']}
    new_root = root_text
    written: dict[str, str] = {}
    for block in blocks:
        sheet_uuid = re.search(r'^\t\t\(uuid "([^"]+)"', block, re.M).group(1)
        link = re.search(r'\(property "Sheetfile" "((?:[^"\\]|\\.)*)"', block).group(1)
        pins = set(re.findall(r'^\t\t\(pin "((?:[^"\\]|\\.)*)"', block, re.M))
        target = re.sub(r'\.(?i:schdoc)$', '.kicad_sch', link)
        stem = target[:-len('.kicad_sch')]
        source = by_file.get(target) or by_name.get(stem)
        if source is None:
            raise HierarchyError('import_needs_friedl', 'the root links to %s, which the import did not save' % link)
        if source is root_entry:
            raise HierarchyError('import_needs_friedl', 'the root sheet links to itself (%s)' % link)
        changed = block.replace('"Sheetfile" "%s"' % link, '"Sheetfile" "%s"' % target)
        changed = re.sub(r'\(path "/"\n(\t+)\(page "[^"]*"\)',
                         lambda m, n=page: '(path "/%s"\n%s(page "%d")' % (root_uuid, m.group(1), n), changed)
        page += 1
        new_root = new_root.replace(block, changed)
        child = (project / source['filename']).read_text()
        child = child.replace('(path "/%s"' % source['uuid'], '(path "/%s/%s"' % (root_uuid, sheet_uuid))
        converted = []
        for label, name, _shape in _global_labels(child):
            # A global label that is one of the root's sheet pins becomes hierarchical.
            if name in pins:
                child = child.replace(label, _as_hierarchical(label), 1)
                converted.append(name)
        child = _without_sheet_instances(child)
        written[target] = child
        used.add(source['filename'])
        children.append({'page': target, 'from': source['filename'], 'sheet_pins': len(pins),
                         'labels_made_hierarchical': len(set(converted)),
                         'pins_without_label': sorted(pins - set(converted))[:20]})
    new_root = new_root.replace('(path "/%s"' % root_entry['uuid'], '(path "/%s"' % root_uuid)
    new_root = re.sub(r'(\(sheet_instances\n\t\t\(path "/"\n\t\t\t\(page ")[^"]*', r'\g<1>1', new_root)
    root_file = board_stem + '.kicad_sch'
    # Every page must be the root or one of its children before anything is written or removed
    # (PR #259 review: a page the root does not link to was deleted without a word).
    unlinked = sorted(entry['filename'] for entry in top if entry['filename'] not in used)
    if unlinked:
        raise HierarchyError('import_needs_friedl', 'the root sheet does not link to %s: join it in the KiCad '
                             'window first, or say it is not part of the design' % ', '.join(unlinked))
    for name in used:
        if name not in written and name != root_file:
            (project / name).unlink()
    for name, body in written.items():
        (project / name).write_text(body)
    (project / root_file).write_text(new_root)
    pro['schematic']['top_level_sheets'] = [{'filename': root_file, 'name': 'Root', 'uuid': root_uuid}]
    pro_path.write_text(json.dumps(pro, indent=2))
    return {'repaired': True, 'root': root_file, 'was': root_entry['filename'], 'children': children}


def _global_labels(schematic: str) -> list[tuple[str, str, str]]:
    """Each global label on a sheet: its whole block, its name and its shape."""
    found = []
    for block in re.finditer(r'\n\t\(global_label "((?:[^"\\]|\\.)*)"\n\t\t\(shape ([a-z_]+)\).*?\n\t\)(?=\n)',
                             schematic, re.S):
        found.append((block.group(0), block.group(1), block.group(2)))
    return found


def _as_hierarchical(block: str) -> str:
    """A global label as a hierarchical label: same name, shape, place and identifier."""
    block = block.replace("\n\t(global_label ", "\n\t(hierarchical_label ", 1)
    block = re.sub(r'\n\t\t\(property "Intersheetrefs".*?\n\t\t\)(?=\n)', "", block, flags=re.S)
    return re.sub(r"\n\t\t\(fields_autoplaced [a-z]+\)", "", block)


def _as_local(block: str) -> str:
    """A global label as a plain net label: same name, place and identifier."""
    block = block.replace("\n\t(global_label ", "\n\t(label ", 1)
    block = re.sub(r"\n\t\t\(shape [a-z_]+\)", "", block, count=1)
    block = re.sub(r'\n\t\t\(property "Intersheetrefs".*?\n\t\t\)(?=\n)', "", block, flags=re.S)
    return re.sub(r"\n\t\t\(fields_autoplaced [a-z]+\)", "", block)


def _members(label: str, aliases: dict[str, list[str]]) -> set[str]:
    """The signals a bus label carries: its alias's members, or its own {A B C} list."""
    inner = re.search(r"\{([^}]*)\}", label)
    if not inner:
        return set()
    name = inner.group(1).strip()
    if name in aliases:
        return set(aliases[name])
    return set(name.split())


def _segment(kind: str, x1: float, y1: float, x2: float, y2: float) -> str:
    return (f"\t({kind}\n\t\t(pts\n\t\t\t(xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})\n\t\t)\n"
            f"\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n"
            f"\t\t(uuid {_quoted(str(uuid.uuid4()))})\n\t)\n")


# KiCad's named papers, in landscape millimetres (User dimensions are explicit).
_PAPER_SIZES = {"A0": (1189, 841), "A1": (841, 594), "A2": (594, 420),
                "A3": (420, 297), "A4": (297, 210), "A5": (210, 148),
                "A": (279.4, 215.9), "B": (431.8, 279.4), "C": (558.8, 431.8),
                "D": (863.6, 558.8), "E": (1117.6, 863.6),
                "USLetter": (279.4, 215.9), "USLegal": (355.6, 215.9), "USLedger": (431.8, 279.4)}


def _page_grid(head):
    """The top sheet's own page in grid units, so the drawing is centred on it (review of #242)."""
    paper = re.search(r'\(paper "([^"]+)"([^)]*)\)', head)
    if not paper:
        return A3
    if paper[1] == "User":
        width, height = map(float, paper[2].split()[:2])
    else:
        width, height = _PAPER_SIZES.get(paper[1], (A3[0] * GRID, A3[1] * GRID))
    if "portrait" in paper[2].split():
        width, height = height, width
    return (width / GRID, height / GRID)


def _resize_paper(head, rectangles, routes, extent):
    """Keep existing page dimensions and enclose final blocks/wires plus margins."""
    paper = re.search(r'\(paper "([^"]+)"([^)]*)\)', head)
    sizes = _PAPER_SIZES
    old_width, old_height = 0, 0
    if paper:
        if paper[1] == 'User':
            old_width, old_height = map(float, paper[2].split()[:2])
        else:
            old_width, old_height = sizes.get(paper[1], (0, 0))
        if 'portrait' in paper[2].split():
            old_width, old_height = old_height, old_width
    max_x = max([extent[0], *(x + w for x, y, w, h in rectangles),
                 *(p[0] for segments in routes.values() for edge in segments for p in edge)])
    max_y = max([extent[1], *(y + h for x, y, w, h in rectangles),
                 *(p[1] for segments in routes.values() for edge in segments for p in edge)])
    width, height = max(old_width, (max_x + 12) * GRID), max(old_height, (max_y + 20) * GRID)
    # Preserve a sufficient named/custom declaration, including its orientation.
    if paper and width == old_width and height == old_height:
        return head
    declaration = f'(paper "User" {width:.2f} {height:.2f})'
    if paper:
        return head[:paper.start()] + declaration + head[paper.end():]
    return head + '\t' + declaration + '\n'


def connect_with_sheet_pins(project: Path, keep_single: frozenset = frozenset()) -> dict[str, Any]:
    """Show how the sheets connect, as Altium's sheet entries did (Friedl, 2026-11-13).

    A global label used on more than one sheet becomes a hierarchical label
    on each, a pin on each sheet's block on the top sheet, and a wire (or a
    bus, for a bus label) joining those pins there, carrying one global label
    of the same name so the net keeps its name. Only a top sheet that holds
    nothing but its sheet blocks is changed. The caller compares netlists.
    """
    pro_files = sorted(project.glob("*.kicad_pro"))
    if len(pro_files) != 1:
        raise HierarchyError("unsupported_project", "the copy needs exactly one .kicad_pro")
    root_path = project / (pro_files[0].stem + ".kicad_sch")
    top = root_path.read_text() if root_path.is_file() else ""
    blocks = list(re.finditer(r"\n\t\(sheet\n.*?\n\t\)(?=\n)", top, re.S))
    body = re.sub(r"\n\t\(sheet\n.*?\n\t\)(?=\n)", "", top, flags=re.S)
    # Only a top sheet holding nothing but plain sheet blocks is rebuilt: notes,
    # drawings, sheet settings or extra fields of his would be lost (review of #240).
    elements = set(re.findall(r"\n\t\(([a-z_]+)", body))
    plain = {"version", "generator", "generator_version", "uuid", "paper", "title_block", "lib_symbols",
             "sheet_instances", "embedded_fonts"}
    if not blocks or elements - plain:
        return {"connected": [], "reason": "the top sheet holds more than its sheet blocks; nothing changed"}
    for block in blocks:
        fields = re.findall(r'\(property "([^"]+)"', block.group(0))
        flags = re.findall(r"\n\t\t\((exclude_from_sim|in_bom|on_board|dnp) ([a-z]+)\)", block.group(0))
        if sorted(fields) != ["Sheetfile", "Sheetname"] or dict(flags) != {
                "exclude_from_sim": "no", "in_bom": "yes", "on_board": "yes", "dnp": "no"}:
            return {"connected": [], "reason": "a sheet block has its own settings or fields; nothing changed"}
    sheets = []
    for block in blocks:
        text_of = block.group(0)
        name = re.search(r'\(property "Sheetname" "((?:[^"\\]|\\.)*)"', text_of)
        file_name = re.search(r'\(property "Sheetfile" "((?:[^"\\]|\\.)*)"', text_of)
        sheet_uuid = re.search(r'\n\t\t\(uuid "([^"]+)"\)', text_of)
        page = re.search(r'\(page "([^"]+)"\)', text_of)
        if not (name and file_name and sheet_uuid) or "\n\t\t(pin " in text_of:
            return {"connected": [], "reason": "a sheet block already has pins or is incomplete; nothing changed"}
        target = project / file_name.group(1)
        if Path(file_name.group(1)).name != file_name.group(1) or not target.is_file():
            raise HierarchyError("unsupported_project", f"sheet file {file_name.group(1)!r} is not in this folder")
        sheets.append({"name": name.group(1), "filename": file_name.group(1), "uuid": sheet_uuid.group(1),
                       "page": page.group(1) if page else str(len(sheets) + 2),
                       "labels": _global_labels(target.read_text())})
    uses: dict[str, list[int]] = {}
    shapes: dict[str, str] = {}
    for index, sheet in enumerate(sheets):
        sheet["shapes"] = {}
        for _, label, shape in sheet["labels"]:
            if index not in uses.setdefault(label, []):
                uses[label].append(index)
            shapes.setdefault(label, shape)
            # Each block's pin shows that sheet's own direction (review of #240).
            sheet["shapes"].setdefault(label, shape)
    shared = sorted(label for label, where in uses.items() if len(where) > 1)
    # A signal a bus already carries between the same blocks is not drawn again on
    # its own (16 Nov, Friedl: the root sheet uses buses, not single nets; SDA, SCL,
    # V1-V3, LS, IRQ and RSTPD ran beside the I2C and RFID Control buses that carry them).
    pro = sorted(project.glob("*.kicad_pro"))
    aliases = {}
    if pro:
        try:
            aliases = dict(json.loads(pro[0].read_text()).get("schematic", {}).get("bus_aliases") or {})
        except (ValueError, AttributeError):
            aliases = {}
    buses = [label for label in shared if "{" in label]
    # keep_single: signals the netlist showed a bus does not really carry (an import's
    # bus whose members are not on its wires); they keep their own wire.
    carried = {label for label in shared if "{" not in label and label not in keep_single
               and any(label in _members(bus, aliases) and set(uses[label]) <= set(uses[bus]) for bus in buses)}
    shared = [label for label in shared if label not in carried]
    if not shared:
        return {"connected": [], "reason": "no global label is used on more than one sheet",
                "top_sheet_crossings": 0}
    try:
        rectangles, pin_positions, routes, junctions, crossings, extent, names = layout(
            len(sheets), {label: uses[label] for label in shared}, _page_grid(top))
    except ValueError as error:
        raise HierarchyError("unsupported_project", str(error)) from error
    for sheet in sheets:
        target = project / sheet["filename"]
        schematic = target.read_text()
        for whole, label, _ in sheet["labels"]:
            if label in shared:
                schematic = schematic.replace(whole, _as_hierarchical(whole), 1)
            elif label in carried:
                schematic = schematic.replace(whole, _as_local(whole), 1)
        target.write_text(schematic)
    parts, drawing = [], []
    for index, sheet in enumerate(sheets):
        x0, y, width, height = (v * GRID for v in rectangles[index])
        pin_blocks = []
        for label in shared:
            if (index, label) not in pin_positions:
                continue
            (px, py), _, angle = pin_positions[index, label]
            px, py = px * GRID, py * GRID
            justify = "right" if angle in (0, 270) else "left"
            pin_blocks.append(f"""
		(pin {_quoted(label)} {sheet["shapes"][label]}
			(at {px:.2f} {py:.2f} {angle})
			(uuid {_quoted(str(uuid.uuid4()))})
			(effects (font (size 1.27 1.27)) (justify {justify}))
		)
""")
        parts.append(f"""	(sheet
		(at {x0:.2f} {y:.2f})
		(size {width:.2f} {height:.2f})
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(stroke (width 0.1524) (type solid))
		(fill (color 0 0 0 0.0000))
		(uuid {_quoted(sheet["uuid"])})
		(property "Sheetname" {_quoted(sheet["name"])}
			(at {x0:.2f} {y - 0.71:.2f} 0)
			(effects (font (size 1.524 1.524) (bold yes)) (justify left bottom))
		)
		(property "Sheetfile" {_quoted(sheet["filename"])}
			(at {x0:.2f} {y + height + 0.64:.2f} 0)
			(effects (font (size 1.27 1.27)) (justify left top))
		)
""" + "".join(pin_blocks) + f"""		(instances
			(project {_quoted(pro_files[0].stem)}
				(path {_quoted("/" + re.search(r'\(uuid "([^"]+)"\)', top).group(1))}
					(page {_quoted(sheet["page"])})
				)
			)
		)
	)
""")
    for label in shared:
        kind = "bus" if "{" in label or "[" in label else "wire"
        for (x1, y1), (x2, y2) in routes[label]:
            drawing.append(_segment(kind, x1 * GRID, y1 * GRID, x2 * GRID, y2 * GRID))
        for jx, jy in junctions[label]:
            drawing.append(f"\t(junction\n\t\t(at {jx * GRID:.2f} {jy * GRID:.2f})\n"
                           f"\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n"
                           f"\t\t(uuid {_quoted(str(uuid.uuid4()))})\n\t)\n")
        # A plain net label on the wire, as KiCad intends for a hierarchical
        # design and as Altium drew it (Friedl, 2026-11-13). Its net takes
        # KiCad's hierarchical name (/HALO); the caller renames the board's
        # net to match, as KiCad's own Update PCB from Schematic would.
        (nx, ny), angle = names[label]
        x, y = nx * GRID, ny * GRID
        drawing.append(f"""	(label {_quoted(label)}
		(at {x:.2f} {y:.2f} {angle})
		(effects (font (size 1.27 1.27)) (justify left bottom))
		(uuid {_quoted(str(uuid.uuid4()))})
	)
""")
    head = top[:blocks[0].start()] + "\n"
    tail = top[blocks[-1].end():]
    head = _resize_paper(head, rectangles, routes, extent)
    root_path.write_text(head + "".join(parts) + "".join(drawing) + tail.lstrip("\n"))
    return {"connected": shared, "carried_by_buses": sorted(carried), "reason": "", "top_sheet_crossings": crossings}


def rename_nets(project: Path, renames: dict[str, str]) -> dict[str, int]:
    """Give the board, its design rules and its net classes the schematic's new net names.

    What KiCad's Update PCB from Schematic does for a renamed net, and nothing
    else: a board names a net only as (net "NAME"); a design rule only inside
    a NetName comparison; a net class only as an exact pattern.
    """
    counts = {"board": 0, "rules": 0, "net_classes": 0}
    if not renames:
        return counts
    for board in project.glob("*.kicad_pcb"):
        source = board.read_text()
        for old, new in renames.items():
            before = '(net %s)' % _quoted(old)
            counts["board"] += source.count(before)
            source = source.replace(before, '(net %s)' % _quoted(new))
        board.write_text(source)
    for rules in project.glob("*.kicad_dru"):
        lines = rules.read_text().split("\n")
        for number, line in enumerate(lines):
            if line.lstrip().startswith("#"):
                continue  # a comment is a note, not a rule (review of #242)
            for old, new in renames.items():
                for quote in ("'", '"'):
                    pattern = re.compile(r"(NetName\s*[!=]=\s*)" + re.escape(quote + old + quote))
                    line, found = pattern.subn(lambda m: m.group(1) + quote + new + quote, line)
                    counts["rules"] += found
            lines[number] = line
        rules.write_text("\n".join(lines))
    for pro in project.glob("*.kicad_pro"):
        settings = json.loads(pro.read_text())
        patterns = (settings.get("net_settings") or {}).get("netclass_patterns") or []
        for item in patterns:
            if item.get("pattern") in renames:
                item["pattern"] = renames[item["pattern"]]
                counts["net_classes"] += 1
        assignments = (settings.get("net_settings") or {}).get("netclass_assignments") or {}
        for old, new in renames.items():
            if old in assignments:
                assignments[new] = assignments.pop(old)
                counts["net_classes"] += 1
        pro.write_text(json.dumps(settings, indent=2) + "\n")
    return counts


__all__ = ["HierarchyError", "connect_with_sheet_pins", "make_hierarchical", "rename_nets"]
