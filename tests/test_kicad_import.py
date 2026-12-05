"""An Altium import made workable mechanically (P0026, 4 Dec 2026).

The board agent spent 1,711 calls on P0026 and never got its import onto the FireFli library:
the sheet links named Altium's .SchDoc files, 125 searches matched resistors and capacitors by
hand, and 99 other parts never reached the library. The real test replays the deterministic part
of that job on his own import, and is skipped where KiCad, the FireFli library or the import is
missing (CI).
"""
from __future__ import annotations

import csv
import json
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))
sys.path.insert(0, str(REPOSITORY_ROOT / "tests"))

from alx.providers import kicad_import as ki  # noqa: E402
from alx.providers.kicad_hierarchy import HierarchyError, adopt_root  # noqa: E402
from alx.providers.kicad_parts import value_of  # noqa: E402
from alx.providers.kicad import _code_refusal  # noqa: E402
from alx.providers.kicad_schematic_helpers import _GEOMETRY  # noqa: E402

P0026_IMPORT = Path.home() / ("Library/Mobile Documents/com~apple~CloudDocs/ALX_Storage/Projects/"
                              "P0026-bne-bmmc-3.6/hardware/kicad/BMMC_V3.5")
FIREFLI = Path.home() / "Desktop/VSC/FireFli-KiCad-Lib"


def _symbol(ref, value, footprint, lib_id="Mylib:Res", extra=()):
    fields = [("Reference", ref), ("Value", value), ("Footprint", footprint), *extra]
    props = "".join('\t\t(property "%s" "%s"\n\t\t\t(at 0 0 0)\n\t\t)\n' % pair for pair in fields)
    return '\t(symbol\n\t\t(lib_id "%s")\n\t\t(at 10 10 0)\n%s\t)\n' % (lib_id, props)


def _sheet(body="", uuid="00000000-0000-0000-0000-000000000001"):
    return '(kicad_sch\n\t(version 20250114)\n\t(uuid "%s")\n%s)\n' % (uuid, body)


class Values(unittest.TestCase):
    def test_drawing_values_are_read(self):
        for text, ohms in (("5k1", 5100), ("4R7", 4.7), ("10E", 10), ("0E", 0), ("100R", 100), ("2.2k", 2200),
                           ("1M", 1e6), ("0 Ω", 0), ("10 ohm", 10)):
            self.assertAlmostEqual(value_of(text), ohms, msg=text)
        for text, pf in (("100nF", 1e5), ("1uF", 1e6), ("4.7µF", 4.7e6), ("22p", 22), ("4u7", 4.7e6)):
            self.assertAlmostEqual(value_of(text) * 1e12, pf, msg=text)
        self.assertIsNone(value_of("ECA1VHG472"))
        self.assertEqual(ki.size_of("lib:MY_0603", {}), "0603")
        self.assertEqual(ki.size_of("lib:CAPC1608X90N", {}), "0603")
        self.assertEqual(ki.size_of("lib:FP-RAD-TH-D_18", {}), None)
        # A tolerance in pF, on the drawing or in the catalogue, is its share of the value (local review).
        self.assertAlmostEqual(ki._tolerance({"TOLERANCE": "±0.25pF"}, 22), 0.25 / 22 * 100)
        self.assertAlmostEqual(ki._tolerance_percent({"Tolerance": "±5%"}, 22), 5)
        self.assertIsNone(ki._tolerance_percent({"Tolerance": "jumper"}, 0))


class Sheets(unittest.TestCase):
    def project(self, folder, *, side_by_side=False):
        root = "aaaaaaaa-0000-0000-0000-000000000001"
        child = "bbbbbbbb-0000-0000-0000-000000000002"
        sheet_symbol = ('\t(sheet\n\t\t(at 0 0)\n\t\t(uuid "cccccccc-0000-0000-0000-000000000003")\n'
                        '\t\t(property "Sheetname" "U_CAN"\n\t\t)\n\t\t(property "Sheetfile" "CAN.SchDoc"\n\t\t)\n'
                        '\t\t(pin "TX" input\n\t\t)\n'
                        '\t\t(instances\n\t\t\t(project "P"\n\t\t\t\t(path "/"\n\t\t\t\t\t(page "9")\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
        (folder / "MAIN.kicad_sch").write_text(_sheet("" if side_by_side else sheet_symbol, root))
        # KiCad 10 saved the CAN page under the project's own name (P0026).
        (folder / "board.kicad_sch").write_text(_sheet(
            '\t(global_label "TX"\n\t\t(shape input)\n\t\t(property "Intersheetrefs" "x"\n\t\t)\n\t)\n'
            '\t(global_label "OTHER"\n\t\t(shape input)\n\t)\n'
            '\t(symbol\n\t\t(instances\n\t\t\t(project "P"\n\t\t\t\t(path "/%s"\n\t\t\t\t\t(reference "U1")\n'
            '\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n' % child, child))
        (folder / "board.kicad_pro").write_text(json.dumps({"schematic": {"top_level_sheets": [
            {"filename": "board.kicad_sch", "name": "CAN", "uuid": child},
            {"filename": "MAIN.kicad_sch", "name": "MAIN", "uuid": root}]}}))

    def test_the_root_takes_the_other_pages_as_children(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            self.project(folder)
            done = adopt_root(folder, "board")
            self.assertTrue(done["repaired"])
            self.assertEqual(done["children"][0]["page"], "CAN.kicad_sch")
            self.assertEqual(done["children"][0]["from"], "board.kicad_sch")
            root = (folder / "board.kicad_sch").read_text()
            self.assertIn('"Sheetfile" "CAN.kicad_sch"', root)
            self.assertIn('(path "/aaaaaaaa-0000-0000-0000-000000000001"', root)
            can = (folder / "CAN.kicad_sch").read_text()
            # A global label that is a sheet pin becomes hierarchical; another stays global.
            self.assertIn('(hierarchical_label "TX"', can)
            self.assertIn('(global_label "OTHER"', can)
            self.assertNotIn("Intersheetrefs", can.split('(global_label "OTHER"')[0])
            self.assertIn('(path "/aaaaaaaa-0000-0000-0000-000000000001/cccccccc-0000-0000-0000-000000000003"', can)
            self.assertNotIn("sheet_instances", can)
            self.assertFalse((folder / "MAIN.kicad_sch").exists())
            pro = json.loads((folder / "board.kicad_pro").read_text())
            self.assertEqual(pro["schematic"]["top_level_sheets"],
                             [{"filename": "board.kicad_sch", "name": "Root", "uuid": "aaaaaaaa-0000-0000-0000-000000000001"}])

    def test_a_page_the_root_does_not_link_to_is_never_deleted(self):
        """PR #259 review: a stand-alone page was removed from the copy without a word."""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            self.project(folder)
            (folder / "EXTRA.kicad_sch").write_text(_sheet("", "dddddddd-0000-0000-0000-000000000004"))
            pro = json.loads((folder / "board.kicad_pro").read_text())
            pro["schematic"]["top_level_sheets"].append(
                {"filename": "EXTRA.kicad_sch", "name": "EXTRA", "uuid": "dddddddd-0000-0000-0000-000000000004"})
            (folder / "board.kicad_pro").write_text(json.dumps(pro))
            before = {path.name: path.read_text() for path in folder.iterdir()}
            with self.assertRaises(HierarchyError) as refused:
                adopt_root(folder, "board")
            self.assertIn("EXTRA.kicad_sch", refused.exception.detail)
            self.assertEqual({path.name: path.read_text() for path in folder.iterdir()}, before)

    def test_pages_side_by_side_need_the_kicad_window(self):
        """Procedure step 1: only KiCad's window joins pages with no root; never guessed at."""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            self.project(folder, side_by_side=True)
            with self.assertRaises(HierarchyError):
                adopt_root(folder, "board")
            pro = json.loads((folder / "board.kicad_pro").read_text())
            pro["schematic"]["top_level_sheets"][1]["filename"] = "board.kicad_sch"
            (folder / "board.kicad_pro").write_text(json.dumps(pro))
            with self.assertRaises(HierarchyError):
                adopt_root(folder, "board")


class Passives(unittest.TestCase):
    def library(self, folder):
        (folder / "catalogue").mkdir()
        with (folder / "catalogue" / "FireFli_Resistors.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, ["Value", "MPN", "Resistance", "Tolerance", "Package"])
            writer.writeheader()
            writer.writerow({"Value": "5.1k", "MPN": "RC0603FR-075K1L", "Resistance": "5.1kΩ", "Tolerance": "±1%", "Package": "0603 (1608 metric)"})
            writer.writerow({"Value": "0", "MPN": "RC0603JR-070RL", "Resistance": "0Ω (<50 mΩ)", "Tolerance": "jumper", "Package": "0603 (1608 metric)"})
        with (folder / "catalogue" / "FireFli_Capacitors.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, ["Value", "MPN", "Capacitance", "Voltage", "Dielectric", "Package",
                                             "Tolerance"])
            writer.writeheader()
            writer.writerow({"Value": "100n", "MPN": "UMK107B7104KAHT", "Capacitance": "100 nF", "Voltage": "50 V", "Dielectric": "X7R", "Package": "0603 (1608 metric)", "Tolerance": "±10%"})
            writer.writerow({"Value": "100n", "MPN": "EMK107B7104KA", "Capacitance": "100 nF", "Voltage": "16 V", "Dielectric": "X7R", "Package": "0603 (1608 metric)", "Tolerance": "±10%"})

    def test_each_is_matched_by_value_and_size_or_says_why_not(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            self.library(folder)
            design = folder / "design"
            design.mkdir()
            (design / "a.kicad_sch").write_text(_sheet(
                _symbol("R1", "${ALTIUM_VALUE}", "lib:MY_0603", extra=[("ALTIUM_VALUE", "5k1")])
                + _symbol("R2", "0E", "lib:MY_0603")
                + _symbol("R3", "47k", "lib:MY_0603")
                + _symbol("C1", "100nF", "lib:MY_0603", "Mylib:Cap", extra=[("VOLTE", "25v")])
                + _symbol("C2", "100nF", "lib:MY_0603", "Mylib:Cap")
                + _symbol("C3", "100nF", "lib:MY_0603", "Mylib:Cap", extra=[("VOLTE", "100v")])
                + _symbol("C4", "ECA1VHG472", "lib:FP-RAD-TH", "Mylib:Cap")
                + _symbol("C5", "100nF", "lib:MY_0603", "Mylib:Cap", extra=[("VOLTE", "25v"), ("TOLERANCE", "1%")])
                + _symbol("R4", "0E", "lib:MY_0603", extra=[("TOLERANCE", "5%")])))
            found = ki.passive_matches(design, folder)
            by_ref = {ref: swap["part"] for swap in found["swaps"] for ref in swap["refs"]}
            self.assertEqual(by_ref, {"R1": "FireFli_Resistors:RC0603FR-075K1L", "R2": "FireFli_Resistors:RC0603JR-070RL",
                                      "R4": "FireFli_Resistors:RC0603JR-070RL", "C1": "FireFli_Capacitors:UMK107B7104KAHT"})
            needs = {ref: item["needs"] for item in found["unmatched"] for ref in item["refs"]}
            self.assertIn("no FireFli resistor", needs["R3"])
            # No rated voltage on the drawing and two parts in the library: the rail decides (AL/X).
            self.assertIn("the rail it sits on decides", needs["C2"])
            self.assertIn("meeting its rating", needs["C3"])
            # A radial electrolytic is not a chip capacitor: it is a part to take, not a passive.
            self.assertNotIn("C4", by_ref)
            self.assertNotIn("C4", needs)
            # Asked for at 1 %, a 10 % capacitor is not a match (PR #259 review).
            self.assertIn("C5", needs)
            self.assertEqual(found["counted"], 8)


class SameDrawing(unittest.TestCase):
    def test_one_lib_id_with_two_lib_name_drawings_is_two_parts(self):
        """PR #259 second review: Altium symbols of one lib_id can use different lib_name drawings."""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            one = _symbol("C1", "100n", "lib:MY_0603", "Mylib:Cap ceramic")
            two = _symbol("C2", "100n", "lib:MY_0603", "Mylib:Cap ceramic")
            (folder / "a.kicad_sch").write_text(_sheet(
                one.replace("\t\t(lib_id", "\t\t(lib_name \"Cap ceramic_1\")\n\t\t(lib_id", 1)
                + two.replace("\t\t(lib_id", "\t\t(lib_name \"Cap ceramic_2\")\n\t\t(lib_id", 1)))
            self.assertIn("different symbols", ki.same_drawing(folder, ["C1", "C2"]))
            (folder / "a.kicad_sch").write_text(_sheet(one + two))
            self.assertIsNone(ki.same_drawing(folder, ["C1", "C2"]))


class Helpers(unittest.TestCase):
    def setUp(self):
        self.ns = {}
        exec(_GEOMETRY, self.ns)

    def test_a_part_turned_and_mirrored_is_placed_as_kicad_places_it(self):
        """P0026 R23: at 90 degrees, mirrored x; its second pin is where its wire ends."""
        placed = self.ns["_placed"]
        self.assertEqual(placed(["at", "101.6", "254", "90"], "x", 0.0, -10.16), (111.76, 254.0))
        # Without a turn, the order never mattered.
        self.assertEqual(placed(["at", "10", "10", "0"], "x", 0.0, 2.54), (10.0, 12.54))
        self.assertEqual(placed(["at", "10", "10", "180"], "y", 2.54, 0.0), (12.54, 10.0))

    def test_a_symbol_is_drawn_from_its_lib_name_first(self):
        sx, key = self.ns["_sx"], self.ns["_drawing_key"]
        root, _ = sx('(kicad_sch (symbol (lib_name "Cap ceramic_2") (lib_id "Mylib:Cap ceramic")) '
                     '(symbol (lib_id "Mylib:Res")))')
        first, second = [n for n in root if isinstance(n, list) and n[0] == "symbol"]
        self.assertEqual((key(first), key(second)), ("Cap ceramic_2", "Mylib:Res"))


class CodeIsNotEvidence(unittest.TestCase):
    def test_her_own_program_and_the_conversion_scripts_are_refused(self):
        """P0026: her KiCad tool's code was read 72 times, the conversion scripts 23."""
        for path in ("~/Desktop/VSC/AL_X/src/alx/providers/kicad.py",
                     "/Users/x/Library/Application Support/ALX/runtime-code/abc/src/alx/tools",
                     "/Users/x/Desktop/VSC/FireFli-KiCad-Lib/convert/map.py"):
            self.assertTrue(_code_refusal(path), path)
        for path in ("/Users/x/Desktop/VSC/FireFli-KiCad-Lib/SCHEMATIC_STANDARD.md",
                     "/Users/x/Desktop/VSC/FireFli-KiCad-Lib/tools/reference_p0005/redraw.py",
                     str(REPOSITORY_ROOT / "docs" / "BOARD_EDIT_DONE.md")):
            self.assertFalse(_code_refusal(path), path)


class NotParts(unittest.TestCase):
    """Holes and test points are not parts (Friedl, 4 Dec 2026)."""

    def test_holes_and_test_points_are_known_by_letter_or_by_what_they_say(self):
        self.assertEqual(ki.not_a_part("MH1", {"Value": "Mounting Hole"}), "hole")
        self.assertEqual(ki.not_a_part("X7", {"Description": "Mounting hole 3.5 mm"}), "hole")
        self.assertEqual(ki.not_a_part("TP3", {"Value": "5Viso"}), "test_pad")
        self.assertIsNone(ki.not_a_part("J1", {"Value": "4 pin header"}))

    def test_a_maker_footprint_names_its_part_and_a_package_footprint_does_not(self):
        self.assertEqual(ki.footprint_part("Vault:FP-LTST-C190GKT-MFG"), "LTST-C190GKT")
        for name in ("Lib:MY_1X08", "Lib:MY_Testpad2", "Lib:SOIC127P600X175-8N", "Lib:FP-DO-214AC-MFG",
                     "Lib:FP-MMZ1608-0_6-IPC_A", "Lib:MOUNTING"):
            self.assertEqual(ki.footprint_part(name), "", name)

    def test_a_hook_fits_only_clear_of_other_nets(self):
        def pad(ref, net, at, size, layers=("F.Cu",)):
            return {"kind": "pad", "ref": ref, "net": net, "at": at, "size": size, "layers": list(layers)}
        index = {"objects": [
            {"kind": "part", "ref": "TP1", "side": "F", "rotation": 0},
            {"kind": "part", "ref": "R1", "side": "F", "rotation": 0},
            pad("TP1", "3V3", [0, 0], [2, 2]),
            # Another net's pad 2.3 mm to the right: a 3.8 mm hook across reaches it, along y it does not.
            pad("R1", "SIG", [2.3, 0], [0.6, 0.6]),
            # Same net is no obstacle.
            pad("R1", "3V3", [0, 1.2], [0.6, 0.6]),
        ]}
        self.assertTrue(ki.pad_room(index, "TP1", (3.8, 2.03)))
        index["objects"].append({"kind": "track", "net": "SIG", "layer": "F.Cu", "width": 0.2,
                                 "start": [-3, -1.5], "end": [3, -1.5]})
        self.assertFalse(ki.pad_room(index, "TP1", (3.8, 2.03)))
        # A track on the other side is no obstacle.
        index["objects"][-1]["layer"] = "B.Cu"
        self.assertTrue(ki.pad_room(index, "TP1", (3.8, 2.03)))

    def test_a_symbol_left_out_of_the_bom_is_no_part_off_the_library(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.kicad_sch").write_text(_sheet(_symbol("MH1", "Mounting Hole", "X:MOUNTING", "Lib:MH")
                                                     + _symbol("U1", "LM1117", "X:SOT223", "Lib:LDO")))
            self.assertEqual([p["ref"] for p in ki.parts_off_library(root)], ["MH1", "U1"])
            text = (root / "a.kicad_sch").read_text().replace('(lib_id "Lib:MH")', '(lib_id "Lib:MH")\n\t\t(in_bom no)')
            (root / "a.kicad_sch").write_text(text)
            self.assertEqual([p["ref"] for p in ki.parts_off_library(root)], ["U1"])
            from alx.providers.kicad_swap import off_library_parts
            self.assertEqual([ref for ref, _lib in off_library_parts(root)], ["U1"])


@unittest.skipUnless(P0026_IMPORT.is_dir() and FIREFLI.is_dir()
                     and Path("/Applications/KiCad/KiCad.app").is_dir(), "needs KiCad, the FireFli library and P0026")
class P0026Replay(unittest.TestCase):
    """The deterministic part of the P0026 job, from his own import, in a handful of calls."""

    def test_the_import_reaches_the_library_in_a_few_calls(self):
        from alx.bootstrap.kicad import build_kicad_runtime
        from alx.contracts import CapabilityResultState
        from alx.specialists.worker import _plain
        from kicad_actions import kicad_call
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            shutil.copytree(P0026_IMPORT, root / "import")
            runtime = build_kicad_runtime(lambda: "call", {"ALX_KICAD_DESIGN_ROOTS": str(root)}, root / "storage")
            # The library as last committed, never his working copy: parts AL/X saves while she
            # works must not change what this test finds, and this test saves into it.
            import subprocess
            own = root / "FireFli-KiCad-Lib"
            own.mkdir()
            archive = subprocess.run(["git", "-C", str(runtime.provider._firefli_library()), "archive", "HEAD"],
                                     capture_output=True, check=True).stdout
            subprocess.run(["tar", "-x", "-C", str(own)], input=archive, check=True)
            # JLC's catalogue copy is not in git: read where it is.
            (own / "cache").symlink_to(runtime.provider._firefli_library() / "cache")
            runtime.provider._firefli_library = lambda: own

            def call(action, **arguments):
                if action == "copy_library" and "library_dir" not in arguments:
                    arguments = dict(arguments, library_dir=str(own))
                return kicad_call(runtime.executors, action, arguments)
            started = time.monotonic()
            first = call("start_import", project_dir=str(root / "import"))
            self.assertEqual(first.state, CapabilityResultState.SUCCEEDED, first.failure)
            found = _plain(first.values)
            work = found["work_copy_id"]
            self.assertTrue(found["import"]["sheets"]["repaired"])
            self.assertEqual(len(found["import"]["sheets"]["children"]), 6)
            # Her own P0026 finding: R66 and R64 joined on the board only, the holes on the schematic only.
            self.assertEqual(len(found["import"]["schematic_vs_board"]), 6)
            self.assertEqual(found["erc"]["totals"]["error"], 88)
            swaps = [{"refs": s["refs"], "part": s["part"]} for s in found["import"]["passives"]["swaps"]]
            self.assertGreaterEqual(sum(len(s["refs"]) for s in swaps), 140)  # on the committed library
            self.assertEqual(len(found["import"]["option_parts"]), 37)
            # The import is put in FireFli's format on the way in (Friedl, 5 Dec 2026).
            self.assertTrue(found["formatted"]["done"], found["formatted"])
            # Parts FireFli's title block covers are listed for the layout stage, never moved here.
            self.assertIn("U5", found["formatted"]["under_title_block"]["BMMC_V3.5 updated.kicad_sch"])
            # An import keeps fitted and not fitted as the client drew them: marking U15 not
            # fitted is refused (on P0026 she marked 34, and JLC had fitted 22 of them).
            unfit = call("edit", work_copy_id=work, intent=[], script="""
for name in sheets():
    s = sheet(name)
    root, spans = s._view()
    for symbol in _children(root, "symbol"):
        if s._ref(symbol) == "U15":
            a, b = spans[id(symbol)]
            s.text = s.text[:a] + s.text[a:b].replace("(dnp no)", "(dnp yes)", 1) + s.text[b:]
            s.save()
""")
            self.assertEqual(unfit.failure["code"], "change_unmet", unfit.failure)
            self.assertIn("fitted and not fitted as the client drew", str(unfit.failure))
            # Nor power flags to quiet ERC: that is the fix stage (28 were added on P0026).
            flagged = call("edit", work_copy_id=work, intent=[], symbols=["power:PWR_FLAG"], script="""
s = sheet("CAN_Communication.kicad_sch")
s.place_power("power:PWR_FLAG", s.symbol("U15")["pins"]["3"])
s.save()
""")
            self.assertEqual(flagged.failure["code"], "change_unmet", flagged.failure)
            self.assertIn("no power flags", str(flagged.failure))
            self.assertNotIn("fitted_not_as_drawn", _plain(call("check", work_copy_id=work).values))
            # A question about parts shows them: KiCad's drawing of the sheet, a box on each part.
            runtime.provider.render_folder = root / "renders"
            asked = runtime.provider.schematic_section({"work_copy_id": work, "sheet": "CAN_Communication.kicad_sch",
                                                        "refs": ["U12", "U14"]})
            self.assertTrue(Path(asked["document"]).is_file())
            page = asked["pages"][0]
            self.assertEqual([box["label"] for box in page["boxes"]], ["U12", "U14"])
            for box in page["boxes"]:
                self.assertTrue(page["section"][0] <= box["at"][0] and box["at"][2] <= page["section"][2])
            # Each box is the part's drawn outline: U14's body and pins are about 30 x 30 mm.
            u14 = next(box["at"] for box in page["boxes"] if box["label"] == "U14")
            self.assertGreater((u14[2] - u14[0]) * 25.4 / 72, 25)
            refused = call("approve_step", work_copy_id=work, work_copy_revision=found["work_copy_revision"],
                           step="schematic")
            self.assertEqual(refused.failure["code"], "library_first", refused.failure)
            swapped = call("swap_part", work_copy_id=work, swaps=swaps)
            self.assertEqual(swapped.state, CapabilityResultState.SUCCEEDED, swapped.failure)
            self.assertEqual(_plain(swapped.values)["change_report"]["compared_to_original"]["new"], 0,
                             _plain(swapped.values)["change_report"]["compared_to_original"])
            checked = _plain(call("check", work_copy_id=work).values)
            self.assertEqual(checked["library"]["off_library_count"], 275 - sum(len(s["refs"]) for s in swaps))
            library = _plain(call("copy_library").values)["work_copy_id"]
            taken = call("take_import_parts", work_copy_id=work, library_copy_id=library, parts=[
                {"refs": ["U15"], "library": "ICs", "mpn": "MCP2561FDT-E/SN", "manufacturer": "Microchip",
                 "description": "CAN FD transceiver, SOIC-8",
                 "datasheet": "https://ww1.microchip.com/downloads/en/DeviceDoc/20005167C.pdf", "lcsc": "C129897"},
                {"refs": ["F1"], "library": "Misc", "mpn": "MF-RX300/72-0", "manufacturer": "Bourns",
                 "description": "PTC resettable fuse, 72 V, 3 A hold",
                 "datasheet": "https://www.bourns.com/docs/product-datasheets/mfrx72.pdf", "lcsc": ""},
                # The same part named again for its other reference: one library part (PR #259 review).
                {"refs": ["F2"], "library": "Misc", "mpn": "MF-RX300/72-0", "manufacturer": "Bourns",
                 "description": "PTC resettable fuse, 72 V, 3 A hold",
                 "datasheet": "https://www.bourns.com/docs/product-datasheets/mfrx72.pdf", "lcsc": ""},
                # Another part number making the same library name is refused, never merged (local review).
                {"refs": ["F2"], "library": "Misc", "mpn": "MF-RX300_72-0", "manufacturer": "Bourns",
                 "description": "x", "datasheet": "x", "lcsc": ""}])
            taken = _plain(taken.values)
            self.assertEqual([item["part"] for item in taken["refused"]], ["MF-RX300_72-0"])
            self.assertIn("same library name", taken["refused"][0]["why"])
            parts = {item["part"]: item for item in taken["taken"]}
            self.assertTrue(parts["FireFli_ICs:MCP2561FDT-E_SN"]["complete"])
            # No LCSC number: listed for him, never a substitute chosen (procedure 4.6).
            self.assertEqual(parts["FireFli_Misc:MF-RX300_72-0"]["missing"], ["LCSC"])
            copy = runtime.provider._load(library)[0] / "project"
            footprint = (copy / "footprints" / "FireFli_ICs.pretty" / "MCP2561FDT-E_SN.kicad_mod").read_text()
            self.assertIn("(model", footprint)
            self.assertNotIn("User.", footprint)
            self.assertEqual(parts["FireFli_Misc:MF-RX300_72-0"]["refs"], ["F1", "F2"])
            self.assertEqual((copy / "symbols" / "FireFli_Misc.kicad_sym").read_text().count('(symbol "MF-RX300_72-0"'), 1)
            # A failure part-way leaves the library copy as it was (PR #259 review).
            from alx.providers.kicad import inventory
            spare = _plain(call("copy_library").values)["work_copy_id"]
            spare_root = runtime.provider._load(spare)[0]
            before = inventory(spare_root / "project")
            import alx.providers.kicad_library_parts as library_parts
            original = library_parts.with_catalogue_row

            def broken(*_args, **_kwargs):
                raise OSError("disk full")
            library_parts.with_catalogue_row = broken
            try:
                failed = call("take_import_parts", work_copy_id=work, library_copy_id=spare, parts=[
                    {"refs": ["U12"], "library": "ICs", "mpn": "ISOW7821DWER", "manufacturer": "TI",
                     "description": "Isolator", "datasheet": "https://www.ti.com/lit/gpn/isow7821", "lcsc": ""}])
            finally:
                library_parts.with_catalogue_row = original
            self.assertNotEqual(failed.state, CapabilityResultState.SUCCEEDED)
            self.assertEqual(inventory(spare_root / "project"), before)
            self.assertFalse(runtime.provider._load(spare)[1].get("taint"))
            self.assertLess(time.monotonic() - started, 600)
            # Every other part in one call, as the import carries it (Friedl, 4 Dec 2026: take the
            # client's parts as they are, then check in bulk; the rerun took 0 of 99 in 870 calls).
            plan = found["import"]["parts_to_take"]
            # 103 of the 109 left: the other six are chip resistors and capacitors with no match yet.
            self.assertEqual(sum(len(entry["refs"]) for entry in plan), 103)
            fresh = _plain(call("copy_library").values)["work_copy_id"]
            everything = _plain(call("take_import_parts", work_copy_id=work, library_copy_id=fresh,
                                      all_parts=True).values)
            self.assertIn("finished", everything, {k: str(v)[:1500] for k, v in everything.items()})
            self.assertNotIn("stopped", everything["finished"], everything["finished"])
            self.assertGreaterEqual(len(everything["finished"]["swapped"]), 75)
            # The STM32 is drawn in two units: both are swapped with the rest, none left for her.
            self.assertFalse(everything["left"], everything["left"])
            self.assertIn("U2", everything["finished"]["swapped"])
            # Test points valued by their rail are not part numbers (rerun: four TP parts made).
            self.assertFalse([item for item in everything["taken"] if item["part"].endswith((":3V3", ":12V"))])
            named = [entry for entry in plan if entry["mpn"] and not entry["in_library"]]
            # Every reference is taken, or refused saying why (Altium's copies of one symbol merge).
            # (Test points given his test point part are counted with the holes, below.)
            self.assertEqual(sum(len(item["refs"]) for item in everything["taken"] + everything["refused"]
                                 + everything["left"] if not item.get("test_hook")),
                             sum(len(entry["refs"]) for entry in named), everything["refused"])
            self.assertGreaterEqual(len(everything["taken"]), 45, everything["refused"])
            # One part number on two footprints is listed for comparing, never two library parts.
            for item in everything["refused"]:
                self.assertRegex(item["why"], "footprints|symbols")
            self.assertEqual(len(everything["swaps"]), len(everything["taken"]))
            # Parts the import names no number for are left for her to look up, never guessed.
            self.assertIn("D3", [ref for entry in plan if not entry["mpn"] and not entry.get("not_a_part")
                                 for ref in entry["refs"]])
            # The LEDs' footprint is named after Lite-On's green LED: a hint, never their number.
            self.assertEqual(next(e for e in plan if "D3" in e["refs"]).get("footprint_names"), "LTST-C190GKT")
            # Holes and test points are not parts: holes leave the BOM, each test point gets his
            # test point part where it has room (Friedl, 4 Dec 2026).
            not_parts = everything["not_parts"]
            self.assertEqual(not_parts["holes"], ["MH1", "MH2", "MH3", "MH4"])
            self.assertEqual(sorted(not_parts["test_hooks"]) + not_parts["plain_pads"],
                             sorted(["TP1", "TP2", "TP3", "TP4", "TP5", "TP8", "TP9", "TP10"]))
            off = _plain(call("check", work_copy_id=work).values)["library"]["refs"]
            self.assertFalse([ref for ref in off if ref.startswith(("MH", "TP"))], off)
            # Test pads she names: the client's four-pad "headers" J1 and J3, too many pads for a hook.
            named = _plain(call("take_import_parts", work_copy_id=work, library_copy_id=fresh,
                                test_pads=["J1", "J3"]).values)
            self.assertEqual(named["not_parts"]["plain_pads"], ["J1", "J3"])
            off = _plain(call("check", work_copy_id=work).values)["library"]["refs"]
            self.assertNotIn("J1", off)
            # One part number on two of the client's footprints (CDBA3100-HF on SMA for D18, on
            # Comchip's "403AE" for D26 and D27): taken from the one on the datasheet's land
            # pattern, every reference goes onto it and the difference is noted for his report.
            diode = {"library": "Semiconductors", "mpn": "CDBA3100-HF", "manufacturer": "Comchip Technology",
                     "description": "Schottky diode 100 V 3 A, DO-214AC (SMA)", "lcsc": "",
                     "datasheet": "https://www.comchiptech.com/admin/files/product/CDBA340-HF%20Thru%20CDBA3100-HF%20RevB.pdf"}
            first = _plain(call("take_import_parts", work_copy_id=work, library_copy_id=fresh,
                                parts=[dict(diode, refs=["D18"])]).values)
            self.assertEqual([item["part"] for item in first["taken"]], ["FireFli_Semiconductors:CDBA3100-HF"],
                             first["refused"])
            call("save_library", work_copy_id=fresh)
            both = call("take_import_parts", work_copy_id=work, library_copy_id=fresh,
                        parts=[dict(diode, refs=["D18"]), dict(diode, refs=["D26", "D27"])])
            self.assertEqual(both.state, CapabilityResultState.SUCCEEDED, both.failure)
            both = _plain(both.values)
            self.assertFalse(both["refused"], both["refused"])
            self.assertIn("footprints_unified", both, {k: str(v)[:600] for k, v in both.items()})
            unified = both["footprints_unified"][0]
            self.assertEqual(unified["part"], "FireFli_Semiconductors:CDBA3100-HF")
            self.assertEqual(sorted(r for refs in unified["client_footprints"].values() for r in refs),
                             ["D18", "D26", "D27"])
            self.assertLess(time.monotonic() - started, 900)


if __name__ == "__main__":
    unittest.main()
