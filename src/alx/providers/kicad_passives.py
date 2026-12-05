"""Capacitors for the FireFli library from JLC's catalogue, through the library's generator (26 Nov 2026).

Changing C94-C96 on P0009 to 0402 took the board agent 33 reads of AL/X's own code and of
the library generator, its README and build script, to work out how to add a 0402 part.
Here that is mechanical:

- jlc_candidates lists the capacitors JLC stocks for a value and size, under Friedl's
  brand rule (Taiyo Yuden for X5R/X7R, YAGEO CC for C0G), from the library's local copy
  of JLC's catalogue. Which one to use is AL/X's choice (Law 2).
- capacitor_entry, resistor_entry and with_entry add a part to its generator, from its data
  as looked up on its JLC listing and datasheet, and with_lcsc_row its LCSC number to
  generator/lcsc.csv, where the generator reads them, so the next build keeps it.

decode reads the makers' numbering only to search his ranges in the catalogue (Taiyo
Yuden's UMK105B7104KV-F, YAGEO's CC0402JRNPO9BN101). A part is never added from its
decoded number: on 4 Dec 2026 a Taiyo Yuden numbering it did not know (MSASH31...) left
the job with no way to add a part Friedl had looked up himself.
"""
from __future__ import annotations

import csv
import math
import io
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from alx.providers.kicad_library_parts import jlc_label

# Sizes the generator has footprints for (generator/capacitors.py FOOTPRINTS).
# The capacitor sizes the FireFli library has footprints for, by Taiyo Yuden's size code, and
# every chip size's metric name. The one place they are listed: find_part, add_passive and
# the part-number decoder all read these (P0026 rerun: 1206 was added to one of four copies).
TAIYO_SIZE = {'105': '0402', '107': '0603', '212': '0805', '316': '1206', '325': '1210', '432': '1812'}
CHIP_METRIC = {'0201': '0603', '0402': '1005', '0603': '1608', '0805': '2012', '1206': '3216', '1210': '3225',
               '1812': '4532', '2010': '5025', '2512': '6332'}
TAIYO_VOLTS = {'A': 4.0, 'J': 6.3, 'L': 10.0, 'E': 16.0, 'T': 25.0, 'G': 35.0, 'U': 50.0, 'H': 100.0}
TAIYO_DIELECTRIC = {'BJ': 'X5R', 'B7': 'X7R'}
TAIYO_TOLERANCE = {'J': '±5%', 'K': '±10%', 'M': '±20%'}
# Thickness letters the library's own Taiyo Yuden parts confirm, by size.
TAIYO_THICKNESS = {('0402', 'V'): '0.5 mm', ('0603', 'A'): '0.8 mm', ('0805', 'G'): '1.25 mm'}
YAGEO_VOLTS = {'5': 6.3, '6': 10.0, '7': 16.0, '8': 25.0, '9': 50.0, '0': 100.0, 'A': 200.0, 'B': 500.0}
YAGEO_TOLERANCE = {'B': '±0.1 pF', 'C': '±0.25 pF', 'D': '±0.5 pF', 'F': '±1%', 'G': '±2%', 'J': '±5%',
                   'K': '±10%'}
YAGEO_THICKNESS = {'0402': '0.5 mm', '0603': '0.8 mm'}
ENOUGH_STOCK = 1000
CACHE = Path('cache') / 'jlc-parts.sqlite3'   # inside the FireFli library, made by generator/lookup_lcsc.py

_TAIYO = re.compile(r'^([AJLETGUH])MK(%s)([A-Z]?)(BJ|B7)(\d{3}|\d?R\d+)([JKM])([A-Z])' % '|'.join(TAIYO_SIZE))
_YAGEO = re.compile(r'^CC(%s)([BCDFGJK])[RK]NPO([056789AB])B[NB](\d{3}|\d?R\d+)$'
                    % '|'.join(sorted(set(TAIYO_SIZE.values()))))


def picofarads(code: str) -> float:
    """A maker's capacitance code in pF: 104 is 10 x 10^4 pF, 4R7 is 4.7 pF, R50 is 0.5 pF."""
    if 'R' in code:
        return float(code.replace('R', '.') if not code.startswith('R') else '0.' + code[1:])
    return int(code[:2]) * 10 ** int(code[2])


def capacitance(pf: float) -> tuple[str, str]:
    """(the catalogue's Capacitance, the schematic's Value): ('100 nF', '100n'), ('1.8 pF', '1.8p')."""
    for scale, unit, short in ((1e6, 'µF', 'u'), (1e3, 'nF', 'n'), (1.0, 'pF', 'p')):
        if pf >= scale or scale == 1.0:
            number = '%g' % round(pf / scale, 4)
            return '%s %s' % (number, unit), number + short
    raise AssertionError('unreachable')


def volts(value: float) -> str:
    return '%g V' % value


def decode(mpn: str) -> dict | None:
    """A Taiyo Yuden X5R/X7R or YAGEO CC C0G part number as the generator's fields, else None."""
    found = _TAIYO.match(mpn)
    if found:
        voltage, size_code, _special, dielectric, code, tolerance, thickness = found.groups()
        size = TAIYO_SIZE[size_code]
        pf = picofarads(code)
        return {'mpn': mpn, 'manufacturer': 'Taiyo Yuden', 'size': size, 'pf': pf,
                'capacitance': capacitance(pf)[0], 'value': capacitance(pf)[1],
                'tolerance': TAIYO_TOLERANCE[tolerance], 'volts': TAIYO_VOLTS[voltage],
                'voltage': volts(TAIYO_VOLTS[voltage]), 'dielectric': TAIYO_DIELECTRIC[dielectric],
                'thickness': TAIYO_THICKNESS.get((size, thickness), '')}
    found = _YAGEO.match(mpn)
    if found:
        size, tolerance, voltage, code = found.groups()
        pf = picofarads(code)
        return {'mpn': mpn, 'manufacturer': 'YAGEO', 'size': size, 'pf': pf,
                'capacitance': capacitance(pf)[0], 'value': capacitance(pf)[1],
                'tolerance': YAGEO_TOLERANCE[tolerance], 'volts': YAGEO_VOLTS[voltage],
                'voltage': volts(YAGEO_VOLTS[voltage]), 'dielectric': 'C0G',
                'thickness': YAGEO_THICKNESS.get(size, '')}
    return None


def catalogue_date(cache: Path) -> str:
    return datetime.fromtimestamp(cache.stat().st_mtime, tz=timezone.utc).date().isoformat()


def jlc_candidates(cache: Path, pf: float, size: str, limit: int = 12) -> list[dict]:
    """Capacitors of this value and size that JLC stocks, under Friedl's brand rule.

    Taiyo Yuden X5R/X7R and YAGEO CC C0G only (10-30); in stock in the local catalogue
    copy, lowest voltage first within each dielectric. Each says its ratings, LCSC
    number and JLC library type."""
    if not cache.is_file():
        raise FileNotFoundError(str(cache))
    connection = sqlite3.connect('file:%s?mode=ro' % cache, uri=True)
    try:
        prefixes = ['%sMK%s' % (letter, code) for letter in TAIYO_VOLTS
                    for code, name in TAIYO_SIZE.items() if name == size]
        prefixes.append('CC%s' % size)
        found = {}
        for prefix in prefixes:
            # A range on the indexed part number: LIKE would read all seven million rows.
            for lcsc, mpn, maker, library, stock in connection.execute(
                    'SELECT lcsc, mpn, manufacturer, library, stock FROM parts WHERE mpn >= ? AND mpn < ? '
                    'AND stock > 0', (prefix, prefix + '\x7f')):
                part = decode(str(mpn))
                if part is None or abs(part['pf'] - pf) > pf * 1e-6 or part['size'] != size:
                    continue
                if part['manufacturer'].upper() not in str(maker or '').upper():
                    continue
                best = found.get(part['mpn'])
                if best is None or stock > best['stock']:
                    found[part['mpn']] = dict(part, lcsc=lcsc, jlc_library=jlc_label(library), stock=int(stock))
    finally:
        connection.close()
    order = {'C0G': 0, 'X7R': 1, 'X5R': 2}
    # A listing with a handful left cannot build a batch; shown only when nothing else is stocked.
    plenty = [p for p in found.values() if p['stock'] >= ENOUGH_STOCK]
    ranked = sorted(plenty or found.values(), key=lambda p: (order[p['dielectric']], p['volts'], -p['stock']))
    return [{k: v for k, v in p.items() if k != 'pf'} for p in ranked[:limit]]


def jlc_listing(cache: Path, mpn: str, manufacturer: str) -> dict | None:
    """The one JLC listing of an exact part number, as lookup_lcsc.py chooses it, else None."""
    connection = sqlite3.connect('file:%s?mode=ro' % cache, uri=True)
    try:
        rows = [row for row in connection.execute(
            'SELECT lcsc, manufacturer, library, stock FROM parts WHERE mpn = ?', (mpn,))
            if manufacturer.upper() in str(row[1] or '').upper()]
    finally:
        connection.close()
    stocked = [row for row in rows if row[3]]
    if len(rows) > 1 and len(stocked) == 1:
        rows = stocked
    if len(rows) != 1:
        return None
    return {'lcsc': rows[0][0], 'jlc_library': jlc_label(rows[0][2]), 'stock': int(rows[0][3] or 0)}


# The dielectrics a ceramic capacitor's datasheet names.
DIELECTRICS = ('C0G', 'X5R', 'X7R', 'X7S', 'X6S', 'X8R', 'Y5V')
CAPACITOR_FIELDS = ('mpn', 'manufacturer', 'size', 'value', 'capacitance', 'tolerance', 'voltage', 'dielectric',
                    'datasheet', 'lcsc')
RESISTOR_FIELDS = ('mpn', 'manufacturer', 'size', 'value', 'resistance', 'tolerance', 'power', 'voltage',
                   'datasheet', 'lcsc')


def capacitor_entry(part: dict) -> str:
    """The line generator/capacitors.py lists a capacitor with: its data as looked up from its JLC
    listing and datasheet, nothing deduced from its part number (Friedl, 4 Dec 2026)."""
    return '    Part(%r, %r, %r, %r, %r, %r, %r, %r, %r,\n         %r),\n' % (
        part['mpn'], part['manufacturer'], part['size'], part['value'], part['capacitance'], part['tolerance'],
        part['voltage'], part['dielectric'], part.get('thickness') or '', part['datasheet'])


def resistor_entry(part: dict) -> str:
    """The entry generator/resistors.py lists a resistor with, from its looked-up data."""
    description = part.get('description') or '%s chip resistor, %s %s, %s, %s, %s (%s metric)' % (
        part['manufacturer'], part['resistance'], part['tolerance'], part['power'], part['voltage'], part['size'],
        CHIP_METRIC[part['size']])
    return ('        dict(row(mpn=%r, size=%r, value=%r, resistance=%r,\n'
            '                 description=%r,\n'
            '                 series=%r, datasheet=%r, tolerance=%r, tcr=%r,\n'
            '                 rating=Rating(%r, %r, %r), keywords=%r),\n'
            '             Manufacturer=%r),\n') % (
        part['mpn'], part['size'], part['value'], part['resistance'], description, part.get('series') or '',
        part['datasheet'], part['tolerance'], part.get('tcr') or '', part['power'], part['voltage'],
        part.get('overload') or '', 'R resistor %s %s %s' % (part['size'], part['manufacturer'], part['mpn']),
        part['manufacturer'])


# Where a looked-up part is added: the end of the capacitors' PARTS, the end of the resistors' single rows.
_PARTS_END = ')\n\nLCSC = lcsc()\n'
_SINGLE_END = '    ]\n\n\ndef rows() -> list[dict[str, str]]:'


def with_entry(source: str, mpn: str, entry: str, kind: str) -> str:
    """The library generator's source with one part's entry added where its kind's list ends."""
    if re.search(r'["\']%s["\']' % re.escape(mpn), source):
        raise ValueError('%s is already in the library generator' % mpn)
    anchor = _PARTS_END if kind == 'capacitor' else _SINGLE_END
    if source.count(anchor) != 1:
        raise ValueError('the library generator has changed shape: no single place to add a %s' % kind)
    return source.replace(anchor, entry + anchor, 1)


def with_size(source: str, kind: str, size: str, land: dict, body: dict, land_source: str) -> str:
    """The generator's source with a chip size it lacks: its footprint, from the maker's
    recommended land pattern as looked up in the datasheet (A overall, B gap, C pad length,
    D pad width, mm) and the body, beside the sizes already there, and its metric name. The
    courtyard is the larger of land and body plus 0.2 mm each side, as the existing sizes are."""
    metric = CHIP_METRIC[size]
    a, b, c, d = (float(land[key]) for key in ('A', 'B', 'C', 'D'))
    length, width, height = (float(body[key]) for key in ('length', 'width', 'height'))
    if not (a > b > 0 and c > 0 and d > 0 and abs(b + 2 * c - a) <= 0.05 and min(length, width, height) > 0):
        raise ValueError('the land pattern does not add up: A (%s) must be B (%s) plus twice C (%s), all in mm'
                         % (a, b, c))
    letter, word = ('C', 'Capacitor') if kind == 'capacitor' else ('R', 'Resistor')
    courtyard = (math.ceil((max(a, length) / 2 + 0.2) * 20) / 20, math.ceil((max(d, width) / 2 + 0.2) * 20) / 20)
    entry = ('    "%s": Chip(\n        "%s_%s_%sMetric",\n        %r,\n        "%s %s %s", (%s, %s, %s), '
             '(%s, %s, %s, %s), (%s, %s),\n        f"{MODEL_ROOT}/%s_%s_%sMetric.step"),\n') % (
        size, letter, size, metric,
        '%s SMD %s (%s Metric), land pattern from %s (A %s B %s C %s D %s mm), body %sx%sx%s mm' % (
            word, size, metric, land_source, a, b, c, d, length, width, height),
        word.lower(), size, metric, length, width, height, a, b, c, d, courtyard[0], courtyard[1],
        letter, size, metric)
    found = re.search(r'\nFOOTPRINTS = \{\n.*?\n\}\n', source, re.S)
    table = re.search(r'\nMETRIC = \{[^}\n]*\}\n', source)
    if found is None or table is None:
        raise ValueError('the library generator has changed shape: no FOOTPRINTS or METRIC table')
    if re.search(r'\n    "%s": Chip\(' % size, found.group(0)):
        raise ValueError('the generator already has a %s footprint' % size)
    source = source[:found.end() - 2] + entry + source[found.end() - 2:]
    table = re.search(r'\nMETRIC = \{[^}\n]*\}\n', source)
    return source[:table.end() - 2] + ', "%s": "%s"' % (size, metric) + source[table.end() - 2:]


def with_lcsc_row(table: str, mpn: str, lcsc: str, library: str) -> str:
    """generator/lcsc.csv with the part's LCSC number and JLC library type."""
    listed = [row for row in csv.DictReader(io.StringIO(table)) if row.get('MPN') == mpn]
    if listed and listed[0].get('LCSC') == lcsc:
        return table  # looked up before the part was added
    if listed:
        raise ValueError('generator/lcsc.csv lists %s as %s, not %s' % (mpn, listed[0].get('LCSC'), lcsc))
    out = io.StringIO()
    csv.writer(out, lineterminator='\n').writerow([mpn, lcsc, library, ''])
    return (table if table.endswith('\n') else table + '\n') + out.getvalue()


__all__ = ['CAPACITOR_FIELDS', 'DIELECTRICS', 'RESISTOR_FIELDS', 'capacitor_entry', 'catalogue_date', 'decode',
           'jlc_candidates', 'jlc_listing', 'resistor_entry', 'with_entry', 'with_lcsc_row', 'with_size']
