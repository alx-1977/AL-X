"""The kicad capability's one input schema takes what each action's own contract takes (1 Dec 2026).

add_part's pins (with type and side) were checked against part_facts' stricter pins, because
the merged schema let the last definition of a name win; every add_part was refused and the
connector part was built by hand in fourteen edits.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from alx.contracts import ValueKind  # noqa: E402
from alx.tools.kicad import CONTRACTS, DEFINITION  # noqa: E402


class MergedSchema(unittest.TestCase):
    def test_a_field_two_actions_define_differently_is_left_to_its_action(self) -> None:
        merged = DEFINITION.input_schema.properties
        for definition in CONTRACTS.values():
            for name, schema in definition.input_schema.properties.items():
                self.assertIn(merged[name], (schema, merged[name]))
                if merged[name] != schema:
                    self.assertEqual(merged[name].kind, ValueKind.ANY, name)

    def test_add_part_pins_and_a_check_layout_footprint_get_through(self) -> None:
        schema = DEFINITION.input_schema
        self.assertTrue(schema.accepts({"action": "add_part", "pins": [
            {"number": "1", "name": "A", "type": "passive", "side": "left"}]}))
        self.assertTrue(schema.accepts({"action": "check_layout", "footprint": "FireFli_Connectors/687124182122"}))
        self.assertTrue(schema.accepts({"action": "part_facts", "pins": [{"number": "1", "name": "A"}]}))


if __name__ == "__main__":
    unittest.main()
