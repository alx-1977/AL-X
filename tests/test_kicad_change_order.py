"""The change order and library-first mechanics (D-085, 30 Nov 2026)."""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from alx.providers.kicad_eco import completeness, part_changes, parts_list  # noqa: E402
from support import maker_step  # noqa: E402

SHEET = """(kicad_sch
\t(symbol
\t\t(lib_id "%s")
\t\t(property "Reference" "%s")
\t\t(property "Value" "%s")
\t\t(property "Footprint" "%s")
\t\t(property "MPN" "%s")
\t\t(property "LCSC" "%s")
\t)
\t(symbol
\t\t(lib_id "power:GND")
\t\t(property "Reference" "#PWR01")
\t\t(property "Value" "GND")
\t)
)
"""
FIELDS = {"MPN": "WSD2098DN23", "Manufacturer": "Winsok", "Datasheet": "https://x/ds.pdf", "LCSC": "C148379",
          "Footprint": "FireFli_Semiconductors:DFN-6"}
WITH_MODEL = '(footprint "DFN-6" (model "${FIREFLI_KICAD_LIB}/3dmodels/DFN-6.step"))'


class PartChanges(unittest.TestCase):
    def test_each_part_is_added_removed_replaced_or_changed_with_her_reason(self) -> None:
        def part(lib_id, value, mpn):
            return {"part": lib_id, "value": value, "footprint": "F:P", "mpn": mpn, "manufacturer": "", "lcsc": ""}
        before = {"Q1": part("L:A", "A", "DMN2008LFU-7"), "R2": part("L:R", "10k", "R10K"),
                  "R10": part("L:R", "1k", "R1K"), "C1": part("L:C", "1u", "C1U")}
        after = {"Q1": part("L:B", "B", "WSD2098DN23"), "R2": dict(part("L:R", "10k", "R10K"), lcsc="C1"),
                 "R10": part("L:R", "1k", "R1K"), "C2": part("L:C", "1u", "C1U")}
        changes = part_changes(before, after, {"Q1": "EOL; pin-for-pin drop-in"})
        self.assertEqual([(c["ref"], c["change"]) for c in changes],
                         [("C1", "removed"), ("C2", "added"), ("Q1", "replaced"), ("R2", "changed")])
        self.assertEqual(changes[2]["reason"], "EOL; pin-for-pin drop-in")
        self.assertEqual(changes[3]["fields_changed"], ["lcsc"])

    def test_the_parts_list_skips_power_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.kicad_sch").write_text(SHEET % ("FireFli_Semiconductors:WSD2098DN23", "Q1", "WSD",
                                                               "FireFli_Semiconductors:DFN-6", "WSD2098DN23", "C1"))
            found = parts_list(Path(folder))
            self.assertEqual(list(found), ["Q1"])
            self.assertEqual(found["Q1"]["mpn"], "WSD2098DN23")


    def test_a_part_made_not_fitted_is_in_the_change_order(self) -> None:
        """PR #259 review: a fitted part made not fitted changed nothing the order listed."""
        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder) / "a.kicad_sch"
            fields = ("FireFli_Semiconductors:WSD2098DN23", "Q1", "WSD", "FireFli_Semiconductors:DFN-6",
                      "WSD2098DN23", "C1")
            sheet.write_text(SHEET % fields)
            before = parts_list(Path(folder))
            sheet.write_text((SHEET % fields).replace('\t\t(property "Reference" "Q1")',
                                                      '\t\t(dnp yes)\n\t\t(property "Reference" "Q1")', 1))
            changes = part_changes(before, parts_list(Path(folder)))
            self.assertEqual([(c["ref"], c["change"], c["fields_changed"]) for c in changes],
                             [("Q1", "changed", ["fitted"])])

    def test_board_only_changes_are_listed(self) -> None:
        """PR #259 review: a board-only change showed only as a file name."""
        from alx.providers.kicad_eco import board_changes
        from test_kicad_index import BOARD
        moved = BOARD.replace("(at 10 20 90)", "(at 11 20 90)", 1).replace(
            '(uuid "fp-c1")', '(uuid "fp-c1")\n\t\t(model "${FIREFLI_KICAD_LIB}/3dmodels/C.step")', 1).replace(
            '\t(via (at 12 22)', '\t(via (at 15 22) (size 0.45) (drill 0.2) (layers "F.Cu" "B.Cu") (net "GND") '
            '(uuid "via-2"))\n\t(via (at 12 22)', 1)
        found = board_changes(BOARD, moved)
        self.assertEqual(found["moved"], [{"ref": "R1", "was": [10.0, 20.0], "now": [11.0, 20.0]}])
        self.assertEqual(found["model"][0]["ref"], "C1")
        self.assertEqual(found["copper"], {"via": {"added": 1}})
        # A reroute that keeps the counts still shows (local review of PR #259).
        wider = BOARD.replace("(start 10 20) (end 13 24) (width 0.2)", "(start 10 20) (end 13 24) (width 0.3)")
        self.assertEqual(board_changes(BOARD, wider)["copper"], {"track": {"changed": 1}})
        self.assertEqual(board_changes(BOARD, BOARD), {})


class Completeness(unittest.TestCase):
    def catalogue(self, folder: Path, stock: int) -> Path:
        path = folder / "jlc.sqlite3"
        connection = sqlite3.connect(path)
        connection.execute("CREATE TABLE parts (lcsc TEXT PRIMARY KEY, mpn TEXT, manufacturer TEXT, library TEXT, "
                           "package TEXT, stock INTEGER)")
        connection.execute("INSERT INTO parts VALUES ('C148379', 'WSD2098DN23', 'Winsok', 'expand', 'DFN', ?)",
                           (stock,))
        connection.commit()
        connection.close()
        return path

    def test_a_complete_part_has_its_fields_a_model_and_a_listed_lcsc(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "3dmodels").mkdir()
            (folder / "3dmodels" / "DFN-6.step").write_text("step")
            found = completeness(FIELDS, WITH_MODEL, folder, self.catalogue(folder, 1200))
            self.assertEqual(found, {"complete": True, "missing": [], "stock": 1200})
            # Out of stock is said, not refused: the change order shows it.
            (folder / "empty").mkdir()
            self.assertEqual(completeness(FIELDS, WITH_MODEL, folder, self.catalogue(folder / "empty", 0))["stock"], 0)

    def test_each_gap_is_named(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            catalogue = self.catalogue(folder, 5)
            bare = completeness(dict(FIELDS, MPN="", Datasheet="~"), '(footprint "DFN-6")', folder, catalogue)
            self.assertEqual(bare["missing"], ["MPN", "Datasheet", "3D model (the footprint names none)"])
            gone = completeness(FIELDS, WITH_MODEL, folder, catalogue)
            self.assertTrue(gone["missing"][0].startswith("3D model ("))
            unknown = completeness(dict(FIELDS, LCSC="C1"), WITH_MODEL, folder, catalogue)
            self.assertIn("LCSC C1 (not in the JLC catalogue)", unknown["missing"])
            no_footprint = completeness(dict(FIELDS, Footprint=""), None, folder, catalogue)
            self.assertIn("footprint", no_footprint["missing"])

    def test_a_box_model_is_not_complete(self) -> None:
        # 1 Dec 2026: the back-hinge FPC went on the board with a box drawn to its datasheet size.
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "3dmodels").mkdir()
            (folder / "3dmodels" / "DFN-6.step").write_bytes(maker_step(2.0, 2.0, 0.75, curved=False))
            found = completeness(FIELDS, WITH_MODEL, folder, self.catalogue(folder, 3))
            self.assertEqual(found["missing"], ["3D model (DFN-6.step is only plain boxes, not the maker's model)"])
            (folder / "3dmodels" / "DFN-6.step").write_bytes(maker_step(2.0, 2.0, 0.75))
            (folder / "x").mkdir()
            self.assertTrue(completeness(FIELDS, WITH_MODEL, folder, self.catalogue(folder / "x", 3))["complete"])

    def test_an_embedded_model_counts(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            footprint = ('(footprint "X" (model "kicad-embed://x.step") '
                         '(embedded_files (file (name "x.step") (type model))))')
            found = completeness(FIELDS, footprint, Path(folder), self.catalogue(Path(folder), 3))
            self.assertTrue(found["complete"], found)


def _board(*parts):
    body = "".join(
        '(footprint "L:F" (layer "F.Cu") (property "Reference" "%s" (at 0 0 0) (layer "F.SilkS") '
        '(effects (font (face "Roboto SemiBold") (size %s %s) (thickness 0.254) (italic yes)))))\n' % (ref, size, size)
        for ref, size in parts)
    return "(kicad_pcb\n" + body + ")\n"


class Designators(unittest.TestCase):
    def test_a_new_part_must_carry_the_boards_usual_designator(self) -> None:
        from alx.providers.kicad_eco import designator_mismatches
        original = _board(("R1", "0.5"), ("R2", "0.5"), ("C9", "1.0"))
        copy = _board(("R1", "0.5"), ("R2", "0.5"), ("C9", "1.0"), ("J4", "0.8"))
        # C9 was already his own exception; J4 is new and differs.
        self.assertEqual(designator_mismatches(original, copy), ["J4"])
        self.assertEqual(designator_mismatches(original, _board(("R1", "0.5"), ("R2", "0.5"), ("C9", "1.0"),
                                                                 ("J4", "0.5"))), [])


class LibraryFirst(unittest.TestCase):
    def test_a_firefli_part_missing_from_the_library_is_not_passed_over(self) -> None:
        # Before 1 Dec 2026 a part the library lookup could not find was skipped unchecked.
        from types import SimpleNamespace
        from alx.providers.kicad import KiCadError, KiCadProvider

        def absent(names, project, kind):
            raise KiCadError("arguments_unusable", {"detail": "no symbol"})
        stub = SimpleNamespace(_firefli_library=lambda: Path("/nonexistent"), _library_parts=absent)
        gaps = KiCadProvider._incomplete_parts(stub, ["FireFli_ICs:GONE", "Device:R"], Path("/nonexistent"))
        self.assertEqual(gaps, {"FireFli_ICs:GONE": ["not in the FireFli library (add_part, then save_library)"]})


class EarlierVersion(unittest.TestCase):
    def test_an_earlier_version_is_read_from_a_folder_or_a_backup_zip(self) -> None:
        import zipfile
        from types import SimpleNamespace
        from alx.providers.kicad import KiCadError, KiCadProvider
        stub = SimpleNamespace(_reference_location=lambda given: Path(given), _where_things_are=lambda: "")
        with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
            folder = Path(folder)
            (folder / "old").mkdir()
            (folder / "old" / "a.kicad_sch").write_text("(kicad_sch)")
            (folder / "old" / "notes.txt").write_text("x")
            self.assertEqual(KiCadProvider._earlier_sheets(stub, str(folder / "old")), {"a.kicad_sch": "(kicad_sch)"})
            with zipfile.ZipFile(folder / "b.zip", "w") as bundle:
                bundle.writestr("proj/b.kicad_sch", "(kicad_sch b)")
            self.assertEqual(KiCadProvider._earlier_sheets(stub, str(folder / "b.zip")), {"b.kicad_sch": "(kicad_sch b)"})
            with self.assertRaises(KiCadError):
                KiCadProvider._earlier_sheets(stub, str(folder / "nothing"))


if __name__ == "__main__":
    unittest.main()
