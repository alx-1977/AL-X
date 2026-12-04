"""Fixes from AL/X's KiCad failures of 24-25 Nov (P0005 teardrops, P0009 RF switch)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from alx.providers import datasheet_fetch  # noqa: E402
from alx.providers.datasheet_fetch import DatasheetError, fetch_datasheet  # noqa: E402
from alx.providers.kicad_helpers import script_runner  # noqa: E402
from alx.providers.kicad_schematic_helpers import SCHEMATIC_HELPERS  # noqa: E402
from alx.providers.kicad_steps import routing_added  # noqa: E402

BOARD = '(kicad_pcb (version 20260206)%s)'
TRACK = ' (segment (start 0 0) (end 1 0) (width 0.2) (layer "F.Cu") (net "A") (uuid "%s"))'


class ScriptNames(unittest.TestCase):
    def test_argv_and_pcbnew_are_in_reach(self) -> None:
        runner = script_runner("print(argv[1])")
        self.assertIn("argv=_sys.argv", runner)
        self.assertIn("pcbnew=_pcbnew", runner)


class HelpNeverKillsTheScript(unittest.TestCase):
    def setUp(self) -> None:
        self.ns = {"__name__": "test"}
        exec(compile(SCHEMATIC_HELPERS, "schematic_helpers", "exec"), self.ns)  # noqa: S102

    def test_a_sheet_method_the_instructions_name_is_found(self) -> None:
        self.assertNotIn("no helper named", self.ns["help"]("Sheet.add_wire"))

    def test_an_unknown_name_lists_the_helpers(self) -> None:
        answer = self.ns["help"]("Sheet.add")
        self.assertIn("no helper named Sheet.add", answer)
        self.assertIn("Sheet.add_wire", answer)

    def test_private_names_are_not_offered(self) -> None:
        self.assertIn("no helper named", self.ns["help"]("_sx"))


class RoutingAdded(unittest.TestCase):
    def test_copper_added_or_not(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            before, after = Path(folder, "a.kicad_pcb"), Path(folder, "b.kicad_pcb")
            before.write_text(BOARD % (TRACK % "1"))
            after.write_text(BOARD % (TRACK % "2"))  # same track, new id: nothing added
            self.assertFalse(routing_added(before, after))
            after.write_text(BOARD % (TRACK % "1" + TRACK.replace("(end 1 0)", "(end 2 0)") % "3"))
            self.assertTrue(routing_added(before, after))
            after.write_text(BOARD % "")  # copper removed only
            self.assertFalse(routing_added(before, after))

    def test_a_keepout_added_at_placement_is_not_routing(self) -> None:
        """29 Nov: the PA.760.A's datasheet clearance, added with the part, read as routing begun;
        the placement was refused for its connections still to route."""
        from alx.providers.kicad_steps import edit_refusal
        keepout = (' (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "k") (name "AE1 clearance")'
                   ' (keepout (tracks allowed) (vias allowed) (pads allowed) (copperpour not_allowed)'
                   ' (footprints allowed)) (polygon (pts (xy 0 0) (xy 5 0) (xy 5 5) (xy 0 5))))')
        pour = keepout.replace(' (keepout (tracks allowed) (vias allowed) (pads allowed) (copperpour not_allowed)'
                               ' (footprints allowed))', '').replace('(net 0) (net_name "")', '(net 1) (net_name "GND")')
        with tempfile.TemporaryDirectory() as folder:
            before, after = Path(folder, "a.kicad_pcb"), Path(folder, "b.kicad_pcb")
            before.write_text(BOARD % (TRACK % "1"))
            after.write_text(BOARD % (TRACK % "1" + keepout))
            self.assertFalse(routing_added(before, after))
            after.write_text(BOARD % (TRACK % "1" + pour))   # a copper pour is routing
            self.assertTrue(routing_added(before, after))
        steps = {"schematic": "s", "placement": "p", "routing": "r"}
        was = dict(steps, copper={"t": 1}, rule_areas={})
        now = dict(steps, placement="p2", copper={"t": 1, "k": 1}, rule_areas={"k": 1})
        approvals = {"schematic": {"schematic": "s"}}
        self.assertIsNone(edit_refusal(was, now, steps, approvals))
        poured = dict(now, rule_areas={})
        self.assertEqual(edit_refusal(was, poured, steps, approvals)["needs"], "placement")

    def test_a_keepout_alone_leaves_routing_unchanged(self) -> None:
        # Review of #257: with no part moved, a keepout read as routing changed and needed his approval.
        from alx.providers.kicad_steps import fingerprints, original_of, step_status
        keepout = (' (zone (net 0) (net_name "") (layers "F.Cu") (uuid "k") (name "AE1 clearance")'
                   ' (keepout (tracks allowed) (vias allowed) (pads allowed) (copperpour not_allowed)'
                   ' (footprints allowed)) (polygon (pts (xy 0 0) (xy 5 0) (xy 5 5) (xy 0 5))))')
        with tempfile.TemporaryDirectory() as folder:
            board = Path(folder, "b.kicad_pcb")
            board.write_text(BOARD % (TRACK % "1"))
            original = original_of(fingerprints(Path(folder), "b.kicad_pcb"))
            legacy = dict(original, routing=fingerprints(Path(folder), "b.kicad_pcb")["routing_with_keepouts"])
            board.write_text(BOARD % (TRACK % "1" + keepout))
            now = fingerprints(Path(folder), "b.kicad_pcb")
            self.assertEqual(step_status(original, {}, now)["routing"], "unchanged")
            self.assertEqual(now["routing"], original["routing"])
            self.assertEqual(step_status(original, {}, now)["placement"], "needs_approval")
            # An original recorded with keepouts counted still reads as unchanged while it is.
            board.write_text(BOARD % (TRACK % "1"))
            self.assertEqual(step_status(legacy, {}, fingerprints(Path(folder), "b.kicad_pcb"))["routing"],
                             "unchanged")


    def test_a_keepout_changed_after_his_approval_needs_it_again(self) -> None:
        # Review of #257: an antenna clearance shrunk after he approved the board was written back unseen.
        from alx.providers.kicad_steps import STEPS, fingerprints, original_of, step_status
        keepout = (' (zone (net 0) (net_name "") (layers "F.Cu") (uuid "k") (name "AE1 clearance")'
                   ' (keepout (tracks allowed) (vias allowed) (pads allowed) (copperpour not_allowed)'
                   ' (footprints allowed)) (polygon (pts (xy 0 0) (xy 5 0) (xy 5 5) (xy 0 5))))')
        with tempfile.TemporaryDirectory() as folder:
            board, here = Path(folder, "b.kicad_pcb"), Path(folder)
            board.write_text(BOARD % (TRACK % "1"))
            original = original_of(fingerprints(here, "b.kicad_pcb"))
            board.write_text(BOARD % (TRACK % "1" + keepout))
            seen = fingerprints(here, "b.kicad_pcb")
            approvals = {step: {name: seen[name] for name in STEPS[:index + 1]} for index, step in enumerate(STEPS)}
            self.assertEqual(set(step_status(original, approvals, seen).values()), {"approved", "unchanged"})
            # The same approvals as recorded before #257: keepouts in routing, placement footprints only.
            legacy = {step: dict(record, **({"placement": seen["placement_footprints"]} if "placement" in record else {}),
                                 **({"routing": seen["routing_with_keepouts"]} if "routing" in record else {}))
                      for step, record in approvals.items()}
            self.assertIn(step_status(original, legacy, seen)["placement"], ("approved", "unchanged"))
            board.write_text(BOARD % (TRACK % "1" + keepout.replace("(xy 5 5) (xy 0 5)", "(xy 2 2) (xy 0 2)")))
            shrunk = fingerprints(here, "b.kicad_pcb")
            # Moved after his approval: no longer what he approved, so the change order, built from
            # the copy as he is shown it, carries it (D-085).
            for records in (approvals, legacy):
                status = step_status(original, records, shrunk)
                self.assertIn(status["placement"], ("adjusted", "needs_approval"))


    def test_an_older_copy_with_keepouts_still_takes_routing(self) -> None:
        # Review of #257: on a copy recorded before keepouts were placement, a track added after
        # his placement approval made the unchanged placement read as changed, and was refused.
        from alx.providers.kicad_steps import fingerprints, edit_refusal, step_status
        keepout = (' (zone (net 0) (net_name "") (layers "F.Cu") (uuid "k") (name "AE1 clearance")'
                   ' (keepout (tracks allowed) (vias allowed) (pads allowed) (copperpour not_allowed)'
                   ' (footprints allowed)) (polygon (pts (xy 0 0) (xy 5 0) (xy 5 5) (xy 0 5))))')
        with tempfile.TemporaryDirectory() as folder:
            board, here = Path(folder, "b.kicad_pcb"), Path(folder)
            board.write_text(BOARD % keepout)
            was = fingerprints(here, "b.kicad_pcb")
            # As recorded before #257: placement footprints only, routing with keepouts, no keepouts kept.
            original = {"schematic": was["schematic"], "placement": was["placement_footprints"],
                        "routing": was["routing_with_keepouts"]}
            approvals = {"schematic": {"schematic": was["schematic"]}}
            board.write_text(BOARD % (keepout + TRACK % "1"))
            now = fingerprints(here, "b.kicad_pcb")
            self.assertEqual(step_status(original, approvals, now)["placement"], "needs_approval")
            # The provider adds his original's keepouts to such a record; then it holds.
            original["keepouts"] = was["keepouts"]
            self.assertEqual(step_status(original, approvals, now)["placement"], "unchanged")
            self.assertIsNone(edit_refusal(was, now, original, approvals))
            board.write_text(BOARD % (keepout.replace("(xy 5 5) (xy 0 5)", "(xy 2 2) (xy 0 2)") + TRACK % "1"))
            self.assertEqual(step_status(original, approvals, fingerprints(here, "b.kicad_pcb"))["placement"],
                             "needs_approval")


class Datasheets(unittest.TestCase):
    def setUp(self) -> None:
        datasheet_fetch._NEXAR_SPENT.clear()

    tearDown = setUp

    def test_a_miss_names_similar_datasheets_already_saved(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "M524MEA-2491516617.pdf").write_bytes(b"%PDF-1.7")
            with self.assertRaises(DatasheetError) as caught:
                fetch_datasheet("M524", "Particle", Path(folder), client=None, nexar=[], digikey=None,
                                download=lambda url: b"")
            self.assertIn("M524MEA-2491516617.pdf", caught.exception.detail)

    def test_a_spent_nexar_key_is_not_asked_again(self) -> None:
        asked = []

        class Client:
            def post(self, url, data=None, json=None, headers=None):
                asked.append(url)
                from types import SimpleNamespace
                if "token" in url:
                    return SimpleNamespace(json=lambda: {"access_token": "t"})
                return SimpleNamespace(json=lambda: {"errors": [{"message": "You have exceeded your part limit of 100."}]})

        with tempfile.TemporaryDirectory() as folder:
            for _ in range(2):
                with self.assertRaises(DatasheetError):
                    fetch_datasheet("X1", "Maker", Path(folder), client=Client(), nexar=[("k", "s")], digikey=None,
                                    download=lambda url: b"")
        self.assertEqual(len(asked), 2)  # token and query, once


def test_find_part_is_asked_afresh_once_the_library_changes():
    # Review of #247: a cached "not found" told her to make a part she had just added. P0026 rerun
    # (4 Dec 2026): 45 repeat searches. A search is kept until a library action, which forgets it.
    from alx.specialists.board_agent import LIBRARY_ACTIONS, _library_read, _read_key
    key = _read_key("kicad", {"action": "find_part", "query": "74LVC1G123"})
    assert key is not None and _library_read(key)
    assert {"add_part", "add_passive", "save_library", "take_import_parts"} <= set(LIBRARY_ACTIONS)
    datasheet = _read_key("kicad", {"action": "fetch_datasheet", "part": "74LVC1G123"})
    assert datasheet is not None and not _library_read(datasheet)



def test_find_part_takes_any_one_filter():
    # Greptile on #247: every filter was required, so {"query": "comparator"} was refused.
    from alx.tools.kicad import FIND_PART
    assert FIND_PART.input_schema.required == ()


if __name__ == "__main__":
    unittest.main()
