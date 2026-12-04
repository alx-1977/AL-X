"""Part facts read once from a datasheet and kept with the FireFli library (27 Nov 2026).

P0009's B-SoM to M-SoM job made 808 calls; 335 were reads, the same M-SoM datasheet
26 times and Particle's pin maps about 60, because nothing learnt was kept from one
call to the next. Here what she finds (each pin's name and function, layout and
design notes) is saved in the library's facts/ folder, one JSON file per part,
every fact naming the document and page it came from, and handed back whenever
that part comes up again. Friedl, 27 Nov: saved without asking him; facts are
notes, never the symbols or footprints.

What a fact says is AL/X's reading (Law 1); keeping, merging and finding it again
is mechanical (Law 2).
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import tempfile
from collections.abc import Mapping
from datetime import date
from pathlib import Path

FOLDER = "facts"
from alx.contracts.kicad import FACT_FIELDS, SAVE_FIELDS  # noqa: E402,F401 - the one list, shared with the board agent
MAX_PINS = 400
MAX_NOTES = 80
MAX_INDEX = 60
# Simple passives: the library part holds all a job needs (value, package, rating, LCSC).
PASSIVE_LIBRARIES = ("FireFli_Resistors", "FireFli_Capacitors", "FireFli_Inductors")
MAX_ALIASES = 20
MAX_TEXT = 600
# Pins handed over per call, by their text: a 400-pin part comes in pieces (start, next_start).
PIN_PAGE_CHARACTERS = 15_000
MAX_SHORT = 300


class FactsError(ValueError):
    """Facts that cannot be kept as given; the message says why."""


def key_of(name: str) -> str:
    """A part name compared the way people write it: case, dashes and spaces ignored."""
    return re.sub(r"[^0-9a-z]", "", str(name).casefold())


def part_of_document(path: str) -> str:
    """The part a datasheet file names: fetch_datasheet adds -<hash> after the part number."""
    stem = Path(str(path)).stem
    return re.sub(r"-[0-9a-f]{6,}$", "", stem, flags=re.IGNORECASE)


def file_name(part: str) -> str:
    name = re.sub(r"[^0-9A-Za-z._+-]", "_", part.strip()).strip("._")
    if not name:
        raise FactsError("part must name the part (its part number)")
    return name + ".json"


def _entries(library: Path):
    folder = library / FOLDER
    if not folder.is_dir():
        return
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            yield path, data


def find(library: Path, name: str) -> tuple[Path, dict] | None:
    """The facts held for a part, by its name or any alias, or None."""
    wanted = key_of(name)
    if not wanted:
        return None
    for path, data in _entries(library):
        names = [path.stem, data.get("part", "")] + list(data.get("aliases") or [])
        if wanted in {key_of(item) for item in names if isinstance(item, str)}:
            return path, data
    return None


def held(library: Path) -> dict[str, str]:
    """Every name facts are held under (part and aliases, compared form) -> the part."""
    out: dict[str, str] = {}
    for path, data in _entries(library):
        part = str(data.get("part") or path.stem)
        for item in [path.stem, part] + list(data.get("aliases") or []):
            if isinstance(item, str) and key_of(item):
                out[key_of(item)] = part
    return out


_SYMBOLS: dict = {}


def library_part(library: Path, name: str) -> dict | None:
    """The FireFli library symbol a part number names: {"library", "symbol", "pins" (its pin
    numbers, empty for a symbol that extends another), "fields"}, or None."""
    # LIBRARY:NAME, as find_part gives it, is that library's symbol (review of #255).
    only, _, bare = str(name).rpartition(":")
    wanted = key_of(bare)
    if not wanted:
        return None
    for path in sorted((Path(library) / "symbols").glob("*.kicad_sym")):
        if only and path.stem != only:
            continue
        try:
            stamp = path.stat().st_mtime_ns
        except OSError:
            continue
        cached = _SYMBOLS.get(path)
        if cached is None or cached[0] != stamp:
            text = path.read_text(errors="replace")
            names = {key_of(m.group(1)): (m.group(1), m.start()) for m in re.finditer(r'\n\t\(symbol "([^"]+)"', text)}
            cached = _SYMBOLS[path] = (stamp, text, names)
        _, text, names = cached
        if wanted not in names:
            continue
        symbol, start = names[wanted]
        start = text.index("(", start)
        depth, end, quoted, escaped = 0, start, False, False
        for end in range(start, len(text)):
            char = text[end]
            if quoted:
                # A bracket inside a quoted value is text, not structure (review of #255).
                escaped, quoted = (False, True) if escaped else (char == "\\", char != '"')
                continue
            if char == '"':
                quoted = True
            depth += {"(": 1, ")": -1}.get(char, 0)
            if depth == 0:
                break
        block = text[start:end + 1]
        fields = {}
        for field, value in re.findall(r'\(property "((?:[^"\\]|\\.)*)" "((?:[^"\\]|\\.)*)"', block):
            fields.setdefault(field, value)
        return {"library": path.stem, "symbol": symbol, "fields": fields,
                "pins": sorted(set(re.findall(r'\(number "([^"]*)"', block)), key=_pin_order)}
    return None


def pins_total(library: Path, part: str, data: dict | None = None) -> int | None:
    """How many pins the part's pin table has: its own library symbol's, or the one its facts fit."""
    for name in (part, (data or {}).get("fits")):
        symbol = library_part(library, name) if name else None
        # A connector's mounting and shield pads are in no datasheet's pin table.
        pins = [n for n in (symbol or {}).get("pins") or ()
                if not re.fullmatch(r"(?i)(MP|MH|SH|SHIELD|SHELL)\d*", n)]
        if pins:
            return len(pins)
    return None


def passive(part: dict | None) -> bool:
    return bool(part) and part["library"] in PASSIVE_LIBRARIES


def _held(data: dict, total: int | None) -> dict:
    held = len(data.get("pins") or {})
    out = {"pins_held": held}
    if total:
        out.update(pins_total=total, complete=held >= total)
    return out


def view(path: Path, data: dict, start: int = 0, total: int | None = None) -> dict:
    """The facts as she reads them: pins as one line each, keyed by pin number, from pin
    index start for about PIN_PAGE_CHARACTERS (next_start says where the rest begins);
    the notes come with the first piece."""
    ordered = sorted((data.get("pins") or {}).items(), key=lambda kv: _pin_order(kv[0]))
    pins, used, index = {}, 0, max(0, start)
    while index < len(ordered):
        number, pin = ordered[index]
        text = " | ".join(str(pin[k]) for k in ("name", "kind", "function", "note") if pin.get(k))
        line = "%s (%s p.%s)" % (text, pin.get("source", "?"), pin.get("page", "?"))
        if pins and used + len(line) > PIN_PAGE_CHARACTERS:
            break
        pins[number], used, index = line, used + len(line), index + 1
    notes = [] if start else [
        "%s%s (%s p.%s)" % ((note["topic"] + ": ") if note.get("topic") else "", note["text"],
                            note.get("source", "?"), note.get("page", "?"))
        for note in data.get("notes") or []]
    out = {"part": data.get("part") or path.stem, "aliases": list(data.get("aliases") or []),
           "description": data.get("description") or "", "sources": list(data.get("sources") or []),
           "pins": pins, "pin_count": len(ordered), "notes": notes, "updated": data.get("updated") or "",
           "file": str(path), "fits": data.get("fits") or "",
           "index": ["%s: p.%s" % (item["topic"], item["page"]) for item in data.get("index") or []],
           "category": data.get("category") or "",
           "specs": ["%s%s: %s %s (%s, %s p.%s)" % (s["name"], " @ " + s["condition"] if s.get("condition") else "",
                                                 s["value"], s.get("unit", ""), s["better"], s.get("source", "?"),
                                                 s.get("page", "?")) for s in (data.get("specs") or {}).values()],
           **_held(data, total)}
    if index < len(ordered):
        out["next_start"] = index
    return out


def brief(path: Path, data: dict, total: int | None = None) -> dict:
    """What a datasheet read carries: that facts are kept and how many, never the facts
    themselves, so the document's own text always arrives whole."""
    held = _held(data, total)
    if held.get("complete") is False or not data.get("index"):
        # 28 Nov replay: the M-SoM's facts held one pin of 70; told only "facts are kept", she read
        # its datasheet twice and never completed them.
        lacking = (["pins held %d of %d" % (held["pins_held"], held["pins_total"])] if held.get("complete") is False
                   else []) + ([] if data.get("index") else ["no page index"])
        hint = ("kept facts are incomplete (%s): while this datasheet is open, save the rest in one part_facts "
                "call, so no later job reads it again" % ", ".join(lacking))
    else:
        hint = "kept facts: part_facts gives them, with the page index; read here only the page of something they lack"
    return {"part": data.get("part") or path.stem, "pins": len(data.get("pins") or {}),
            "notes": len(data.get("notes") or []), **held, "hint": hint}


def _same_words(text: str) -> str:
    # Only spacing and case: a decimal point or sign changes a value (1.8 V is not 18 V).
    return " ".join(str(text).split()).casefold()


def _pin_order(number: str):
    return [(0, int(part)) if part.isdigit() else (1, part) for part in re.findall(r"\d+|\D+", str(number))]


def _text(value, field: str, limit: int, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise FactsError("%s must be text" % field)
    value = " ".join(value.split())
    if required and not value:
        raise FactsError("%s is needed" % field)
    if len(value) > limit:
        raise FactsError("%s is longer than %d characters; keep each fact short" % (field, limit))
    return value


def _page(value, where: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise FactsError("%s needs page: the datasheet page it is read from (a whole number)" % where)
    return value


def save(library: Path, part: str, *, source: str = "", aliases=(), description: str = "",
         pins=(), notes=(), index=(), fits: str = "", category: str = "", specs=()) -> tuple[Path, dict, dict]:
    """Merge new facts into the part's file; returns (path, data, counts saved).

    A pin given again replaces what was held for that pin; a note already held
    (same words) is not added twice. Every pin and note names its page in source.
    """
    part = _text(part, "part", 100, required=True)
    from alx.providers.kicad_compare import CATEGORIES, KINDS, CompareError, check_spec, spec_key
    pins, notes, sections, specs = list(pins or ()), list(notes or ()), list(index or ()), list(specs or ())
    if (pins or notes or sections or specs) and not str(source or "").strip():
        raise FactsError("source is needed with pins or notes: the datasheet (or document) path they are read from")
    label = Path(str(source)).name if source else ""
    folder = library / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    lock = os.open(folder, os.O_RDONLY)  # the folder itself: no lock file left in his library
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        found = find(library, part)
        if found is None:
            path, data = folder / file_name(part), {"part": part}
        else:
            path, data = found
        counts = {"pins": 0, "notes": 0, "aliases": 0, "index": 0}
        stored_pins = dict(data.get("pins") or {})
        for index, pin in enumerate(pins):
            if not isinstance(pin, Mapping):
                raise FactsError("pins[%d] must be an object" % index)
            number = _text(pin.get("number"), "pins[%d].number" % index, 20, required=True)
            kind = _text(pin.get("kind"), "pins[%d].kind" % index, 20)
            if kind and kind not in KINDS:
                raise FactsError("pins[%d].kind is one of %s" % (index, ", ".join(KINDS)))
            entry = {"name": _text(pin.get("name"), "pins[%d].name" % index, 100, required=True), "kind": kind,
                     "function": _text(pin.get("function"), "pins[%d].function" % index, MAX_SHORT),
                     "note": _text(pin.get("note"), "pins[%d].note" % index, MAX_SHORT),
                     "source": label, "page": _page(pin.get("page"), "pins[%d]" % index)}
            stored_pins[number] = {k: v for k, v in entry.items() if v != ""}
            counts["pins"] += 1
        if len(stored_pins) > MAX_PINS:
            raise FactsError("more than %d pins for one part" % MAX_PINS)
        stored_notes = list(data.get("notes") or [])
        known = {_same_words(note.get("text", "")) for note in stored_notes}
        for index, note in enumerate(notes):
            if not isinstance(note, Mapping):
                raise FactsError("notes[%d] must be an object" % index)
            text = _text(note.get("text"), "notes[%d].text" % index, MAX_TEXT, required=True)
            entry = {"topic": _text(note.get("topic"), "notes[%d].topic" % index, 60), "text": text,
                     "source": label, "page": _page(note.get("page"), "notes[%d]" % index)}
            if _same_words(text) in known:
                continue
            known.add(_same_words(text))
            stored_notes.append({k: v for k, v in entry.items() if v != ""})
            counts["notes"] += 1
        if len(stored_notes) > MAX_NOTES:
            raise FactsError("more than %d notes for one part: keep the ones a later job needs" % MAX_NOTES)
        # The page of each section, so a later detail is read at its page only (28 Nov, Friedl).
        stored_index = {key_of(item.get("topic", "")): item for item in data.get("index") or []}
        for number, item in enumerate(sections):
            if not isinstance(item, Mapping):
                raise FactsError("index[%d] must be an object" % number)
            topic = _text(item.get("topic"), "index[%d].topic" % number, 60, required=True)
            stored_index[key_of(topic)] = {"topic": topic, "page": _page(item.get("page"), "index[%d]" % number),
                                           "source": label}
            counts["index"] += 1
        if len(stored_index) > MAX_INDEX:
            raise FactsError("more than %d index entries" % MAX_INDEX)
        stored_aliases = list(data.get("aliases") or [])
        names = {key_of(item) for item in stored_aliases + [data.get("part", ""), path.stem]}
        for item in aliases or ():
            item = _text(item, "aliases", 100)
            if item and key_of(item) not in names:
                owner = find(library, item)
                if owner is not None and owner[0] != path:
                    raise FactsError("%s already names another part's facts (%s)" % (item, owner[0].name))
                names.add(key_of(item))
                stored_aliases.append(item)
                counts["aliases"] += 1
        if len(stored_aliases) > MAX_ALIASES:
            raise FactsError("more than %d aliases" % MAX_ALIASES)
        # A part's kind and its ratings, so a replacement is compared by code (1 Dec 2026).
        category = _text(category, "category", 20) or data.get("category", "")
        if category and category not in CATEGORIES:
            raise FactsError("category is one of %s" % ", ".join(CATEGORIES))
        if specs and not category:
            raise FactsError("specs need the part's category (%s)" % ", ".join(CATEGORIES))
        stored_specs = dict(data.get("specs") or {})
        for number, item in enumerate(specs):
            if not isinstance(item, Mapping):
                raise FactsError("specs[%d] must be an object" % number)
            name = _text(item.get("name"), "specs[%d].name" % number, 40, required=True)
            condition = _text(item.get("condition"), "specs[%d].condition" % number, 60)
            value = item.get("value")
            if isinstance(value, str):
                value = _text(value, "specs[%d].value" % number, 40, required=True)
            try:
                unit, better = check_spec(category, name, _text(item.get("unit"), "specs[%d].unit" % number, 12),
                                          str(item.get("better") or ""), value)
            except CompareError as error:
                raise FactsError("specs[%d]: %s" % (number, error)) from error
            stored_specs[spec_key(name, condition)] = {
                k: v for k, v in {"name": name, "condition": condition, "value": value, "unit": unit,
                                  "better": better, "source": label,
                                  "page": _page(item.get("page"), "specs[%d]" % number)}.items() if v != ""}
            counts["specs"] = counts.get("specs", 0) + 1
        description = _text(description, "description", MAX_SHORT)
        sources = list(data.get("sources") or [])
        if source and str(source) not in sources:
            sources.append(str(source))
        data = dict(data, aliases=stored_aliases, sources=sources, pins=stored_pins, notes=stored_notes,
                    index=sorted(stored_index.values(), key=lambda item: (item["page"], item["topic"])),
                    updated=date.today().isoformat())
        if description:
            data["description"] = description
        if category:
            data["category"] = category
        if stored_specs:
            data["specs"] = stored_specs
        # The library symbol these pins land on when the part is not one itself (the M-SoM on the
        # M.2 connector symbol): its pins count whether the pin table is complete.
        fits = _text(fits, "fits", 100)
        if fits:
            data["fits"] = fits
        handle, temporary = tempfile.mkstemp(dir=folder, prefix=".facts-", suffix=".json")
        try:
            with os.fdopen(handle, "w") as out:
                json.dump(data, out, indent=1, ensure_ascii=False, sort_keys=True)
                out.write("\n")
            os.replace(temporary, path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
    finally:
        os.close(lock)
    return path, data, counts


__all__ = ["FactsError", "brief", "find", "held", "key_of", "library_part", "part_of_document", "passive", "pins_total", "save",
           "view"]
