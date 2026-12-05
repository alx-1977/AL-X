"""Package and value swaps in one call per step, and capacitors from JLC through the generator (26 Nov 2026).

The real-KiCad test needs KiCad and the FireFli library; it is skipped where either is missing (CI).
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))
sys.path.insert(0, str(REPOSITORY_ROOT / "tests"))

from alx.providers.kicad_passives import (capacitor_entry, decode, jlc_candidates, jlc_listing,  # noqa: E402
                                          resistor_entry, with_entry, with_lcsc_row)
from alx.providers.kicad_swap import (board_fields, board_script_many, expand_refs, library_fields,  # noqa: E402
                                      placed_symbols, schematic_refs, symbol_changes)

GENERATOR = '''PARTS = (
    # Taiyo Yuden X5R / X7R
    taiyo("UMK107B7104KAHT", "0603", "100n", "100 nF", "±10%", "50 V", "X7R", "0.8 mm"),
    # YAGEO C0G
    yageo("CC0603JRNPO9BN220", "C105620", "0603", "22p", "22 pF", "±5%", "0.8 mm"),
)

LCSC = lcsc()
'''


MSASH31 = {"mpn": "MSASH31LSB7104KTNA01", "manufacturer": "Taiyo Yuden", "size": "1206", "value": "100n",
           "capacitance": "100 nF", "tolerance": "±10%", "voltage": "100 V", "dielectric": "X7R",
           "datasheet": "https://www.lcsc.com/datasheet/C7307273.pdf", "lcsc": "C7307273"}


class PartNumbers(unittest.TestCase):
    def test_the_makers_numbering_is_read(self):
        self.assertEqual({k: v for k, v in decode("UMK105B7104KV-FR").items() if k != "mpn"},
                         {"manufacturer": "Taiyo Yuden", "size": "0402", "pf": 100000, "capacitance": "100 nF",
                          "value": "100n", "tolerance": "±10%", "volts": 50.0, "voltage": "50 V",
                          "dielectric": "X7R", "thickness": "0.5 mm"})
        self.assertEqual(decode("TMK107BBJ106MA-T")["dielectric"], "X5R")
        self.assertEqual(decode("TMK107BBJ106MA-T")["capacitance"], "10 µF")
        part = decode("CC0402BRNPO9BN1R8")
        self.assertEqual((part["capacitance"], part["value"], part["tolerance"], part["dielectric"]),
                         ("1.8 pF", "1.8p", "±0.1 pF", "C0G"))
        self.assertEqual(decode("CC0402CRNPO9BNR50")["capacitance"], "0.5 pF")

    def test_parts_outside_his_brand_rule_are_not_offered(self):
        # 1206 is in the library since P0026 (4 Dec 2026); 0201 is not.
        self.assertEqual(decode("HMK316B7104KL-T")["size"], "1206")
        # Taiyo Yuden C0G (YAGEO for C0G), YAGEO X7R, a size the generator has no footprint for.
        for mpn in ("UMK105CG4R7CV-F", "CC0402KRX7R9BB104", "JMK063BJ104KP-F", "GRM155R71C104KA88D"):
            self.assertIsNone(decode(mpn), mpn)

    def test_the_generator_gets_the_part_as_looked_up(self):
        """4 Dec 2026, Friedl: look the part up, never deduce it from the part number. C7307273 is a
        Taiyo Yuden part in a numbering the old decoder did not know; it goes in from its listing."""
        part = dict(MSASH31, thickness="")
        source = with_entry(GENERATOR, part["mpn"], capacitor_entry(part), "capacitor")
        self.assertIn("    Part('MSASH31LSB7104KTNA01', 'Taiyo Yuden', '1206', '100n', '100 nF', '±10%', '100 V', "
                      "'X7R', '',\n         'https://www.lcsc.com/datasheet/C7307273.pdf'),\n)\n\nLCSC = lcsc()\n",
                      source)
        with self.assertRaises(ValueError):
            with_entry(source, part["mpn"], capacitor_entry(part), "capacitor")
        resistor = {"mpn": "RC1206FR-0710KL", "manufacturer": "YAGEO", "size": "1206", "value": "10k",
                    "resistance": "10kΩ", "tolerance": "±1%", "power": "1/4 W", "voltage": "200 V",
                    "datasheet": "https://example.com/rc.pdf", "lcsc": "C17902"}
        rows = "    ]\n\n\ndef rows() -> list[dict[str, str]]:\n    return []\n"
        added = with_entry(rows, resistor["mpn"], resistor_entry(resistor), "resistor")
        self.assertIn("dict(row(mpn='RC1206FR-0710KL', size='1206'", added)
        self.assertIn("rating=Rating('1/4 W', '200 V', '')", added)
        self.assertIn("Manufacturer='YAGEO'", added)
        with self.assertRaises(ValueError):
            with_entry("no anchor", resistor["mpn"], resistor_entry(resistor), "resistor")

    def test_the_lcsc_table_gets_one_row(self):
        table = "MPN,LCSC,JLC library,Note\nA,C1,Basic,\n"
        self.assertEqual(with_lcsc_row(table, "B", "C2", "Extended"),
                         "MPN,LCSC,JLC library,Note\nA,C1,Basic,\nB,C2,Extended,\n")
        self.assertEqual(with_lcsc_row(table, "A", "C1", "Basic"), table)
        with self.assertRaises(ValueError):
            with_lcsc_row(table, "A", "C9", "Basic")


class JlcCatalogue(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.cache = Path(self.folder.name) / "jlc-parts.sqlite3"
        connection = sqlite3.connect(self.cache)
        connection.execute("CREATE TABLE parts (lcsc TEXT PRIMARY KEY, mpn TEXT, manufacturer TEXT, library TEXT, "
                           "package TEXT, stock INTEGER)")
        connection.execute("CREATE INDEX by_mpn ON parts (mpn)")
        connection.executemany("INSERT INTO parts VALUES (?, ?, ?, ?, ?, ?)", [
            ("C1", "EMK105BJ105KV-F", "Taiyo Yuden", "expand", "0402", 343020),
            ("C2", "JMK105BJ105KV-F", "Taiyo Yuden", "expand", "0402", 192433),
            ("C3", "UMK105B7105KV-F", "TAIYO YUDEN", "base", "0402", 5000),
            ("C4", "LMK105BJ105KVBF", "Taiyo Yuden", "expand", "0402", 13),
            ("C5", "LMK107BJ105KA-T", "Taiyo Yuden", "expand", "0603", 90000),
            ("C6", "GRM155R61A105KE15D", "Murata", "base", "0402", 9000000),
            ("C7", "TMK105BJ105MV-F", "Taiyo Yuden", "expand", "0402", 0),
            ("C8", "UMK105B7105KV-F", "Taiyo Yuden", "expand", "0402", 0),
        ])
        connection.commit()
        connection.close()

    def tearDown(self):
        self.folder.cleanup()

    def test_stocked_parts_of_the_value_and_size_under_his_brand_rule(self):
        found = jlc_candidates(self.cache, 1e6, "0402")
        self.assertEqual([p["mpn"] for p in found], ["UMK105B7105KV-F", "JMK105BJ105KV-F", "EMK105BJ105KV-F"])
        self.assertEqual((found[0]["lcsc"], found[0]["jlc_library"], found[0]["stock"]), ("C3", "Basic", 5000))

    def test_a_listing_with_a_handful_left_shows_only_when_nothing_else_does(self):
        connection = sqlite3.connect(self.cache)
        connection.execute("DELETE FROM parts WHERE stock >= 1000")
        connection.commit()
        connection.close()
        self.assertEqual([p["mpn"] for p in jlc_candidates(self.cache, 1e6, "0402")], ["LMK105BJ105KVBF"])

    def test_one_listing_of_the_exact_part(self):
        self.assertEqual(jlc_listing(self.cache, "UMK105B7105KV-F", "Taiyo Yuden"),
                         {"lcsc": "C3", "jlc_library": "Basic", "stock": 5000})
        self.assertIsNone(jlc_listing(self.cache, "NOPE", "Taiyo Yuden"))


class SwapPieces(unittest.TestCase):
    def test_ranges_are_spelt_out(self):
        self.assertEqual(expand_refs(["C94-C96", "R3", "C95"]), ["C94", "C95", "C96", "R3"])
        self.assertEqual(expand_refs(["C1-3"]), ["C1", "C2", "C3"])
        for bad in (["C9-C2"], ["C1-C900"], ["x y"], "C1"):
            with self.assertRaises(ValueError, msg=bad):
                expand_refs(bad)

    def test_the_footprint_takes_the_parts_own_fields(self):
        block = ('(symbol "FireFli_Capacitors:X" (property "Reference" "C") (property "Value" "100n")'
                 ' (property "Footprint" "FireFli_Capacitors:C_0402_1005Metric") (property "MPN" "X")'
                 ' (property "Description" "a \\"quoted\\" cap") (property "ki_keywords" "C")'
                 ' (property "Value" "C"))')
        fields = library_fields(block)
        self.assertEqual(fields["Value"], "100n")
        self.assertEqual(fields["Description"], 'a "quoted" cap')
        self.assertEqual(board_fields(fields), {"Value": "100n", "MPN": "X", "Description": 'a "quoted" cap'})

    def test_every_instance_reference_is_found(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.kicad_sch").write_text(
                '(kicad_sch\n\t(symbol\n\t\t(lib_id "Device:C")\n\t\t(property "Reference" "C1")\n'
                '\t\t(instances (project "p" (path "/x" (reference "C1")) (path "/y" (reference "C7"))))\n\t)\n'
                '\t(symbol\n\t\t(lib_id "power:GND")\n\t\t(property "Reference" "#PWR01")\n\t)\n)\n')
            shared = ("Device:C", "C1", ("C1", "C7"))
            placed = placed_symbols(Path(folder))
            self.assertEqual(placed, {"C1": shared, "C7": shared})
            # One symbol serves both uses of the sheet: C7 alone cannot change, both together can.
            with self.assertRaisesRegex(ValueError, "also changes C1"):
                schematic_refs(placed, ["C7"])
            self.assertEqual(schematic_refs(placed, ["C7", "C1"]), ["C1"])

    def test_a_symbol_without_kicads_indentation_is_found(self):
        """27 Nov replay: P0009's C94-C96 began "(symbol" at column 0, written by an earlier edit."""
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.kicad_sch").write_text(
                '(kicad_sch\n(symbol\n\t\t(lib_id "Device:C")\n\t\t(property "Reference" "C94")\n)\n)\n')
            self.assertEqual(placed_symbols(Path(folder))["C94"], ("Device:C", "C94", ("C94",)))

    def test_an_edit_says_part_by_part_what_changed(self):
        sheet = ('(kicad_sch\n\t(symbol\n\t\t(lib_id "%s")\n\t\t(property "Reference" "C1")\n'
                 '\t\t(property "Value" "%s")\n\t)\n%s)\n')
        with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as after:
            Path(before, "a.kicad_sch").write_text(sheet % ("Lib:C0603", "100n", ""))
            Path(after, "a.kicad_sch").write_text(sheet % (
                "Lib:C0402", "100n", '\t(symbol\n\t\t(lib_id "Lib:R")\n\t\t(property "Reference" "R1")\n\t)\n'))
            self.assertEqual(symbol_changes(Path(before), Path(after)), ([
                {"ref": "C1", "unit": "1", "change": "changed", "was": {"lib_id": "Lib:C0603"},
                 "now": {"lib_id": "Lib:C0402"}},
                {"ref": "R1", "unit": "1", "change": "added", "lib_id": "Lib:R"}], 0))

    def test_each_unit_of_a_part_is_compared_and_nothing_is_dropped_unsaid(self):
        unit = ('\t(symbol\n\t\t(lib_id "Lib:Q")\n\t\t(unit %d)\n\t\t(property "Reference" "U1")\n'
                '\t\t(property "Note" "%s")\n\t\t(uuid "u-%d")\n\t)\n')
        many = "".join('\t(symbol\n\t\t(lib_id "Lib:R")\n\t\t(property "Reference" "R%d")\n'
                       '\t\t(property "Value" "%%s")\n\t\t(uuid "r-%d")\n\t)\n' % (n, n) for n in range(65))
        with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as after:
            Path(before, "a.kicad_sch").write_text("(kicad_sch\n" + unit % (1, "x", 1) + unit % (2, "x", 2) + ")\n")
            Path(after, "a.kicad_sch").write_text("(kicad_sch\n" + unit % (1, "y", 1) + unit % (2, "x", 2) + ")\n")
            changes, omitted = symbol_changes(Path(before), Path(after))
            self.assertEqual([(c["ref"], c["unit"], c["now"]) for c in changes], [("U1", "1", {"Note": "y"})])
            Path(before, "a.kicad_sch").write_text("(kicad_sch\n" + many.replace("%s", "1k") + ")\n")
            Path(after, "a.kicad_sch").write_text("(kicad_sch\n" + many.replace("%s", "2k") + ")\n")
            changes, omitted = symbol_changes(Path(before), Path(after))
            self.assertEqual((len(changes), omitted), (60, 5))

    def test_a_part_that_keeps_its_footprint_takes_only_the_fields(self):
        script = board_script_many([(["R1", "R2"], "Lib:F", {"Value": "1k"}, ("R2",))])
        self.assertIn("(['R1', 'R2'], ['R2'], 'Lib/F', {'Value': '1k'})", script)
        self.assertIn("if ref not in keep:", script)
        self.assertIn("set_field(board, ref, name, value)", script)


FIREFLI = Path("/Users/friedlbasson/Desktop/VSC/FireFli-KiCad-Lib")
RESISTOR = "FireFli_Resistors:RC0603FR-0710KL"


def _firefli_configured():
    try:
        from test_kicad_schematic_helpers import CLI, DEVICE, PYTHON
    except Exception:  # noqa: BLE001 - no KiCad helpers, no real test
        return False
    settings = Path.home() / "Library/Preferences/kicad/10.0"
    return (PYTHON.is_file() and CLI.is_file() and DEVICE.is_file() and (settings / "sym-lib-table").is_file()
            and "FireFli_Resistors" in (settings / "sym-lib-table").read_text()
            and (FIREFLI / "catalogue/FireFli_Resistors.csv").is_file())


BOARD_MAKER = '''
import pcbnew, sys
board = pcbnew.BOARD()
library = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Resistor_SMD.pretty"
for number, x in ((1, 101.6), (2, 127.0), (3, 152.4), (4, 177.8)):
    part = pcbnew.FootprintLoad(library, "R_0805_2012Metric")
    part.SetFPID(pcbnew.LIB_ID("Resistor_SMD", "R_0805_2012Metric"))
    part.SetReference("R%d" % number)
    part.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(101.6)))
    board.Add(part)
board.Save(sys.argv[1])
'''


@unittest.skipUnless(_firefli_configured(), "KiCad or the FireFli library is not installed")
class RealSwap(unittest.TestCase):
    def test_schematic_then_board_one_call_each(self):
        from alx.bootstrap.kicad import build_kicad_runtime
        from alx.contracts import CapabilityResultState
        from kicad_actions import kicad_call
        from test_kicad_schematic_helpers import PYTHON, schematic
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            project = root / "designs" / "board"
            project.mkdir(parents=True)
            maker = root / "make_board.py"
            maker.write_text(BOARD_MAKER)
            made = subprocess.run([str(PYTHON), str(maker), str(project / "board.kicad_pcb")],
                                  capture_output=True, text=True, timeout=120)
            self.assertEqual(made.returncode, 0, made.stderr[-2000:])
            (project / "board.kicad_pro").write_text(json.dumps({"meta": {"filename": "board.kicad_pro", "version": 1}}))
            (project / "board.kicad_sch").write_text(schematic())
            runtime = build_kicad_runtime(lambda: "call", {"ALX_KICAD_DESIGN_ROOTS": str(root / "designs")},
                                          root / "storage")

            def call(action, **arguments):
                return kicad_call(runtime.executors, action, arguments)
            work = call("check", project_dir=str(project)).values["work_copy_id"]
            absent = call("swap_part", work_copy_id=work, refs=["R1"], part="FireFli_Resistors:NOT_MADE_YET")
            self.assertIn("save_library", absent.failure["recovery"]["hint"])
            # Library first (D-085): a part whose 3D model is not in the library does not go in.
            real_library = runtime.provider._firefli_library
            runtime.provider._firefli_library = lambda: root / "no-library"
            incomplete = call("swap_part", work_copy_id=work, refs=["R1"], part=RESISTOR)
            runtime.provider._firefli_library = real_library
            self.assertEqual(incomplete.failure["code"], "library_part_incomplete", incomplete.failure)
            self.assertIn("3D model", incomplete.failure["recovery"]["parts"][RESISTOR][0])
            first = call("swap_part", work_copy_id=work, refs=["R1-R2"], part=RESISTOR)
            self.assertEqual(first.state, CapabilityResultState.SUCCEEDED, first.failure)
            self.assertEqual({c["ref"] for c in first.values["change_report"]["symbol_changes"]}, {"R1", "R2"})
            self.assertEqual((first.values["side"], list(first.values["swapped"])), ("schematic", ["R1", "R2"]))
            copy = runtime.provider._load(work)[0] / "project"
            self.assertEqual(placed_symbols(copy)["R1"][0], RESISTOR)
            self.assertEqual(placed_symbols(copy)["R3"][0], "Device:R")
            early = call("swap_part", work_copy_id=work, refs=["R1-R2"], part=RESISTOR)
            self.assertEqual(early.failure["code"], "step_not_approved", early.failure)
            # He approves what he was shown (17 Nov): the copy is opened for him first.
            provider = runtime.provider
            provider.render_folder = root / "renders"
            provider.viewer_settle_seconds = 0
            provider.open_viewer = lambda what, path, index: type("V", (), {"terminate": lambda self: None})()
            provider.capture_screen = lambda target: Path(target).write_bytes(b"png")
            call("open_in_kicad", work_copy_id=work, what="schematic")
            approved = call("approve_step", work_copy_id=work, step="schematic",
                            work_copy_revision=first.values["work_copy_revision"])
            self.assertEqual(approved.state, CapabilityResultState.SUCCEEDED, approved.failure)
            second = call("swap_part", work_copy_id=work, refs=["R1-R2"], part=RESISTOR)
            self.assertEqual(second.state, CapabilityResultState.SUCCEEDED, second.failure)
            self.assertEqual((second.values["side"], list(second.values["swapped"])), ("board", ["R1", "R2"]))
            board = (copy / "board.kicad_pcb").read_text()
            self.assertEqual(board.count('(footprint "FireFli_Resistors:R_0603_1608Metric"'), 2)
            self.assertEqual(board.count('(footprint "Resistor_SMD:R_0805_2012Metric"'), 2)
            self.assertIn('"RC0603FR-0710KL"', board)
            done = call("swap_part", work_copy_id=work, refs=["R1-R2"], part=RESISTOR)
            self.assertEqual(done.values["side"], "none", done.failure)
            # A value change on the same footprint: the board keeps the pads and takes the new fields.
            other = "FireFli_Resistors:RC0603FR-07100KL"
            value = call("swap_part", work_copy_id=work, refs=["R1"], part=other)
            self.assertEqual(value.values["side"], "schematic", value.failure)
            call("open_in_kicad", work_copy_id=work, what="schematic")
            again = call("approve_step", work_copy_id=work, step="schematic",
                         work_copy_revision=value.values["work_copy_revision"])
            self.assertEqual(again.state, CapabilityResultState.SUCCEEDED, again.failure)
            fields = call("swap_part", work_copy_id=work, refs=["R1"], part=other)
            self.assertEqual((fields.values["side"], list(fields.values["swapped"])), ("board", ["R1"]), fields.failure)
            board = (copy / "board.kicad_pcb").read_text()
            self.assertIn('"RC0603FR-07100KL"', board)
            self.assertEqual(board.count('(footprint "FireFli_Resistors:R_0603_1608Metric"'), 2)
            self.assertEqual(call("swap_part", work_copy_id=work, refs=["R1"], part=other).values["side"], "none")
            # The change order lists both swaps, from the copy against his original; the new
            # footprints moved pads, so his placement approval comes first.
            call("open_in_kicad", work_copy_id=work, what="board")
            placed = call("approve_step", work_copy_id=work, step="placement",
                          work_copy_revision=fields.values["work_copy_revision"])
            self.assertEqual(placed.state, CapabilityResultState.SUCCEEDED, placed.failure)
            order = call("change_order", work_copy_id=work, reasons={"R1": "100k divider"})
            self.assertEqual(order.state, CapabilityResultState.SUCCEEDED, order.failure)
            parts = {entry["ref"]: entry for entry in order.values["parts"]}
            self.assertEqual(set(parts), {"R1", "R2"})
            self.assertEqual((parts["R1"]["change"], parts["R1"]["after"]["part"], parts["R1"]["reason"]),
                             ("replaced", other, "100k divider"))
            self.assertEqual({p["part"] for p in order.values["library_parts"]}, {RESISTOR, other})
            self.assertIn("board.kicad_pcb", order.values["files_to_write"])


@unittest.skipUnless(_firefli_configured(), "KiCad or the FireFli library is not installed")
class RealAddPassive(unittest.TestCase):
    def test_looked_up_parts_go_in_through_the_generator(self):
        """4 Dec 2026: C7307273 (a Taiyo Yuden numbering the old decoder refused) and a resistor go
        in from their looked-up data, on the library's existing 1206 footprints."""
        import shutil
        from alx.bootstrap.kicad import build_kicad_runtime
        from alx.contracts import CapabilityResultState
        from kicad_actions import kicad_call
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            library = root / "designs" / "FireFli-KiCad-Lib"
            for name in ("generator/capacitors.py", "generator/resistors.py", "generator/common.py",
                         "generator/lcsc.csv", "symbols/FireFli_Capacitors.kicad_sym",
                         "symbols/FireFli_Resistors.kicad_sym", "catalogue/FireFli_Capacitors.csv",
                         "catalogue/FireFli_Resistors.csv"):
                (library / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(FIREFLI / name, library / name)
            for name in ("FireFli_Capacitors.pretty", "FireFli_Resistors.pretty"):
                shutil.copytree(FIREFLI / "footprints" / name, library / "footprints" / name)
            (library / "cache").mkdir()
            connection = sqlite3.connect(library / "cache/jlc-parts.sqlite3")
            connection.execute("CREATE TABLE parts (lcsc TEXT PRIMARY KEY, mpn TEXT, manufacturer TEXT, "
                               "library TEXT, package TEXT, stock INTEGER)")
            connection.execute("INSERT INTO parts VALUES ('C9999999', 'TEST316B7104KT', 'Taiyo Yuden', "
                               "'expand', '1206', 5000)")
            connection.commit()
            connection.close()
            runtime = build_kicad_runtime(lambda: "call", {"ALX_KICAD_DESIGN_ROOTS": str(root / "designs")},
                                          root / "storage")
            runtime.provider._firefli_library = lambda: library

            def call(action, **arguments):
                return kicad_call(runtime.executors, action, arguments)
            part = dict(MSASH31, mpn="TEST316B7104KT", lcsc="C9999999")
            copied = call("copy_library", library_dir=str(library))
            self.assertEqual(copied.state, CapabilityResultState.SUCCEEDED, copied.failure)
            work = copied.values["work_copy_id"]
            short = call("add_passive", work_copy_id=work, kind="capacitor", mpn=part["mpn"])
            self.assertEqual(short.failure["code"], "arguments_unusable")
            self.assertIn("capacitance", str(short.failure))
            added = call("add_passive", work_copy_id=work, kind="capacitor", **part)
            self.assertEqual(added.state, CapabilityResultState.SUCCEEDED, added.failure)
            self.assertEqual(added.values["symbol"], "FireFli_Capacitors:TEST316B7104KT")
            self.assertEqual(added.values["footprint"], "FireFli_Capacitors:C_1206_3216Metric")
            self.assertEqual((added.values["jlc_library"], added.values["stock"]), ("Extended", 5000))
            copy = runtime.provider._load(work)[0] / "project"
            self.assertIn('(symbol "TEST316B7104KT"', (copy / "symbols/FireFli_Capacitors.kicad_sym").read_text())
            self.assertIn("TEST316B7104KT,C9999999,Extended,", (copy / "generator/lcsc.csv").read_text())
            self.assertIn("C9999999", (copy / "catalogue/FireFli_Capacitors.csv").read_text())
            # The original library is untouched until write_back.
            self.assertNotIn("TEST316B7104KT", (library / "generator/capacitors.py").read_text())
            again = call("add_passive", work_copy_id=work, kind="capacitor", **part)
            self.assertEqual(again.failure["code"], "arguments_unusable", again.failure)
            wrong = call("add_passive", work_copy_id=work, kind="capacitor", **dict(
                part, mpn="TEST316B7104KTX", lcsc="C1"))
            self.assertEqual(wrong.failure["code"], "arguments_unusable")
            self.assertIn("jlc_library", str(wrong.failure))
            resistor = {"mpn": "AC1206FR-0710KL", "manufacturer": "YAGEO", "size": "1206", "value": "10k",
                        "resistance": "10kΩ", "tolerance": "±1%", "power": "1/4 W", "voltage": "200 V",
                        "datasheet": "https://www.lcsc.com/datasheet/C17999.pdf", "lcsc": "C17999",
                        "jlc_library": "Basic"}
            ranged = call("add_passive", work_copy_id=work, kind="resistor", **dict(resistor, mpn="RC1206FR-07390KL"))
            self.assertIn("already in the library", str(ranged.failure))
            made = call("add_passive", work_copy_id=work, kind="resistor", **resistor)
            self.assertEqual(made.state, CapabilityResultState.SUCCEEDED, made.failure)
            self.assertEqual(made.values["footprint"], "FireFli_Resistors:R_1206_3216Metric")
            self.assertIn('(symbol "AC1206FR-0710KL"', (copy / "symbols/FireFli_Resistors.kicad_sym").read_text())
            self.assertIn("AC1206FR-0710KL,C17999,Basic,", (copy / "generator/lcsc.csv").read_text())
            # A size the library lacks (R81's 2010, 4 Dec): asked for the maker's land pattern, then made.
            zero = dict(resistor, mpn="TEST2010-0R", size="2010", value="0", resistance="0Ω",
                        tolerance="jumper", power="3/4 W", voltage="200 V", lcsc="C9999998",
                        datasheet="https://www.lcsc.com/datasheet/C723376.pdf")
            asked = call("add_passive", work_copy_id=work, kind="resistor", **zero)
            self.assertEqual(asked.failure["code"], "arguments_unusable")
            self.assertIn("land", str(asked.failure))
            wrong_land = call("add_passive", work_copy_id=work, kind="resistor", **zero,
                              land={"A": 6.0, "B": 3.0, "C": 1.2, "D": 2.7},
                              body={"length": 5.0, "width": 2.5, "height": 0.55}, land_source="test")
            self.assertIn("does not add up", str(wrong_land.failure))
            made_size = call("add_passive", work_copy_id=work, kind="resistor", **zero,
                             land={"A": 6.0, "B": 3.6, "C": 1.2, "D": 2.7},
                             body={"length": 5.0, "width": 2.5, "height": 0.55},
                             land_source="YAGEO RC datasheet, recommended land pattern")
            self.assertEqual(made_size.state, CapabilityResultState.SUCCEEDED, made_size.failure)
            self.assertTrue(made_size.values["new_footprint"])
            self.assertEqual(made_size.values["footprint"], "FireFli_Resistors:R_2010_5025Metric")
            pad = (copy / "footprints/FireFli_Resistors.pretty/R_2010_5025Metric.kicad_mod").read_text()
            self.assertIn("(size 1.2 2.7)", pad)
            self.assertIn('(symbol "TEST2010-0R"', (copy / "symbols/FireFli_Resistors.kicad_sym").read_text())
            self.assertTrue((copy / "3dmodels/FireFli_Resistors.3dshapes/R_2010_5025Metric.step").is_file())


class CandidateSizes(unittest.TestCase):
    def test_every_library_size_is_offered_however_the_package_is_written(self):
        """P0026 rerun: 1206 was added to the library, find_part never offered a 1206 candidate."""
        from alx.providers.kicad import KiCadProvider
        provider = KiCadProvider.__new__(KiCadProvider)
        seen = []
        import alx.providers.kicad_passives as passives
        original, dated = passives.jlc_candidates, passives.catalogue_date
        passives.jlc_candidates = lambda cache, pf, size: seen.append(size) or []
        passives.catalogue_date = lambda cache: "2026-12-04"
        try:
            provider._firefli_library = lambda: Path("/nonexistent")
            for package in ("1206", "C_1206_3216Metric", "1206 (3216 metric)", "0402"):
                provider._jlc_capacitors({"value": "100n", "package": package, "kind": "C"})
        finally:
            passives.jlc_candidates, passives.catalogue_date = original, dated
        self.assertEqual(seen, ["1206", "1206", "1206", "0402"])


class OneSizeTable(unittest.TestCase):
    def test_every_capacitor_size_has_its_metric_name_and_decodes(self):
        """P0026 rerun: 1206 added to one of four size lists; add_passive then failed KeyError '1206'."""
        from alx.providers.kicad_passives import CHIP_METRIC, TAIYO_SIZE
        for code, size in TAIYO_SIZE.items():
            self.assertIn(size, CHIP_METRIC)
            self.assertEqual(decode("UMK%sB7104KV-F" % code)["size"], size)
            self.assertEqual(decode("CC%sJRNPO9BN101" % size)["size"], size)

if __name__ == "__main__":
    unittest.main()
