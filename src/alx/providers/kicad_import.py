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

import json
import re
from pathlib import Path
from typing import Any

from alx.providers.kicad_library_parts import FIELDS, is_firefli, part_name, ref_order
from alx.providers.kicad_parts import catalogue_rows, value_of
from alx.providers.kicad_swap import placed_parts

PASSIVE_PREFIXES = ('R', 'C')


# ---------------------------------------------------------------- values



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
    from alx.providers.kicad_passives import CHIP_METRIC
    metric = {name: size for size, name in CHIP_METRIC.items()}
    for code in re.findall(r'(?<!\d)(\d{4})(?!\d)', str(body or '')):
        if code in CHIP_METRIC:
            return code
        if code in metric:
            return metric[code]
    return None


# ---------------------------------------------------------------- sheets

# ---------------------------------------------------------------- parts


def _value(fields: dict[str, str]) -> str:
    value = fields.get('Value', '')
    if '${' in value:
        value = fields.get('ALTIUM_VALUE', '') or value
    return value


def parts_off_library(project: Path) -> list[dict[str, Any]]:
    """Every placed part that is not a FireFli library part: what it is and what it is drawn on."""
    out = []
    for ref, part in sorted(placed_parts(project).items(), key=lambda item: ref_order(item[0])):
        if is_firefli(part['lib_id']) or part['lib_id'].startswith('power:') or part['fields'].get('in_bom') == 'no':
            continue
        fields = part['fields']
        out.append({'ref': ref, 'lib_id': part['lib_id'], 'value': _value(fields),
                    'footprint': fields.get('Footprint', ''), 'dnp': part['dnp'],
                    'chip_passive': _chip_passive(ref, fields) is not None})
    return out



def _chip_passive(ref: str, fields: dict[str, str]) -> tuple[str, float, str] | None:
    """(R or C, value in ohms or pF, size) for a chip resistor or capacitor; None for anything else
    (a radial electrolytic or a thermistor named R is another part, not a chip passive)."""
    kind = re.match(r'[A-Za-z]+', ref)
    kind = kind.group(0) if kind else ''
    if kind not in PASSIVE_PREFIXES:
        return None
    size = size_of(fields.get('Footprint', ''), fields)
    value = _value(fields)
    amount = value_of(value)
    if amount is not None and kind == 'C':
        amount *= 1e12   # in pF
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


def _tolerance(fields: dict[str, str], amount: float) -> float | None:
    """The tolerance the drawing asks for, in percent; '±0.25pF' on a capacitor as its share of the value."""
    for name, value in fields.items():
        if re.search(r'(?i)toleran', name):
            found = _as_percent(value, amount)
            if found is not None:
                return found
    return None



def _tolerance_percent(row: dict[str, str], amount: float) -> float | None:
    """A catalogue row's tolerance in percent (see _as_percent)."""
    return _as_percent(row.get('Tolerance', ''), amount)


def _as_percent(text: str, amount: float) -> float | None:
    """A tolerance in percent: '±1%' is 1; a C0G part's '±0.25 pF' is that share of its value (amount,
    in pF). None when none is stated."""
    given = str(text or '').strip().lstrip('±+/-').strip()
    number = _number(given)
    if number is None:
        return None
    if re.search(r'(?i)pf\s*$', given):
        return number / amount * 100 if amount else None
    return number if given.endswith('%') else None


def _number(body: str) -> float | None:
    match = re.match(r'\s*(\d+(?:\.\d+)?)', str(body or ''))
    return float(match.group(1)) if match else None


def passive_matches(project: Path, library: Path) -> dict[str, Any]:
    """Every chip resistor and capacitor not yet on a FireFli part, matched by value and size.

    swaps: groups ready for swap_part (refs, the FireFli part, and what it was matched on).
    unmatched: groups with nothing in the library that meets what the drawing asks, saying what is
    missing; a capacitor with no rated voltage on the drawing is matched only when the library
    has one part of that value and size (otherwise the rail decides, which is AL/X's to judge)."""
    resistors = catalogue_rows(library, 'FireFli_Resistors')
    capacitors = catalogue_rows(library, 'FireFli_Capacitors')
    groups: dict[tuple, list[str]] = {}
    asks: dict[tuple, dict[str, Any]] = {}
    for ref, part in placed_parts(project).items():
        if is_firefli(part['lib_id']):
            continue
        found = _chip_passive(ref, part['fields'])
        if found is None:
            continue
        kind, amount, size = found
        fields = part['fields']
        key = (kind, amount, size, _voltage(fields), _dielectric(fields), _tolerance(fields, amount))
        groups.setdefault(key, []).append(ref)
        asks[key] = {'value': _value(fields), 'size': size}
    swaps, unmatched = [], []
    for key, refs in sorted(groups.items(), key=lambda item: (item[0][0], item[0][1], item[0][2])):
        kind, amount, size, rated, dielectric, tolerance = key
        refs = sorted(refs, key=ref_order)
        asked = dict(asks[key], refs=refs)
        if rated is not None:
            asked['voltage'] = '%g V' % rated
        if dielectric:
            asked['dielectric'] = dielectric
        if tolerance is not None:
            asked['tolerance'] = '%g %%' % tolerance
        if kind == 'R':
            fits = [row for row in resistors if row['Package'].startswith(size) and value_of(row['Value']) is not None
                    and abs(value_of(row['Value']) - amount) <= 1e-9 * max(amount, 1)]
            if tolerance is not None and amount != 0:   # a 0 ohm jumper has no tolerance
                fits = [row for row in fits if (_tolerance_percent(row, amount) or 100) <= tolerance]
            # A thick-film part where the drawing asks no better than 1 %: the precision series only
            # where it asks for one (P0005's rule).
            fits.sort(key=lambda row: (_number(row['Tolerance'].lstrip('±')) or 100) < 1)
        else:
            fits = [row for row in capacitors if row['Package'].startswith(size) and value_of(row['Value']) is not None
                    and abs(value_of(row['Value']) * 1e12 - amount) <= 1e-6 * amount]
            if rated is not None:
                fits = [row for row in fits if (_number(row['Voltage']) or 0) >= rated]
            if tolerance is not None:
                # A tolerance the catalogue cannot state is not taken to meet the drawing (PR #259 review:
                # a capacitor asked for at 1 % could be matched to a 10 % part).
                fits = [row for row in fits if (_tolerance_percent(row, amount) or 100) <= tolerance]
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
            what = 'capacitor' if kind == 'C' else 'resistor'
            if kind == 'C':
                short = (' meeting its rating, dielectric and tolerance'
                         if rated is not None or dielectric or tolerance is not None else '')
            else:
                short = ' and tolerance' if tolerance is not None else ''
            asked['needs'] = ('no FireFli %s of this value and size%s: take one from his range (find_part\'s '
                              'jlc_candidates); when that holds none, search_jlc for a replacement of any brand '
                              'and offer him the closest; then add_passive it with its looked-up data'
                              % (what, short))
            unmatched.append(asked)
            continue
        row = fits[0]
        swaps.append({'refs': refs, 'part': _symbol_of(row, kind), 'mpn': row['MPN'], 'matched_on': asked})
    return {'swaps': swaps, 'unmatched': unmatched,
            'counted': sum(len(refs) for refs in groups.values())}



def _symbol_of(row: dict[str, str], kind: str) -> str:
    """The library symbol of a catalogue row: the FireFli library and the part number."""
    return '%s:%s' % ('FireFli_Resistors' if kind == 'R' else 'FireFli_Capacitors', row['MPN'])


# ---------------------------------------------------------------- intake of the other parts

# Where an import keeps a part's number, maker and datasheet: KiCad's and FireFli's own fields,
# then Altium's vault fields (P0026: MANUFACTURER PART NUMBER, PARTNUMBER, COMPONENTLINK1URL).
MPN_FIELDS = ('MPN', 'MANUFACTURER PART NUMBER', 'Manufacturer Part Number', 'PARTNUMBER', 'PART NUMBER')
MAKER_FIELDS = ('Manufacturer', 'MANUFACTURER', 'MANUFACTURER NAME', 'Manufacturer Name')


# Parts that have no part number of their own: their value names a rail or a hole, never a part
# (P0026 rerun: test points TP 3V3, 5Viso, 3V3iso and 12V became four library parts).
GENERIC_LETTERS = ('TP', 'MH', 'H', 'FID')
# What a field holds when there is no part number (P0026: MPN "NA" became a library part NA).
PLACEHOLDERS = ('na', 'n/a', 'none', 'tbd', 'tba', '-', '--', 'dnp', 'nf', 'not fitted', '?')


def not_a_part(ref: str, fields: dict[str, str]) -> str | None:
    """'hole' or 'test_pad' for what an import draws as a part but is only copper and a drill
    (Friedl, 4 Dec 2026: mounting holes are not parts, they are holes; P0026's MH1-MH4 and TP1-TP10
    were left off the library stretch after stretch). Anything else is a part: None."""
    letters = _letters(ref)
    said = ' '.join(str(fields.get(name) or '') for name in ('Value', 'Description')).casefold()
    if letters in ('MH', 'H') or re.search(r'mounting\s*hole', said):
        return 'hole'
    if letters == 'TP' or re.search(r'test\s*(point|pad)', said):
        return 'test_pad'
    return None


# How Altium's vault names a footprint drawn from a maker's datasheet: FP-<part>-MFG
# (FP-LTST-C190GKT-MFG). Other names (MY_1X08, SOIC127P600X175-8N) name a package, not a part.
_MAKER_FOOTPRINT = re.compile(r'(?i)FP-([A-Z0-9][A-Z0-9.+-]{4,}?)-MFG')


def footprint_part(footprint: str) -> str:
    """The part number an imported footprint is named after (LTST-C190GKT), or ''. A hint beside a
    part the import names no number for, never its number: P0026's blue and red LEDs sit on the
    green one's footprint."""
    found = _MAKER_FOOTPRINT.fullmatch(str(footprint or '').split(':')[-1].strip())
    name = found.group(1) if found else ''
    return name if re.search(r'[A-Za-z]', name) and re.search(r'\d', name) and not common_package(name) else ''


def _net_key(name: str) -> str:
    return re.sub(r'^[+/~]+', '', str(name).rsplit('/', 1)[-1]).casefold()


def import_data(fields: dict[str, str], ref: str = '', nets: frozenset = frozenset()) -> dict[str, str]:
    """A part's number, maker, datasheet and description as the import carries them (4 Dec 2026,
    Friedl: take the client's parts as they are, then check them; AL/X looked each one up and
    took none of 99). A value that is one word of letters and digits is the part number when no
    field names one (SMF3.3, ECA1VHG472); a description ("BLUE LED 0603") is not."""
    def first(names):
        return next((str(fields[name]).strip() for name in names if str(fields.get(name) or '').strip()), '')
    mpn = first(MPN_FIELDS).strip('\'"` ')
    if mpn.casefold() in PLACEHOLDERS:
        mpn = ''
    value = _value(fields).strip().strip('\'"` ')
    # One word of letters and digits (SMF3.3), or a long catalogue number (691322110002, 43650-0201).
    generic = _letters(ref) in GENERIC_LETTERS or _net_key(value) in nets
    if not mpn and not generic and (re.fullmatch(r'(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9.+/_#,-]{3,}', value)
                                    or re.fullmatch(r'\d[\d-]{6,}\d', value)):
        mpn = value
    links = sorted((name for name in fields if re.fullmatch(r'COMPONENTLINK\d+URL', name)),
                   key=lambda name: (not re.search(r'(?i)data', fields.get(name.replace('URL', 'DESCRIPTION'), '')),
                                     name))
    datasheet = str(fields.get('Datasheet') or '').strip()
    if not re.match(r'(?i)https?://', datasheet):
        datasheet = next((str(fields[name]).strip() for name in links
                          if re.match(r'(?i)https?://', str(fields[name]).strip())), '')
    return {'mpn': mpn, 'manufacturer': first(MAKER_FIELDS), 'datasheet': datasheet,
            'description': str(fields.get('Description') or '').strip() or value}


def _letters(ref: str) -> str:
    found = re.match(r'[A-Za-z]+', ref)
    return found.group(0).upper() if found else ''


def _key(mpn: str) -> str:
    return re.sub(r'[^A-Z0-9]', '', mpn.upper())


def library_rows(library: Path) -> dict[str, list[dict[str, str]]]:
    """Every FireFli catalogue's rows, by library name (FireFli_ICs, ...)."""
    out = {}
    for table in sorted((Path(library) / 'catalogue').glob('FireFli_*.csv')):
        out[table.stem] = catalogue_rows(library, table.stem)
    return out


def library_for(ref: str, rows: dict[str, list[dict[str, str]]]) -> str:
    """The FireFli library a reference letter belongs in, from where the library already keeps parts
    of that letter (Q and D in Semiconductors, J and P in Connectors); Misc when none has it."""
    letters = _letters(ref)
    counts = {name: sum(1 for row in table if _letters(row.get('Reference', '')) == letters)
              for name, table in rows.items()}
    best = max(counts, key=lambda name: (counts[name], name == 'FireFli_Misc'), default=None)
    return (best if best and counts[best] else 'FireFli_Misc').replace('FireFli_', '')


def _similar(mpn: str, rows: dict[str, list[dict[str, str]]], library: str) -> list[dict[str, str]]:
    """Library parts whose part number shares the base of this one (BSS123 for BSS123LT1G), for
    AL/X to judge: same part from another maker or packing, or not."""
    key = _key(mpn)
    out = []
    for name, table in rows.items():
        for row in table:
            other = _key(row.get('MPN', ''))
            common = len(next((key[:i] for i in range(min(len(key), len(other)), 0, -1) if key[:i] == other[:i]), ''))
            if other and other != key and common >= 5 and common >= 0.6 * min(len(key), len(other)):
                out.append({'part': '%s:%s' % (name, part_name(row['MPN'])), 'mpn': row['MPN'],
                            'description': row.get('Description', ''), 'footprint': row.get('Footprint', '')})
    return sorted(out, key=lambda row: row['part'])[:3]


def common_package(*names: str) -> str | None:
    """The common package a footprint is on, from its name or the part's description, or None."""
    from alx.contracts.kicad import COMMON_PACKAGES
    for label in names:
        for pattern in COMMON_PACKAGES:
            found = re.search(r'(?<![A-Za-z0-9])(%s)(?![A-Za-z0-9])' % pattern, str(label or ''), re.I)
            if found:
                return found.group(1).upper()
    # A chip size (an 0603 LED or ferrite bead) is as common as any of them.
    for label in names:
        size = _size_in(str(label or '').split(':')[-1])
        if size:
            return size
    return None


def _described(entry: dict[str, Any], rows: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    """Library parts of the same kind whose description shares the words that say what this one is
    (blue, 0603, LED; 4 pins, header; test point), for a part the import gives no number for. Which
    is right is AL/X's call (Law 2): offered, never chosen."""
    words = {w for w in re.findall(r'[a-z]+|\d+', ('%s %s' % (entry['value'], entry['description'])).casefold())
             if len(w) >= 3 or w.isdigit()}
    if _letters(entry['refs'][0]) == 'TP':
        words |= {'test', 'point'}
    table = rows.get('FireFli_' + entry['library'], [])
    scored = []
    for row in table:
        have = set(re.findall(r'[a-z]+|\d+', ('%s %s' % (row.get('Description', ''), row.get('Value', ''))).casefold()))
        score = len(words & have)
        if score >= 2:
            scored.append((-score, row['MPN'], {'part': '%s:%s' % ('FireFli_' + entry['library'], part_name(row['MPN'])),
                                                'mpn': row['MPN'], 'description': row.get('Description', ''),
                                                'footprint': row.get('Footprint', '')}))
    return [item for _score, _mpn, item in sorted(scored)[:3]]


def _segment_gap(box, a, b) -> float:
    """Distance from a box (x0, y0, x1, y1) to the segment a-b; 0 when they touch."""
    x0, y0, x1, y1 = box

    def point_gap(p):
        dx = max(x0 - p[0], 0.0, p[0] - x1)
        dy = max(y0 - p[1], 0.0, p[1] - y1)
        return (dx * dx + dy * dy) ** 0.5

    def to_segment(p):
        vx, vy = b[0] - a[0], b[1] - a[1]
        length = vx * vx + vy * vy
        t = 0.0 if not length else max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / length))
        qx, qy = a[0] + t * vx, a[1] + t * vy
        return ((p[0] - qx) ** 2 + (p[1] - qy) ** 2) ** 0.5

    # Sampled along the segment as well, so a segment crossing the box reads as touching it.
    steps = max(1, int((((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5) / 0.05))
    along = min(point_gap((a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps))
                for i in range(steps + 1))
    corners = min(to_segment(c) for c in ((x0, y0), (x0, y1), (x1, y0), (x1, y1)))
    return min(along, corners)


def _pad_box(pad, rotation) -> tuple:
    """A pad's extent as a box: its size turned with its part (a part at an odd angle is boxed by
    its longest side, never smaller than it is)."""
    w, h = (float(v) for v in pad.get('size') or (0, 0))
    turn = float(rotation or 0) % 180
    if abs(turn - 90) < 1:
        w, h = h, w
    elif turn > 1:
        w = h = max(w, h)
    x, y = (float(v) for v in pad['at'])
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def pad_room(index: dict, ref: str, size: tuple, clearance: float = 0.2) -> bool:
    """Whether a pad of size (w, h) fits where this test point's pad is, either way round, clear of
    every other net's copper on its side by the clearance (Friedl, 4 Dec 2026: his test hooks where
    they fit, otherwise a plain pad like the client's)."""
    objects = index['objects']
    part = next((o for o in objects if o['kind'] == 'part' and o.get('ref') == ref), None)
    own = [o for o in objects if o['kind'] == 'pad' and o.get('ref') == ref]
    if part is None or len(own) != 1:
        return False
    layer = 'B.Cu' if part.get('side') == 'B' else 'F.Cu'
    net = own[0].get('net') or None
    rotations = {o['ref']: o.get('rotation') for o in objects if o['kind'] == 'part'}

    def on_layer(layers):
        return layer in layers or '*.Cu' in layers or ('F&B.Cu' in layers)

    x, y = (float(v) for v in own[0]['at'])
    for w, h in (size, size[::-1]):
        box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        clear = True
        for o in objects:
            if o.get('ref') == ref or (net and o.get('net') == net):
                continue
            if o['kind'] == 'pad' and on_layer(o.get('layers') or ()):
                other = _pad_box(o, rotations.get(o.get('ref')))
                gap_x = max(other[0] - box[2], box[0] - other[2], 0.0)
                gap_y = max(other[1] - box[3], box[1] - other[3], 0.0)
                gap = (gap_x * gap_x + gap_y * gap_y) ** 0.5
            elif o['kind'] == 'track' and o.get('layer') == layer and o.get('start') and o.get('end'):
                gap = _segment_gap(box, o['start'], o['end']) - float(o.get('width') or 0) / 2
            elif o['kind'] == 'via' and on_layer(o.get('layers') or ('F.Cu', 'B.Cu')) or (
                    o['kind'] == 'via' and not o.get('layers')):
                gap = _segment_gap(box, o['at'], o['at']) - float(o.get('size') or 0) / 2
            else:
                continue
            if gap < clearance:
                clear = False
                break
        if clear:
            return True
    return False


def board_nets(board_text: str) -> frozenset:
    """The board's net names, as compared with a part's value (a test point valued 3V3)."""
    return frozenset(_net_key(name) for name in re.findall(r'\(net \d+ "((?:[^"\\]|\\.)*)"\)', board_text)
                     if name) | frozenset(_net_key(name) for name in re.findall(r'\(net "((?:[^"\\]|\\.)*)"\)', board_text))


def intake_plan(project: Path, library: Path | None, nets: frozenset = frozenset()) -> list[dict[str, Any]]:
    """The import's parts that are not resistors or capacitors and not on the FireFli library, one
    entry per part: its references (same part number, drawing and footprint), what the import says it
    is, the library it belongs in, and the FireFli part that already is it (same part number) or
    looks like it. A part the library already holds is used, never made again (Friedl, 4 Dec 2026:
    no ten different 10k 0603 resistors)."""
    rows = library_rows(library) if library is not None else {}
    index = {}
    for name, table in rows.items():
        for row in table:
            index.setdefault(_key(row.get('MPN', '')), '%s:%s' % (name, part_name(row.get('MPN', ''))))
    groups: dict[tuple, dict[str, Any]] = {}
    for ref, part in sorted(placed_parts(project).items(), key=lambda item: ref_order(item[0])):
        if (is_firefli(part['lib_id']) or part['lib_id'].startswith('power:') or _chip_passive(ref, part['fields'])
                or part['fields'].get('in_bom') == 'no'):
            continue
        data = import_data(part['fields'], ref, nets)
        kind = not_a_part(ref, part['fields'])
        if kind:
            # Holes and test pads are one entry each kind: none is a part to look up.
            key = (kind,)
            if key in groups:
                groups[key]['refs'].append(ref)
            else:
                groups[key] = {'refs': [ref], 'not_a_part': kind, 'mpn': '', 'value': _value(part['fields']),
                               'footprint': part['fields'].get('Footprint', ''), 'library': '', 'in_library': None,
                               'similar': [], 'missing': []}
            continue
        key = (part['lib_id'], part['drawing'], part['fields'].get('Footprint', ''), data['mpn'] or _value(part['fields']))
        if key in groups:
            groups[key]['refs'].append(ref)
            continue
        found = index.get(_key(data['mpn'])) if data['mpn'] else None
        groups[key] = {'refs': [ref], **data, 'value': _value(part['fields']),
                       'footprint': part['fields'].get('Footprint', ''), 'library': library_for(ref, rows),
                       'in_library': found,
                       'similar': [] if found else _similar(data['mpn'], rows, '') if data['mpn'] else None,
                       'missing': [name for name in ('mpn', 'manufacturer', 'datasheet') if not data[name]]}
        if not data['mpn'] and footprint_part(groups[key]['footprint']):
            groups[key]['footprint_names'] = footprint_part(groups[key]['footprint'])
    for entry in groups.values():
        if entry['similar'] is None:
            entry['similar'] = _described(entry, rows)
    return list(groups.values())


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
    for ref, part in sorted(placed_parts(project).items(), key=lambda item: ref_order(item[0])):
        prefix = re.match(r'[A-Za-z]+', ref)
        prefix = prefix.group(0) if prefix else ''
        value = _value(part['fields'])
        link = (prefix == 'R' and value_of(value) == 0) or prefix in ('JP', 'SJ', 'J0')
        if not link:
            continue
        nets = sorted({net for net in pads.get(ref, {}).values() if net})
        out.append({'ref': ref, 'value': value, 'nets': nets, 'fitted': not part['dnp'],
                    'sheet': part['sheet']})
    return out


# ---------------------------------------------------------------- parts taken from the import

# Fields a FireFli part carries (convert/extract.py): the symbol keeps these and the three below.
# A FireFli symbol keeps the first five of the library's fields from the drawing and adds the
# other three after its description.
KEEP_FIELDS, EXTRA_FIELDS = FIELDS[:5], FIELDS[5:]
PART_DATA = ('library', 'mpn', 'manufacturer', 'description', 'datasheet', 'lcsc')
# Altium mechanical layers arrive as User.N, numbered differently per design: in a library
# footprint they are fabrication drawing.
USER_LAYER = re.compile(r'\(layer "User\.\d+"\)')


def _esc(body: str) -> str:
    return json.dumps(str(body), ensure_ascii=False)[1:-1]


def _with_fields(block: str, data: dict[str, str], indent: str) -> str:
    """A library symbol with only FireFli's fields, their values from data."""
    from alx.providers.kicad import sexpr
    node = sexpr(block)
    out, pos = [], 0
    for item in node.named('property'):
        name = str(item.children[1]) if len(item.children) > 1 else ''
        out.append(block[pos:item.start])
        if name in KEEP_FIELDS:
            piece = block[item.start:item.end]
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
        pos = item.end
    out.append(block[pos:])
    return ''.join(out)


def import_symbol(project: Path, ref: str, name: str, data: dict[str, str]) -> str:
    """The FireFli library symbol for a part as the import drew it: its cached drawing renamed after
    the part number, with only FireFli's fields (convert/extract.py, made a function)."""
    from alx.providers.kicad import sexpr
    part = placed_parts(project).get(ref)
    if part is None:
        raise ValueError('%s is not on the schematic' % ref)
    sheet = project / part['sheet']
    body = sheet.read_text(encoding='utf-8')
    root = sexpr(body)
    placed = next(node for node in root.named('symbol')
                  if any(len(p.children) > 2 and p.children[1] == 'Reference' and p.children[2] == ref
                         for p in node.named('property')))
    named = placed.named('lib_name') or placed.named('lib_id')
    key = str(named[0].children[1])
    cache = {str(node.children[1]): body[node.start:node.end]
             for holder in root.named('lib_symbols') for node in holder.named('symbol')}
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


def in_library(symbols_text: str, name: str) -> bool:
    """Whether a symbol library already holds a symbol of this name."""
    return ('\n\t(symbol "%s"\n' % _esc(name)) in symbols_text


def tidy_footprint(body: str, name: str) -> str:
    """A footprint saved from the board, named after the part, Altium's mechanical layers on F.Fab."""
    body = re.sub(r'^\(footprint "(?:[^"\\]|\\.)*"', '(footprint "%s"' % _esc(name), body, count=1)
    return USER_LAYER.sub('(layer "F.Fab")', body)


def same_drawing(project: Path, refs: list[str]) -> str | None:
    """Why these parts cannot be one library part (different drawings or footprints), or None."""
    parts = placed_parts(project)
    missing = [ref for ref in refs if ref not in parts]
    if missing:
        return 'not on the schematic: %s' % ', '.join(missing)
    # The drawing each is actually drawn from (lib_name first) and its footprint (PR #259 second review:
    # Altium symbols of one lib_id can use different lib_name drawings).
    drawings = {(parts[ref]['lib_id'], parts[ref]['drawing'], parts[ref]['fields'].get('Footprint', '')) for ref in refs}
    if len(drawings) > 1:
        return ('these are drawn on %d different symbols or footprints; take them as separate parts: %s'
                % (len(drawings), '; '.join('%s (%s) %s' % trio for trio in sorted(drawings))))
    return None


__all__ = ['EXTRA_FIELDS', 'KEEP_FIELDS', 'PART_DATA', 'import_symbol', 'in_library', 'option_parts',
           'parts_off_library', 'passive_matches', 'same_drawing', 'size_of', 'tidy_footprint', 'volts']
