"""An antenna's feed as placed: one straight, short line to its source (29 Nov).

On 29 Nov AL/X placed the PA.760.A with a clearance wider than its datasheet asks,
which pushed the antenna 3.5 mm sideways of the RF switch pin it is fed from; the
feed then jogged at the series capacitor and the shunt capacitor sat off the line,
and she showed it to Friedl as done. Nothing measured the feed, so nothing stopped it.

The chain is followed from the antenna's one connected signal pad: through each
two-pad part whose other pad is not ground (a series part) to the first pad of
anything else (the source: a chip, a connector). A two-pad part to ground on the
way is a shunt. Two findings, mechanical only:

- the line turns: pad to pad, the chain changes direction by more than BEND_DEGREES;
- a shunt sits off the line: its signal pad is more than SHUNT_OFF_MM from it.

Where the chain cannot be followed one way only (two series parts on one net, no
source), nothing is said: no finding is a guess.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from alx.providers.kicad_library_parts import is_power_ref

BEND_DEGREES = 20.0
SHUNT_OFF_MM = 1.5
# Pads closer than this are one point (the two pads of an 0201 are 0.5 mm apart).
SAME_POINT_MM = 0.3
ANTENNA = re.compile(r'^(AE|ANT)\d')
# A connector is a source even with two pads, signal and ground (review of #257).
CONNECTOR = re.compile(r'^(J|CN|X)\d')
MAX_PARTS = 8


def _ground(net: str) -> bool:
    return 'GND' in net.rsplit('/', 1)[-1].upper()


def _off_line(point, line) -> float:
    """How far a point is from a polyline."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        dx, dy = bx - ax, by - ay
        length = dx * dx + dy * dy
        t = 0.0 if not length else max(0.0, min(1.0, ((point[0] - ax) * dx + (point[1] - ay) * dy) / length))
        best = min(best, math.dist(point, (ax + t * dx, ay + t * dy)))
    return best


def rf_feed_findings(board_text: str) -> list[dict]:
    """Every antenna feed on the board that turns or has a shunt off its line."""
    from alx.providers.kicad_index import board_index
    shapes = defaultdict(list)
    for o in board_index(board_text)['objects']:
        if o['kind'] == 'pad' and o['ref'] and not is_power_ref(o['ref']) and o.get('at'):
            shapes[(o['ref'], o['pad'], o['net'])].append(o)
    # A pad drawn as several shapes (one number, one net) is one pad, at their middle
    # (review of #257: a split feed pad read as two feeds and the antenna went unchecked).
    pads = [dict(group[0], at=[sum(s['at'][0] for s in group) / len(group),
                               sum(s['at'][1] for s in group) / len(group)])
            for group in shapes.values()]
    by_ref, by_net = defaultdict(list), defaultdict(list)
    for pad in pads:
        by_ref[pad['ref']].append(pad)
        if pad['net']:
            by_net[pad['net']].append(pad)
    findings = []
    for antenna in sorted(ref for ref in by_ref if ANTENNA.match(ref)):
        feeds = [p for p in by_ref[antenna] if p['net'] and not _ground(p['net'])
                 and any(q['ref'] != antenna for q in by_net[p['net']])]
        if len(feeds) != 1:
            continue
        chain, shunts, seen, net, source = [feeds[0]], [], {antenna}, feeds[0]['net'], None
        for _ in range(MAX_PARTS):
            series, ends = [], []
            for pad in by_net[net]:
                if pad['ref'] in seen:
                    continue
                seen.add(pad['ref'])
                own = by_ref[pad['ref']]
                if len(own) == 2 and not CONNECTOR.match(pad['ref']):
                    other = own[1] if own[0] is pad else own[0]
                    if _ground(other['net']):
                        shunts.append(pad)
                    elif other['net']:
                        series.append((pad, other))
                else:
                    ends.append(pad)
            if len(series) == 1 and not ends:
                chain += list(series[0])
                net = series[0][1]['net']
                continue
            if len(ends) == 1 and not series:
                source = ends[0]
                chain.append(source)
            break
        if source is None:
            continue
        points, names = [], []
        for pad in chain:
            if points and math.dist(points[-1], pad['at']) < SAME_POINT_MM:
                continue
            points.append(tuple(pad['at']))
            names.append(pad['pad'])
        where = '%s at (%.2f, %.2f) to %s at (%.2f, %.2f)' % (
            feeds[0]['pad'], *feeds[0]['at'], source['pad'], *source['at'])
        for index in range(1, len(points) - 1):
            a, b, c = points[index - 1], points[index], points[index + 1]
            turn = abs(math.degrees(math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])))
            turn = min(turn, 360 - turn)
            if turn > BEND_DEGREES:
                findings.append({'rule': 'rf_feed_straight', 'key': '%s:turn:%s' % (antenna, names[index]),
                                 'text': '%s feed turns %.0f° at %s (%s): an RF feed runs in one straight line '
                                         'from its source to the antenna' % (antenna, turn, names[index], where)})
        for shunt in shunts:
            off = _off_line(shunt['at'], points) if len(points) > 1 else 0.0
            if off > SHUNT_OFF_MM:
                findings.append({'rule': 'rf_feed_straight', 'key': '%s:shunt:%s' % (antenna, shunt['ref']),
                                 'text': '%s sits %.1f mm off the %s feed line (%s): a shunt part sits on the '
                                         'line it shunts' % (shunt['pad'], off, antenna, where)})
    return findings


__all__ = ['rf_feed_findings']
