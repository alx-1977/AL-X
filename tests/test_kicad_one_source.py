"""Every fact of the KiCad tool is written down once (P0026 sweep, 4 Dec 2026).

On 4 Dec the capacitor sizes were kept in four places; 1206 was added to three, and the board
agent hit KeyError '1206' after two other stretches had been lost to the same gap. The sweep
found five more facts kept in several places (what a FireFli part is, what a power symbol is,
LIBRARY:NAME, JLC's library labels, the required part fields) and four readers of the placed
parts. Each now has one home; this test fails when one is written down again elsewhere.

The helper scripts that run inside KiCad's own confined Python (kicad_schematic_helpers,
kicad_helpers, kicad_board_helpers) cannot import AL/X code, so they keep their own reading of a
power symbol; they are named here as the only exception.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src" / "alx"
FILES = sorted((SOURCE / "providers").glob("kicad*.py")) + [
    SOURCE / "tools" / "kicad.py", SOURCE / "tools" / "board_agent.py", SOURCE / "specialists" / "board_agent.py",
    SOURCE / "contracts" / "kicad.py"]
# Run inside KiCad's own Python, apart from AL/X's code.
IN_KICAD = {"kicad_schematic_helpers.py", "kicad_helpers.py", "kicad_board_helpers.py"}

# (what, pattern, its one home)
FACTS = (
    ("chip sizes and their metric names", r"['\"]0402['\"][^\n]{0,80}['\"]0603['\"]|0402\|0603", "providers/kicad_passives.py"),
    ("LIBRARY:NAME", re.escape("[^/\\\\:]+:"), "providers/kicad_library_parts.py"),
    ("what a FireFli part is", r"startswith\(\s*['\"]FireFli_", "providers/kicad_library_parts.py"),
    ("what a power symbol is", r"ref[^\n]{0,12}\.startswith\(\s*['\"]#['\"]\s*\)", "providers/kicad_library_parts.py"),
    ("a part's library name from its part number", re.escape("[/,\\\\ ]"), "providers/kicad_library_parts.py"),
    ("JLC's library labels", r"['\"]base['\"]\s*:\s*['\"]Basic['\"]", "providers/kicad_library_parts.py"),
    ("the fields a complete part needs", r"['\"]MPN['\"],\s*['\"]Manufacturer['\"],\s*['\"]Datasheet['\"],\s*['\"]LCSC['\"]",
     "providers/kicad_library_parts.py"),
    ("a component value as a number", r"^def (value_of|resistance|capacitance_pf|_ohms|farads)\b", "providers/kicad_parts.py"),
    ("the catalogue's rows", r"^def (catalogue_rows|_catalogue)\b", "providers/kicad_parts.py"),
    ("the order of references", r"^def (ref_order|_ref_key)\b", "providers/kicad_library_parts.py"),
    ("the placed parts of a project", r"^def (placed_parts|_placed_parts|_non_library_parts|off_library_parts)\b"
     r"|\\n\\t\\\(symbol\\n\\t\\t\\\(lib_id", "providers/kicad_swap.py"),
    ("the ratings that decide each kind of part", r"['\"]mosfet['\"]\s*:\s*\{|vgs_max \(V\)", "contracts/kicad.py"),
    ("the kinds of pin", r"['\"]supply['\"],\s*['\"]ground['\"],\s*['\"]io_supply['\"]|supply, ground, io_supply",
     "contracts/kicad.py"),
    ("the scripts that swap parts", r"^def (schematic_script|board_script)\w*\(", "providers/kicad_swap.py"),
    ("the part_facts fields that save facts", r"['\"]pins['\"],\s*['\"]notes['\"],\s*['\"]aliases['\"]",
     "contracts/kicad.py"),
)


class OneSource(unittest.TestCase):
    def test_each_fact_has_one_home(self):
        for what, pattern, home in FACTS:
            with self.subTest(what):
                found = []
                for path in FILES:
                    if path == SOURCE / home or path.name in IN_KICAD:
                        continue
                    for number, line in enumerate(path.read_text().splitlines(), 1):
                        if re.search(pattern, line):
                            found.append("%s:%d %s" % (path.name, number, line.strip()[:90]))
                self.assertEqual(found, [], "%s is kept in %s only; use it from there" % (what, home))

    def test_each_home_still_holds_its_fact(self):
        """A pattern that matches nothing anywhere proves nothing: each must match in its home."""
        for what, pattern, home in FACTS:
            with self.subTest(what):
                text = (SOURCE / home).read_text()
                self.assertTrue(any(re.search(pattern, line) for line in text.splitlines()),
                                "%s: its home %s no longer matches the check" % (what, home))

    def test_a_second_copy_is_caught(self):
        """The check itself: a size list written again elsewhere fails it."""
        pattern = FACTS[0][1]
        self.assertTrue(re.search(pattern, "size = re.search(r'\\b(0402|0603|0805)\\b', package)"))
        self.assertTrue(re.search(pattern, "METRIC = {'0402': '1005', '0603': '1608'}"))


if __name__ == "__main__":
    unittest.main()
