"""An Altium import made workable, mechanically (P0026, 4 Dec 2026).

Friedl imports an Altium project in KiCad himself (docs/ALTIUM_TO_KICAD_PROCEDURE.md, step 0).
On P0026 the board agent then spent 1,711 calls and never got the import onto the FireFli
library: the sheet links still named Altium's .SchDoc files, every resistor and capacitor was
matched by hand (125 searches), and the other 99 parts never reached the library at all.

What here has one correct answer is done here:

- repair_sheets: the root sheet's links point at the .kicad_sch files KiCad wrote, the other
  sheets become its children, and global labels that are the root's sheet pins become
  hierarchical labels (AL/X's own P0026 repair, made general). An import whose pages sit side
  by side with no root (the KiCad 10 same-file-name bug) is not guessed at: it needs the KiCad
  window, which is his step (procedure step 1).
- parts_off_library: every placed part not on a FireFli library part.
- passive_matches: each chip resistor and capacitor matched to a FireFli library part by value
  and size, its rated voltage and dielectric kept where the drawing gives them. Where nothing
  matches, or the drawing does not give what a match needs, it says what is missing and
  chooses nothing.
- option_parts: the 0 ohm links and jumpers, with the two nets each one joins and whether it
  is fitted, for him to decide which are fitted (P0026: the old designer marked nothing
  not-fitted, and 0 ohm links tied the 3V3, 5V and 12V rails together after assembly).
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

PASSIVE_PREFIXES = ('R', 'C')
SIZES = {'0201': '0201', '0402': '0402', '0603': '0603', '0805': '0805', '1206': '1206', '1210': '1210',
         '1812': '1812', '2010': '2010', '2512': '2512', '0603M': '0201', '1005': '0402', '1608': '0603',
         '2012': '0805', '3216': '1206', '3225': '1210', '4532': '1812', '5025': '2010', '6332': '2512'}
# The size names Friedl's FireFli catalogue uses, imperial first.
_IMPERIAL = ('0201', '0402', '0603', '0805', '1206', '1210', '1812', '2010', '2512')
_METRIC = {'1005': '0402', '1608': '0603', '2012': '0805', '3216': '1206', '3225': '1210', '4532': '1812',
           '5025': '2010', '6332': '2512'}


class ImportNeedsFriedl(Exception):
    """The import cannot be repaired without the KiCad window (his step)."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


# ---------------------------------------------------------------- values

def resistance(body: str) -> float | None:
    """Ohms from a drawing's value: 5k1, 4R7, 10E, 0E, 100R, 2.2k, 1M, 0 Ω, 10 ohm. None if not one."""
    value = str(body or '').strip().replace('Ω', '').replace('Ω', '').replace(' ', '')
    value = re.sub(r'(?i)ohms?$', '', value)
    match = re.fullmatch(r'(\d+)([RrEeKkMm])(\d+)', value)
    if match:
        scale = {'r': 1, 'e': 1, 'k': 1e3, 'm': 1e6}[match.group(2).lower()]
        return float('%s.%s' % (match.group(1), match.group(3))) * scale
    match = re.fullmatch(r'(\d+(?:\.\d+)?)([RrEeKkM]?)', value)
    if match:
        scale = {'': 1, 'r': 1, 'e': 1, 'k': 1e3, 'm': 1e6}[match.group(2).lower() if match.group(2) != 'M' else 'm']
        return float(match.group(1)) * scale
    return None


def capacitance_pf(body: str) -> float | None:
    """Picofarads from a drawing's value: 100nF, 1uF, 4.7µF, 22p, 10n, 4u7. None if not one."""
    value = str(body or '').strip().replace('µ', 'u').replace('μ', 'u').replace(' ', '')
    value = re.sub(r'(?i)f$', '', value)
    scale = {'p': 1, 'n': 1e3, 'u': 1e6, 'm': 1e9}
    match = re.fullmatch(r'(\d+)([pnum])(\d+)', value)
    if match:
        return float('%s.%s' % (match.group(1), match.group(3))) * scale[match.group(2)]
    match = re.fullmatch(r'(\d+(?:\.\d+)?)([pnum])', value)
    if match:
        return float(match.group(1)) * scale[match.group(2)]
    return None


def volts(body: str) -> float | None:
    match = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*[Vv]\s*', str(body or ''))
    return float(match.group(1)) if match else None


def size_of(footprint: str, fields: dict[str, str]) -> str | None:
    """A chip part's size (imperial, as the catalogue names it) from its fields or footprint name."""
    for name, value in fields.items():
        if re.search(r'(?i)case|package|size', name):
            found = _size_in(value)
            if found:
                return found
    return _size_in(footprint.split(':')[-1])


def _size_in(body: str) -> str | None:
    for code in re.findall(r'(?<!\d)(\d{4})(?!\d)', str(body or '')):
        if code in _IMPERIAL:
            return code
        if code in _METRIC:
            return _METRIC[code]
    return None


# ---------------------------------------------------------------- sheets

_SHEET_BLOCK = re.compile(r'^\t\(sheet\n.*?^\t\)\n', re.M | re.S)
_LABEL_BLOCK = re.compile(r'^\t\(global_label "((?:[^"\\]|\\.)*)"\n.*?^\t\)\n', re.M | re.S)


def repair_sheets(project: Path, board_stem: str) -> dict[str, Any]:
    """Make an import's root sheet the project's root with its pages as children, in place.

    Returns what was done. Raises ImportNeedsFriedl when the pages have no root sheet joining
    them (side by side, the KiCad 10 same-file-name bug), or a link names a page that is not
    there: those need the KiCad window (procedure step 1)."""
    pro_path = project / (board_stem + '.kicad_pro')
    pro = json.loads(pro_path.read_text())
    top = (pro.get('schematic') or {}).get('top_level_sheets') or []
    files = [entry.get('filename') for entry in top]
    if len(set(files)) != len(files):
        raise ImportNeedsFriedl('two top-level pages share one file name (KiCad 10 import bug): save each '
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
        raise ImportNeedsFriedl('the pages sit side by side with no root sheet joining them: KiCad joins '
                                'them only in its window (procedure step 1)')
    if len(roots) > 1:
        raise ImportNeedsFriedl('more than one page holds sheet symbols: %s' % ', '.join(e['filename'] for e in roots))
    root_entry = roots[0]
    root_text = (project / root_entry['filename']).read_text()
    root_uuid = re.search(r'^\t\(uuid "([^"]+)"\)', root_text, re.M).group(1)
    blocks = _SHEET_BLOCK.findall(root_text)
    children, page = [], 2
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
            raise ImportNeedsFriedl('the root links to %s, which the import did not save' % link)
        if source is root_entry:
            raise ImportNeedsFriedl('the root sheet links to itself (%s)' % link)
        changed = block.replace('"Sheetfile" "%s"' % link, '"Sheetfile" "%s"' % target)
        changed = re.sub(r'\(path "/"\n(\t+)\(page "[^"]*"\)',
                         lambda m, n=page: '(path "/%s"\n%s(page "%d")' % (root_uuid, m.group(1), n), changed)
        page += 1
        new_root = new_root.replace(block, changed)
        child = (project / source['filename']).read_text()
        child = child.replace('(path "/%s"' % source['uuid'], '(path "/%s/%s"' % (root_uuid, sheet_uuid))
        converted: list[str] = []

        def hierarchical(match, pins=pins, converted=converted):
            body, name = match.group(0), match.group(1)
            if name not in pins:
                return body
            converted.append(name)
            body = re.sub(r'^\t\t\(property "Intersheetrefs".*?^\t\t\)\n', '', body, flags=re.M | re.S)
            return body.replace('\t(global_label', '\t(hierarchical_label', 1)
        child = _LABEL_BLOCK.sub(hierarchical, child)
        child = re.sub(r'\n\t\(sheet_instances\n.*?^\t\)\n', '\n', child, flags=re.M | re.S)
        written[target] = child
        children.append({'page': target, 'from': source['filename'], 'sheet_pins': len(pins),
                         'labels_made_hierarchical': len(set(converted)),
                         'pins_without_label': sorted(pins - set(converted))[:20]})
    new_root = new_root.replace('(path "/%s"' % root_entry['uuid'], '(path "/%s"' % root_uuid)
    new_root = re.sub(r'(\(sheet_instances\n\t\t\(path "/"\n\t\t\t\(page ")[^"]*', r'\g<1>1', new_root)
    root_file = board_stem + '.kicad_sch'
    sources = {entry['filename'] for entry in top}
    for name in sources:
        if name not in written and name != root_file:
            (project / name).unlink()
    for name, body in written.items():
        (project / name).write_text(body)
    (project / root_file).write_text(new_root)
    pro['schematic']['top_level_sheets'] = [{'filename': root_file, 'name': 'Root', 'uuid': root_uuid}]
    pro_path.write_text(json.dumps(pro, indent=2))
    return {'repaired': True, 'root': root_file, 'was': root_entry['filename'], 'children': children}


# ---------------------------------------------------------------- parts

def _placed_parts(project: Path) -> dict[str, dict[str, Any]]:
    """Each placed part by reference: library ID, fields and whether it is fitted."""
    from alx.providers.kicad import sexpr
    parts: dict[str, dict[str, Any]] = {}
    for sheet in sorted(project.glob('*.kicad_sch')):
        root = sexpr(sheet.read_text(errors='replace'))
        for symbol in root.named('symbol'):
            lib_id = [str(n.children[1]) for n in symbol.named('lib_id') if len(n.children) > 1]
            fields: dict[str, str] = {}
            for node in symbol.named('property'):
                if len(node.children) > 2:
                    fields.setdefault(str(node.children[1]), str(node.children[2]))
            ref = fields.get('Reference', '')
            if not lib_id or not ref or ref.startswith('#'):
                continue
            dnp = any(len(n.children) > 1 and str(n.children[1]) == 'yes' for n in symbol.named('dnp'))
            parts.setdefault(ref, {'ref': ref, 'lib_id': lib_id[0], 'fields': fields, 'dnp': dnp,
                                   'sheet': sheet.name})
    return parts


def _value(fields: dict[str, str]) -> str:
    value = fields.get('Value', '')
    if '${' in value:
        value = fields.get('ALTIUM_VALUE', '') or value
    return value


def parts_off_library(project: Path) -> list[dict[str, Any]]:
    """Every placed part that is not a FireFli library part: what it is and what it is drawn on."""
    out = []
    for ref, part in sorted(_placed_parts(project).items(), key=lambda item: _ref_key(item[0])):
        if part['lib_id'].startswith('FireFli_') or part['lib_id'].startswith('power:'):
            continue
        fields = part['fields']
        out.append({'ref': ref, 'lib_id': part['lib_id'], 'value': _value(fields),
                    'footprint': fields.get('Footprint', ''), 'dnp': part['dnp'],
                    'chip_passive': _chip_passive(ref, fields) is not None})
    return out


def _ref_key(ref: str):
    match = re.fullmatch(r'([A-Za-z_]*)(\d*)(.*)', ref)
    prefix, number, rest = match.groups() if match else (ref, '', '')
    return (prefix, int(number) if number else -1, rest)


def _chip_passive(ref: str, fields: dict[str, str]) -> tuple[str, float, str] | None:
    """(R or C, value in ohms or pF, size) for a chip resistor or capacitor; None for anything else
    (a radial electrolytic or a thermistor named R is another part, not a chip passive)."""
    kind = re.match(r'[A-Za-z]+', ref)
    kind = kind.group(0) if kind else ''
    if kind not in PASSIVE_PREFIXES:
        return None
    size = size_of(fields.get('Footprint', ''), fields)
    value = _value(fields)
    amount = resistance(value) if kind == 'R' else capacitance_pf(value)
    if size is None or amount is None:
        return None
    return kind, amount, size


def _voltage(fields: dict[str, str]) -> float | None:
    for name, value in fields.items():
        if re.search(r'(?i)volt', name):
            found = volts(value)
            if found is not None:
                return found
    return None


def _dielectric(fields: dict[str, str]) -> str | None:
    for name, value in fields.items():
        if re.search(r'(?i)dielectric|ceramic type|temperature coefficient', name):
            body = value.upper().replace('NP0', 'C0G').replace('NPO', 'C0G')
            for kind in ('C0G', 'X7R', 'X5R', 'X7S', 'X6S', 'Y5V'):
                if kind in body:
                    return kind
    return None


def _tolerance(fields: dict[str, str]) -> float | None:
    for name, value in fields.items():
        if re.search(r'(?i)toleran', name):
            match = re.search(r'(\d+(?:\.\d+)?)\s*%', value)
            if match:
                return float(match.group(1))
    return None


def _catalogue(library: Path, name: str) -> list[dict[str, str]]:
    path = library / 'catalogue' / (name + '.csv')
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def _number(body: str) -> float | None:
    match = re.match(r'\s*(\d+(?:\.\d+)?)', str(body or ''))
    return float(match.group(1)) if match else None


def passive_matches(project: Path, library: Path) -> dict[str, Any]:
    """Every chip resistor and capacitor not yet on a FireFli part, matched by value and size.

    swaps: groups ready for swap_part (refs, the FireFli part, and what it was matched on).
    unmatched: groups with nothing in the library that meets what the drawing asks, saying what is
    missing; a capacitor with no rated voltage on the drawing is matched only when the library
    has one part of that value and size (otherwise the rail decides, which is AL/X's to judge)."""
    resistors = _catalogue(library, 'FireFli_Resistors')
    capacitors = _catalogue(library, 'FireFli_Capacitors')
    groups: dict[tuple, list[str]] = {}
    asks: dict[tuple, dict[str, Any]] = {}
    for ref, part in _placed_parts(project).items():
        if part['lib_id'].startswith('FireFli_'):
            continue
        found = _chip_passive(ref, part['fields'])
        if found is None:
            continue
        kind, amount, size = found
        fields = part['fields']
        key = (kind, amount, size, _voltage(fields), _dielectric(fields), _tolerance(fields))
        groups.setdefault(key, []).append(ref)
        asks[key] = {'value': _value(fields), 'size': size}
    swaps, unmatched = [], []
    for key, refs in sorted(groups.items(), key=lambda item: (item[0][0], item[0][1], item[0][2])):
        kind, amount, size, rated, dielectric, tolerance = key
        refs = sorted(refs, key=_ref_key)
        asked = dict(asks[key], refs=refs)
        if rated is not None:
            asked['voltage'] = '%g V' % rated
        if dielectric:
            asked['dielectric'] = dielectric
        if tolerance is not None:
            asked['tolerance'] = '%g %%' % tolerance
        if kind == 'R':
            fits = [row for row in resistors if row['Package'].startswith(size) and _row_ohms(row) is not None
                    and abs(_row_ohms(row) - amount) <= 1e-9 * max(amount, 1)]
            if tolerance is not None:
                fits = [row for row in fits if (_number(row['Tolerance'].lstrip('±')) or 100) <= tolerance]
            # A thick-film part where the drawing asks no better than 1 %: the precision series only
            # where it asks for one (P0005's rule).
            fits.sort(key=lambda row: (_number(row['Tolerance'].lstrip('±')) or 100) < 1)
        else:
            fits = [row for row in capacitors if row['Package'].startswith(size)
                    and capacitance_pf(row['Capacitance']) is not None
                    and abs(capacitance_pf(row['Capacitance']) - amount) <= 1e-6 * amount]
            if rated is not None:
                fits = [row for row in fits if (_number(row['Voltage']) or 0) >= rated]
            if dielectric == 'C0G':
                fits = [row for row in fits if row['Dielectric'] == 'C0G']
            elif dielectric == 'X5R':
                fits = [row for row in fits if row['Dielectric'] in ('X5R', 'X7R')]
            elif dielectric:
                fits = [row for row in fits if row['Dielectric'] == dielectric]
            fits.sort(key=lambda row: (row['Dielectric'] != (dielectric or row['Dielectric']),
                                       _number(row['Voltage']) or 0))
            if rated is None and len({row['MPN'] for row in fits}) > 1:
                asked['needs'] = ('the drawing gives no rated voltage and the library has %s at this value and '
                                  'size: the rail it sits on decides' % ', '.join(
                                      '%s (%s, %s)' % (r['MPN'], r['Voltage'], r['Dielectric']) for r in fits))
                unmatched.append(asked)
                continue
        if not fits:
            asked['needs'] = ('no FireFli capacitor of this value and size%s: add one with add_passive from '
                              'find_part\'s JLC candidates' % (' meeting its rating' if rated is not None or dielectric
                                                               else '') if kind == 'C'
                              else 'no FireFli resistor of this value and size%s in the library' % (
                                  ' and tolerance' if tolerance is not None else ''))
            unmatched.append(asked)
            continue
        row = fits[0]
        swaps.append({'refs': refs, 'part': _symbol_of(row, kind), 'mpn': row['MPN'], 'matched_on': asked})
    return {'swaps': swaps, 'unmatched': unmatched,
            'counted': sum(len(refs) for refs in groups.values())}


def _row_ohms(row: dict[str, str]) -> float | None:
    """A catalogue row's resistance: its first word ("0Ω (<50 mΩ)" is a 0 ohm jumper)."""
    words = row.get('Resistance', '').split()
    return resistance(words[0]) if words else None


def _symbol_of(row: dict[str, str], kind: str) -> str:
    """The library symbol of a catalogue row: the FireFli library and the part number."""
    return '%s:%s' % ('FireFli_Resistors' if kind == 'R' else 'FireFli_Capacitors', row['MPN'])


# ---------------------------------------------------------------- option parts

def option_parts(project: Path, board_text: str) -> list[dict[str, Any]]:
    """Every 0 ohm link and jumper with the nets its pads join (from the board) and whether it is
    fitted. Which are fitted is his decision: listed, never chosen."""
    from alx.providers.kicad_index import board_index
    pads: dict[str, dict[str, str]] = {}
    for item in board_index(board_text)['objects']:
        if item.get('kind') == 'pad' and item.get('ref'):
            pads.setdefault(item['ref'], {})[str(item.get('number', ''))] = item.get('net') or ''
    out = []
    for ref, part in sorted(_placed_parts(project).items(), key=lambda item: _ref_key(item[0])):
        prefix = re.match(r'[A-Za-z]+', ref)
        prefix = prefix.group(0) if prefix else ''
        value = _value(part['fields'])
        link = (prefix == 'R' and resistance(value) == 0) or prefix in ('JP', 'SJ', 'J0')
        if not link:
            continue
        nets = sorted({net for net in pads.get(ref, {}).values() if net})
        out.append({'ref': ref, 'value': value, 'nets': nets, 'fitted': not part['dnp'],
                    'sheet': part['sheet']})
    return out


# ---------------------------------------------------------------- parts taken from the import

# Fields a FireFli part carries (convert/extract.py): the symbol keeps these and the three below.
KEEP_FIELDS = ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description')
EXTRA_FIELDS = ('Manufacturer', 'MPN', 'LCSC')
PART_DATA = ('library', 'mpn', 'manufacturer', 'description', 'datasheet', 'lcsc')
# Altium mechanical layers arrive as User.N, numbered differently per design: in a library
# footprint they are fabrication drawing.
USER_LAYER = re.compile(r'\(layer "User\.\d+"\)')


def _block_end(body: str, start: int) -> int:
    depth, i, quoted = 0, start, False
    while i < len(body):
        c = body[i]
        if quoted:
            if c == '\\':
                i += 1
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError('unbalanced block')


def _string_end(body: str, i: int) -> int:
    i += 1
    while body[i] != '"':
        i += 2 if body[i] == '\\' else 1
    return i + 1


def _children(body: str, start: int) -> list[tuple[int, int]]:
    out, i, end = [], start + 1, _block_end(body, start)
    while i < end - 1:
        if body[i] == '(':
            j = _block_end(body, i)
            out.append((i, j))
            i = j
        elif body[i] == '"':
            i = _string_end(body, i)
        else:
            i += 1
    return out


def _head(body: str, start: int) -> str:
    j = start + 1
    while body[j] not in ' \n\t()':
        j += 1
    return body[start + 1:j]


def _first_string(body: str, start: int) -> str:
    i = body.index('"', start)
    return body[i + 1:_string_end(body, i) - 1]


def _esc(body: str) -> str:
    return str(body).replace('\\', '\\\\').replace('"', '\\"')


def part_name(mpn: str) -> str:
    """A library part's name from its part number (convert/extract.py: / , \\ and spaces to _)."""
    return re.sub(r'[/,\\ ]', '_', mpn.strip())


def _with_fields(block: str, data: dict[str, str], indent: str) -> str:
    """A library symbol with only FireFli's fields, their values from data."""
    out, pos = [], 0
    for start, end in [(a, b) for a, b in _children(block, 0) if _head(block, a) == 'property']:
        name = _first_string(block, start)
        out.append(block[pos:start])
        if name in KEEP_FIELDS:
            piece = block[start:end]
            if name != 'Reference':
                match = re.match(r'(\(property "(?:[^"\\]|\\.)*" )"(?:[^"\\]|\\.)*"', piece)
                piece = match.group(1) + '"%s"' % _esc(data[name]) + piece[match.end():]
            out.append(piece)
            if name == 'Description':
                for extra in EXTRA_FIELDS:
                    out.append('\n%s(property "%s" "%s"\n%s\t(at 0 0 0)\n%s\t(hide yes)\n%s\t(effects (font (size 1.27 1.27)))\n%s)'
                               % (indent, extra, _esc(data[extra]), indent, indent, indent, indent))
        else:
            out[-1] = out[-1].rstrip(' \t\n')
        pos = end
    out.append(block[pos:])
    return ''.join(out)


def import_symbol(project: Path, ref: str, name: str, data: dict[str, str]) -> str:
    """The FireFli library symbol for a part as the import drew it: its cached drawing renamed after
    the part number, with only FireFli's fields (convert/extract.py, made a function)."""
    for sheet in sorted(project.glob('*.kicad_sch')):
        body = sheet.read_text(encoding='utf-8')
        root = body.index('(kicad_sch')
        for start, end in _children(body, root):
            if _head(body, start) != 'symbol':
                continue
            block = body[start:end]
            if not re.search(r'\(property "Reference" "%s"' % re.escape(ref), block):
                continue
            key = (re.search(r'\(lib_name "([^"]+)"', block) or re.search(r'\(lib_id "([^"]+)"', block)).group(1)
            cache_at = body.index('(lib_symbols')
            cache = {_first_string(body, a): body[a:b] for a, b in _children(body, cache_at)
                     if _head(body, a) == 'symbol'}
            if key not in cache:
                raise ValueError('%s: its drawing %s is not in the sheet\'s symbol cache' % (ref, key))
            drawing = cache[key]
            base = key.split(':')[-1]
            drawing = drawing.replace('(symbol "%s"' % key, '(symbol "%s"' % name, 1)
            drawing = drawing.replace('(symbol "%s_' % base, '(symbol "%s_' % name)
            drawing = _with_fields(drawing, data, '\t\t')
            prefix = re.match(r'[A-Za-z]+', ref).group(0)
            drawing = re.sub(r'\(property "Reference" "[^"]*"', '(property "Reference" "%s"' % prefix, drawing, count=1)
            # Cache blocks sit two tabs deep, library symbols one.
            return '\n'.join(line[1:] if line.startswith('\t') else line for line in drawing.split('\n'))
    raise ValueError('%s is not on the schematic' % ref)


def add_symbol(library_file: Path, name: str, block: str) -> None:
    """Put one symbol into a FireFli symbol library file, replacing one of the same name."""
    body = library_file.read_text(encoding='utf-8') if library_file.is_file() else ''
    existing: dict[str, str] = {}
    if body:
        existing = {_first_string(body, a): body[a:b] for a, b in _children(body, 0) if _head(body, a) == 'symbol'}
    existing[name] = block
    body = ''.join('\t%s\n' % item for _key, item in sorted(existing.items()))
    library_file.write_text('(kicad_symbol_lib\n\t(version 20231120)\n\t(generator "firefli_lib")\n' + body + ')\n',
                            encoding='utf-8')


def tidy_footprint(body: str, name: str) -> str:
    """A footprint saved from the board, named after the part, Altium's mechanical layers on F.Fab."""
    body = re.sub(r'^\(footprint "(?:[^"\\]|\\.)*"', '(footprint "%s"' % _esc(name), body, count=1)
    return USER_LAYER.sub('(layer "F.Fab")', body)


def add_catalogue_row(catalogue: Path, row: dict[str, str]) -> None:
    """One part's line in its library's catalogue, by MPN, keeping the file's own columns."""
    rows, columns = {}, ['Reference', 'Value', 'Footprint', 'Datasheet', 'Description', 'Manufacturer', 'MPN',
                         'LCSC', 'Note']
    if catalogue.is_file():
        with catalogue.open(newline='', encoding='utf-8') as stream:
            reader = csv.DictReader(stream)
            columns = list(reader.fieldnames or columns)
            rows = {item['MPN']: item for item in reader}
    for name in row:
        if name not in columns:
            columns.append(name)
    rows[row['MPN']] = {**rows.get(row['MPN'], {}), **row}
    with catalogue.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows[key] for key in sorted(rows))


def same_drawing(project: Path, refs: list[str]) -> str | None:
    """Why these parts cannot be one library part (different drawings or footprints), or None."""
    parts = _placed_parts(project)
    missing = [ref for ref in refs if ref not in parts]
    if missing:
        return 'not on the schematic: %s' % ', '.join(missing)
    drawings = {(parts[ref]['lib_id'], parts[ref]['fields'].get('Footprint', '')) for ref in refs}
    if len(drawings) > 1:
        return ('these are drawn on %d different symbols or footprints; take them as separate parts: %s'
                % (len(drawings), '; '.join('%s %s' % pair for pair in sorted(drawings))))
    return None


__all__ = ['ImportNeedsFriedl', 'add_catalogue_row', 'add_symbol', 'import_symbol', 'part_name', 'same_drawing',
           'tidy_footprint', 'capacitance_pf', 'option_parts', 'parts_off_library', 'passive_matches',
           'repair_sheets', 'resistance', 'size_of', 'volts']
