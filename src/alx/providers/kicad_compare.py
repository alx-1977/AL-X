"""How close a replacement part is to the part it replaces (1 Dec 2026).

Friedl, 1 Dec: a build was fitted with an MCP2562 instead of the MCP2561. Same pin count and
package, but pin 5 is SPLIT on one and VIO, a supply that must be driven, on the other; the
CANbus took days to troubleshoot. Pin numbers alone do not say a part is a drop-in.

What each pin does and each rating is, AL/X reads from each datasheet separately and keeps
with part_facts (Law 1). Comparing what is kept is mechanical (Law 2):

- pins: every pin number on both parts, of the same kind, and the same name unless she
  recorded why two names do the same job (VDD and VCC);
- specs: each rating of the original against the candidate's, equal, better or worse by its
  direction; a rating that must match (frequency, inductance, value) and differs changes
  the circuit.

Tier A: every pin the same and every rating equal or better. B: every pin the same, some
rating worse or not given (each listed). C: a pin or a must-match rating differs, so it is
not a drop-in: never a build swap, only a schematic change.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from alx.providers.kicad_library_parts import jlc_label

# What a pin is, chosen from the datasheet. A supply for the logic level (VIO) is not the
# chip's supply, and an analog output (SPLIT) is neither.
KINDS = ('supply', 'ground', 'io_supply', 'input', 'output', 'bidirectional', 'open_drain', 'analog',
         'rf', 'clock', 'enable', 'reference', 'no_connect', 'exposed_pad', 'mechanical', 'other')
DIRECTIONS = ('higher', 'lower', 'match')
# The ratings that decide each kind of part: name -> (unit, which way is better). Other parts
# (ICs, connectors, LEDs) take the ratings she names, each with its unit and direction.
SPECS = {
    'mosfet': {'polarity': ('', 'match'), 'channels': ('', 'match'), 'vds': ('V', 'higher'),
               'vgs_max': ('V', 'higher'), 'vth_max': ('V', 'lower'), 'rds_on': ('mOhm', 'lower'),
               'id': ('A', 'higher'), 'qg': ('nC', 'lower'), 'height': ('mm', 'lower')},
    'diode': {'vr': ('V', 'higher'), 'if': ('A', 'higher'), 'vf': ('V', 'lower'), 'ir': ('uA', 'lower'),
              'height': ('mm', 'lower')},
    'crystal': {'frequency': ('MHz', 'match'), 'load_capacitance': ('pF', 'match'),
                'tolerance': ('ppm', 'lower'), 'stability': ('ppm', 'lower'), 'esr': ('Ohm', 'lower')},
    'inductor': {'inductance': ('uH', 'match'), 'tolerance': ('%', 'lower'), 'isat': ('A', 'higher'),
                 'irated': ('A', 'higher'), 'dcr': ('mOhm', 'lower'), 'height': ('mm', 'lower')},
    'resistor': {'resistance': ('Ohm', 'match'), 'tolerance': ('%', 'lower'), 'power': ('W', 'higher'),
                 'tcr': ('ppm', 'lower')},
    'capacitor': {'capacitance': ('uF', 'match'), 'dielectric': ('', 'match'), 'voltage': ('V', 'higher'),
                  'tolerance': ('%', 'lower')},
    'thermistor': {'resistance': ('Ohm', 'match'), 'b_value': ('K', 'match'), 'tolerance': ('%', 'lower')},
}
CATEGORIES = tuple(SPECS) + ('ic', 'connector', 'led', 'switch', 'antenna', 'other')
# A must-match rating within this share is the same (rounding between datasheets).
MATCH_SHARE = 0.005


class CompareError(ValueError):
    """What is kept is not enough to compare; the message says what to keep."""


def _key(text) -> str:
    return re.sub(r'[^0-9a-z]', '', str(text or '').casefold())


def spec_key(name: str, condition: str = '') -> str:
    return _key(name) + ('@' + _key(condition) if _key(condition) else '')


def check_spec(category: str, name: str, unit: str, better: str, value) -> tuple[str, str]:
    """A rating as kept: its unit and direction, from the table for a known kind of part."""
    table = SPECS.get(category, {})
    known = table.get(_key(name)) or next((v for k, v in table.items() if _key(k) == _key(name)), None)
    if known:
        if (unit or '') != known[0]:
            raise CompareError('%s of a %s is kept in %s, not %s' % (name, category, known[0] or 'words', unit))
        unit, better = known
    elif better not in DIRECTIONS:
        raise CompareError('%s needs better: higher, lower or match' % name)
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise CompareError('%s needs a value' % name)
    if isinstance(value, str) and better != 'match':
        raise CompareError('%s is a number (a word value only for a rating that must match)' % name)
    return unit, better


def _pins(original: Mapping, candidate: Mapping, same_function: Mapping[str, str]) -> tuple[list[dict], list[str], list[str]]:
    rows, differ, unknown = [], [], []
    def order(number):
        return [(0, int(p)) if p.isdigit() else (1, p) for p in re.findall(r'\d+|\D+', str(number))]
    for number in sorted(set(original) | set(candidate), key=order):
        a, b = original.get(number), candidate.get(number)
        row = {'pin': number, 'original': '', 'candidate': '', 'same': False}
        for side, pin in (('original', a), ('candidate', b)):
            if pin:
                row[side] = ' | '.join(str(v) for v in (pin.get('name'), pin.get('kind'), pin.get('function')) if v)
        rows.append(row)
        if a is None or b is None:
            differ.append('pin %s is only on the %s' % (number, 'original' if b is None else 'candidate'))
            continue
        if not a.get('kind') or not b.get('kind'):
            unknown.append(number)
            continue
        if a['kind'] != b['kind']:
            differ.append('pin %s: %s (%s) on the original, %s (%s) on the candidate' % (
                number, a.get('name'), a['kind'], b.get('name'), b['kind']))
            continue
        reason = str(same_function.get(number) or '').strip()
        if _key(a.get('name')) != _key(b.get('name')) and not reason:
            differ.append('pin %s: %s on the original, %s on the candidate, both %s: give same_function '
                          '{"%s": why} if they do the same job' % (number, a.get('name'), b.get('name'), a['kind'], number))
            continue
        row['same'] = True
        if reason and _key(a.get('name')) != _key(b.get('name')):
            row['same_because'] = reason[:200]
    return rows, differ, unknown


# Parts firmware talks to or depends on: whether the firmware sees any difference is asked.
FIRMWARE_CATEGORIES = ('ic',)


def compare(original: Mapping, candidate: Mapping, *, passive: bool = False,
            same_function: Mapping[str, str] | None = None, firmware: Mapping | str | None = None) -> dict:
    """How close a candidate is to the original, from both parts' kept facts: tier, the pin
    table, every pin difference and every rating equal, better, worse or not given."""
    o_specs, c_specs = dict(original.get('specs') or {}), dict(candidate.get('specs') or {})
    if not o_specs:
        raise CompareError('no ratings kept for %s: keep its category and specs with part_facts'
                           % original.get('part', 'the original'))
    if original.get('category') and candidate.get('category') and original['category'] != candidate['category']:
        raise CompareError('%s is a %s and %s a %s' % (original.get('part'), original['category'],
                                                      candidate.get('part'), candidate['category']))
    # A tick is not a reason (2 Dec: same_function true for every drop-in): only {pin: why} counts.
    same_function = same_function if isinstance(same_function, Mapping) else {}
    rows, differ, unknown = ([], [], []) if passive else _pins(
        original.get('pins') or {}, candidate.get('pins') or {}, same_function)
    if not passive and not (original.get('pins') and candidate.get('pins')):
        raise CompareError('pins not kept for %s: keep each part\'s pin table, with each pin\'s kind, with part_facts'
                           % ' and '.join(str(d.get('part', '?')) for d in (original, candidate) if not d.get('pins')))
    if unknown:
        raise CompareError('pin kind not kept for pin(s) %s: keep each pin\'s kind (%s) with part_facts'
                           % (', '.join(unknown[:20]), ', '.join(KINDS)))
    specs, worse, changed = [], [], []
    # 2 Dec: each datasheet words a test condition its own way ("max IF 2A Tj 25C"), so a rating
    # matches by name; the condition decides only between several of one name.
    by_name: dict[str, list] = {}
    for item in c_specs.values():
        by_name.setdefault(_key(item.get('name')), []).append(item)
    for key, mine in o_specs.items():
        same = by_name.get(_key(mine.get('name')), [])
        theirs = c_specs.get(key) or (same[0] if len(same) == 1 else None)
        entry = {'name': mine['name'], 'spec': mine['name'] + (' @ ' + mine['condition'] if mine.get('condition') else ''),
                 'unit': mine.get('unit', ''), 'original': mine['value'],
                 'candidate': theirs['value'] if theirs else None}
        if theirs is not None and theirs.get('condition') and theirs.get('condition') != mine.get('condition'):
            entry['candidate_condition'] = theirs['condition']
        if theirs is None or theirs.get('unit', '') != mine.get('unit', ''):
            entry['verdict'] = 'not given'
            worse.append('%s not given for the candidate' % entry['spec'])
        elif mine['better'] == 'match':
            a, b = mine['value'], theirs['value']
            same = (_key(a) == _key(b)) if isinstance(a, str) or isinstance(b, str) else (
                abs(a - b) <= MATCH_SHARE * max(abs(a), abs(b), 1e-12))
            entry['verdict'] = 'equal' if same else 'differs'
            if not same:
                changed.append('%s: %s %s on the original, %s %s on the candidate' % (
                    entry['spec'], a, entry['unit'], b, entry['unit']))
        else:
            a, b = mine['value'], theirs['value']
            if a == b:
                entry['verdict'] = 'equal'
            elif (b > a) == (mine['better'] == 'higher'):
                entry['verdict'] = 'better'
            else:
                entry['verdict'] = 'worse'
                entry['off'] = abs(b - a) / max(abs(a), 1e-12)
                worse.append('%s: %s %s, the original %s' % (entry['spec'], b, entry['unit'], a))
        specs.append(entry)
    # Friedl, 2 Dec 2026: "If a part is used that requires a firmware change, that needs to be a
    # schematic level change ... We cannot have different FW versions for the same product type from
    # one batch to another." Registers, IDs and defaults are in no pin or rating, so she says it.
    if (original.get('category') or candidate.get('category')) in FIRMWARE_CATEGORIES:
        said = firmware.get('firmware') if isinstance(firmware, Mapping) else firmware
        why = str(firmware.get('why') or '') if isinstance(firmware, Mapping) else ''
        if said not in ('same', 'differs'):
            raise CompareError('an IC: say whether the firmware sees any difference (register map, device ID, '
                               'defaults, timing it relies on), read from both datasheets: firmware "same" or '
                               '"differs", with why')
        if said == 'differs':
            changed.append('firmware sees a difference%s: never a build swap, a schematic change only'
                           % (' (%s)' % why[:200] if why else ''))
    tier = 'C' if differ or changed else ('B' if worse else 'A')
    return {'tier': tier, 'pins': rows, 'pin_differences': differ, 'must_match_differences': changed,
            'worse': worse, 'specs': specs,
            'distance': round(sum(e.get('off', 0) for e in specs) + sum(e['verdict'] == 'not given' for e in specs), 4)}


def unexplained(result: Mapping, weaker_ok: Mapping | None) -> list[str]:
    """The weaker or missing ratings she has not judged against the circuit (2 Dec 2026: Friedl,
    "There is no point if I still have to go look at datasheets or double check her findings").
    A judgement names the rating and says, with numbers, what the circuit needs of it."""
    given = {_key(k): str(v or '') for k, v in (weaker_ok or {}).items()} if isinstance(weaker_ok, Mapping) else {}
    return [e['spec'] for e in result.get('specs', ()) if e.get('verdict') in ('worse', 'not given')
            and not re.search(r'\d', given.get(_key(e.get('name')), '') or given.get(_key(e['spec']), ''))]


def rank_key(result: Mapping, listing: Mapping | None = None):
    """Closest first: tier, fewest worse ratings, least far off, a JLC basic or preferred part, most stock."""
    listing = listing or {}
    return (result['tier'], len(result['worse']), result['distance'],
            0 if jlc_label(listing.get('library')) in ('Basic', 'Preferred') else 1,
            -int(listing.get('stock') or 0))


__all__ = ['CATEGORIES', 'DIRECTIONS', 'FIRMWARE_CATEGORIES', 'KINDS', 'SPECS', 'CompareError', 'check_spec', 'compare', 'rank_key', 'unexplained',
           'spec_key']
