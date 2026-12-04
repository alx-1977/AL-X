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


# What to do next after each kind of KiCad refusal, when the refusal itself gives no detail
# (P0026 rerun, 4 Dec 2026: refusals with no detail were tried again and again, or ended a step;
# Friedl: every way blocked must say the way forward).
NEXT_STEPS = {
    'arguments_unusable': 'an argument is missing or wrong: read the action\'s description and call again with what it asks for',
    'path_denied': 'that place is not readable or writable here: name the project by its number (P0009) or the work copy by its work_copy_id; files in his folders are read with read_reference',
    'unsupported_project': 'KiCad could not read the design, or a change left it unreadable (often an unbalanced bracket or a missing sheet file): check the change, or inspect the copy to see what is there',
    'invalid_report': 'the tool built a result it could not return: report it as a tool fault, do not retry the same call',
    'cli_failed': 'KiCad\'s command line stopped: stderr says why; fix that and call again once',
    'cli_timeout': 'KiCad took too long: ask for less at a time (fewer sheets, refs or layers)',
    'render_failed': 'the drawing could not be made: ask for a smaller area or another sheet',
    'footprint_ambiguous': 'more than one footprint matches: give the exact LIBRARY:NAME',
    'board_open': 'his board is open in KiCad: ask him to close it, then call again',
    'original_changed': 'his original changed while the copy was made: make a new copy',
    'work_copy_changed': 'the copy changed since the revision given: use the latest work_copy_revision and call again',
    'work_copy_tainted': 'a change on this copy stopped half-way: make a new copy (start again from his original)',
    'work_copy_busy': 'another call is changing this copy: wait for it, then call again',
    'script_failed': 'the script stopped: stderr ends with the line and the reason; fix that line and call again once',
    'export_would_overwrite': 'the output file already exists: choose another name or folder',
    'rename_ambiguous': 'the new name matches more than one: give it exactly',
    'unsupported_file': 'this file type is not read here: PDFs, pictures, text and CSV files, KiCad files and Altium project files are; for a spreadsheet ask him for a CSV, for a datasheet use fetch_datasheet',
    'project_too_large': 'too large to read whole: read part of it (match, entry or offset), or the one file you need',
    'evidence_full': 'the copy holds too much change evidence: make a new copy from his original',
    'verification_failed': 'a file did not match after writing, so nothing was kept: call again once; if it repeats, report it as a tool fault',
    'unavailable': 'a tool or service did not answer: call again once later; if it repeats, carry on with other work and report it',
    'engine_unavailable': 'KiCad\'s Python is not available: report it as a tool fault',
    'engine_timeout': 'KiCad\'s Python took too long: ask for less at a time',
    'engine_failed': 'KiCad\'s Python stopped: stderr says why',
    'step_not_approved': 'the earlier step needs his yes first: report the step for his approval',
    'schematic_board_differ': 'the schematic and board connect pins differently: unmet lists them; fix those, then check again',
    'board_not_clean': 'the board has errors the step cannot pass: the result lists them; fix those first',
    'change_unmet': 'the change was put back because connections changed that were not asked for: unmet lists each one; keep those pins joined (move wire ends with the symbol) and try once more',
    'library_parts_required': 'a part is not a FireFli library part: take it in with take_import_parts, add_part or add_passive, then swap_part',
    'change_order_required': 'the change order is needed first: call change_order',
    'library_part_incomplete': 'a library part lacks data: the result lists what; add it to the part',
    'import_needs_friedl': 'only the KiCad window can join these pages: tell him what detail says',
    'library_first': 'every part must be on the FireFli library first: take the rest with take_import_parts all_parts true, then swap_part',
    'board_unavailable': 'the board file could not be opened: check the path, or make a new copy',
    'section_failed': 'that part of the document could not be read: try another section',
    'section_too_large': 'that section is too large: ask for a smaller one',
    'document_unavailable': 'the document could not be fetched: try another source for it',
    'page_failed': 'that page could not be read: try the next one',
}


# Packages whose land pattern is the same from every maker: a footprint on one of these is not
# compared with the datasheet again once made (Friedl, 4 Dec 2026: "passives and other common
# packages do not need rechecking"). Chip sizes are the FireFli passives' own sizes.
COMMON_PACKAGES = (r'SOT-?23(-?\d)?', r'SOT-?223', r'SOT-?323', r'SOT-?363', r'SOT-?523', r'SOT-?89',
                   r'SOD-?123F?L?', r'SOD-?323F?', r'SOD-?523', r'SOD-?923', r'SMAF?', r'SMBF?', r'SMC',
                   r'DO-?214A[ABC]', r'DO-?219', r'MINIMELF', r'MELF', r'SOIC-?\d+', r'SO-?\d+', r'TSSOP-?\d+',
                   r'MSOP-?\d+', r'SSOP-?\d+', r'TO-?252', r'TO-?263', r'D2?PAK', r'TO-?220', r'TO-?92')
