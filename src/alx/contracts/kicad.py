"""Trusted scope for a delegated presentation edit, outside model arguments."""

from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PresentationEditScope:
    work_copy_id: str
    work_copy_revision: str


presentation_edit_scope: ContextVar[PresentationEditScope | None] = ContextVar(
    "presentation_edit_scope", default=None,
)


# The part_facts fields that save facts; a call with none of them only looks facts up. The pin and
# note fields save the datasheet's facts; category and specs only its ratings (D-086). Read by the
# kicad provider and by the board agent's cache of lookups (PR #259 review: the agent kept its own
# copy without category and specs, so a ratings save left the old lookup cached).
FACT_FIELDS = ("pins", "notes", "aliases", "description", "index", "fits")
SAVE_FIELDS = FACT_FIELDS + ("category", "specs")


# What a pin is, chosen from the datasheet. A supply for the logic level (VIO) is not the
# chip's supply, and an analog output (SPLIT) is neither.
KINDS = ('supply', 'ground', 'io_supply', 'input', 'output', 'bidirectional', 'open_drain', 'analog',
         'rf', 'clock', 'enable', 'reference', 'no_connect', 'exposed_pad', 'mechanical', 'other')
DIRECTIONS = ('higher', 'lower', 'match')
# The ratings that decide each kind of part: name -> (unit, which way is better). Other parts
# (ICs, connectors, LEDs) take the ratings she names, each with its unit and direction.
SPECS = {
    'mosfet': {'polarity': ('', 'match'), 'channels': ('', 'match'), 'vds': ('V', 'higher'),
               'vgs_max': ('V', 'higher'), 'vth_max': ('V', 'lower'), 'rds_on': ('mOhm', 'lower'),
               'id': ('A', 'higher'), 'qg': ('nC', 'lower'), 'height': ('mm', 'lower')},
    'diode': {'vr': ('V', 'higher'), 'if': ('A', 'higher'), 'vf': ('V', 'lower'), 'ir': ('uA', 'lower'),
              'height': ('mm', 'lower')},
    'crystal': {'frequency': ('MHz', 'match'), 'load_capacitance': ('pF', 'match'),
                'tolerance': ('ppm', 'lower'), 'stability': ('ppm', 'lower'), 'esr': ('Ohm', 'lower')},
    'inductor': {'inductance': ('uH', 'match'), 'tolerance': ('%', 'lower'), 'isat': ('A', 'higher'),
                 'irated': ('A', 'higher'), 'dcr': ('mOhm', 'lower'), 'height': ('mm', 'lower')},
    'resistor': {'resistance': ('Ohm', 'match'), 'tolerance': ('%', 'lower'), 'power': ('W', 'higher'),
                 'tcr': ('ppm', 'lower')},
    'capacitor': {'capacitance': ('uF', 'match'), 'dielectric': ('', 'match'), 'voltage': ('V', 'higher'),
                  'tolerance': ('%', 'lower')},
    'thermistor': {'resistance': ('Ohm', 'match'), 'b_value': ('K', 'match'), 'tolerance': ('%', 'lower')},
}
CATEGORIES = tuple(SPECS) + ('ic', 'connector', 'led', 'switch', 'antenna', 'other')
