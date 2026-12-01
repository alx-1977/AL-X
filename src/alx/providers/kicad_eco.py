"""The change order of a KiCad job, and what makes a library part complete (D-085).

Mechanics only. The parts list compares her copy with his original part by part;
a library part's completeness is read from its own fields, its footprint file and
the local JLC catalogue. Nothing here judges whether a change is right: the
change order lists it, and Friedl's one yes approves it.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

# The fields every FireFli part carries when it is complete (D-085, library first).
REQUIRED_FIELDS = ('MPN', 'Manufacturer', 'Datasheet', 'LCSC')
SHOWN_FIELDS = ('value', 'footprint', 'mpn', 'manufacturer', 'lcsc')


def parts_list(folder: Path) -> dict[str, dict]:
    """Every placed part of a project's schematics by reference: its library part and the fields
    a change order shows. Power symbols and flags (#PWR, #FLG) are not parts."""
    from alx.providers.kicad_swap import _placed
    found = {}
    for names, lib_id, _own, fields, _key in _placed(Path(folder)):
        for ref in names:
            if ref.startswith('#'):
                continue
            found[ref] = {'part': lib_id, 'value': fields.get('Value', ''),
                          'footprint': fields.get('Footprint', ''), 'mpn': fields.get('MPN', ''),
                          'manufacturer': fields.get('Manufacturer', ''), 'lcsc': fields.get('LCSC', '')}
    return found


def _ref_key(ref: str):
    match = re.fullmatch(r'([A-Za-z_#]*)(\d*)(.*)', ref)
    prefix, number, rest = match.groups() if match else (ref, '', '')
    return (prefix, int(number) if number else -1, rest)


def part_changes(before: dict[str, dict], after: dict[str, dict], reasons: dict | None = None) -> list[dict]:
    """Each part added, removed, replaced (another library part) or changed (same part, other
    fields), by reference, with the old and new fields and her reason where she gave one."""
    reasons = reasons or {}
    changes = []
    for ref in sorted(set(before) | set(after), key=_ref_key):
        old, new = before.get(ref), after.get(ref)
        if old == new:
            continue
        if old is None:
            kind = 'added'
        elif new is None:
            kind = 'removed'
        elif old['part'] != new['part'] or old['mpn'] != new['mpn']:
            kind = 'replaced'
        else:
            kind = 'changed'
        entry = {'ref': ref, 'change': kind}
        if old is not None:
            entry['before'] = old
        if new is not None:
            entry['after'] = new
        if old is not None and new is not None:
            entry['fields_changed'] = [name for name in ('part',) + SHOWN_FIELDS if old.get(name) != new.get(name)]
        reason = reasons.get(ref)
        if isinstance(reason, str) and reason.strip():
            entry['reason'] = reason.strip()[:400]
        changes.append(entry)
    return changes


def designator_styles(board_text: str) -> dict[str, tuple]:
    """Each part's visible silkscreen designator style, by reference: (face, size, thickness, bold,
    italic). Logos and hidden or off-silk references are left out."""
    from alx.providers.kicad import sexpr
    found = {}
    for footprint in sexpr(board_text).named('footprint'):
        for prop in footprint.named('property'):
            if len(prop.children) < 3 or prop.children[1] != 'Reference' or not str(prop.children[2]).strip():
                continue
            layer = prop.named('layer')
            if not layer or not str(layer[0].children[1]).endswith('SilkS'):
                continue
            if any(len(h.children) < 2 or h.children[1] == 'yes' for h in prop.named('hide')):
                continue
            effects = prop.named('effects')
            font = effects[0].named('font') if effects else []
            font = font[0] if font else None

            def value(name, default=''):
                items = font.named(name) if font is not None else []
                return tuple(str(v) for v in items[0].children[1:]) if items else default
            found[str(prop.children[2])] = (value('face'), value('size'), value('thickness'),
                                            value('bold', ('no',)), value('italic', ('no',)))
    return found


def designator_mismatches(original_text: str, copy_text: str) -> list[str]:
    """Parts whose designator on her copy is not in the board's usual style, unless his original
    already had it that way (1 Dec: six new parts came in with the library's own text)."""
    from collections import Counter
    now, before = designator_styles(copy_text), designator_styles(original_text)
    if not now:
        return []
    usual = Counter(now.values()).most_common(1)[0][0]
    return sorted((ref for ref, style in now.items() if style != usual and before.get(ref) != style), key=_ref_key)


def _model_present(footprint_text: str, library_root: Path) -> tuple[bool, str]:
    """Whether a footprint names a 3D model that exists: a file in the library or one embedded."""
    models = re.findall(r'\(model\s+"?([^"\s)]+)', footprint_text)
    if not models:
        return False, '3D model (the footprint names none)'
    for model in models:
        if model.startswith('kicad-embed://'):
            name = model[len('kicad-embed://'):]
            if re.search(r'\(name\s+"%s"' % re.escape(name), footprint_text):
                return True, ''
            continue
        path = model.replace('${FIREFLI_KICAD_LIB}', str(library_root))
        if '${' not in path and Path(path).is_file():
            from alx.providers.kicad_models import plain_boxes
            if plain_boxes(Path(path).read_bytes()):
                # A box drawn from the datasheet size is a placeholder (Friedl, 1 Dec 2026).
                return False, "3D model (%s is only plain boxes, not the maker's model)" % Path(path).name
            return True, ''
    return False, '3D model (%s not found)' % models[0]


def jlc_stock(catalogue: Path, lcsc: str) -> int | None:
    """The stock of one LCSC number in the local JLC catalogue, or None when it is not listed."""
    connection = sqlite3.connect('file:%s?mode=ro' % catalogue, uri=True)
    try:
        row = connection.execute('SELECT stock FROM parts WHERE lcsc = ?', (lcsc,)).fetchone()
    finally:
        connection.close()
    return None if row is None else int(row[0] or 0)


def completeness(fields: dict, footprint_text: str | None, library_root: Path,
                 catalogue: Path | None) -> dict:
    """What a FireFli library part lacks before it may go on a schematic or board (D-085):
    missing lists each gap; stock is JLC's, from the local catalogue, as of its date."""
    missing = []
    for name in REQUIRED_FIELDS:
        if str(fields.get(name, '')).strip() in ('', '~'):
            missing.append(name)
    if not re.fullmatch(r'[^/\\:]+:[^/\\:]+', str(fields.get('Footprint', ''))):
        missing.append('footprint')
    elif footprint_text is None:
        missing.append('footprint (%s not in the library)' % fields['Footprint'])
    else:
        present, gap = _model_present(footprint_text, library_root)
        if not present:
            missing.append(gap)
    stock = None
    lcsc = str(fields.get('LCSC', '')).strip()
    if lcsc not in ('', '~'):
        if catalogue is None or not catalogue.is_file():
            missing.append('JLC stock (the local JLC catalogue is not there to check %s)' % lcsc)
        else:
            stock = jlc_stock(catalogue, lcsc)
            if stock is None:
                missing.append('LCSC %s (not in the JLC catalogue)' % lcsc)
    return {'complete': not missing, 'missing': missing, 'stock': stock}


__all__ = ['completeness', 'designator_mismatches', 'designator_styles', 'jlc_stock', 'part_changes', 'parts_list']
