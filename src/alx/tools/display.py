"""AL/X shows Friedl something on her screen (D-073).

One capability, `show_on_screen`: a title, an information column and up to two
board views, drawn over the moving wave the reader screen uses. She decides
what to show and what each mark means; the viewer only draws it. Board views
are read from KiCad files, his (read only, through a copy) or her own work
copies, so what he sees is his actual copper. A reference is a section of a
datasheet page shown as printed, never redrawn, with her boxes on it.
"""

from __future__ import annotations

import threading
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, Mapping

from alx.contracts import (
    CapabilityDefinition,
    CapabilityResult,
    CapabilityResultState,
    SideEffect,
    StructuredSchema,
    ValueKind,
)

SHOW_ON_SCREEN = "show_on_screen"
TONES = ("ok", "bad", "info", "warn")
MAX_ITEMS = 12
MAX_VIEWS = 2
MAX_PAGES = 2
MAX_BOXES = 8
SIDES = ("right", "left", "below")
_FAILURES = ("arguments_unusable", "board_unavailable", "path_denied", "section_failed",
             "section_too_large", "engine_unavailable", "unavailable", "document_unavailable",
             "page_failed")

_STRING = StructuredSchema(ValueKind.STRING)
_NUMBER = StructuredSchema(ValueKind.NUMBER)
_NAMES = StructuredSchema(ValueKind.ARRAY, items=_STRING)
_POINT = StructuredSchema(ValueKind.ARRAY, items=_NUMBER)
_TONED = StructuredSchema(ValueKind.OBJECT, {"text": _STRING, "tone": _STRING}, ("text",),
                          extra_properties=False)
_ITEM = StructuredSchema(ValueKind.OBJECT, {"title": _STRING, "detail": _STRING, "tone": _STRING},
                         ("title",), extra_properties=False)
_DIM = StructuredSchema(ValueKind.OBJECT, {"from": _POINT, "to": _POINT, "text": _STRING,
                                           "tone": _STRING}, ("from", "to", "text"),
                        extra_properties=False)
_VIEW = StructuredSchema(
    ValueKind.OBJECT,
    {"label": _STRING, "sublabel": _STRING, "tone": _STRING,
     "board": _STRING, "work_copy_id": _STRING, "footprint": _STRING, "window": _POINT,
     "refs": _NAMES, "nets": _NAMES, "planes": _NAMES,
     "marks": StructuredSchema(ValueKind.OBJECT), "rotate": StructuredSchema(ValueKind.BOOLEAN),
     "placement": StructuredSchema(ValueKind.BOOLEAN),
     "dims": StructuredSchema(ValueKind.ARRAY, items=_DIM)},
    ("label",), extra_properties=False)
_BOX = StructuredSchema(ValueKind.OBJECT, {"at": _POINT, "label": _STRING, "tone": _STRING,
                                           "side": _STRING}, ("at", "label"), extra_properties=False)
_PAGE = StructuredSchema(
    ValueKind.OBJECT,
    {"page": StructuredSchema(ValueKind.INTEGER), "section": _POINT, "caption": _STRING,
     "boxes": StructuredSchema(ValueKind.ARRAY, items=_BOX)},
    ("page", "section"), extra_properties=False)
_SCHEMATIC = StructuredSchema(
    ValueKind.OBJECT,
    {"work_copy_id": _STRING, "sheet": _STRING, "refs": _NAMES, "label": _STRING, "sublabel": _STRING},
    ("work_copy_id", "sheet", "refs"), extra_properties=False)
_CHECKED = StructuredSchema(ValueKind.OBJECT, {"layout_check": _STRING, "no_layout": _STRING},
                            (), extra_properties=False)
_REFERENCE = StructuredSchema(
    ValueKind.OBJECT,
    {"label": _STRING, "sublabel": _STRING, "document": _STRING,
     "pages": StructuredSchema(ValueKind.ARRAY, items=_PAGE)},
    ("label", "document", "pages"), extra_properties=False)

DEFINITION = CapabilityDefinition(
    SHOW_ON_SCREEN,
    "Show Friedl something on your screen, over the moving wave: a title, a verdict, a short "
    "column of items and up to two board views side by side - his board on the left, your "
    "fix on a work copy on the right - so he can accept the change or not. Say one line and "
    "let the screen carry the detail. A review shows corrections, not questions: correct the "
    "board on your copy first, show Current and Amended, then at most one short line asking "
    "whether a difference was intended; never ask him how to review or what to check. title is the part or subject only (e.g. AE1); context "
    "names the project. Text limits, in characters: title 24, subtitle 40, context 80, "
    "verdict 120, item title 80 and detail 200, note 400, said 300, view label 40 and "
    "sublabel 60. Tones: ok (green, correct), bad (red, needs attention), info (cyan). "
    "Lead the items with what is wrong; what is correct gets one quiet item. A view reads a "
    "window [x0, y0, x1, y1] in mm of a KiCad board - board is a path in his design folders "
    "(read through a copy, never changed), work_copy_id one of your own copies; for a library "
    "copy add footprint LIBRARY/NAME, drawn alone as part FP, as check_layout measures it. Leave window "
    "out: the named parts are then framed with a fixed margin, both views in one frame, the "
    "same way every time. Include every "
    "part of the circuit, from its connector on. refs are the parts to draw, nets the tracks, "
    "vias and copper shapes, planes the ground or power pours to show faintly; a signal pour "
    "named in nets and not in planes is drawn as copper. marks colours a part, "
    "'net:<name>' or 'keepout' by tone; mark what differs red on his board and green on your "
    "copy; unmarked copper is blue. placement true draws the named parts alone, no copper, "
    "with pin 1 ringed and pin numbers on the pads: the placement step (D-082) is shown so, "
    "both views alike. rotate turns the view 90 degrees. dims draws dimension "
    "lines between two points in mm. reference is the datasheet section the layout follows, "
    "shown as printed behind a link, never redrawn: document is the PDF in his design "
    "folders, each page a page number and a section [x0, y0, x1, y1] in points from the top "
    "left of the page, boxes the places where his layout differs, in the same points, each "
    "with a short label such as his value. Showing replaces what is on screen; he closes it. "
    "shown is true only when the screen reported drawing it; when false it is not on screen "
    "(closed, not open or broken), so say that, never that it is showing. When shown, the "
    "screen itself comes back to you as a picture with this result: look at it before you "
    "say anything about it, and if something is missing or wrong on it, fix it and show "
    "again rather than describe the gap. Names not on the board are refused; every "
    "connection of a part you name is drawn, with its silkscreen marks. Two views are "
    "headed Current (his board) and Amended (your copy), in that order. A view of your "
    "copy, and a datasheet shown beside your own items or verdict (a footprint against its "
    "land pattern), need checked: never type readings yourself. layout_check is the check_id "
    "of a kicad check_layout of that copy or of the footprint in a library copy "
    "against the manufacturer's drawing, made after its last edit. The screen shows what "
    "KiCad measured against each number, red where it differs, amber where a number is not "
    "yet accounted for, and boxes them on the datasheet page; the verdict cannot be ok "
    "unless the check passed. Only where no datasheet gives a layout for these parts, "
    "no_layout says so in a short reason, shown to him as not checked. A question about parts "
    "on a schematic shows them: schematic names your copy (work_copy_id), one sheet file and up to "
    "8 refs, and KiCad's drawing of that part of the sheet fills the screen with each part boxed, "
    "beside your title, verdict and items: the question in plain words, what each choice means "
    "and what you propose. Never ask him about parts he cannot see. Not with views.",
    StructuredSchema(
        ValueKind.OBJECT,
        {"title": _STRING, "subtitle": _STRING, "context": _STRING, "verdict": _TONED,
         "items": StructuredSchema(ValueKind.ARRAY, items=_ITEM), "note": _STRING,
         "said": _STRING, "views": StructuredSchema(ValueKind.ARRAY, items=_VIEW),
         "reference": _REFERENCE, "checked": _CHECKED, "schematic": _SCHEMATIC},
        ("title",), extra_properties=False),
    StructuredSchema(
        ValueKind.OBJECT, {"shown": StructuredSchema(ValueKind.BOOLEAN),
                           "version": StructuredSchema(ValueKind.INTEGER),
                           "views": StructuredSchema(ValueKind.ARRAY,
                                                     items=StructuredSchema(ValueKind.OBJECT)),
                           "reference_pages": StructuredSchema(ValueKind.INTEGER),
                           "image_sha256": StructuredSchema(ValueKind.STRING),
                           "screen_image": StructuredSchema(ValueKind.STRING),
                           "nets_drawn": StructuredSchema(ValueKind.ARRAY,
                                                          items=StructuredSchema(ValueKind.ARRAY,
                                                                                 items=StructuredSchema(ValueKind.STRING)))},
        ("shown", "version"), extra_properties=False),
    SideEffect.NONE,
    _FAILURES,
)
DEFINITIONS = (DEFINITION,)


def _json_value(value: Any) -> Any:
    """Copy frozen structured containers into frontend JSON containers."""
    if isinstance(value, Mapping):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    return value


class DisplayBoard:
    """What is on the viewer now; the screen polls it and opens on a new version."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # Each run has its own id, so a screen left open across a restart
        # never mistakes a new display for one it has already seen.
        self._id = uuid.uuid4().hex
        self._version = 0
        self._display: dict[str, Any] | None = None
        # Datasheet section images of the current version, served apart from
        # the display itself, which her screen polls every two seconds.
        self._assets: tuple[bytes, ...] = ()
        # The newest version the screen reported drawing. Publishing is not
        # showing: on 2026-11-10 the screen had crashed and she still told
        # Friedl it was on screen, because publishing alone said "shown".
        self._drawn = 0
        self._drawn_changed = threading.Condition(self._lock)

    def publish(self, display: Mapping[str, Any], assets: tuple[bytes, ...] = ()) -> int:
        with self._lock:
            self._version += 1
            self._display = dict(display)
            self._assets = tuple(assets)
            return self._version

    def asset(self, board_id: str, version: int, index: int) -> bytes | None:
        """An image of the version on screen now; anything else is gone."""
        with self._lock:
            if board_id != self._id or version != self._version or not 0 <= index < len(self._assets):
                return None
            return self._assets[index]

    def mark_drawn(self, board_id: str, version: int) -> None:
        """The screen drew this version (it reports after drawing it)."""
        with self._lock:
            if board_id == self._id and 0 < version <= self._version:
                self._drawn = max(self._drawn, version)
                self._drawn_changed.notify_all()

    def wait_drawn(self, version: int, timeout: float) -> bool:
        """Whether the screen draws this version (or a newer one) in time."""
        with self._lock:
            return self._drawn_changed.wait_for(lambda: self._drawn >= version, timeout)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"id": self._id, "version": self._version,
                    "display": _json_value(self._display)}


def _tone(value: Any) -> str | None:
    if value in (None, ""):
        return None
    if value not in TONES:
        raise ValueError(f"tone must be one of {', '.join(TONES)}")
    return value


def _text(value: Any, limit: int, name: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"{name} is text of at most {limit} characters")
    return value


def _number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("a position is a number")
    return float(value)


def _reference(value: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Check a reference and work out, mechanically, where each box falls in its image."""
    label = _text(value.get("label"), 40, "reference.label")
    sublabel = _text(value.get("sublabel"), 60, "reference.sublabel")
    document = value.get("document")
    if not isinstance(document, str) or not document.strip():
        raise ValueError("reference.document is the path of a PDF")
    pages = list(value.get("pages") or [])
    if not 1 <= len(pages) <= MAX_PAGES:
        raise ValueError(f"reference has 1 to {MAX_PAGES} pages")
    shown, requests = [], []
    for page in pages:
        section = [_number(v) for v in page.get("section") or ()]
        if len(section) != 4 or section[0] >= section[2] or section[1] >= section[3]:
            raise ValueError("a section is [x0, y0, x1, y1] in points, x0 < x1, y0 < y1")
        x0, y0, x1, y1 = section
        boxes = list(page.get("boxes") or [])
        if len(boxes) > MAX_BOXES:
            raise ValueError(f"at most {MAX_BOXES} boxes on a page")
        placed = []
        for box in boxes:
            at = [_number(v) for v in box.get("at") or ()]
            if len(at) != 4 or at[0] >= at[2] or at[1] >= at[3]:
                raise ValueError("a box is [x0, y0, x1, y1] in points, x0 < x1, y0 < y1")
            if at[2] <= x0 or at[0] >= x1 or at[3] <= y0 or at[1] >= y1:
                raise ValueError("a box lies outside its section")
            side = box.get("side") or "right"
            if side not in SIDES:
                raise ValueError(f"side is one of {', '.join(SIDES)}")
            width, height = x1 - x0, y1 - y0
            placed.append({"x": (max(at[0], x0) - x0) / width, "y": (max(at[1], y0) - y0) / height,
                           "w": (min(at[2], x1) - max(at[0], x0)) / width,
                           "h": (min(at[3], y1) - max(at[1], y0)) / height,
                           "label": _text(box.get("label"), 40, "box.label"),
                           "tone": _tone(box.get("tone")) or "bad", "side": side})
        shown.append({"asset": len(requests), "w": x1 - x0, "h": y1 - y0,
                      "caption": _text(page.get("caption"), 60, "caption"), "boxes": placed})
        requests.append({"document": document, "page": page.get("page"), "section": section})
    return {"label": label, "sublabel": sublabel, "pages": shown}, requests


MAX_ROWS = 16


def _checked(value: Any, read_layout_check: Callable[[str], Mapping[str, Any] | None] | None,
             work_copies: set[str], shown_document: str | None = None,
             footprints: set[tuple[str, str]] | None = None) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """What KiCad measured on her copy against the manufacturer's drawing (2026-11-13).

    She twice showed Friedl a layout with a clean DRC that differed from
    Würth's drawing, after the rule to check it was already in her
    instructions. A view of her copy now needs a layout check the tool made,
    of that copy, since its last edit; nothing on it is typed by her. It
    also gives the datasheet page, with the numbers that differ or are not
    yet accounted for boxed on it.
    """
    no_layout = _text(value.get("no_layout"), 120, "checked.no_layout").strip()
    check_id = value.get("layout_check")
    if no_layout:
        if check_id:
            raise ValueError("checked has layout_check or no_layout, not both")
        return {"no_layout": no_layout, "rows": [], "differs": False, "passed": False}, None
    if not isinstance(check_id, str) or not check_id:
        raise ValueError("checked.layout_check is the check_id from kicad check_layout")
    if read_layout_check is None:
        raise ValueError("layout checks cannot be read here")
    result = read_layout_check(check_id)
    if result is None:
        raise ValueError("there is no layout check " + check_id)
    if work_copies and result.get("work_copy_id") not in work_copies:
        raise ValueError("that layout check is not of the copy on screen; check this copy")
    if footprints and (result.get("work_copy_id"), result.get("footprint")) not in footprints:
        # A check of one footprint never stands beside another: copy and
        # footprint together name one view (reviews of D-081).
        raise ValueError("that layout check is of another footprint than the one on screen")
    if shown_document and Path(str(shown_document)).expanduser().resolve() != Path(
            str(result.get("document_path", ""))).expanduser().resolve():
        # A measurement of one part never stands beside another part's datasheet (review of D-080 batch).
        raise ValueError("that layout check is against another document than the datasheet shown")
    if not result.get("current"):
        raise ValueError("the copy changed after that layout check; check it again")
    numbers = [n for n in result.get("numbers", ()) if n.get("status") != "not_applicable"]
    order = {"differs": 0, "unaccounted": 1, "matches": 2}
    numbers.sort(key=lambda n: order.get(n.get("status"), 3))
    tone = {"differs": "bad", "unaccounted": "warn", "matches": "ok"}
    # A number read off a picture by text recognition is marked so on his screen.
    rows = [{"what": (("≈ " if n.get("basis") else "") + ("◦ " if n.get("read_from") == "picture" else "")
                      + (n.get("measures") or "not accounted for"))[:60],
             "datasheet_mm": n.get("value"),
             "board_mm": n.get("board_mm"), "tone": tone.get(n.get("status"), "info")}
            for n in numbers[:MAX_ROWS]]
    counts = result.get("counts") or {}
    summary = " · ".join(text for text in (
        f"{counts.get('matches', 0)} match", f"{counts.get('differs', 0)} differ" if counts.get("differs") else "",
        f"{counts.get('unaccounted', 0)} not accounted for" if counts.get("unaccounted") else "",
        "readings not yet confirmed by Friedl" if result.get("rf") and not result.get("confirmed") else "",
        "◦ read from a picture" if any(n.get("read_from") == "picture" for n in numbers) else "")
        if text)
    checked = {"document": str(result.get("document", ""))[:60], "page": result.get("page"),
               "rows": rows, "summary": summary, "differs": bool(counts.get("differs")),
               "passed": bool(result.get("passed"))}
    # The page as printed, with what is not yet right boxed on it.
    x0, y0, x1, y1 = result["section"]
    marks = [n for n in numbers if n.get("status") in ("differs", "unaccounted") and n.get("at")][:MAX_BOXES]
    reference = {"label": str(result.get("part", ""))[:40], "sublabel": "Datasheet p.%s" % result.get("page"),
                 "document": result["document_path"], "pages": [{
                     "page": result["page"], "section": [x0, y0, x1, y1],
                     "boxes": [{"at": [max(x0, n["at"][0] - 2), max(y0, n["at"][1] - 2),
                                       min(x1, n["at"][2] + 2), min(y1, n["at"][3] + 2)],
                                "label": ("board %.2f" % n["board_mm"]) if n.get("status") == "differs" else "?",
                                "tone": "bad" if n.get("status") == "differs" else "warn"}
                               for n in marks]}]}
    return checked, reference


def build_display_executors(
    board: DisplayBoard,
    read_section: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None,
    call_id_source: Callable[[], str],
    draw_wait_seconds: float = 12.0,
    read_page: Callable[[Mapping[str, Any]], bytes] | None = None,
    capture: Callable[[str, int], str | None] | None = None,
    read_layout_check: Callable[[str], Mapping[str, Any] | None] | None = None,
    read_schematic: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None,
) -> Mapping[str, Callable[[Mapping[str, Any]], CapabilityResult]]:
    def failed(code: str, reason: str = "") -> CapabilityResult:
        failure = {"code": code, **({"reason": reason[:300]} if reason else {})}
        return CapabilityResult(call_id_source(), SHOW_ON_SCREEN, CapabilityResultState.FAILED,
                                failure=failure)

    def show(arguments: Mapping[str, Any]) -> CapabilityResult:
        try:
            display: dict[str, Any] = {
                "title": _text(arguments.get("title"), 24, "title"),
                "subtitle": _text(arguments.get("subtitle"), 40, "subtitle"),
                "context": _text(arguments.get("context"), 80, "context"),
                "note": _text(arguments.get("note"), 400, "note"),
                "said": _text(arguments.get("said"), 300, "said"),
            }
            if not display["title"].strip():
                raise ValueError("title is required")
            verdict = arguments.get("verdict")
            display["verdict"] = None if not verdict else {
                "text": _text(verdict.get("text"), 120, "verdict.text"),
                "tone": _tone(verdict.get("tone"))}
            items = list(arguments.get("items") or [])
            if len(items) > MAX_ITEMS:
                raise ValueError(f"at most {MAX_ITEMS} items")
            display["items"] = [{"title": _text(item.get("title"), 80, "item.title"),
                                 "detail": _text(item.get("detail"), 200, "item.detail"),
                                 "tone": _tone(item.get("tone"))} for item in items]
            views = list(arguments.get("views") or [])
            if len(views) > MAX_VIEWS:
                raise ValueError(f"at most {MAX_VIEWS} views")
            for view in views:
                _text(view.get("label"), 40, "label")
                _text(view.get("sublabel"), 60, "sublabel")
                if bool(view.get("board")) == bool(view.get("work_copy_id")):
                    raise ValueError("each view names a board or a work_copy_id, not both")
                if view.get("footprint") and not view.get("work_copy_id"):
                    raise ValueError("footprint is for a library work copy (work_copy_id)")
                for key, value in dict(view.get("marks") or {}).items():
                    _tone(value)
                for dim in view.get("dims") or ():
                    _tone(dim.get("tone"))
                    if len(dim["from"]) != 2 or len(dim["to"]) != 2:
                        raise ValueError("a dimension runs between two [x, y] points")
            checked, measured_reference = None, None
            copies = {view["work_copy_id"] for view in views if view.get("work_copy_id")}
            # A datasheet on screen beside her own comparison needs KiCad's
            # measurement too: on 13 Nov she typed U.FL readings into items
            # under a green "matches" and buried a missing keep-out.
            compared = bool(arguments.get("reference")) and bool(display["items"] or display["verdict"])
            if copies or compared:
                if not arguments.get("checked"):
                    raise ValueError(
                        "a view of your copy, or a datasheet shown with your comparison, needs checked: "
                        "the check_id of a kicad check_layout (of that copy, or of the footprint in a "
                        "library copy) against the manufacturer's drawing; or no_layout with the reason")
                checked, measured_reference = _checked(
                    arguments["checked"], read_layout_check, copies,
                    (arguments.get("reference") or {}).get("document"),
                    {(view["work_copy_id"], view["footprint"]) for view in views if view.get("footprint")})
                if not checked["passed"] and (display["verdict"] or {}).get("tone") == "ok":
                    raise ValueError("the layout check did not pass, so the verdict cannot be ok")
            display["checked"] = checked
            chosen = arguments.get("reference") or measured_reference
            reference, page_requests = (None, []) if not chosen else _reference(chosen)
            question = arguments.get("schematic")
            if question and views:
                raise ValueError("a schematic is shown on its own, not with board views")
            if question and not [ref for ref in question.get("refs") or () if str(ref).strip()]:
                raise ValueError("schematic.refs names the parts the question is about")
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            return failed("arguments_unusable", str(error))
        schematic = None
        if question:
            if read_schematic is None or read_page is None:
                return failed("unavailable", "KiCad is not available to draw the schematic")
            try:
                schematic, more = _reference(read_schematic(question))
            except Exception as error:  # noqa: BLE001 - reported as her evidence
                code = getattr(error, "code", None) or (error.args[0] if error.args else "")
                code = code if code in _FAILURES else "section_failed"
                detail = getattr(error, "recovery", None) or {}
                return failed(code, str(detail.get("detail", "") if isinstance(detail, Mapping) else error))
            # Its page images follow the datasheet's.
            for page in schematic["pages"]:
                page["asset"] += len(page_requests)
            page_requests = page_requests + more
        if views and read_section is None:
            return failed("unavailable", "KiCad is not available to read boards")
        if page_requests and read_page is None:
            return failed("unavailable", "datasheet pages cannot be shown here")
        def not_on_board(geometry):
            # A name that is not on the board is a mistake to correct, never
            # something to draw as nothing (2026-11-12: two feeds went missing).
            missing = {kind: list(names) for kind, names in (geometry.get("missing") or {}).items() if names}
            if not missing:
                return None
            return failed("arguments_unusable", "not on this board: " + "; ".join(
                f"{kind} {', '.join(names)}" for kind, names in sorted(missing.items())))

        def read(view, window):
            arguments = {key: view.get(key) for key in ("board", "work_copy_id", "refs", "nets", "planes",
                                                         "placement")}
            if view.get("footprint"):
                # A library footprint stands alone on its own board, as part FP.
                arguments.update(footprint=view["footprint"], refs=["FP"])
            return read_section({**arguments, "window": window})

        drawn = []
        for view in views:
            try:
                geometry = read(view, view.get("window"))
            except Exception as error:  # noqa: BLE001 - reported as her evidence
                code = getattr(error, "code", None) or (error.args[0] if error.args else "")
                code = code if code in _FAILURES else "section_failed"
                detail = getattr(error, "recovery", None) or {}
                return failed(code, str(detail.get("detail", "") if isinstance(detail, Mapping) else ""))
            refused = not_on_board(geometry)
            if refused:
                return refused
            drawn.append({
                "label": _text(view.get("label"), 40, "label"),
                "sublabel": _text(view.get("sublabel"), 60, "sublabel"),
                "tone": view.get("tone"), "rotate": bool(view.get("rotate")),
                "marks": dict(view.get("marks") or {}), "dims": list(view.get("dims") or ()),
                "geometry": geometry,
            })
        # Framed by the tool, two views share one frame: both boards are read
        # again over the window that holds the parts on either (2026-11-12).
        windows = [tuple(item["geometry"].get("window") or ()) for item in drawn]
        if len(drawn) == 2 and not any(view.get("window") for view in views) and windows[0] != windows[1]:
            frame = [min(w[0] for w in windows), min(w[1] for w in windows),
                     max(w[2] for w in windows), max(w[3] for w in windows)]
            for item, view in zip(drawn, views):
                try:
                    geometry = read(view, frame)
                except Exception as error:  # noqa: BLE001 - reported as her evidence
                    return failed("section_failed", str(error)[:300])
                # The board can change between reads: every read is checked.
                refused = not_on_board(geometry)
                if refused:
                    return refused
                item["geometry"] = geometry
        # Two views are always his board as it is and her amended copy, under
        # the same two headings (Friedl, 2026-11-12); her own label moves under.
        if len(drawn) == 2:
            for item, heading in zip(drawn, ("Current", "Amended")):
                # Her own words move under the heading, unless they only repeat it.
                own = [text for text in (item["label"], item["sublabel"])
                       if text and text.strip().casefold() != heading.casefold()]
                item["sublabel"] = " · ".join(own)
                item["label"] = heading
        display["views"] = drawn
        assets = []
        for request in page_requests:
            try:
                assets.append(bytes(read_page(request)))
            except Exception as error:  # noqa: BLE001 - reported as her evidence
                code = getattr(error, "code", None) or (error.args[0] if error.args else "")
                code = code if code in _FAILURES else "page_failed"
                detail = getattr(error, "recovery", None) or {}
                return failed(code, str(detail.get("detail", "") if isinstance(detail, Mapping) else ""))
        display["reference"] = reference
        display["schematic"] = schematic
        version = board.publish(display, tuple(assets))
        # The screen polls every two seconds, then loads and draws the page.
        shown = board.wait_drawn(version, draw_wait_seconds)
        # D-075: what she put on his screen comes back to her as a picture, so
        # she sees what he sees before she says anything about it.
        seen = None
        if shown and capture is not None:
            try:
                seen = capture(board.snapshot()["id"], version)
            except Exception:  # noqa: BLE001 - a missing picture is reported as such
                seen = None
            # Versions only rise: if this one is still current after the
            # picture, the picture is of this one. Otherwise it may not be.
            if board.snapshot()["version"] != version:
                seen = None
        return CapabilityResult(
            call_id_source(), SHOW_ON_SCREEN, CapabilityResultState.SUCCEEDED,
            {"shown": shown, "version": version,
             **({"image_sha256": seen} if seen else {"screen_image": "not captured"}),
             "nets_drawn": [item["geometry"].get("nets_drawn", []) for item in drawn],
             "views": [{"label": item["label"],
                        "parts": sorted(part["ref"] for part in item["geometry"].get("parts", ())),
                        "tracks": len(item["geometry"].get("tracks", ()))} for item in drawn],
             "reference_pages": len(assets)})

    return {SHOW_ON_SCREEN: show}


__all__ = ["DEFINITIONS", "DisplayBoard", "SHOW_ON_SCREEN", "build_display_executors"]
