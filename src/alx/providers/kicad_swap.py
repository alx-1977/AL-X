"""One library part for another at the same pins, schematic then board (26 Nov 2026).

"C94-C96 to 0402" on P0009 meant: find or make the library part, swap each symbol, swap
each footprint, check. The board agent worked each step out by reading code. swap_part
does it in one call per step of Friedl's order (D-082): the schematic first; once he has
approved it, the board, with every pad keeping its net and the footprint taking the new
part's fields (an assembler builds from those: 16 Nov the swapped switches still named the
old MPN). The scripts here run through the ordinary edit, so every check and gate applies.
"""
from __future__ import annotations

import re
from pathlib import Path
from alx.providers.kicad_library_parts import is_power_ref

# Fields a footprint never takes from its symbol: KiCad's own, and the simulator's.
NOT_ON_BOARD = ('Reference', 'Footprint', 'ki_keywords', 'ki_fp_filters', 'ki_description')
_PROPERTY = re.compile(r'\(property "((?:[^"\\]|\\.)*)" "((?:[^"\\]|\\.)*)"')
_RANGE = re.compile(r'^([A-Za-z_]+)(\d+)\s*[-–]\s*(?:\1)?(\d+)$')


def expand_refs(refs) -> list[str]:
    """References as given, with ranges spelt out: ["C94-C96", "R3"] -> C94, C95, C96, R3."""
    if not isinstance(refs, (list, tuple)):
        raise ValueError('refs is a list of references, e.g. ["C94-C96", "R3"]')
    out = []
    for given in refs:
        given = str(given).strip()
        span = _RANGE.match(given)
        if span:
            first, last = int(span.group(2)), int(span.group(3))
            if last < first or last - first > 200:
                raise ValueError('%s is not a range of references' % given)
            out.extend('%s%d' % (span.group(1), n) for n in range(first, last + 1))
        elif re.fullmatch(r'[A-Za-z_]+\d+[A-Za-z]?', given) or re.fullmatch(r'[A-Za-z_]{2,}', given):
            # A reference with no number is a reference too (P0026: JGND, a ground jumper).
            out.append(given)
        else:
            raise ValueError('%r is not a reference' % given)
    return list(dict.fromkeys(out))


def _unescape(value: str) -> str:
    return re.sub(r'\\(.)', r'\1', value)


def library_fields(symbol_block: str) -> dict[str, str]:
    """A library symbol's own fields, by name (its first property of each name)."""
    fields = {}
    for name, value in _PROPERTY.findall(symbol_block):
        fields.setdefault(_unescape(name), _unescape(value))
    return fields


def _placed(folder: Path):
    """(every reference, library ID, own Reference, fields, identity) of each placed symbol on the
    project's sheets; the identity is its sheet, UUID and unit, so the units of one part stay apart."""
    from alx.providers.kicad import sexpr
    for sheet in sorted(Path(folder).rglob('*.kicad_sch')):
        if any(piece.startswith('.') or piece == 'backups' or piece.endswith('-backups')
               for piece in sheet.relative_to(folder).parts[:-1]):
            continue
        # Parsed, not matched by layout: sheets AL/X wrote earlier can lack KiCad's own indentation
        # (27 Nov replay: P0009's C94-C96 began "(symbol" at column 0 and were not found).
        root = sexpr(sheet.read_text(errors='replace'))
        if root.name != 'kicad_sch':
            continue
        for symbol in root.named('symbol'):
            lib_id = [str(n.children[1]) for n in symbol.named('lib_id') if len(n.children) > 1][:1]
            fields = {}
            for n in symbol.named('property'):
                if len(n.children) > 2:
                    fields.setdefault(str(n.children[1]), str(n.children[2]))
            # Not fitted (DNP) is the symbol's own flag, kept beside its fields.
            dnp = any(len(n.children) > 1 and str(n.children[1]) == 'yes' for n in symbol.named('dnp'))
            fields['dnp'] = 'yes' if dnp else 'no'
            # Left out of the BOM: a hole or a test pad, not a part (Friedl, 4 Dec 2026).
            out_of_bom = any(len(n.children) > 1 and str(n.children[1]) == 'no' for n in symbol.named('in_bom'))
            fields['in_bom'] = 'no' if out_of_bom else 'yes'
            # The cached drawing it is drawn from: lib_name before lib_id, as KiCad reads it.
            lib_name = [str(n.children[1]) for n in symbol.named('lib_name') if len(n.children) > 1][:1]
            fields['drawing'] = lib_name[0] if lib_name else lib_id[0] if lib_id else ''
            own = fields.get('Reference')
            if not lib_id or not own:
                continue
            names = [own] + [str(n.children[1]) for n in _all(symbol, 'reference') if len(n.children) > 1]
            names = tuple(dict.fromkeys(n for n in names if not is_power_ref(n)))
            if names:
                uuid = [str(n.children[1]) for n in symbol.named('uuid') if len(n.children) > 1][:1]
                unit = [str(n.children[1]) for n in symbol.named('unit') if len(n.children) > 1][:1]
                identity = (str(sheet.relative_to(folder)), uuid[0] if uuid else own, unit[0] if unit else '1')
                yield names, lib_id[0], own, dict(fields, unit=identity[2]), identity


def placed_symbols(folder: Path) -> dict[str, tuple[str, str, tuple[str, ...]]]:
    """Every placed symbol by reference, across the project's sheets: (library ID, the symbol's own
    Reference, every reference it carries). A sheet used more than once gives one symbol several
    references; changing it changes them all."""
    return {name: (lib_id, own, names) for names, lib_id, own, _fields, _key in _placed(folder) for name in names}


def placed_parts(folder: Path) -> dict[str, dict]:
    """Every placed part by reference: its library ID, fields, whether it is fitted and its sheet.
    The one reader of a project's placed parts (P0026 sweep, 4 Dec 2026: four readers had grown,
    one matching text by indentation). Power symbols and flags are not parts."""
    found: dict[str, dict] = {}
    for names, lib_id, _own, fields, key in _placed(folder):
        for ref in names:
            found.setdefault(ref, {'ref': ref, 'lib_id': lib_id, 'drawing': fields.get('drawing') or lib_id,
                                   'fields': fields, 'dnp': fields.get('dnp') == 'yes', 'sheet': key[0]})
    return found


def unit_counts(folder: Path) -> dict[str, int]:
    """How many placed symbols (units) each reference is drawn with: an MCU in two units is 2."""
    counts: dict[str, int] = {}
    for names, _lib_id, _own, _fields, _key in _placed(folder):
        for ref in names:
            counts[ref] = counts.get(ref, 0) + 1
    return counts


def off_library_parts(folder: Path) -> list[tuple[str, str]]:
    """(reference, library ID) of every placed part that is not a FireFli library part. A symbol left
    out of the BOM is a hole or a test pad, not a part."""
    from alx.providers.kicad_library_parts import is_firefli
    return sorted((ref, part['lib_id']) for ref, part in placed_parts(folder).items()
                  if not is_firefli(part['lib_id']) and not part['lib_id'].startswith('power:')
                  and part['fields'].get('in_bom') != 'no')


SHOWN_CHANGES = 60


def symbol_changes(before: Path, after: Path) -> tuple[list[dict], int]:
    """What an edit changed on the placed symbols, part by part: its library symbol and each field
    that differs, old and new (27 Nov replay: the board agent read a 25 kB diff of three swapped
    capacitors 27 times, 2000 characters a call, to see what it had changed). Each placed symbol is
    compared by its sheet, UUID and unit; returns the first SHOWN_CHANGES and how many more there are."""
    def parts(folder):
        return {key: dict(fields, lib_id=lib_id, ref=own) for _names, lib_id, own, fields, key in _placed(folder)}
    old, new = parts(before), parts(after)
    out = []
    for key in sorted(old.keys() | new.keys(), key=lambda k: ((old.get(k) or new.get(k))['ref'], k)):
        was, now = old.get(key), new.get(key)
        either = now or was
        if was is None or now is None:
            out.append({'ref': either['ref'], 'unit': either['unit'], 'change': 'added' if was is None else 'removed',
                        'lib_id': either['lib_id']})
            continue
        # The drawing is news only when a lib_name drawing is involved; otherwise it is the lib_id again.
        plain_drawing = was.get('drawing') == was.get('lib_id') and now.get('drawing') == now.get('lib_id')
        names = [name for name in dict.fromkeys([*was, *now]) if name != 'unit' and was.get(name) != now.get(name)
                 and not (name == 'drawing' and plain_drawing)]
        if names:
            out.append({'ref': now['ref'], 'unit': now['unit'], 'change': 'changed',
                        'was': {n: was.get(n) for n in names}, 'now': {n: now.get(n) for n in names}})
    return out[:SHOWN_CHANGES], max(0, len(out) - SHOWN_CHANGES)


def _all(node, name):
    for child in node.children:
        if hasattr(child, 'children'):
            if child.name == name:
                yield child
            yield from _all(child, name)


def schematic_refs(placed: dict, refs: list[str]) -> list[str]:
    """The symbols to swap for these references, by their own Reference. A shared sheet's symbol
    serves every use of the sheet, so all its references must be asked for together."""
    out = []
    for ref in refs:
        _lib_id, own, names = placed[ref]
        left = [name for name in names if name not in refs]
        if left:
            raise ValueError('%s is on a sheet used more than once: swapping it also changes %s. Name them '
                             'all, or give that use its own sheet first' % (ref, ', '.join(left)))
        out.append(own)
    return list(dict.fromkeys(out))


def schematic_script_many(parts: dict[str, str]) -> str:
    """Each named symbol becomes its part where it stands, all in one edit (P0026: 156 resistors and
    capacitors in 24 groups); a pin that moved is joined back by a wire from where it was, so every
    connection stays, and a two-pin part sits centred between the old pin ends."""
    return '''import json
parts, done, joined = %r, [], []
for name in sheets():
    s = sheet(name)
    here = [item for item in s.symbols() if item["ref"] in parts and item["lib_id"] != parts[item["ref"]]]
    for item in here:
        # Each unit of a part drawn in several by its own id (P0026: U2's second unit was left).
        def unit_now():
            return next(x for x in s.symbols(only=item["ref"]) if x["uuid"] == item["uuid"])
        before = item["pins"]
        s.swap_symbol(item["ref"], parts[item["ref"]], uuid=item["uuid"] or None)
        after = unit_now()["pins"]
        if len(before) == 2 and set(before) == set(after):
            # A two-pin part sits centred between the old pin ends (convert/schswap.py, P0005): a
            # shorter part's joining wires then run inside the old span, never onto a wire beyond
            # it (P0026: off-centre swaps left 30 T-joins on Altium wires).
            old_mid = [sum(p[i] for p in before.values()) / 2 for i in (0, 1)]
            new_mid = [sum(p[i] for p in after.values()) / 2 for i in (0, 1)]
            shift = (round(old_mid[0] - new_mid[0], 4), round(old_mid[1] - new_mid[1], 4))
            if shift != (0.0, 0.0):
                x, y = unit_now()["at"]
                s.swap_symbol(item["ref"], parts[item["ref"]], at=(x + shift[0], y + shift[1]),
                              uuid=item["uuid"] or None)
                after = unit_now()["pins"]
        for number, old in before.items():
            new = after.get(number)
            if new is not None and tuple(new) != tuple(old):
                s.add_wire(tuple(old), tuple(new))
                joined.append("%%s.%%s" %% (item["ref"], number))
        if item["ref"] not in done:
            done.append(item["ref"])
    if here:
        # A new part's value is another length: its text placed again, clear of the rest.
        s.tidy_all_fields(sorted({item["ref"] for item in here}))
        s.save()
print(json.dumps({"swapped": done, "joined": joined}))
''' % (dict(sorted(parts.items())),)


def out_of_bom_script(refs: list[str]) -> str:
    """Each named symbol left out of the BOM where it stands, in one edit: a hole or a test pad."""
    return '''import json
refs, done = %r, []
for name in sheets():
    s = sheet(name)
    here = sorted({item["ref"] for item in s.symbols() if item["ref"] in refs})
    for ref in here:
        s.leave_out_of_bom(ref)
        done.append(ref)
    if here:
        s.save()
print(json.dumps({"out_of_bom": done}))
''' % (sorted(refs),)


def board_script_many(groups: list[tuple[list[str], str, dict[str, str], tuple]]) -> str:
    """Each group (refs, footprint, fields, keep) takes its footprint in place, every pad keeping its
    net, with the new part's fields; refs in keep already have the footprint and take only the fields.
    All in one edit, the zones poured once."""
    return '''import json
board, unconnected = load(), {}
for refs, keep, footprint, fields in %r:
    for ref in refs:
        if ref not in keep:
            got = replace_part(board, ref, footprint)
            if got["unconnected"]:
                unconnected[ref] = got["unconnected"]
        for name, value in fields.items():
            set_field(board, ref, name, value)
refill(board)
save(board)
print(json.dumps({"unconnected": unconnected}))
''' % ([(sorted(refs), sorted(keep), footprint.replace(':', '/', 1), fields) for refs, footprint, fields, keep in groups],)


def board_fields(fields: dict[str, str]) -> dict[str, str]:
    return {name: value for name, value in fields.items()
            if name not in NOT_ON_BOARD and not name.startswith(('ki_', 'Sim.'))}


__all__ = ['unit_counts', 'out_of_bom_script', 'board_fields', 'board_script_many', 'off_library_parts', 'placed_parts',
           'schematic_script_many', 'expand_refs', 'library_fields', 'placed_symbols', 'schematic_refs', 'symbol_changes']
