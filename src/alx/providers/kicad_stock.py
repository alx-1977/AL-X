"""JLC stock for a PCBA order, the part placed on each BOM line, and the build ECO (1 Dec 2026).

Friedl, 1 Dec: on an earlier build the fab house fitted a wrong replacement part without
anyone knowing, and the CANbus took days to troubleshoot; on P0009 about ten parts were out
of stock. So the order of each line is fixed: the primary part, else the alternative listed
on its FireFli library part, else a drop-in he approved. His schematic and board never
change for a build; only the order's BOM does, and every build carries an ECO listing the
original part and the part actually placed.

Stock is JLC's own assembly stock, read live from JLC's parts search (LCSC's shop stock is a
different warehouse: a basic 10k resistor showed 0 there and 37 million at JLC). Which line
takes which part is mechanical (Law 2); whether a drop-in is right is his yes.
"""

from __future__ import annotations

import csv
import io
import math
import re
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor

JLC_SEARCH = 'https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList'
# JLC lists each part's attrition (lossNumber, the extra parts an order uses); when a listing
# gives none, this margin stands in for it.
SPARE_PERCENT = 5
SPARE_MINIMUM = 5
LCSC = re.compile(r'C\d+')
_ALT = re.compile(r'Alt(?: (\d+))? LCSC')


class StockError(RuntimeError):
    """JLC could not be asked; the message says why."""


def needed(per_board: int, boards: int, loss: int | None = None) -> int:
    """Parts JLC must hold for an order: every board's, plus JLC's attrition for the part (or,
    without one, the spare margin)."""
    count = per_board * boards
    if loss is not None and loss >= 0:
        return count + loss
    return count + max(SPARE_MINIMUM, math.ceil(count * SPARE_PERCENT / 100))


def jlc_lookup(lcsc: str, post: Callable | None = None) -> dict | None:
    """One LCSC number's live JLC listing: mpn, manufacturer, stock, library type, package and
    description, or None when JLC does not list it."""
    if not LCSC.fullmatch(lcsc or ''):
        return None
    post = post or _post
    try:
        data = post(JLC_SEARCH, {'keyword': lcsc, 'currentPage': 1, 'pageSize': 10})
    except Exception as error:  # noqa: BLE001 - any failure means the stock is unknown
        raise StockError('JLC parts search failed for %s: %s' % (lcsc, type(error).__name__)) from error
    if not isinstance(data, Mapping) or data.get('code') != 200:
        raise StockError('JLC parts search answered %r for %s' % (
            data.get('code') if isinstance(data, Mapping) else type(data).__name__, lcsc))
    for item in _listed(data):
        if item['lcsc'] == lcsc:
            return item
    return None


def _listed(data) -> list[dict]:
    out = []
    for item in ((data.get('data') or {}).get('componentPageInfo') or {}).get('list') or []:
        try:
            loss = int(item['lossNumber']) if item.get('lossNumber') is not None else None
        except (TypeError, ValueError):
            loss = None
        out.append({'lcsc': str(item.get('componentCode') or ''), 'mpn': str(item.get('componentModelEn') or ''),
                    'manufacturer': str(item.get('componentBrandEn') or ''),
                    'stock': int(item.get('stockCount') or 0),
                    'library': str(item.get('componentLibraryType') or ''),
                    'package': str(item.get('componentSpecificationEn') or ''), 'loss': loss,
                    'description': str(item.get('describe') or '')[:200],
                    'type': str(item.get('firstSortName') or item.get('componentTypeEn') or ''),
                    # JLC's own copy of the datasheet: a signed link, good for about 30 minutes.
                    'datasheet': str(item.get('dataManualFileAccessIdUrl') or '')})
    return out


def jlc_search(keyword: str, post: Callable | None = None, limit: int = 20) -> list[dict]:
    """JLC's live parts search for a keyword (part number, value and package, ...), in stock first."""
    keyword = str(keyword or '').strip()
    if not keyword:
        return []
    post = post or _post
    try:
        data = post(JLC_SEARCH, {'keyword': keyword, 'currentPage': 1, 'pageSize': max(1, min(limit, 50)),
                                 'searchType': 2})
    except Exception as error:  # noqa: BLE001 - any failure means nothing is known
        raise StockError('JLC parts search failed for %r: %s' % (keyword, type(error).__name__)) from error
    if not isinstance(data, Mapping) or data.get('code') != 200:
        raise StockError('JLC parts search answered %r' % (data.get('code') if isinstance(data, Mapping) else None))
    return sorted(_listed(data), key=lambda item: -item['stock'])[:limit]


def _post(url, payload):
    import httpx
    response = httpx.post(url, json=payload, timeout=30, headers={'User-Agent': 'Mozilla/5.0'})
    response.raise_for_status()
    return response.json()


def alternatives(fields: Mapping[str, str]) -> list[dict]:
    """The alternatives a FireFli library part lists, in order: "Alt LCSC", then "Alt 2 LCSC" …,
    each with its "Alt … MPN" and "Alt … Manufacturer"."""
    found = []
    for name, value in fields.items():
        match = _ALT.fullmatch(name)
        if match and LCSC.fullmatch(str(value).strip()):
            number = int(match.group(1) or 1)
            prefix = 'Alt' if number == 1 else 'Alt %d' % number
            found.append((number, {'lcsc': str(value).strip(),
                                   'mpn': str(fields.get(prefix + ' MPN', '')).strip(),
                                   'manufacturer': str(fields.get(prefix + ' Manufacturer', '')).strip()}))
    return [entry for _, entry in sorted(found, key=lambda item: item[0])]


def next_alternative(fields: Mapping[str, str]) -> str:
    """The field prefix for one more alternative on a library part: "Alt", else "Alt 2" …"""
    taken = {int(m.group(1) or 1) for m in map(_ALT.fullmatch, fields) if m}
    number = next(n for n in range(1, len(taken) + 2) if n not in taken)
    return 'Alt' if number == 1 else 'Alt %d' % number


def bom_rows(kicad_bom: str) -> list[dict]:
    """KiCad's grouped BOM (BOM_LABELS columns) as lines: refs, value, footprint, lcsc, quantity."""
    rows = []
    for row in csv.DictReader(io.StringIO(kicad_bom)):
        refs = [ref.strip() for ref in row.get('Designator', '').split(',') if ref.strip()]
        try:
            quantity = int(row.get('Quantity') or len(refs))
        except ValueError:
            quantity = len(refs)
        rows.append({'refs': refs, 'value': row.get('Comment', ''),
                     'footprint': row.get('Footprint', '').split(':', 1)[-1],
                     'lcsc': row.get('LCSC Part #', '').strip(), 'quantity': quantity})
    return rows


def pin_table(original: Mapping[str, Mapping], substitute: Mapping[str, Mapping]) -> tuple[list[dict], list[str]]:
    """Both parts' pins side by side, each marked same or check, and the pin numbers only one
    part has (any such pin means it is not a drop-in)."""
    def words(pin):
        return re.sub(r'[^0-9a-z]', '', str((pin or {}).get('name', '')).casefold())

    def order(number):
        return [(0, int(p)) if p.isdigit() else (1, p) for p in re.split(r'(\d+)', str(number)) if p]
    rows, odd = [], []
    for number in sorted(set(original) | set(substitute), key=order):
        a, b = original.get(number), substitute.get(number)
        if a is None or b is None:
            odd.append(number)
        rows.append({'pin': number, 'original': ' | '.join(str(v) for v in ((a or {}).get('name'), (a or {}).get('function')) if v),
                     'substitute': ' | '.join(str(v) for v in ((b or {}).get('name'), (b or {}).get('function')) if v),
                     'same': a is not None and b is not None and words(a) == words(b)})
    return rows, odd


_RATING = re.compile(r'^\d+(?:\.\d+)?(?:p|n|u|µ|m|k|M)?(H|F|Hz|Ω|V|A)$')


def defining_value(original: Mapping) -> str:
    """The value that makes the part what it is, by its kind: a crystal's frequency, an inductor's
    inductance, a capacitor's capacitance, a resistor's resistance (2 Dec: Y1 was searched by its
    10 pF load capacitance)."""
    tokens = [w for w in str(original.get('description') or '').split() if _RATING.match(w)]
    kind = str(original.get('type') or '').lower()
    order = (('crystal', 'oscillator', 'resonator'), 'Hz'), (('inductor', 'choke', 'bead'), 'H'), \
        (('capacitor',), 'F'), (('resistor', 'thermistor'), 'Ω')
    units = [unit for words, unit in order if any(w in kind for w in words)] + ['Hz', 'H', 'F', 'Ω']
    for unit in units:
        found = [w for w in tokens if _RATING.match(w).group(1) == unit]
        if found:
            return found[0]
    return ''


def _same_value(value: str, description: str) -> bool:
    norm = lambda s: s.replace('µ', 'u').casefold()  # noqa: E731
    return norm(value) in [norm(w) for w in str(description).split()]


def search_words(original: Mapping) -> list[str]:
    """What to ask JLC for a part like this one (2 Dec 2026: Friedl found a stocked 68 uH 10x10 for
    L5 in 30 s; she had only re-checked her old candidates): its part-number family, its defining
    value with its size, and its main ratings."""
    words = []
    family = re.match(r'[A-Za-z]*\d+(?:[A-Za-z]+\d+)*', str(original.get('mpn') or ''))
    if family and len(family.group(0)) >= 4:
        words.append(family.group(0))
    tokens = [w for w in str(original.get('description') or '').split() if _RATING.match(w)]
    package = str(original.get('package') or '').strip()
    by_unit: dict[str, list[str]] = {}
    for token in tokens:
        by_unit.setdefault(_RATING.match(token).group(1), []).append(token)
    value = defining_value(original)
    if value:
        words.append(('%s %s' % (value, package)).strip())
    ratings = ' '.join(by_unit.get(u, [''])[0] for u in ('A', 'V') if by_unit.get(u))
    if ratings:
        words.append(('%s %s' % (ratings, package)).strip())
    return list(dict.fromkeys(words))


def candidates(original: Mapping, need: int, search: Callable[[str], list[dict]], limit: int = 8) -> list[dict]:
    """JLC parts like the original with stock for the build, same kind first then same package,
    most stock first: what she compares before proposing a drop-in. Each says how many builds
    of this size its stock covers."""
    found: dict[str, dict] = {}
    for words in search_words(original):
        try:
            listed = search(words)
        except StockError:
            continue
        for item in listed:
            if item['lcsc'] != original.get('lcsc') and item['stock'] >= need:
                found.setdefault(item['lcsc'], item)
    kind, package = str(original.get('type') or ''), str(original.get('package') or '')
    value = defining_value(original)
    family = (search_words({'mpn': original.get('mpn')}) or [''])[0]
    if value:
        # A part with another value is not like it, whatever its family (L5's search gave a 270 uH).
        found = {k: i for k, i in found.items() if _same_value(value, i.get('description', ''))}
    ranked = sorted(found.values(), key=lambda i: (bool(kind) and i.get('type') != kind,
                                                   i.get('package') != package,
                                                   bool(family) and family.casefold() not in str(i.get('mpn')).casefold(),
                                                   -i['stock']))
    return [dict({k: i.get(k) for k in ('lcsc', 'mpn', 'manufacturer', 'stock', 'package', 'library', 'description')},
                 builds=i['stock'] // max(need, 1), same_package=i.get('package') == package)
            for i in ranked if not kind or i.get('type') == kind][:limit]


def place(lines: list[dict], boards: int, lookup: Callable[[str], dict | None],
          substitutes: Mapping[str, Mapping] | None = None, leave_out: Iterable[str] = (),
          substitute_check: Callable[[dict, dict], list[str]] | None = None) -> list[dict]:
    """The part placed on every BOM line, in his order (1 Dec): primary, else the library's
    alternatives, else his approved drop-in (substitutes, by the primary's LCSC number), else
    left out when leave_out names its LCSC number or all its designators, else short.

    Each line gets: need, original (with its live stock), tried, placed (or None), source
    (primary, alternative, drop-in, not fitted, no LCSC, short) and problems."""
    substitutes = dict(substitutes or {})
    leave_out = {str(item).strip() for item in leave_out}
    wanted = set()
    for line in lines:
        wanted.add(line['lcsc'])
        wanted.update(alt['lcsc'] for alt in line.get('alternatives', ()))
    wanted.update(str(sub.get('lcsc', '')) for sub in substitutes.values())
    wanted = sorted(code for code in wanted if LCSC.fullmatch(code))
    with ThreadPoolExecutor(max_workers=6) as pool:
        live = dict(zip(wanted, pool.map(lookup, wanted)))
    out = []
    # Stock already given to earlier lines, by LCSC number: two lines that fall back to one
    # alternative share its stock (PR #259 review: 60 + 60 passed against 100).
    taken: dict[str, int] = {}

    def left(code, info):
        return info['stock'] - taken.get(code, 0)
    for line in lines:
        need = needed(line['quantity'], boards, (live.get(line['lcsc']) or {}).get('loss'))
        original = dict(line.get('original') or {}, lcsc=line['lcsc'])
        entry = {'refs': line['refs'], 'value': line['value'], 'footprint': line['footprint'],
                 'quantity': line['quantity'], 'need': need, 'original': original, 'tried': [],
                 'placed': None, 'source': 'short', 'problems': [], 'warnings': []}
        out.append(entry)
        if not LCSC.fullmatch(line['lcsc']):
            entry['source'] = 'no LCSC'
            continue
        first = live.get(line['lcsc'])
        entry['listing'] = first
        original['stock'] = first['stock'] if first else None
        original['package'] = first['package'] if first else ''
        candidates = [('primary', line['lcsc'], dict(original))]
        candidates += [('alternative', alt['lcsc'], alt) for alt in line.get('alternatives', ())]
        for source, code, named in candidates:
            info = live.get(code)
            enough = needed(line['quantity'], boards, info.get('loss')) if info else need
            entry['tried'].append({'source': source, 'lcsc': code, 'stock': info['stock'] if info else None,
                                   'need': enough, **({'given_to_other_lines': taken[code]} if taken.get(code) else {})})
            if info and left(code, info) >= enough:
                taken[code] = taken.get(code, 0) + enough
                entry['need'] = enough
                entry['placed'] = dict(info, mpn=named.get('mpn') or info['mpn'],
                                       manufacturer=named.get('manufacturer') or info['manufacturer'])
                entry['source'] = source
                break
        if entry['placed']:
            continue
        sub = substitutes.get(line['lcsc'])
        if sub:
            code = str(sub.get('lcsc', '')).strip()
            info = live.get(code)
            entry['tried'].append({'source': 'drop-in', 'lcsc': code, 'stock': info['stock'] if info else None})
            problems = []
            if info is None:
                problems.append('%s is not listed at JLC' % code)
            else:
                enough = needed(line['quantity'], boards, info.get('loss'))
                if left(code, info) < enough:
                    problems.append('JLC holds %d of %s, %d needed%s' % (
                        info['stock'], code, enough,
                        ' (%d already given to other lines)' % taken[code] if taken.get(code) else ''))
                # JLC names one package differently per maker (DFN2030-6B-EP, DFN-6-EP(2x3) and DFN-6L(2x3)
                # are the same 2x3 mm body: P0009's Q1, 1 Dec), so a differing name is his to check, not a refusal.
                if first and info['package'] != first['package']:
                    entry['warnings'] = ['JLC names its package %s, the original %s: check the land pattern' % (
                        info['package'] or '?', first['package'] or '?')]
                if substitute_check:
                    problems += substitute_check(line, info)
            if problems:
                entry['problems'] = problems
            else:
                taken[code] = taken.get(code, 0) + enough
                entry['placed'] = info
                entry['need'] = enough
                entry['source'] = 'drop-in'
                entry['reason'] = str(sub.get('reason') or '').strip()[:300]
                entry['warnings'] = entry['warnings'] + ['weaker: %s' % w for w in line.get('worse', ())] + [
                    'acceptable here: %s' % why for why in line.get('weaker_ok', ())]
            continue
        if line['lcsc'] in leave_out or (line['refs'] and set(line['refs']) <= leave_out):
            entry['source'] = 'not fitted'
    return out


def placed_bom(placed: list[dict]) -> str:
    """JLC's BOM with the part placed on each line; lines not fitted are left out."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(('Comment', 'Designator', 'Footprint', 'LCSC Part #'))
    for entry in placed:
        if entry['source'] in ('not fitted', 'short'):
            continue
        lcsc = entry['placed']['lcsc'] if entry['placed'] else entry['original'].get('lcsc', '')
        writer.writerow((entry['value'], ','.join(entry['refs']), entry['footprint'], lcsc))
    return out.getvalue()


def _part(part: Mapping | None) -> str:
    if not part:
        return '—'
    text = ' '.join(str(part.get(k) or '') for k in ('mpn', 'manufacturer')).strip() or '?'
    return '%s (%s)' % (text, part.get('lcsc') or 'no LCSC')


def _cell(text) -> str:
    return str(text).replace('|', '/').replace('\n', ' ')


def eco_markdown(header: Mapping[str, str], placed: list[dict], pins: Mapping[str, list[dict]]) -> str:
    """The build ECO: every BOM line's original part and the part placed, changed lines first."""
    changed = [e for e in placed if e['source'] != 'primary']
    same = [e for e in placed if e['source'] == 'primary']
    lines = ['# Build ECO — %s' % header.get('name', ''), '']
    lines += ['- **%s:** %s' % (key, _cell(value)) for key, value in header.items() if key != 'name']
    lines += ['- **Stock rule:** JLC assembly stock, live: boards × per board, plus JLC\'s attrition for the part '
              '(%d%%, at least %d, where JLC lists none)' % (SPARE_PERCENT, SPARE_MINIMUM), '']
    lines += ['%d lines: %d as drawn, %d alternative, %d drop-in, %d NOT FITTED, %d without an LCSC number.' % (
        len(placed), len(same), sum(e['source'] == 'alternative' for e in placed),
        sum(e['source'] == 'drop-in' for e in placed), sum(e['source'] == 'not fitted' for e in placed),
        sum(e['source'] == 'no LCSC' for e in placed)), '']
    head = ['| Designators | Original part | Part placed | Why | Stock when checked |',
            '|---|---|---|---|---|']

    def row(entry):
        source = entry['source']
        stock = entry['placed']['stock'] if entry['placed'] else entry['original'].get('stock')
        if source == 'primary':
            why, placed_text = 'as drawn', 'same'
        elif source == 'alternative':
            why, placed_text = 'primary short: library alternative', _part(entry['placed'])
        elif source == 'drop-in':
            why = 'primary and alternatives short: approved drop-in' + (
                ' — %s' % entry['reason'] if entry.get('reason') else '') + ''.join(
                ' — %s' % warning for warning in entry.get('warnings', ()))
            placed_text = _part(entry['placed'])
        elif source == 'not fitted':
            why, placed_text = 'no stock at any step: left out of the BOM', '**NOT FITTED**'
        else:
            why, placed_text = 'no LCSC number on the part', '**NOT FITTED**'
        marker = '' if source == 'primary' else '**⚠** '
        return '| %s%s | %s | %s | %s | %s (need %d) |' % (
            marker, _cell(', '.join(entry['refs'])), _cell(_part(entry['original'])), _cell(placed_text),
            _cell(why), '?' if stock is None else stock, entry['need'])
    if changed:
        lines += ['## Changed from the schematic', ''] + head + [row(e) for e in changed] + ['']
    lines += ['## As drawn', ''] + head + [row(e) for e in same] + ['']
    for code, table in pins.items():
        lines += ['## Pins of drop-in %s' % code, '', '| Pin | Original | Drop-in | |', '|---|---|---|---|']
        lines += ['| %s | %s | %s | %s |' % (_cell(r['pin']), _cell(r['original']), _cell(r['substitute']),
                                            'same' if r['same'] else '**check**') for r in table]
        lines.append('')
    return '\n'.join(lines)


def eco_csv(placed: list[dict]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(('Designators', 'Quantity', 'Original MPN', 'Original manufacturer', 'Original LCSC',
                     'Placed MPN', 'Placed manufacturer', 'Placed LCSC', 'Source', 'Stock', 'Needed', 'Reason'))
    for entry in placed:
        original, part = entry['original'], entry['placed'] or {}
        writer.writerow((' '.join(entry['refs']), entry['quantity'], original.get('mpn', ''),
                         original.get('manufacturer', ''), original.get('lcsc', ''), part.get('mpn', ''),
                         part.get('manufacturer', ''), part.get('lcsc', ''), entry['source'],
                         part.get('stock', original.get('stock', '')), entry['need'], entry.get('reason', '')))
    return out.getvalue()


__all__ = ['JLC_SEARCH', 'SPARE_MINIMUM', 'SPARE_PERCENT', 'StockError', 'alternatives', 'bom_rows', 'candidates',
           'eco_csv', 'search_words',
           'eco_markdown', 'jlc_lookup', 'jlc_search', 'needed', 'next_alternative', 'pin_table', 'place', 'placed_bom']
