"""Every way blocked says the way forward (P0026 rerun, 4 Dec 2026).

The rerun's refusals with no detail were tried again and again or ended a step; the replacement
search the tool pointed to was refused to the board job; the import's parts were looked up one
by one though the import carried their part numbers."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


class WayForward(unittest.TestCase):
    def test_every_kicad_refusal_has_a_next_step(self):
        from alx.contracts.kicad import NEXT_STEPS
        from alx.tools.kicad import FAILURES
        self.assertEqual(sorted(set(FAILURES) - set(NEXT_STEPS)), [])

    def test_a_bare_refusal_is_given_its_next_step(self):
        from alx.contracts.kicad import NEXT_STEPS
        from alx.providers.kicad import KiCadError
        from alx.tools import kicad as tool

        class Provider:
            def __getattr__(self, name):
                def refuse(arguments):
                    raise KiCadError("unsupported_file")
                return refuse
        invoke = tool.build_kicad_executors(Provider(), lambda: "call")[tool.KICAD]
        result = invoke({"action": "read_reference", "path": "x.xlsx"})
        self.assertEqual(result.failure["recovery"]["detail"], NEXT_STEPS["unsupported_file"])

    def test_the_board_job_may_search_for_parts_and_replacements(self):
        from alx.tools.board_agent import BOARD_AGENT_KICAD_ACTIONS
        for action in ("search_jlc", "compare_parts", "check_stock", "find_part", "take_import_parts"):
            self.assertIn(action, BOARD_AGENT_KICAD_ACTIONS)


class ImportData(unittest.TestCase):
    def test_the_import_names_the_part_number_maker_and_datasheet(self):
        from alx.providers.kicad_import import import_data
        self.assertEqual(import_data({"Value": "SMF3.3", "MANUFACTURER": "Littelfuse", "Datasheet": "",
                                      "COMPONENTLINK1DESCRIPTION": "Datasheet",
                                      "COMPONENTLINK1URL": "https://example.com/smf.pdf",
                                      "Description": "TVS DIODE 3.3V"}),
                         {"mpn": "SMF3.3", "manufacturer": "Littelfuse", "datasheet": "https://example.com/smf.pdf",
                          "description": "TVS DIODE 3.3V"})
        self.assertEqual(import_data({"Value": "x", "MANUFACTURER PART NUMBER": "'INA230AIDGST"})["mpn"],
                         "INA230AIDGST")
        self.assertEqual(import_data({"Value": "691322110002"})["mpn"], "691322110002")
        # A description is never taken for a part number: it is looked up.
        self.assertEqual(import_data({"Value": "BLUE LED 0603"})["mpn"], "")
        # A test point valued by its rail, or a rail's name, is no part number (rerun: four TP parts).
        self.assertEqual(import_data({"Value": "3V3iso"}, "TP5")["mpn"], "")
        self.assertEqual(import_data({"Value": "12V"}, "X1", frozenset({"12v"}))["mpn"], "")
        self.assertEqual(import_data({"Value": "x", "MPN": "NA"})["mpn"], "")

    def test_a_reference_letter_goes_where_the_library_keeps_that_letter(self):
        from alx.providers.kicad_import import library_for
        rows = {"FireFli_Semiconductors": [{"Reference": "Q"}, {"Reference": "D"}],
                "FireFli_Connectors": [{"Reference": "J"}, {"Reference": "P"}], "FireFli_Misc": [{"Reference": "F"}]}
        self.assertEqual(library_for("Q5", rows), "Semiconductors")
        self.assertEqual(library_for("P8", rows), "Connectors")
        self.assertEqual(library_for("MH1", rows), "Misc")


class CommonPackages(unittest.TestCase):
    def test_common_packages_are_not_checked_again(self):
        """Friedl, 4 Dec 2026: passives and common packages need no re-check once created."""
        from alx.providers.kicad_import import common_package
        self.assertEqual(common_package("x:FP-DO-214AC-MFG"), "DO-214AC")
        self.assertEqual(common_package("", "TVS DIODE 3.3V 6.8V SOD123FL"), "SOD123FL")
        self.assertEqual(common_package("", "MOSFET N-CH SOT-23-3"), "SOT-23-3")
        self.assertEqual(common_package("", "LED BLUE CLEAR CHIP SMD 0603"), "0603")
        # An unusual footprint is compared with its datasheet once.
        self.assertIsNone(common_package("x:FP-403AE-MFG", "Schottky rectifier"))
        self.assertIsNone(common_package("x:FP-43045-0400-MFG", "Micro-Fit header"))

if __name__ == "__main__":
    unittest.main()
