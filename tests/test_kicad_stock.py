"""Stock for a PCBA order and the build ECO (1 Dec 2026).

Friedl, 1 Dec: a fab house once fitted a wrong replacement without telling anyone and the
CANbus took days to troubleshoot; P0009 had about ten parts out of stock. Each BOM line takes
the primary part, else the library's alternative, else a drop-in he approved; the schematic
never changes, and every build carries an ECO of the original and the placed part.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from alx.config.settings import KiCadSettings  # noqa: E402
from alx.contracts import SideEffect  # noqa: E402
from alx.contracts.capabilities import arguments_match  # noqa: E402
from alx.providers.kicad import KiCadError, KiCadProvider  # noqa: E402
from alx.providers.kicad_stock import (alternatives, bom_rows, eco_markdown, jlc_lookup, needed,  # noqa: E402
                                       next_alternative, place, placed_bom)
from alx.tools.kicad import DEFINITION, FREE_WHEN  # noqa: E402


def listing(code, stock, package="0402", mpn=None, loss=None):
    return {"lcsc": code, "mpn": mpn or "MPN-" + code, "manufacturer": "Maker", "stock": stock,
            "library": "extended", "package": package, "loss": loss, "description": ""}


def line(code, refs=("R1",), quantity=1, alts=()):
    return {"refs": list(refs), "value": "10k", "footprint": "R0402", "lcsc": code, "quantity": quantity,
            "original": {"mpn": "ORIG-" + code, "manufacturer": "Orig"}, "alternatives": list(alts)}


class PlacementOrder(unittest.TestCase):
    def test_lines_that_share_a_part_share_its_stock(self) -> None:
        """PR #259 review: two lines needing 60 each both passed against a stock of 100."""
        live = {"C1": listing("C1", 0), "C2": listing("C2", 0), "C3": listing("C3", 100, loss=0)}
        alt = [{"lcsc": "C3", "mpn": "", "manufacturer": ""}]
        placed = place([line("C1", ("R1",), quantity=6, alts=alt), line("C2", ("R2",), quantity=6, alts=alt)],
                       10, live.get)
        self.assertEqual([entry["source"] for entry in placed], ["alternative", "short"])
        self.assertEqual(placed[1]["tried"][-1]["given_to_other_lines"], 60)

    def test_a_lines_own_primary_is_held_for_it_first(self) -> None:
        """Local review: line 1 fell back to line 2's primary and left line 2 short."""
        live = {"C1000": listing("C1000", 0, loss=0), "C2000": listing("C2000", 100, loss=0)}
        placed = place([line("C1000", ("R1",), quantity=1, alts=[{"lcsc": "C2000", "mpn": "", "manufacturer": ""}]),
                        line("C2000", ("R2",), quantity=1)], 55, live.get)
        self.assertEqual([entry["source"] for entry in placed], ["short", "primary"])

    def test_primary_then_alternative_then_drop_in_then_left_out(self) -> None:
        live = {"C1": listing("C1", 1000), "C2": listing("C2", 0), "C3": listing("C3", 500),
                "C4": listing("C4", 0), "C5": listing("C5", 0), "C6": listing("C6", 900),
                "C7": listing("C7", 0), "C8": listing("C8", 0, package="0603")}
        lines = [line("C1"), line("C2", ("R2",), alts=[{"lcsc": "C3", "mpn": "", "manufacturer": ""}]),
                 line("C4", ("R3",), alts=[{"lcsc": "C5", "mpn": "", "manufacturer": ""}]),
                 line("C7", ("R4", "R5")), line("C9", ("R6",)), line("", ("R7",))]
        placed = place(lines, 10, live.get, {"C4": {"for": "C4", "lcsc": "C6", "reason": "same 10k 1%"}},
                       leave_out=["R4", "R5"])
        self.assertEqual([e["source"] for e in placed],
                         ["primary", "alternative", "drop-in", "not fitted", "short", "no LCSC"])
        self.assertEqual(placed[1]["placed"]["lcsc"], "C3")
        self.assertEqual(placed[2]["reason"], "same 10k 1%")
        bom = placed_bom(placed)
        self.assertIn("10k,R2,R0402,C3", bom)
        self.assertIn("10k,R3,R0402,C6", bom)
        self.assertNotIn("R4", bom)
        self.assertNotIn("R6", bom)

    def test_a_short_drop_in_is_refused_and_another_package_name_is_his_to_check(self) -> None:
        # P0009's Q1 (1 Dec): JLC calls one 2x3 mm DFN DFN2030-6B-EP, DFN-6-EP(2x3) and DFN-6L(2x3).
        live = {"C1": listing("C1", 0, package="DFN2030-6B-EP"), "C2": listing("C2", 9999, package="DFN-6L(2x3)"),
                "C3": listing("C3", 3, package="DFN2030-6B-EP")}
        named = place([line("C1")], 10, live.get, {"C1": {"for": "C1", "lcsc": "C2"}})[0]
        self.assertEqual(named["source"], "drop-in")
        self.assertIn("DFN-6L(2x3)", named["warnings"][0])
        self.assertIn("check the land pattern", eco_markdown({"name": "x"}, [named], {}))
        few = place([line("C1")], 10, live.get, {"C1": {"for": "C1", "lcsc": "C3"}})[0]
        self.assertIn("JLC holds 3 of C3", few["problems"][0])

    def test_stock_must_cover_the_boards_and_jlcs_attrition(self) -> None:
        self.assertEqual(needed(2, 10, loss=10), 30)
        self.assertEqual(needed(2, 10), 25)
        self.assertEqual(needed(10, 100), 1050)
        live = {"C1": listing("C1", 29, loss=10)}
        self.assertEqual(place([line("C1", quantity=2)], 10, live.get)[0]["source"], "short")
        live = {"C1": listing("C1", 30, loss=10)}
        self.assertEqual(place([line("C1", quantity=2)], 10, live.get)[0]["source"], "primary")



class LibraryAlternatives(unittest.TestCase):
    def test_alternatives_in_order_and_the_next_free_name(self) -> None:
        fields = {"LCSC": "C1", "Alt 2 LCSC": "C3", "Alt 2 MPN": "B", "Alt LCSC": "C2", "Alt MPN": "A",
                  "Alt Manufacturer": "M", "Alt 3 LCSC": "~"}
        self.assertEqual([a["lcsc"] for a in alternatives(fields)], ["C2", "C3"])
        self.assertEqual(alternatives(fields)[0]["manufacturer"], "M")
        self.assertEqual(next_alternative(fields), "Alt 4")
        self.assertEqual(next_alternative({"LCSC": "C1"}), "Alt")

    def test_a_drop_in_is_kept_on_the_library_part(self) -> None:
        symbol = ('(kicad_symbol_lib\n\t(version 20231120)\n\t(generator "firefli_lib")\n'
                  '\t(symbol "AO3400A"\n\t\t(property "Reference" "Q"\n\t\t\t(at 0 0 0)\n\t\t)\n'
                  '\t\t(property "LCSC" "C20917"\n\t\t\t(at 0 0 0)\n\t\t)\n'
                  '\t\t(symbol "AO3400A_0_1"\n\t\t\t(pin passive line (at 0 0 0) (length 1) (name "G") (number "1"))\n\t\t)\n\t)\n'
                  '\t(symbol "BSS138"\n\t\t(property "Reference" "Q"\n\t\t\t(at 0 0 0)\n\t\t)\n\t)\n)\n')
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder).resolve()
            root = folder / "designs" / "FireFli-KiCad-Lib"
            (root / "symbols").mkdir(parents=True)
            (root / "symbols" / "FireFli_Semiconductors.kicad_sym").write_text(symbol)
            settings = KiCadSettings.from_environment({"ALX_KICAD_DESIGN_ROOTS": str(folder / "designs")},
                                                      folder / "storage")
            provider = KiCadProvider(settings, lambda exe, args: None)
            provider._firefli_library = lambda: root
            # Only a drop-in becomes an alternative: both parts' facts are kept first.
            from alx.providers.kicad_facts import save
            for part in ("AO3400A", "WSD2098DN23"):
                save(root, part, source="ds.pdf", category="mosfet",
                     pins=[{"number": "1", "name": "G", "kind": "input", "page": 1}],
                     specs=[{"name": "vds", "value": 30 if part == "AO3400A" else 20, "unit": "V", "page": 2}])
            provider.jlc_lookup = lambda code: listing(code, 100, mpn="WSD2098DN23")
            copy = provider.copy_library({"library_dir": str(root)})["work_copy_id"]
            # 2 Dec: a weaker rating is judged against the circuit, with numbers, or the part is refused.
            for judged in ({}, {"vds": "fine"}):
                with self.assertRaises(KiCadError) as refused:
                    provider.add_alternative({"work_copy_id": copy, "part": "FireFli_Semiconductors:AO3400A",
                                              "lcsc": "C148379", "weaker_ok": judged})
                self.assertIn("vds", refused.exception.recovery["detail"])
            ok = {"vds": "the switch sees at most 5 V, so 20 V leaves 4x margin"}
            done = provider.add_alternative({"work_copy_id": copy, "part": "FireFli_Semiconductors:AO3400A",
                                             "lcsc": "C148379", "weaker_ok": ok})
            self.assertEqual((done["added"], done["fields"], done["mpn"], done["tier"]), (True, "Alt", "WSD2098DN23", "B"))
            self.assertEqual(done["worse"], ["vds: 20 V, the original 30"])
            written = (settings.work_root / copy / "project" / "symbols" / "FireFli_Semiconductors.kicad_sym").read_text()
            own = written[written.index('(symbol "AO3400A"'):written.index('(symbol "AO3400A_0_1"')]
            self.assertIn('(property "Alt LCSC" "C148379"', own)
            self.assertIn('(property "Alt MPN" "WSD2098DN23"', own)
            self.assertNotIn("Alt", written[written.index('(symbol "BSS138"'):])
            again = provider.add_alternative({"work_copy_id": copy, "part": "FireFli_Semiconductors:AO3400A",
                                              "lcsc": "C148379", "weaker_ok": ok})
            self.assertFalse(again["added"])
            second = provider.add_alternative({"work_copy_id": copy, "part": "FireFli_Semiconductors:AO3400A",
                                               "lcsc": "C22396932", "weaker_ok": ok})
            self.assertEqual(second["fields"], "Alt 2")
            with self.assertRaises(KiCadError):
                provider.add_alternative({"work_copy_id": copy, "part": "FireFli_Semiconductors:BSS999",
                                          "lcsc": "C1"})


class TheEco(unittest.TestCase):
    def test_changed_lines_come_first_and_unfitted_ones_say_so(self) -> None:
        live = {"C1": listing("C1", 1000), "C2": listing("C2", 0), "C3": listing("C3", 500)}
        placed = place([line("C1"), line("C2", ("U3",), alts=[{"lcsc": "C3", "mpn": "ALT", "manufacturer": "AM"}]),
                        line("C9", ("U9",))], 5, live.get, leave_out=["C9"])
        eco = eco_markdown({"name": "P0009_JLC_v4", "Boards": "5"}, placed, {})
        self.assertLess(eco.index("## Changed from the schematic"), eco.index("## As drawn"))
        self.assertIn("| **⚠** U3 | ORIG-C2 Orig (C2) | ALT AM (C3) | primary short: library alternative |", eco)
        self.assertIn("**NOT FITTED**", eco)
        self.assertIn("- **Boards:** 5", eco)

    def test_kicads_grouped_bom_is_read(self) -> None:
        rows = bom_rows('"Comment","Designator","Footprint","LCSC Part #","Quantity"\n'
                        '"10k","R1,R2","FireFli_Resistors:R0402","C25744","2"\n')
        self.assertEqual(rows, [{"refs": ["R1", "R2"], "value": "10k", "footprint": "R0402", "lcsc": "C25744",
                                 "quantity": 2}])


class Approval(unittest.TestCase):
    def test_an_export_with_drop_ins_needs_his_yes_and_one_without_does_not(self) -> None:
        plain = {"action": "export", "assembly": True, "boards": 5}
        with_drop_in = dict(plain, substitutes=[{"for": "C1", "lcsc": "C2"}])
        self.assertIs(DEFINITION.effect_for(plain), SideEffect.NONE)
        self.assertTrue(arguments_match(FREE_WHEN, plain))
        self.assertIs(DEFINITION.effect_for(with_drop_in), SideEffect.EFFECTFUL)
        self.assertFalse(arguments_match(FREE_WHEN, with_drop_in))
        for action in ("check_stock", "search_jlc", "add_alternative"):
            self.assertTrue(arguments_match(FREE_WHEN, {"action": action}))


class LiveAnswer(unittest.TestCase):
    def test_jlcs_answer_is_read_and_a_failure_is_not_taken_for_no_stock(self) -> None:
        answer = {"code": 200, "data": {"componentPageInfo": {"list": [
            {"componentCode": "C25804x"},
            {"componentCode": "C25804", "componentModelEn": "0603WAF1002T5E", "componentBrandEn": "UNI-ROYAL",
             "stockCount": 37246142, "componentLibraryType": "base", "componentSpecificationEn": "0603",
             "lossNumber": 10, "describe": "10kΩ ±1%"}]}}}
        found = jlc_lookup("C25804", post=lambda url, payload: answer)
        self.assertEqual((found["stock"], found["package"], found["loss"]), (37246142, "0603", 10))
        self.assertIsNone(jlc_lookup("C1", post=lambda url, payload: answer))
        from alx.providers.kicad_stock import StockError

        def down(url, payload):
            raise OSError("offline")
        with self.assertRaises(StockError):
            jlc_lookup("C25804", post=down)
        with self.assertRaises(StockError):
            jlc_lookup("C25804", post=lambda url, payload: {"code": 500})


if __name__ == "__main__":
    unittest.main()
