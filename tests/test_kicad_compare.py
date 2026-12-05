"""How close a replacement is to the part it replaces (1 Dec 2026).

A build was fitted with an MCP2562 for the MCP2561: same pin numbers, but pin 5 is SPLIT on
one and VIO, a supply that must be driven, on the other. The comparison reads each pin's kind
and each rating from both parts' kept facts; tier C is never a drop-in.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from alx.config.settings import KiCadSettings  # noqa: E402
from alx.providers.kicad import KiCadError, KiCadProvider  # noqa: E402
from alx.providers.kicad_compare import CATEGORIES, KINDS, SPECS, CompareError, compare, rank_key  # noqa: E402
from alx.providers.kicad_facts import FactsError, find, save  # noqa: E402
from alx.tools.kicad import PART_FACTS  # noqa: E402


def pins(*rows):
    return {str(n): {"name": name, "kind": kind} for n, name, kind in rows}


CAN = [(1, "TXD", "input"), (2, "VSS", "ground"), (3, "VDD", "supply"), (4, "RXD", "output"),
       (6, "CANL", "bidirectional"), (7, "CANH", "bidirectional"), (8, "STBY", "input")]
MCP2561 = {"part": "MCP2561", "category": "ic", "pins": pins(*CAN, (5, "SPLIT", "analog")),
           "specs": {"vdd": {"name": "vdd max", "value": 5.5, "unit": "V", "better": "higher"}}}
MCP2562 = {"part": "MCP2562", "category": "ic", "pins": pins(*CAN, (5, "VIO", "io_supply")),
           "specs": {"vdd": {"name": "vdd max", "value": 5.5, "unit": "V", "better": "higher"}}}


def fet(rds, channels=2, height=0.65, part="FET"):
    return {"part": part, "category": "mosfet",
            "pins": pins((1, "S1", "other"), (2, "G1", "input"), (3, "G2", "input"), (4, "S2", "other"),
                         (7, "D", "exposed_pad")),
            "specs": {"channels": {"name": "channels", "value": channels, "unit": "", "better": "match"},
                      "rdson@25v": {"name": "rds_on", "condition": "2.5 V", "value": rds, "unit": "mOhm",
                                    "better": "lower"},
                      "height": {"name": "height", "value": height, "unit": "mm", "better": "lower"}}}


class Tiers(unittest.TestCase):
    def test_the_mcp2562_is_not_a_drop_in_for_the_mcp2561(self) -> None:
        result = compare(MCP2561, MCP2562, firmware="same")
        self.assertEqual(result["tier"], "C")
        self.assertIn("pin 5: SPLIT (analog) on the original, VIO (io_supply)", result["pin_differences"][0])

    def test_a_part_the_firmware_sees_differently_is_never_a_drop_in(self) -> None:
        # Friedl, 2 Dec: no two firmware versions for one product (U1, MP2723 against MP2723A).
        twin = dict(MCP2561, part="TWIN")
        with self.assertRaises(CompareError):
            compare(MCP2561, twin)
        self.assertEqual(compare(MCP2561, twin, firmware="same")["tier"], "A")
        differs = compare(MCP2561, twin, firmware={"firmware": "differs", "why": "OTG bit only on the A"})
        self.assertEqual(differs["tier"], "C")
        self.assertIn("OTG bit only on the A", differs["must_match_differences"][0])
        self.assertEqual(compare(fet(9.6), fet(9.0))["tier"], "A")  # a transistor runs no firmware

    def test_two_names_for_one_job_need_her_reason(self) -> None:
        renamed = dict(MCP2561, pins=dict(MCP2561["pins"], **{"3": {"name": "VCC", "kind": "supply"}}))
        self.assertEqual(compare(MCP2561, renamed, firmware="same")["tier"], "C")
        self.assertEqual(compare(MCP2561, renamed, same_function=True, firmware="same")["tier"], "C")
        kept = compare(MCP2561, renamed, same_function={"3": "both the 5 V supply (p.1 of each)"}, firmware="same")
        self.assertEqual(kept["tier"], "A")
        self.assertEqual(kept["pins"][2]["same_because"], "both the 5 V supply (p.1 of each)")

    def test_weaker_ratings_are_b_and_listed_a_must_match_rating_is_c(self) -> None:
        self.assertEqual(compare(fet(9.6), fet(9.0))["tier"], "A")
        weaker = compare(fet(9.6), fet(12.7, height=0.8))
        self.assertEqual(weaker["tier"], "B")
        self.assertEqual(len(weaker["worse"]), 2)
        self.assertIn("rds_on @ 2.5 V: 12.7 mOhm, the original 9.6", weaker["worse"])
        self.assertEqual(compare(fet(9.6), fet(9.6, channels=1))["tier"], "C")
        unknown = fet(9.6)
        del unknown["specs"]["height"]
        self.assertEqual(compare(fet(9.6), unknown)["tier"], "B")

    def test_a_rating_matches_by_name_whatever_each_datasheet_calls_its_condition(self) -> None:
        # 2 Dec: B240AF-13 kept "vf @ max IF 2A Tj 25C"; the SS24FL's sheet words it otherwise.
        diode = {"part": "B240AF-13", "category": "diode", "pins": pins((1, "K", "other"), (2, "A", "other")),
                 "specs": {"vf@maxif2atj25c": {"name": "vf", "condition": "max IF 2A Tj 25C", "value": 0.5,
                                               "unit": "V", "better": "lower"}}}
        other = dict(diode, part="SS24FL", specs={"vf@if2a": {"name": "vf", "condition": "IF=2A", "value": 0.55,
                                                            "unit": "V", "better": "lower"}})
        result = compare(diode, other)
        self.assertEqual((result["tier"], result["specs"][0]["verdict"]), ("B", "worse"))
        self.assertEqual(result["specs"][0]["candidate_condition"], "IF=2A")
        two = dict(other, specs=dict(other["specs"], **{"vf@if1a": {"name": "vf", "condition": "IF=1A", "value": 0.45,
                                                                    "unit": "V", "better": "lower"}}))
        self.assertEqual(compare(diode, two)["specs"][0]["verdict"], "not given")

    def test_closest_first(self) -> None:
        winsok, xfh = compare(fet(9.6), fet(13.5, height=1.0)), compare(fet(9.6), fet(12.7, height=0.8))
        ranked = sorted([(winsok, {"stock": 2458}), (xfh, {"stock": 2921})], key=lambda r: rank_key(*r))
        self.assertIs(ranked[0][0], xfh)
        a = compare(fet(9.6), fet(9.0))
        self.assertLess(rank_key(a, {"stock": 1}), rank_key(xfh, {"stock": 10 ** 6}))

    def test_nothing_is_compared_without_kept_kinds_and_ratings(self) -> None:
        bare = dict(MCP2562, pins={"1": {"name": "TXD"}})
        with self.assertRaises(CompareError):
            compare(dict(MCP2561, pins={"1": {"name": "TXD", "kind": "input"}}), bare)
        with self.assertRaises(CompareError):
            compare(dict(MCP2561, specs={}), MCP2562)
        crystal = {"part": "X", "category": "crystal", "specs": {"frequency": {
            "name": "frequency", "value": 27.12, "unit": "MHz", "better": "match"}, "tolerance": {
            "name": "tolerance", "value": 10, "unit": "ppm", "better": "lower"}}}
        loose = dict(crystal, specs=dict(crystal["specs"], tolerance=dict(crystal["specs"]["tolerance"], value=20)))
        self.assertEqual(compare(crystal, loose, passive=True)["tier"], "B")


class Keeping(unittest.TestCase):
    def test_kinds_categories_and_ratings_are_kept_in_their_units(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            library = Path(folder)
            save(library, "FH8808G2", source="fh.pdf", category="mosfet",
                 pins=[{"number": "1", "name": "S1", "kind": "other", "page": 2}],
                 specs=[{"name": "rds_on", "condition": "2.5 V", "value": 12.7, "unit": "mOhm", "page": 3},
                        {"name": "polarity", "value": "N", "page": 1}])
            data = find(library, "FH8808G2")[1]
            self.assertEqual(data["specs"]["rdson@25v"]["better"], "lower")
            self.assertEqual(data["pins"]["1"]["kind"], "other")
            for wrong in ({"specs": [{"name": "rds_on", "value": 0.0127, "unit": "Ohm", "page": 3}]},
                          {"pins": [{"number": "1", "name": "S1", "kind": "source", "page": 2}]},
                          {"category": "widget"},
                          {"category": "ic", "specs": [{"name": "iq", "value": 5, "unit": "uA", "page": 1}]}):
                with self.assertRaises(FactsError):
                    save(library, "FH8808G2", source="fh.pdf", **wrong)

    def test_the_tool_lists_every_kind_category_and_rating(self) -> None:
        for word in KINDS + CATEGORIES + tuple(name for table in SPECS.values() for name in table):
            self.assertIn(word, PART_FACTS.purpose)


class ThroughTheTool(unittest.TestCase):
    def test_candidates_come_back_closest_first_and_tier_c_is_never_an_alternative(self) -> None:
        symbol = ('(kicad_symbol_lib\n\t(version 20231120)\n\t(generator "firefli_lib")\n'
                  '\t(symbol "MCP2561"\n\t\t(property "Reference" "U"\n\t\t\t(at 0 0 0)\n\t\t)\n'
                  '\t\t(property "MPN" "MCP2561"\n\t\t\t(at 0 0 0)\n\t\t)\n\t)\n)\n')
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder).resolve()
            root = folder / "designs" / "FireFli-KiCad-Lib"
            (root / "symbols").mkdir(parents=True)
            (root / "symbols" / "FireFli_ICs.kicad_sym").write_text(symbol)
            for part, data in (("MCP2561", MCP2561), ("MCP2562", MCP2562), ("MCP2561FD", dict(MCP2561, part="MCP2561FD"))):
                save(root, part, source="ds.pdf", category="ic",
                     pins=[dict(number=n, page=1, **p) for n, p in data["pins"].items()],
                     specs=[{"name": "vdd max", "value": 5.5, "unit": "V", "better": "higher", "page": 2}])
            settings = KiCadSettings.from_environment({"ALX_KICAD_DESIGN_ROOTS": str(folder / "designs")},
                                                      folder / "storage")
            provider = KiCadProvider(settings, lambda exe, args: None)
            provider._firefli_library = lambda: root
            provider.jlc_lookup = lambda code: {"lcsc": code, "mpn": {"C1": "MCP2562", "C2": "MCP2561FD"}[code],
                                                "manufacturer": "Microchip", "stock": 500, "library": "extended",
                                                "package": "SOIC-8", "loss": 2, "description": ""}
            found = provider.compare_parts({"original": "FireFli_ICs:MCP2561", "candidates": [
                {"part": "MCP2562", "lcsc": "C1", "firmware": "same"}, {"part": "MCP2561FD", "lcsc": "C2", "firmware": "same"},
                {"part": "NOPE"}]})
            self.assertEqual([(r["part"], r["tier"]) for r in found["ranked"]], [("MCP2561FD", "A"), ("MCP2562", "C")])
            self.assertEqual(found["not_compared"][0]["part"], "NOPE")
            copy = provider.copy_library({"library_dir": str(root)})["work_copy_id"]
            with self.assertRaises(KiCadError) as refused:
                provider.add_alternative({"work_copy_id": copy, "part": "FireFli_ICs:MCP2561", "lcsc": "C1", "firmware": "same"})
            self.assertIn("not a drop-in", refused.exception.recovery["detail"])
            kept = provider.add_alternative({"work_copy_id": copy, "part": "FireFli_ICs:MCP2561", "lcsc": "C2", "firmware": "same"})
            self.assertEqual((kept["added"], kept["tier"]), (True, "A"))


class InABuild(unittest.TestCase):
    def test_a_build_never_takes_a_tier_c_part_even_when_given(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder).resolve()
            root = folder / "lib"
            root.mkdir()
            for part, data in (("MCP2561", MCP2561), ("MCP2562", MCP2562), ("MCP2561FD", dict(MCP2561, part="MCP2561FD"))):
                save(root, part, source="ds.pdf", category="ic",
                     pins=[dict(number=n, page=1, **p) for n, p in data["pins"].items()],
                     specs=[{"name": "vdd max", "value": 5.5, "unit": "V", "better": "higher", "page": 2}])
            work = folder / "copy"
            (work / "project").mkdir(parents=True)
            (work / "project" / "b.kicad_sch").write_text(
                '(kicad_sch\n\t(symbol\n\t\t(lib_id "FireFli_ICs:MCP2561")\n\t\t(property "Reference" "U1")\n'
                '\t\t(property "MPN" "MCP2561")\n\t)\n)\n')
            settings = KiCadSettings.from_environment({}, folder / "storage")
            provider = KiCadProvider(settings, lambda exe, args: None)
            provider._firefli_library = lambda: root
            provider._revision = lambda *args: "0" * 64
            provider.jlc_lookup = lambda code: {"lcsc": code, "mpn": {"C9": "MCP2561", "C1": "MCP2562", "C2": "MCP2561FD"}[code],
                                                "manufacturer": "Microchip", "stock": 0 if code == "C9" else 500,
                                                "library": "extended", "package": "SOIC-8", "loss": 2, "description": ""}
            bom = '"Comment","Designator","Footprint","LCSC Part #","Quantity"\n"MCP2561","U1","SOIC8","C9","1"\n'
            meta = {"source": str(folder / "P0001"), "board": "b.kicad_pcb"}
            wrong = provider._stock_plan(work, meta, bom, {"boards": 5, "substitutes": [{"for": "C9", "lcsc": "C1", "firmware": "same"}]})
            self.assertEqual(wrong["lines"][0]["source"], "short")
            self.assertIn("not a drop-in", wrong["undecided"][0])
            self.assertIn("pin 5: SPLIT (analog)", wrong["undecided"][0])
            right = provider._stock_plan(work, meta, bom, {"boards": 5, "substitutes": [{"for": "C9", "lcsc": "C2", "firmware": "same"}]})
            self.assertEqual(right["lines"][0]["source"], "drop-in")
            self.assertIn("C2", right["pins"])



class JudgedAndSearched(unittest.TestCase):
    def test_a_weaker_rating_needs_a_reason_from_the_circuit_with_numbers(self) -> None:
        from alx.providers.kicad_compare import unexplained
        weaker = compare(fet(9.6), fet(12.7, height=0.8))
        self.assertEqual(sorted(unexplained(weaker, {})), ["height", "rds_on @ 2.5 V"])
        self.assertEqual(unexplained(weaker, {"rds_on": "fine", "height": "fits"}), ["rds_on @ 2.5 V", "height"])
        self.assertEqual(unexplained(weaker, {"rds_on": "Q1 carries 1 A: 12.7 mOhm drops 13 mV",
                                              "height": "0.8 mm under a 3 mm lid"}), [])
        self.assertEqual(unexplained(compare(fet(9.6), fet(9.0)), None), [])

    def test_a_short_line_comes_with_what_jlc_has_like_it(self) -> None:
        # 2 Dec: Friedl found a stocked 68 uH 10x10 for L5 in 30 s; she had re-checked old candidates.
        from alx.providers.kicad_stock import candidates, search_words
        l5 = {"lcsc": "C6827823", "mpn": "744066680", "package": "SMD,10x10mm", "type": "Power Inductors",
              "description": "1.5A 1.5A 216mΩ 68uH ±30% SMD,10x10mm Power Inductors ROHS"}
        self.assertEqual(search_words(l5), ["744066680", "68uH SMD,10x10mm", "1.5A SMD,10x10mm"])
        crystal = {"type": "Crystals", "description": "10pF 27.12MHz 50Ω ±10ppm", "package": "SMD3225-4P"}
        self.assertEqual(search_words(crystal), ["27.12MHz SMD3225-4P"])
        self.assertEqual(search_words({"mpn": "74LV1T34GWH", "package": "TSSOP-5", "description": "1.6V~5.5V"})[0],
                         "74LV1T34")

        def item(code, stock, package="SMD,10x10mm", kind="Power Inductors"):
            return {"lcsc": code, "mpn": code, "manufacturer": "M", "stock": stock, "package": package,
                    "library": "expand", "description": "1.2A %s ±20%%" % value, "type": kind}
        value = "68uH"
        listed = [item("C5760300", 10), item("C5364067", 501), item("C1", 900, package="SMD,12x12mm"),
                  item("C2", 5000, kind="Chip Resistor"), item("C3", 2), item("C6827823", 0)]
        value = "270uH"
        listed.append(item("C4", 9000))  # another value: not like it, whatever its family
        found = candidates(l5, 5, lambda words: listed)
        self.assertEqual([c["lcsc"] for c in found], ["C5364067", "C5760300", "C1"])
        self.assertEqual((found[0]["builds"], found[0]["same_package"], found[2]["same_package"]), (100, True, False))


class ChangeOrderPins(unittest.TestCase):
    def test_a_replaced_ic_shows_its_pin_table_without_a_firmware_answer(self):
        """PR #259 local review: the change order showed no pin table for a replaced IC."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder).resolve()
            root = folder / "FireFli-KiCad-Lib"
            for part, data in (("MCP2561", MCP2561), ("MCP2562", MCP2562)):
                save(root, part, source="ds.pdf", category="ic",
                     pins=[dict(number=n, page=1, **p) for n, p in data["pins"].items()])
            settings = KiCadSettings.from_environment({"ALX_KICAD_DESIGN_ROOTS": str(folder)}, folder / "storage")
            provider = KiCadProvider(settings, lambda exe, args: None)
            provider._firefli_library = lambda: root
            table = provider._pin_table("MCP2561", "MCP2562")
            self.assertEqual(len(table["pins"]), 8)
            self.assertTrue(any("pin 5" in line for line in table["pin_differences"]))
            self.assertIn("not_compared", provider._pin_table("MCP2561", "NOT-KEPT"))

if __name__ == "__main__":
    unittest.main()
