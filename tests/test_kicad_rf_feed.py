"""The antenna feed as placed: one straight line from its source (29 Nov, P0009 PA.760.A)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from alx.providers.kicad_rf_feed import rf_feed_findings  # noqa: E402


def part(ref, x, y, pads, rotation=0):
    body = ''.join('(pad "%s" smd rect (at %s %s) (size 0.5 0.5) (layers "F.Cu") (net "%s"))'
                   % (number, dx, dy, net) for number, dx, dy, net in pads)
    return ('(footprint "Lib:%s" (layer "F.Cu") (at %s %s %s) (property "Reference" "%s" (at 0 0 0)) %s)'
            % (ref, x, y, rotation, ref, body))


def two(ref, x, y, net1, net2, vertical=True):
    """A 0402 with pad 1 above (or left of) pad 2."""
    if vertical:
        return part(ref, x, y, [('1', 0, -0.5, net1), ('2', 0, 0.5, net2)])
    return part(ref, x, y, [('1', -0.5, 0, net1), ('2', 0.5, 0, net2)])


def board(antenna_x, c1_x, c97=(142.55, 137.3), l1_x=142.95):
    """U9 pin 3 at x 142.05 feeds C1 (series) to the antenna feed; C97 and L1 are shunts."""
    switch = part('U9', 142.05, 133.6, [('3', 0, 1.8, 'RFC'), ('4', 0.65, 1.8, 'GND'), ('5', 1.5, 1, 'GND')])
    antenna = part('AE1', antenna_x, 146.65, [('1', 0, -2.25, 'FEED'), ('2', 2.15, -2.25, 'GND'),
                                              ('3', 19.5, 0, 'NC3'), ('4', -19.5, 0, 'NC4')])
    parts = [switch, antenna, two('C1', c1_x, 138.65, 'RFC', 'FEED'),
             two('C97', c97[0], c97[1], 'RFC', 'GND', vertical=False),
             part('L1', l1_x, 140.5, [('1', 0.45, 0, 'GND'), ('2', -0.45, 0, 'FEED')])]
    return '(kicad_pcb (version 20241229) %s)' % ' '.join(parts)


class RfFeedTests(unittest.TestCase):
    def test_a_feed_in_one_straight_line_passes(self):
        # As AL/X redid it: antenna feed, C1 and C97 under U9 pin 3, L1 beside the line.
        self.assertEqual(rf_feed_findings(board(antenna_x=142.05, c1_x=142.05, c97=(142.55, 137.3),
                                                l1_x=142.95)), [])

    def test_the_jogged_feed_he_was_shown_is_found(self):
        # 29 Nov as shown to him: antenna 3.5 mm left of U9 pin 3, C1 in line with the antenna,
        # C97 off to the right of U9.
        found = rf_feed_findings(board(antenna_x=138.57, c1_x=138.57, c97=(143.5, 136.9), l1_x=139.47))
        texts = ' | '.join(f['text'] for f in found)
        self.assertIn('AE1 feed turns 52° at C1.1', texts)
        self.assertIn('C97.1 sits 1.8 mm off the AE1 feed line', texts)
        self.assertEqual({f['rule'] for f in found}, {'rf_feed_straight'})

    def test_a_diagonal_feed_turns_where_it_meets_the_series_part(self):
        # The antenna sideways of the switch, C1 left under U9: the line turns at C1.
        found = rf_feed_findings(board(antenna_x=138.57, c1_x=142.05, l1_x=139.47))
        self.assertTrue(any(f['key'] == 'AE1:turn:C1.2' for f in found), found)

    def test_a_feed_pad_drawn_as_two_shapes_is_one_pad(self):
        # Review of #257: a split feed pad read as two feeds and the antenna went unchecked.
        text = board(antenna_x=138.57, c1_x=138.57, c97=(143.5, 136.9), l1_x=139.47).replace(
            "(pad \"1\" smd rect (at 0 -2.25) (size 0.5 0.5) (layers \"F.Cu\") (net \"FEED\"))",
            "(pad \"1\" smd rect (at -0.2 -2.25) (size 0.5 0.5) (layers \"F.Cu\") (net \"FEED\"))"
            "(pad \"1\" smd rect (at 0.2 -2.25) (size 0.5 0.5) (layers \"F.Cu\") (net \"FEED\"))")
        self.assertIn('(at 0.2 -2.25)', text)
        found = rf_feed_findings(text)
        self.assertTrue(any(f['key'] == 'AE1:turn:C1.1' for f in found), found)

    def test_a_two_pad_connector_is_the_source(self):
        # Review of #257: a coax connector (signal and ground) read as a shunt, and nothing was said.
        connector = part('J1', 142.05, 133.6, [('1', 0, 1.8, 'RFC'), ('2', 1.5, 1, 'GND')])
        text = board(antenna_x=138.57, c1_x=138.57).replace(
            part('U9', 142.05, 133.6, [('3', 0, 1.8, 'RFC'), ('4', 0.65, 1.8, 'GND'), ('5', 1.5, 1, 'GND')]),
            connector)
        self.assertIn('"J1"', text)
        found = rf_feed_findings(text)
        self.assertTrue(any(f['key'] == 'AE1:turn:C1.1' and 'J1.1' in f['text'] for f in found), found)

    def test_a_chain_that_cannot_be_followed_one_way_says_nothing(self):
        # Two series parts on the feed net: which way the feed goes is not known.
        text = board(antenna_x=138.57, c1_x=138.57).replace(
            '(kicad_pcb (version 20241229) ', '(kicad_pcb (version 20241229) %s ' % two('C9', 150, 140, 'FEED', 'OTHER'))
        self.assertEqual(rf_feed_findings(text), [])


if __name__ == '__main__':
    unittest.main()
