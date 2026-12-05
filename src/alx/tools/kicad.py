"""One KiCad capability with an action per job (D-074); structured evidence returns to Core."""
from dataclasses import replace
from enum import Enum

from collections.abc import Mapping

from alx.contracts.kicad import CATEGORIES as PART_CATEGORIES, KINDS as PIN_KINDS, NEXT_STEPS, SPECS as RATING_SPECS
from alx.contracts import (
    CapabilityDefinition, CapabilityResult, CapabilityResultState,
    SideEffect, StructuredSchema, ValueKind,
)

S = StructuredSchema(ValueKind.STRING)
I = StructuredSchema(ValueKind.INTEGER)
B = StructuredSchema(ValueKind.BOOLEAN)
N = StructuredSchema(ValueKind.NUMBER)


def obj(properties, required=None):
    return StructuredSchema(ValueKind.OBJECT, properties,
                            tuple(properties) if required is None else required, extra_properties=False)


def array(item):
    return StructuredSchema(ValueKind.ARRAY, items=item)


TOTALS = obj({'error': I, 'warning': I, 'ignore': I, 'total': I})
RULE_CITATIONS = array(obj({'name': S, 'count': I}))
RECOVERY = obj({'backed_up': array(S), 'written': array(S), 'rollback_status': S,
                'restorations': array(obj({'original': S, 'backup': S, 'restored': B, 'error': S})),
                'remaining_changed': array(S), 'cleanup_errors': array(S),
                'error': obj({'code': S, 'type': S})})
ITEM = obj({'description': S, 'designator': S, 'pad_number': S, 'uuid': S,
            'position': obj({'x': N, 'y': N}, ())})
GROUP = obj({'check_type': S, 'count': I, 'noise': B, 'omitted_findings': I, 'findings': array(
    obj({'severity': S, 'description': S, 'items': array(ITEM)}))})
FAILURES = ('arguments_unusable', 'path_denied', 'unsupported_project', 'invalid_report',
            'cli_failed', 'cli_timeout', 'render_failed', 'footprint_ambiguous', 'board_open',
            'original_changed', 'work_copy_changed', 'work_copy_tainted', 'work_copy_busy',
            'script_failed', 'export_would_overwrite', 'rename_ambiguous', 'unsupported_file',
            'project_too_large', 'evidence_full', 'verification_failed', 'unavailable')
FAILURES += ('engine_unavailable', 'engine_timeout', 'engine_failed', 'step_not_approved',
             'schematic_board_differ', 'board_not_clean', 'change_unmet', 'library_parts_required',
             'change_order_required', 'library_part_incomplete', 'import_needs_friedl', 'library_first')

MAP = StructuredSchema(ValueKind.OBJECT)
SECTION = obj({'before': S, 'after': S, 'changed': B, 'truncated': B})
BOARD_ITEM = obj({'id': S, 'kind': S, 'layers': array(S)})
ERC = obj({'checked': B, 'reason': S, 'totals': TOTALS, 'top_level_sheets': I, 'only_new': B, 'new': TOTALS,
          'groups': array(obj({
    'check_type': S, 'count': I, 'severity': S, 'omitted_findings': I, 'findings': array(obj({
        'severity': S, 'sheet': S, 'description': S, 'items': array(obj({
            'description': S, 'designator': S, 'position': obj({'x': N, 'y': N}, ())}))}))}))},
    ('checked', 'reason', 'totals', 'top_level_sheets', 'groups'))

LAYOUT_RULES = obj({'findings': array(StructuredSchema(ValueKind.OBJECT)), 'omitted': I,
                    'not_checked': S}, ('findings', 'omitted'))
# Every DRC error with a close-up ready for show_on_screen (26 Nov: reported to him, never shown).
ERRORS = obj({'count': I, 'shown': array(MAP)}, ('count', 'shown'))
CHANGE_REPORT = obj({'files_changed': array(S), 'files_truncated': B,
    'file_diffs': array(obj({'name': S, 'diff': S, 'truncated': B})), 'diffs_truncated': B, 'board': obj({
    'layers': SECTION, 'setup': SECTION, 'stackup': SECTION,
    'items_added': array(BOARD_ITEM), 'items_removed': array(BOARD_ITEM),
    'layer_moves': array(obj({'id': S, 'kind': S, 'before': array(S), 'after': array(S)})),
    'added_count': I, 'removed_count': I, 'moved_count': I, 'truncated': B,
    'per_layer_before': MAP, 'per_layer_after': MAP}), 'full_diff_path': S, 'before_copy_path': S,
    'after_copy_path': S, 'layout_rules': LAYOUT_RULES, 'erc': ERC, 'compared_to_original': MAP,
    'gate': MAP, 'drawings': array(MAP), 'symbol_changes': array(MAP), 'symbol_changes_omitted': I, 'unmet': array(S), 'reverted_edits': I, 'errors_to_show': ERRORS,
    'set': array(MAP), 'label_exceptions': array(obj({'label_net': S, 'reason': S})),
    'orientation_exceptions': array(obj({'orientation': S, 'reason': S}))},
    ('files_changed', 'files_truncated', 'file_diffs', 'diffs_truncated', 'board'))
COMPARISON = obj({'files': array(obj({'name': S, 'status': S, 'differing_lines': I,
                                    'line_count_truncated': B})), 'truncated': B})
REFERENCE = obj({'kind': S, 'path': S, 'text': S, 'truncated': B, 'entry': S,
    'media_type': S, 'width': I, 'height': I, 'page_count': I, 'next_offset': I,
    'pages': array(obj({'page': I, 'text': S, 'truncated': B})),
    'documents': array(S), 'streams': array(S), 'board_records_decoded': B,
    'entries': array(obj({'name': S, 'kind': S, 'bytes': I}, ('name',))),
    'facts_held': MAP, 'hint': S, 'total': I}, ('kind',))

ENDPOINT = obj({'reference': S, 'pad': S, 'x_mm': N, 'y_mm': N, 'layer': S}, ())
PORT = obj({'id': S, 'start': ENDPOINT, 'end': ENDPOINT})
MEASUREMENT = obj({'id': S, 'kind': S, 'positive': S, 'negative': S, 'source': S}, ('id', 'kind'))
ANALYSIS = obj({'kind': S, 'start_hz': N, 'stop_hz': N, 'points': I, 'scale': S,
                'step_seconds': N, 'stop_seconds': N}, ('kind',))
TARGET = obj({'measurement_id': S, 'quantity': S, 'at': N, 'minimum': N,
              'maximum': N, 'error_scale': N})
TUNING = obj({'components': array(obj({'reference': S, 'values': array(N),
                                      'tolerance_fraction': N, 'tied_references': array(S)},
                                     ('reference', 'values', 'tolerance_fraction'))),
              'targets': array(TARGET), 'tie_margin': N})

# What a check of a copy returns; library: the parts not on FireFli library parts (D-085).
_CHECKED_FIELDS = {'work_copy_id': S, 'work_copy_revision': S,
                   'custom_rule_citations': RULE_CITATIONS, 'work_copy_tainted': B, 'baseline_eligible': B,
                   'totals': TOTALS, 'violations': array(GROUP), 'unconnected_items': array(GROUP),
                   'schematic_parity': array(GROUP), 'erc': ERC, 'layout_rules': LAYOUT_RULES,
                   'compared_to_original': MAP, 'errors_to_show': ERRORS}
CHECKED = obj({**_CHECKED_FIELDS, 'library': MAP, 'fitted_not_as_drawn': MAP}, tuple(_CHECKED_FIELDS))
_ACTION_DEFINITIONS = (
    CapabilityDefinition('check_kicad_board',
        'Run all-severity KiCad DRC with zone refill on a new isolated project copy. '
        'project_dir is his project\'s folder or just its number (P0009): the folder holding its one '
        'board is found. Requires exactly one top-level board. Returns grouped facts, configured noise flags '
        'and revision for exact write approval. custom_rule_citations counts rule names '
        'cited in violations, not all loaded rules; does not interpret findings. A review of his '
        'board ends in corrections on a copy shown as Current and Amended, not in questions to '
        'him (Friedl, 2026-11-12). erc is '
        "KiCad's electrical rules check of the schematic, errors and warnings; Friedl wants "
        'both clean, like the DRC. When erc.top_level_sheets is more than 1 (an Altium import), '
        "KiCad's board-against-schematic check (schematic_parity) reads only the first sheet: "
        'run make_hierarchical on the copy first, and write it back with his approval. '
        'work_copy_id instead of project_dir checks one of your copies again as it is now; '
        'compared_to_original says what is new against his original. errors_to_show lists every '
        'DRC error (count) with a close-up view of the spot, its nets in red: KiCad shows him none '
        'until its own checker runs, so when you tell him of an error, show it (show_on_screen with '
        'that view); an edit report carries the same.',
        obj({'project_dir': S, 'work_copy_id': S}, ()), CHECKED,
        SideEffect.NONE, FAILURES),
    CapabilityDefinition('edit_kicad_work_copy',
        'Run one bounded Python script on the work copy. Declare intent as a list of postconditions. '
        'Use [] for unchanged connectivity and parts. Each item has op, and optional side '
        '(schematic by default or board). wire {from,to} joins REF.PINs, disconnect {pin} detaches '
        'a pin from its previous net, label {pin, net} sets the exact KiCad net (including sheet path). '
        'add/swap {ref, part} names the new library ID, remove {ref} removes a part. For board set '
        'use {op:"set",side:"board",kind,ids,to} with IDs and work_copy_revision from select. '
        'set_properties(b, ids, values) edits those objects. The gate verifies every postcondition, '
        'unexpected pin and part changes, new FireFli style violations and new ERC/DRC errors. '
        'Failures restore the revision and name what failed. Warnings are reported. '
        'revert_to alone (an earlier revision or start) restores a kept edit. '
        'Schematic helpers (areas [x0,y0,x1,y1] mm):\n'
        'new_sheet(name,file,at=None) -> saved Sheet.\n'
        'arrange_root(order,size=None,gap=25.4) saves a centred root row; name every root sheet in signal order.\n'
        'move_region(source,destination,area) -> {references,items,crossings}.\n'
        'split_sheet(source_file,region,new_name,new_file,keep="remaining") -> {references,items,crossings}; '
        'keep="moved" retains the region on the source instance and transfers the rest.\n'
        'move_section(source_file,region,new_name,new_file) -> {references,items,joined,left}: a section to a page '
        'of its own (A3 when it fits), wires cut at the edge rejoined by global labels; declare '
        '{"nets_renamed":"<new_name>","reason":"..."} so net names may change while every connection is checked.\n'
        'copy_layout(file,ref_map,area,offset,target_area=None) -> {references,items}.\n'
        'restore_parts(refs) puts parts back as an earlier version drew them, with their wiring, labels '
        'and power symbols, in one call: name that version in earlier (a backups or .history folder, or '
        'a KiCad backup zip); never read old sheet files to redraw a part -> {sheet: {parts,items}}.\n'
        'block_grid(sheet,name,origin,columns,rows,col_pitch=12.7,row_pitch=7.62) -> named slots.\n'
        'place_in_slot(sheet,ref,block,column,row,rotation=0) -> (x,y); '
        'mirror_block(sheet,source_block,target_block,ref_map,axis="y") -> anchors by ref.\n'
        'route(sheet,pin_a,pin_b) -> orthogonal wire points or [] if already wired.\n'
        'info_table(sheet,origin,columns_mm,rows) -> table bounds.\n'
        'place_design_block(sheet,library_block,at,ref_map=None) -> {references,items,missing_nets}.\n'
        'Use {"label_net":"<name>","reason":"..."} in intent for a justified label join inside one block, '
        'or {"orientation":"<ref>","reason":"..."} for a deliberate orientation exception. '
        'These declarations appear in the edit report.\n'
        'sheet(name) -> Sheet; sheets() -> list of filenames.\n'
        's.place_power(net,at) -> reference (at is the pin position); supply its library ID in symbols if needed. '
        's.upright(ref) -> {changed,rewire}; when rewiring is needed the helper reports the pins and leaves the drawing intact.\n'
        'Sheet.symbols() -> list of symbol dicts; Sheet.symbol(ref) -> one dict with pins {number:(x,y)}.\n'
        'Sheet.wires() -> list of point lists; Sheet.labels() -> list of {name,kind,at}.\n'
        'print(help(name)) gives the full docstring (e.g. "split_sheet" or "Sheet.symbols"). '
        'Additional board helpers include '
        'remove_parts, place_part, route_connection, to_plane, add_keepout, remove_keepouts, '
        'rf_width(b, impedance=50, on, gap) (an RF width from the board\'s stack-up, grounded coplanar '
        'with gap to the pour, else microstrip; line_impedance(b, width, on, gap) the other way), '
        'round_bends(b, net, radius) (every corner of a net\'s tracks a tangent arc, nothing else '
        'changed), route_connection(..., impedance=50, gap=) for an RF line: route with these, never '
        'by hand-built tracks and arcs, '
        'remove_tracks, remove_dangling_tracks, remove_copper_shapes, add_teardrops, set_title_block, '
        'sync_from_schematic(b,place) (supply needed footprints). '
        'argv[1] is the board. Edit directly: there are no trial runs. An edit his order or the '
        'checks refuse is undone and says why; revert_to undoes a kept one in one call. Never raise '
        'an error to undo. A script cannot start programs: check a copy with check '
        'work_copy_id. Kernel confines writes to its project folder, including '
        'child processes. May edit board, project and rules freely. Returns a bounded plain '
        'change report, structural board diff and DRC totals before/after. Failed edits '
        'restore the copy; uncertain restoration taints it durably. symbol_changes lists each '
        'placed symbol the edit changed, with every differing field old and new, so the full '
        'diff is rarely needed (symbol_changes_omitted counts any beyond the first 60; read the '
        'full diff then). When diffs_truncated, '
        'full_diff_path holds the complete diff and before_copy_path/after_copy_path copies '
        'from before and after the edit; later edits keep them. Read them with '
        'kicad read_reference, continuing long text with offset. evidence_full when retained '
        'evidence would exceed its own limit; the edit is then undone. Review the report before '
        'requesting write-back approval; a new revision invalidates previous approval. '
        'Tested helpers come before your script, in millimetres and degrees, layers as '
        "'F', 'B', 'In1': b = load(); describe(b, ref) gives position, rotation and every pad; "
        'part, move_part(b, ref, x, y), rotate_part(b, ref, deg), pad(b, ref, n), '
        'set_pad(b, ref, n, size=(w, h), at=(x, y)), fields(b, ref), set_field(b, ref, name, value), '
        'tracks(b, net), track_ends(t), '
        'add_track(b, net, [(x, y), ...], width, on), vias(b, net), add_via(b, net, (x, y)), '
        'remove(b, item), zones(b, net, keepout), zone_corners(z), set_zone_corners(z, corners), '
        "a part's drawings by id: graphics(b, ref, on='F.Silk'), set_graphic(b, ref, id, start, "
        "end), remove_graphic(b, ref, id), add_line(b, ref, on, start, end, width); copper "
        'drawn as a shape: copper_shapes(b, net), set_copper_corners(b, id, corners), '
        'remove_copper(b, id), '
        'add_copper(b, net, on, corners), add_taper(b, net, on, narrow, narrow_width, wide, '
        "wide_width); add_track(..., radius=1.0) makes every bend a tangent arc (RF traces, "
        "Friedl 14 Nov); track_length(b, net) in mm, to match P and N; teardrops(b, area) lists "
        "teardrop areas, which a moved part leaves behind as stray copper (remove them); "
        "replace_part(b, ref, 'LIBRARY/NAME', pin_nets={pad: net}) swaps a part for a library "
        "footprint in its place, keeping reference, fields, side and schematic link, after "
        "naming it in footprints so the tool copies it in; refresh_models(b, 'LIBRARY/NAME') gives every "
        "placed copy of that footprint the library's 3D model (after set_model), nothing else changes; "
        "match_designators(b, refs=None) gives designators the board's usual font and size (add_part and "
        "replace_part do it for their part); "
        "footprints and symbols are found in his "
        "library tables, in KiCad's own libraries (power:GND, Device:R) and, for symbols, among those "
        "the project already uses (inspect_schematic lists them) (pads with no net come back as "
        "unconnected); add_part(b, ref, 'LIBRARY/NAME', (x, y), rotation, side, value, pin_nets) "
        "places a part the approved schematic added, or every part of a new board (a net the "
        "board lacks is made); the schematic, which KiCad cannot edit from Python, through "
        "s = sheet('NAME.kicad_sch') (sheets() lists them): s.symbols(), s.symbol(ref) with its "
        "pins {number: (x, y)}, s.wires(), s.labels(); s.swap_symbol(ref, 'LIBRARY:NAME', "
        "value=, footprint=, at=, rotation=) after naming it in symbols (returns old pin points "
        "no new pin lands on), s.remove_symbol(ref) (takes the wiring only it used), "
        "s.tidy(points), s.add_wire(p, q, ...), s.add_label(name, at, angle, kind), "
        "s.add_no_connect(at), s.add_junction(at), s.copy_symbol('#PWR..', at, rotation) for "
        "power and ground, then s.save(); sheet points are in mm on KiCad's 1.27 grid. His way "
        "of drawing is built into s.wire_pin_to(ref, pin, target) (straight out one grid step, "
        "then one turn), s.label_pin(ref, pin, name), s.ground_pin(ref, pin, '#PWR..') and "
        "s.power_pin(...) (on a short wire, GND down, power up), s.pin_direction(ref, pin) and "
        "s.tidy_fields(ref) (reference and value beside the part, the same way every time; "
        "s.tidy_all_fields() for every part of a sheet at once), s.format_import() (an import in "
        "FireFli's format: the client's frame off, FireFli title block and font, values shown; "
        "start_import does it): use "
        "them rather than placing wires, ports and text by hand; "
        "refill(b) and save(b); on a library copy (copy_library): footprints(lib), "
        "footprint(lib, name), save_footprint(lib, fp). Use them rather than guessing pcbnew names; refill "
        "after every change. Never remove items while looping over pcbnew's own lists, never "
        "Remove a part's drawing through the board, never read an outline that is not there: "
        'all crash KiCad. The script may write only inside the work copy. Friedl\'s layout rules: '
        'copper wider than the pad it leaves or meets joins it through a taper (add_taper), '
        'never a step; where the pad is the wider one, no taper; inside an antenna clearance '
        "follow the manufacturer's geometry exactly. Every check and edit report lists "
        'layout_rules findings (steps where copper meets a narrower pad); clear them, or say '
        'why one stands, before showing a board. Board work goes in Friedl\'s order with three stops: '
        'the schematic, shown and approved with approve_step before the board can change; the '
        'placement, approved before copper can be added; then one change_order, whose yes writes it '
        'all back (D-085). An edit that gets ahead is undone with step_not_approved naming the step '
        'he must see. steps gives the schematic as unchanged, approved or needs_approval, the '
        'placement as unchanged, approved, adjusted, needs_approval or waiting, and the routing as '
        'unchanged or changed. '
        'change_report.compared_to_original lists DRC findings his original did not have (new, '
        'new_findings), how many it no longer has (resolved), and schematic/board disagreements '
        'that are new (schematic_vs_board_new) - judge the work by these, not by totals.',
        obj({'work_copy_id': S, 'script': S, 'intent': array(MAP), 'footprints': array(S), 'symbols': array(S),
             'earlier': S, 'revert_to': S, 'work_copy_revision': S}, ('work_copy_id',)),
        obj({'work_copy_id': S, 'work_copy_revision': S, 'stdout': S, 'stderr': S,
             'change_report': CHANGE_REPORT, 'before': TOTALS, 'after': TOTALS, 'steps': MAP,
             'not_library_parts': obj({'parts': array(S), 'detail': S}, ('parts', 'detail'))},
            ('work_copy_id', 'work_copy_revision', 'stdout', 'stderr', 'change_report', 'before', 'after',
             'steps')),
        SideEffect.NONE, FAILURES),
    CapabilityDefinition('export_kicad_manufacturing',
        'Export Gerbers and drill files from an untainted work copy through KiCad CLI. '
        'Gerbers use the board saved plot settings, including layer selection and Protel '
        'extensions. separate_drills (default false) separates plated and non-plated Excellon files. '
        'Gerbers, drill and positions share one origin: the board\'s drill/place origin when it has one, '
        'else absolute. assembly true adds JLC\'s bom.csv (Comment, Designator, Footprint, LCSC Part #) '
        'and positions.csv (Designator, Mid X, Mid Y, Layer, Rotation) beside the zip, from KiCad\'s own '
        'exports, each part turned and shifted by its library footprint\'s JLC Rotation Offset and JLC '
        'Position Offset; the result lists lines without an LCSC number, corrected parts and bottom-side '
        'parts (check those in JLC\'s preview), and each correction used. With assembly, boards (how many '
        'boards the order builds) is required: each BOM line takes, by JLC\'s live stock, the primary part, else '
        'the alternative its FireFli library part lists, else a drop-in in substitutes [{for: primary LCSC, '
        'lcsc, reason}]; leave_out (LCSC numbers or designators) leaves a line unfitted. A line short at every '
        'step is refused: run check_stock first. The schematic never changes for a build; the BOM does, and '
        '<zip stem>_ECO.md and _ECO.csv list every line\'s original part and the part placed. An export with '
        'substitutes needs his yes to the exact call; show him the drop-ins with their pin tables first. '
        'work_copy_revision (required): the revision '
        'the files must be of. '
        'output_dir is relative to manufacturing/kicad-outputs under the nearest ancestor of the '
        'original KiCad project directory (including that directory) whose parent is named Projects '
        'or which contains both manufacturing and hardware directories. If no ancestor matches, '
        'manufacturing/kicad-outputs is created beside the original .kicad_pro. '
        'files_written gives the published paths. Optional renames map generated file '
        'or layer names to exact manufacturer filenames; ambiguous mappings return. Optional '
        'zip_name adds a zip. Publication claims a new output directory and refuses an existing '
        'one. If publication fails partway, recovery lists any files added. '
        'compare_with is a previous zip/folder under home; comparison '
        'by final filename ignores Gerber comments and creation/generator metadata.',
        obj({'work_copy_id': S, 'output_dir': S, 'renames': MAP, 'zip_name': S, 'compare_with': S,
             'separate_drills': B, 'assembly': B, 'work_copy_revision': S, 'boards': I,
             'substitutes': array(MAP), 'leave_out': array(S)},
            ('work_copy_id', 'output_dir', 'work_copy_revision')),
        obj({'files_written': array(S), 'comparison': COMPARISON, 'staging_path': S, 'origin': S,
             'assembly': MAP}, ('files_written', 'comparison', 'staging_path', 'origin')),
        SideEffect.EFFECTFUL, FAILURES),
    CapabilityDefinition('read_reference_file',
        'Read bounded structured reference facts from an absolute or tilde-relative path '
        'under home, including iCloud Drive. Refuses credential paths and symlink escapes. '
        'Folders list entries sorted by name, up to 200 at a time: offset pages on from next_offset, total '
        'counts them, match keeps only names containing it (dashes and case ignored, e.g. match "MP2723"); images give dimensions; PDFs give per-page text; Altium '
        'projects give contents and OLE documents give stream names when board records '
        'cannot be decoded; text/Gerber/KiCad give bounded text; offset (characters, default 0) '
        'continues truncated text at offset plus the length already read; a PDF stops at a page cut short '
        'and gives next_offset to carry on from. Also reads retained '
        'KiCad edit evidence paths. Zip lists entries or reads '
        'one named entry. iCloud placeholders return not_downloaded. Does not interpret content.',
        obj({'path': S, 'entry': S, 'offset': I, 'match': S}, ('path',)), REFERENCE, SideEffect.NONE, FAILURES),
    CapabilityDefinition('write_back_kicad_board',
        'Write every changed KiCad design file (board, schematic, project, rules) of a board work copy back '
        'to his project in one go, once he said yes to its change order (D-085): change_order_id is the '
        'one change_order gave for this exact revision. Requires approval of this exact call: one yes per '
        'job. A library copy is saved with save_library instead, with no approval. '
        'Refuses open boards and changed originals; verifies backups and staged files before '
        'replacement. Written only when the board disagrees with the '
        'schematic nowhere his original did not (schematic_board_differ lists where), and the DRC '
        'finds no error his original did not have, nor anything unconnected once you have routed '
        '(board_not_clean lists them). On failure, already replaced files may remain; recovery depends on '
        'the returned backups and evidence, with no automatic undo. '
        'Generated reports and renders are excluded. report, when given, is your written '
        'review of this board in Markdown (findings, what you changed, what is still open, '
        'first line its title): after the files are written it is saved, new and never over '
        "an existing one, in the project's docs/reviews folder, under the same approval.",
        obj({'work_copy_id': S, 'work_copy_revision': S, 'project_dir': S, 'change_order_id': S, 'report': S},
            ('work_copy_id', 'work_copy_revision', 'project_dir')),
        StructuredSchema(ValueKind.OBJECT, {**RECOVERY.properties, 'report_path': S, 'report_error': S},
                         RECOVERY.required, extra_properties=False),
        SideEffect.EFFECTFUL, FAILURES),
    CapabilityDefinition('analyse_kicad_copper',
        'Read a registered untainted work copy. Ports use two reference/pad endpoints or '
        'two x_mm/y_mm/layer endpoints; a point attaches to the track end whose copper '
        'covers it. Trace each port\'s coil through tracks, arcs, vias and net ties, run '
        'the configured FastHenry at both supplied mesh densities at frequency_hz, and '
        'report per-port inductance, resistance and Q, coupling coefficients, geometry, '
        'board stack-up, mesh convergence and, for square spirals, the Mohan modified '
        'Wheeler cross-check. self_capacitance_estimate_f is the stated self-capacitance '
        'per coil (a few pF for a PCB coil), used for the self-resonance estimate and '
        'reported as stated_estimate. convergence_margin and formula_margin are fractional '
        'limits. Ambiguous geometry, a second route between a port\'s ends, copper of '
        'another net touching a coil, or numerical uncertainty returns needs_judgement. '
        'Never edits a design.',
        obj({'work_copy_id': S, 'ports': array(PORT), 'frequency_hz': N,
             'mesh_densities': array(I), 'convergence_margin': N, 'formula_margin': N,
             'self_capacitance_estimate_f': N}),
        obj({'status': S, 'reasons': array(S), 'geometry': array(MAP), 'stackup': array(MAP),
             'meshes': array(MAP), 'ports': array(MAP), 'coupling': array(MAP),
             'convergence': MAP, 'formula': array(MAP), 'formula_unavailable': array(MAP),
             'conventions': MAP}),
        SideEffect.NONE, FAILURES),
    CapabilityDefinition('simulate_kicad_circuit',
        'Run configured ngspice on exactly one of a registered untainted work-copy schematic '
        '(exported with KiCad CLI) or a supplied SPICE netlist. model_blocks supply missing '
        'models. analysis.kind is ac, transient or operating_point; measurements.kind is '
        'voltage, current (voltage source branch) or impedance. Impedance requires a single '
        'measurement and AC analysis: inject 1 A positive-to-return and zero other AC sources. '
        'Optional tuning enumerates only supplied R/L/C references and discrete SI values; '
        'tied_references take the tuned part\'s value together, as matched halves of a '
        'balanced network do; '
        'targets use real, imag, magnitude or q, at frequency/time, with inclusive ranges '
        'and error_scale. Returns the 20 best ranked candidates (candidates_omitted counts the '
        'rest), every target error and one-part-at-a-time '
        'tolerance sensitivity. Never selects a candidate or edits a design. Ties and no '
        'acceptable candidate return needs_judgement. Netlists and complete logs accompany results.',
        obj({'work_copy_id': S, 'netlist': S, 'model_blocks': array(S), 'analysis': ANALYSIS,
             'measurements': array(MEASUREMENT), 'tuning': TUNING}, ('analysis', 'measurements')),
        obj({'status': S, 'reasons': array(S), 'curves': MAP, 'candidates': array(MAP),
             'candidates_omitted': I, 'netlist': S, 'log': S, 'conventions': MAP}),
        SideEffect.NONE, FAILURES),
)


INSPECT = CapabilityDefinition('inspect',
    'Read a board without changing anything, and look before you judge: every part '
    '(reference, value, footprint, side, position, rotation, every field such as the '
    'manufacturer part number, and each pad with its net), every net with the pads it '
    'joins and its track and via counts, every zone and keep-out with its layers and '
    'extent, the board outline and the copper layers. The board is project_dir (one '
    'top-level board), board (a .kicad_pcb path) or work_copy_id. refs, nets and contains '
    '(text in a reference, value, footprint or field) narrow the parts and nets; limit '
    '(default 300) bounds each list, with truncated saying when more exist. window [x0, y0, x1, y1] '
    '(mm) adds copper: the tracks (points, width, layer, net), vias and pads (ref, number, net, '
    'centre, size) inside it, narrowed by nets and refs when given: what to route to. brief: '
    'just each part\'s reference, value and footprint, and no nets: the list of what is on the board.',
    obj({'project_dir': S, 'board': S, 'work_copy_id': S, 'refs': array(S), 'nets': array(S),
         'contains': S, 'limit': I, 'window': array(N), 'brief': B}, ()),
    obj({'board': MAP, 'parts': array(MAP), 'nets': array(MAP), 'zones': array(MAP),
         'truncated': MAP, 'copper': MAP}, ('board', 'parts', 'nets', 'zones', 'truncated')),
    SideEffect.NONE, FAILURES)

FETCH_DATASHEET = CapabilityDefinition('fetch_datasheet',
    "A part's datasheet as a PDF, by manufacturer part number (manufacturer narrows it). "
    "Asks DigiKey for its link first, and Nexar (Octopart keeps copies of most datasheets, "
    "but its allowance is small) only when that gives no PDF, "
    'downloads each plainly and keeps the first real PDF, in ALX_Storage/Datasheets, where '
    'check_layout, look and read_reference can read it where it is; never copy it elsewhere '
    "(not to his Desktop). Use it before saying a datasheet "
    'cannot be found; tried lists every source and why it failed. A family number that is not one '
    'exact part (74LVC1G123) is refused with candidates in recovery: each part DigiKey lists with '
    'its maker, package and description; choose the exact part_number and call again. A FireFli '
    'resistor, capacitor or inductor answers from its library part instead, unless need says what for. '
    'lcsc (its LCSC number, C…) takes JLC\'s own copy first: the second-source parts JLC stocks '
    '(Shikues, TECH PUBLIC, JSMSEMI) are not at DigiKey; without it JLC is asked after DigiKey by exact '
    'part number.',
    obj({'part_number': S, 'manufacturer': S, 'need': S, 'lcsc': S}, ('part_number',)),
    obj({'path': S, 'source': S, 'url': S, 'tried': array(MAP), 'facts_held': MAP, 'passive': B,
         'library_part': S, 'fields': MAP, 'hint': S},
        ('path', 'source', 'url', 'tried')),
    SideEffect.NONE, FAILURES)
COPY_LIBRARY = CapabilityDefinition('copy_library',
    'A work copy of a KiCad library folder (the FireFli library: footprints and symbols), for '
    'adding or correcting parts; without library_dir it is the FireFli library. Edit it with edit (argv[1] is a file in the copy folder; '
    'footprints(lib), footprint(lib, name) and save_footprint(lib, fp) read and save '
    'footprints; symbol libraries are text, edit them as files), measure a footprint against '
    "its datasheet land pattern with check_layout (footprint LIBRARY/NAME, part FP), and "
    'save it into his library with save_library, which needs no approval. A part is complete before '
    'it goes on a design: symbol, footprint, a 3D model, MPN, maker, datasheet and an LCSC number JLC '
    'lists (D-085, library first). Build a new part from the manufacturer\'s '
    'datasheet land pattern, never by copying an imported Altium footprint; compare the '
    'two and show him any difference rather than choosing.',
    obj({'library_dir': S}, ()),
    obj({'work_copy_id': S, 'work_copy_revision': S, 'footprint_libraries': array(MAP),
         'symbol_libraries': array(S)}),
    SideEffect.NONE, FAILURES)
READING = obj({'number': S, 'measures': MAP, 'not_applicable': S,
               'derived': obj({'value_mm': N, 'basis': S})}, ('number',))
LAYOUT_TARGET = {'work_copy_id': S, 'board': S, 'footprint': S, 'document': S, 'page': I,
                 'section': array(N), 'part': S}
CHECK_LAYOUT = CapabilityDefinition('check_kicad_layout',
    "Measure a board, or a library footprint, against the manufacturer's drawing (layout or "
    'land pattern); you never type a measured value. Name the board (work_copy_id, or board '
    'for his; for a footprint, a copy_library work_copy_id with footprint LIBRARY/NAME and '
    'part FP), the datasheet document, page, '
    'section [x0, y0, x1, y1] in points around the drawing, and part (the reference the '
    'drawing is for, e.g. AE2). Every number printed in the section comes back with an id. '
    'For each, give a reading once: measures says what it is on the board, in the part\'s own '
    'directions - {distance: [from, to], axis: x|y|direct}, {pad_size: REF.PAD, axis}, '
    '{copper_width: NET, at: [x, y] mm from the part centre, axis} or {keepout_size: true, '
    'axis} - where a point is REF.PAD:centre|left|right|top|bottom, REF.keepout:left|right|top|bottom (its keep-out), net=NET@x,y:left|right|top|bottom (the edge of that net\'s copper on the line through x,y mm from the part centre) or REF:centre. A shaped '
    'pad dimensioned arm by arm (an L-shaped feed pad): {pad_size: REF.PAD, at: [x, y], axis} '
    'is the width of its copper on the line through that point, and REF.PAD@x,y:left|right|'
    'top|bottom the edge of its copper there; pads sharing a number are one pad; or '
    'not_applicable with a short reason (a tolerance, a size of the part itself). Part values '
    '(1.8 pF) are set aside by the tool. Where the drawing shows a position without printing '
    'a number (a shunt halfway between its series parts), add a reading with number a short '
    'name, derived {value_mm, basis} and measures; it is measured the same way and shown as '
    'derived. Readings are kept per project and drawing and reused. '
    'KiCad measures; within 0.05 mm matches. passed needs no differing and no unaccounted '
    'number, and for an RF or high-speed analog part (rf true) his confirmation of the '
    'readings (confirm_layout_readings). Show it with show_on_screen checked.layout_check = '
    'check_id.',
    obj({**LAYOUT_TARGET, 'readings': array(READING), 'rf': B},
        ('document', 'page', 'section', 'part')),
    obj({'check_id': S, 'work_copy_id': S, 'document': S, 'document_path': S, 'page': I,
         'section': array(N), 'part': S, 'footprint': S,
         'rf': B, 'confirmed': B, 'passed': B, 'reason': S, 'counts': MAP, 'numbers': array(MAP),
         'numbers_omitted': I}),
    SideEffect.NONE, FAILURES)
CONFIRM_READINGS = CapabilityDefinition('confirm_layout_readings',
    "Record that Friedl has confirmed the readings of the layout check he saw (what each "
    'number measures), for an RF or high-speed analog part. check_id is that check. Needs '
    'his approval of this exact call. If the readings changed after that check nothing is '
    'confirmed; changing a reading later needs it again.',
    obj({'check_id': S}),
    obj({'confirmed': B, 'readings': I}), SideEffect.EFFECTFUL, FAILURES)


APPROVE_STEP = CapabilityDefinition('approve_step',
    "Record Friedl's approval of one step of a board work copy, as he saw it open in KiCad: step is "
    'schematic (before the board changes: every part change, new part or circuit change goes in on the '
    'schematic first) or placement (before any routing). The routing has no approval of its own: it goes '
    'to him in the change order (D-085). Needs his approval of this exact call. Ask only after showing '
    'him that step, current, with open_in_kicad (the schematic for schematic, the board for placement). '
    'work_copy_revision is the revision he saw: a later edit refuses with work_copy_changed. The placement '
    'needs the schematic unchanged or approved first. A step unchanged from his original needs no approval. '
    "Returns every step's state.",
    obj({'work_copy_id': S, 'work_copy_revision': S, 'step': S}),
    obj({'step': S, 'steps': MAP, 'work_copy_id': S, 'work_copy_revision': S}),
    SideEffect.EFFECTFUL, FAILURES)

CHANGE_ORDER = CapabilityDefinition('change_order',
    'The change order of a board job (D-085), built by code from your copy against his original so '
    'nothing is left out: every part added, removed, replaced or changed (reference, old and new part, '
    'value, footprint, MPN, maker, LCSC, whether fitted, your reason; a replaced part with its pin table), '
    'board (parts moved, turned, flipped, given another footprint or 3D model, made not fitted, and copper '
    'added or removed), each new library part and whether it is complete, '
    'its JLC stock as of the catalogue date, the steps, DRC and ERC findings new or fixed against his '
    'original, the files write_back will write, and what you are unsure of with your suggestion. It comes '
    'after his schematic and placement approvals, never instead of them. When the job is done, open the '
    'copy for him with open_in_kicad, build the change order, tell him it '
    'plainly in one message with your questions, and ask for write_back with its change_order_id: his '
    'one yes writes it all. reasons maps a reference to why you changed it; unsure is [{item, '
    'suggestion}]. Any later change to the copy needs a new change order.',
    obj({'work_copy_id': S, 'reasons': MAP, 'unsure': array(obj({'item': S, 'suggestion': S}, ('item',)))},
        ('work_copy_id',)),
    obj({'change_order_id': S, 'work_copy_id': S, 'work_copy_revision': S, 'project': S, 'parts': array(MAP),
         'parts_total': I, 'library_parts': array(MAP), 'jlc_stock': MAP, 'steps': MAP, 'board': MAP,
         'drc_against_original': MAP, 'erc_new': MAP, 'files_to_write': array(S), 'unsure': array(MAP),
         'next': S},
        ('change_order_id', 'work_copy_id', 'work_copy_revision', 'parts', 'files_to_write', 'next')),
    SideEffect.NONE, FAILURES)

SAVE_LIBRARY = CapabilityDefinition('save_library',
    'Save a copy_library work copy into his FireFli library, with no approval (D-085): the library is '
    'in git and every file it replaces is backed up first (backed_up), so any earlier version can be '
    'restored. Save a part as soon as it is complete, then place or swap it in the board '
    'copy; the change order lists every library part the job added. Refuses a library changed since '
    'the copy was made, and files that are not library files. The same copy can be saved again.',
    obj({'work_copy_id': S}, ('work_copy_id',)),
    obj({'written': array(S), 'backed_up': array(S), 'work_copy_id': S, 'work_copy_revision': S, 'next': S},
        ('written', 'backed_up', 'work_copy_id', 'next')),
    SideEffect.NONE, FAILURES)


SET_MODEL = CapabilityDefinition('set_model',
    'Give a part already in the FireFli library the maker\'s 3D model, in a copy_library work copy '
    '(work_copy_id): footprint LIBRARY/NAME (FireFli_Connectors/687124182122), files names the maker or '
    'SamacSys download in Parts-Inbox, body [width, depth] mm from the datasheet so the STEP is checked '
    'against it, model_file picks one STEP when the download has several or names KiCad\'s own model of a '
    'standard package (R_2010_5025Metric.step) when there is no download, model_placement {offset, rotate} '
    'places it when the download does not. The STEP is copied into the library by the tool: never read it '
    'yourself. A box drawn from the datasheet size is refused. Then save_library the copy; a board copy '
    'that already placed the footprint takes the new model with an edit naming it in footprints and '
    'calling refresh_models(board, "LIBRARY/NAME").',
    obj({'work_copy_id': S, 'footprint': S, 'files': S, 'body': array(N),
         'model_file': S, 'model_placement': MAP},
        ('work_copy_id', 'footprint', 'files', 'body')),
    obj({'footprint': S, 'model': MAP, 'work_copy_id': S, 'work_copy_revision': S, 'next': S},
        ('footprint', 'model', 'work_copy_id', 'work_copy_revision', 'next')),
    SideEffect.EFFECTFUL, FAILURES)

CHECK_STOCK = CapabilityDefinition('check_stock',
    'JLC\'s live assembly stock for every BOM line of a board work copy (work_copy_id) for boards boards, '
    'and the part each line would take in his order (1 Dec 2026): the primary part; else the alternative its '
    'FireFli library part lists; else a drop-in given in substitutes [{for: the primary LCSC number, lcsc, '
    'reason, part (its part number when JLC writes it differently), same_function, firmware and '
    'firmware_why for an IC, weaker_ok {rating: what the circuit needs of it, with numbers} for every '
    'weaker or unknown rating}], checked for stock (a '
    'JLC package named differently is a warning to show him) and with compare_parts: a tier C part is '
    'refused, a tier B part\'s weaker ratings go in the ECO; else '
    'leave_out (LCSC numbers or designators) leaves it unfitted. Gives counts, every line not taking its '
    'primary part, the pin tables and the undecided lines. Each short line also comes with candidates: '
    'what JLC has like it now (its part family, its value and size, its ratings) with stock for this '
    'build, same kind first, then same package, each with the builds its stock covers. Compare the '
    'closest of them, not only parts you remember (2 Dec: Friedl found a stocked L5 in 30 s). A weaker '
    'rating is judged by you from the circuit (where the part sits, what it carries) before you propose '
    'it: he should not have to read a datasheet or check your findings. Changes nothing.',
    obj({'work_copy_id': S, 'boards': I, 'substitutes': array(MAP), 'leave_out': array(S)},
        ('work_copy_id', 'boards')),
    obj({'lines': I, 'counts': MAP, 'changed': array(MAP), 'pins': MAP, 'undecided': array(S),
         'work_copy_id': S, 'next': S}, ('lines', 'counts', 'changed', 'undecided', 'next')),
    SideEffect.NONE, FAILURES)

SEARCH_JLC = CapabilityDefinition('search_jlc',
    'JLC\'s live parts search for query (a part number, or value and package such as "10k 0402 1%"): up to '
    '20 listings, most stock first, each with LCSC number, part number, maker, JLC stock, package, JLC '
    'library type, attrition and description. For a drop-in when check_stock finds a line short.',
    obj({'query': S}, ('query',)),
    obj({'query': S, 'parts': array(MAP), 'count': I}, ('query', 'parts', 'count')),
    SideEffect.NONE, FAILURES)

COMPARE_PARTS = CapabilityDefinition('compare_parts',
    'How close each candidate is to the part it would replace (1 Dec 2026: the MCP2562 was fitted for the '
    'MCP2561; pin 5 is SPLIT on one and VIO, a supply to drive, on the other). original: its part number '
    '(or LIBRARY:NAME); candidates [{part, lcsc, same_function}], up to 12. From both parts\' kept facts '
    '(part_facts: category, specs, pins with kind): every pin number on both, of the same kind and name, '
    'unless same_function {pin: why} says two names do one job (VDD and VCC); each rating equal, better or '
    'worse, a must-match rating (frequency, value) the same. For an IC each candidate also says firmware '
    '"same" or "differs" (register map, device ID, defaults, timing the firmware relies on, from both '
    'datasheets) with firmware_why; without it the IC is not compared, and "differs" is tier C: one '
    'product never runs two firmware versions (Friedl, 2 Dec). Tier A: a drop-in, all equal or better. B: a '
    'drop-in with weaker ratings, each listed. C: not a drop-in: never a build swap, only a schematic '
    'change; say what differs and what it needs (hardware, firmware, nothing). Closest first: tier, fewest '
    'worse, least off, a JLC basic or preferred part, most stock. Changes nothing.',
    obj({'original': S, 'candidates': array(MAP)}, ('original', 'candidates')),
    obj({'original': S, 'ranked': array(MAP), 'not_compared': array(MAP), 'next': S},
        ('original', 'ranked', 'not_compared', 'next')),
    SideEffect.NONE, FAILURES)

ADD_ALTERNATIVE = CapabilityDefinition('add_alternative',
    'Keep a drop-in he approved for a build as one more alternative on a FireFli library part, in a '
    'copy_library work copy (work_copy_id): part LIBRARY:NAME, lcsc the drop-in\'s LCSC number (its part '
    'number and maker are read from JLC). Adds "Alt LCSC" (or "Alt 2 LCSC" ...) with its MPN and '
    'Manufacturer; then save_library, and the next order takes it before searching. Only a drop-in (tier A '
    'or B in compare_parts, same_function as there): a tier C part is refused, and every weaker or unknown '
    'rating needs weaker_ok {rating: what the circuits using the part need of it, with numbers}.',
    obj({'work_copy_id': S, 'part': S, 'lcsc': S, 'same_function': MAP, 'firmware': S, 'firmware_why': S,
         'weaker_ok': MAP}, ('work_copy_id', 'part', 'lcsc')),
    obj({'part': S, 'lcsc': S, 'added': B, 'fields': S, 'tier': S, 'worse': array(S), 'mpn': S,
         'manufacturer': S, 'work_copy_id': S,
         'work_copy_revision': S, 'next': S}, ('part', 'lcsc', 'added', 'work_copy_id', 'next')),
    SideEffect.EFFECTFUL, FAILURES)

SELECT = CapabilityDefinition('select',
    'Find Similar on a board, without changing anything: every object of one kind that matches all '
    'the filters given, with its address (id) and properties, from one reading of the board per '
    'revision (no KiCad started). kind: part, field (a part\'s Reference, Value or other text on the '
    'board), pad, track, arc, via, zone, keepout, teardrop, text, graphic. Filters: refs, nets, layer '
    '(F, B or a layer name), name (a field\'s name), value, footprint (LIBRARY:NAME or NAME), area '
    '[x0, y0, x1, y1] mm, reads (a board text\'s exact words), ids. count is how many match; objects '
    'lists them up to limit (default 100); named true leaves out parts without a designator (logos). '
    'work_copy_revision is the revision read: pass it to the edit that uses these object IDs, '
    'and the edit is refused if the copy has changed since. kind view is the whole picture of a job '
    'in one call, every kind together (each object says its kind; counts per kind): the parts named '
    'in refs with their fields and pads, all copper of their nets and of nets named (a ground or '
    'supply net\'s only near the job), and every other pad, copper item and keepout around them '
    '(area, or their extent plus 2 mm); limit defaults to 400. Start a board job with it rather than '
    'one select per kind. kind via also gives via_sizes: every via of the whole selection grouped by '
    'drill and size, with counts and up to 20 examples each, however many vias there are; one call '
    'answers "are all vias 0.2 mm drill" and shows where the odd ones are.',
    obj({'project_dir': S, 'board': S, 'work_copy_id': S, 'kind': S, 'refs': array(S), 'nets': array(S),
         'layer': S, 'name': S, 'value': S, 'footprint': S, 'area': array(N), 'reads': S, 'ids': array(S),
         'named': B, 'limit': I}, ('kind',)),
    obj({'kind': S, 'count': I, 'objects': array(MAP), 'truncated': B, 'board': S, 'work_copy_revision': S,
         'counts': MAP, 'via_sizes': array(obj({'drill': N, 'size': N, 'count': I, 'examples': array(MAP)}))},
        ('kind', 'count', 'objects', 'truncated')),
    SideEffect.NONE, FAILURES)

FIND_PART = CapabilityDefinition('find_part',
    'Find parts in the FireFli library, changing nothing: every part matching all the filters given, '
    'with its exact symbol name (LIBRARY:NAME, for add_symbol and swap_symbol lib_id), footprint, value, '
    'part number, maker, package and LCSC number. Use it before naming any library part: never guess a '
    'name or read library files. query: words that must all appear (part number, kind or description, '
    'e.g. "comparator", "74LVC1G123", "TVS"); value: a component value compared as a number ("1u", '
    '"100n", "4k7"); package: text in the footprint or package ("0603", "DFN"); kind: the library or '
    'reference letter ("Capacitors", "R", "IC"). count 0 means the part is not in the library yet; '
    'for a capacitor value and chip size (0402-1812) jlc_candidates then lists what JLC stocks under his '
    'brand rule (Taiyo Yuden X5R/X7R, YAGEO C0G) with ratings, LCSC number and stock as of '
    'jlc_catalogue_date: choose one and add_passive it. When those hold nothing, search_jlc for a '
    'replacement of any brand and offer him the closest.',
    obj({'query': S, 'value': S, 'package': S, 'kind': S, 'limit': I}, ()),
    obj({'count': I, 'parts': array(MAP), 'truncated': B, 'library': S, 'hint': S,
         'jlc_candidates': array(MAP), 'jlc_catalogue_date': S},
        ('count', 'parts', 'truncated')),
    SideEffect.NONE, FAILURES)

ADD_PASSIVE = CapabilityDefinition('add_passive',
    'Add a capacitor or resistor to a copy_library work copy of the FireFli library, in one call, on the '
    'library\'s existing footprint and symbol for its size: its entry in the library generator, its LCSC '
    'number, then the generator and KiCad\'s re-save, as the library\'s build does. Give the part\'s data as '
    'looked up on its JLC listing (search_jlc) and its datasheet, never worked out from the part number: '
    'kind (capacitor or resistor), mpn, manufacturer, size (e.g. 1206), value as the schematic shows it '
    '(100n, 4k7), tolerance (e.g. ±10%), voltage (rated), datasheet (URL), lcsc and jlc_library; a '
    'capacitor adds capacitance (e.g. 100nF) and dielectric (X7R, C0G...), optionally thickness; a '
    'resistor adds resistance (e.g. 4.7kΩ) and power (e.g. 1/4 W), optionally tcr and series. A size the '
    'library has no footprint for is made with the part: add land {A, B, C, D} (overall length, gap, pad '
    'length, pad width, mm) from the maker\'s recommended land pattern, body {length, width, height} (mm) '
    'and land_source (datasheet and table). His ranges '
    '(find_part\'s jlc_candidates) come first; a part outside them is one he named or chose. Then '
    'save_library the copy (no approval), and swap_part.',
    obj({'work_copy_id': S, 'kind': S, 'mpn': S, 'manufacturer': S, 'size': S, 'value': S, 'capacitance': S,
         'resistance': S, 'tolerance': S, 'voltage': S, 'dielectric': S, 'power': S, 'thickness': S, 'tcr': S,
         'series': S, 'datasheet': S, 'lcsc': S, 'jlc_library': S, 'land': MAP, 'body': MAP, 'land_source': S},
        ('work_copy_id', 'kind', 'mpn')),
    obj({'symbol': S, 'footprint': S, 'part': MAP, 'lcsc': S, 'jlc_library': S, 'stock': I, 'new_footprint': B,
         'work_copy_id': S, 'work_copy_revision': S, 'next': S}),
    SideEffect.NONE, FAILURES)

PART_FACTS = CapabilityDefinition('part_facts',
    'The facts kept for a part (pinout, pin functions, ratings, design and layout guidance, and the page '
    'of each datasheet section), each naming the datasheet and page it came from, changing nothing of '
    'his design. Ask before opening a datasheet: part is its part number or another name it goes by. '
    'When nothing is kept, capture the part in full in one save, once: pins [{number, name, function, '
    'note, page}] for the whole pin table; notes [{topic, text, page}] for the key ratings and the '
    'datasheet\'s own guidance (application circuit, required capacitors, layout, RF, boot pins); index '
    '[{topic, page}] for each section; aliases (module name, family, B-SoM/M-SoM), description and source '
    '(the datasheet path); fits names the FireFli library symbol its pins land on when the part is not one (the M-SoM on its M.2 connector symbol). Later, read only the indexed page of a detail they lack, then add it. pins_held '
    'and pins_total say whether the pin table is complete. Saving needs no approval and merges. FireFli '
    'resistors, capacitors and inductors answer passive with their library fields: no datasheet or facts. '
    'A part with many pins comes in pieces: call again with start set to next_start. For comparing '
    'replacements (1 Dec 2026), each pin also takes kind (%s), and the part takes category (%s) and specs '
    '[{name, value, unit, condition, page, better}]: a mosfet, diode, crystal, inductor, resistor, '
    'capacitor or thermistor uses these names and units: %s; any other part names its own ratings, each '
    'with better (higher, lower or match). A FireFli passive may keep its specs (kept under its MPN). Read '
    'each part\'s datasheet on its own, never beside the part it may replace.' % (
        ', '.join(PIN_KINDS), ', '.join(PART_CATEGORIES),
        '; '.join('%s: %s' % (kind, ', '.join('%s (%s)' % (name, unit) if unit else name
                                              for name, (unit, _better) in specs.items()))
                  for kind, specs in RATING_SPECS.items())),
    obj({'part': S, 'source': S, 'aliases': array(S), 'description': S, 'category': S,
         'specs': array(obj({'name': S, 'value': StructuredSchema(ValueKind.ANY), 'unit': S, 'condition': S,
                             'page': I, 'better': S}, ('name', 'value', 'page'))),
         'pins': array(obj({'number': S, 'name': S, 'kind': S, 'function': S, 'note': S, 'page': I},
                           ('number', 'name', 'page'))),
         'notes': array(obj({'topic': S, 'text': S, 'page': I}, ('text', 'page'))),
         'index': array(obj({'topic': S, 'page': I}, ('topic', 'page'))), 'fits': S, 'start': I}, ('part',)),
    obj({'part': S, 'found': B, 'aliases': array(S), 'description': S, 'sources': array(S), 'pins': MAP,
         'pin_count': I, 'next_start': I, 'notes': array(S), 'index': array(S), 'pins_held': I, 'pins_total': I,
         'complete': B, 'fits': S, 'passive': B, 'library_part': S, 'fields': MAP, 'updated': S, 'file': S, 'saved': MAP,
         'hint': S, 'category': S, 'specs': array(S)},
        ('part', 'found', 'pins', 'notes')),
    SideEffect.NONE, FAILURES)

SWAP_PART = CapabilityDefinition('swap_part',
    'Change parts on a board work copy to one library part at the same pins ("C94-C96 to 0402", a '
    'value change, a reel variant), the schematic then the board. part is the library symbol '
    'LIBRARY:NAME from find_part, complete in the library (D-085); refs may hold ranges ("C94-C96"). '
    'The first call swaps the schematic symbols in place (value, footprint and fields from the library '
    'part; a moved pin is wired back); show him the schematic and approve_step schematic. The next call '
    'swaps the board footprints in place, every pad keeping its net and taking the part\'s fields. Every '
    'check of edit applies, and a refused swap is undone with why. side says which was done (none when '
    'both already match). swaps, instead of refs and part: several groups [{refs, part}] in one call '
    '(match_passives gives them ready), the schematic in one edit and then the board in one edit.',
    obj({'work_copy_id': S, 'refs': array(S), 'part': S, 'swaps': array(MAP)}, ('work_copy_id',)),
    obj({'work_copy_id': S, 'work_copy_revision': S, 'part': S, 'footprint': S, 'side': S,
         'swapped': array(S), 'next': S, 'stdout': S, 'stderr': S, 'change_report': CHANGE_REPORT,
         'before': TOTALS, 'after': TOTALS, 'steps': MAP,
         'not_library_parts': obj({'parts': array(S), 'detail': S}, ('parts', 'detail'))},
        ('work_copy_id', 'work_copy_revision', 'part', 'footprint', 'side', 'swapped', 'next')),
    SideEffect.NONE, FAILURES)

START_IMPORT = CapabilityDefinition('start_import',
    'Start the clean-up of an Altium project he imported in KiCad (project_dir: the folder he saved the '
    'import in), in one call: a new work copy whose root sheet takes the other pages as children (the '
    'links Altium left to .SchDoc files point at the saved pages), checked as check checks a new copy. '
    'import lists what the clean-up needs: parts_to_take (one entry per part that is not a resistor or '
    'capacitor and not on the FireFli library: its refs, the part number, maker, datasheet and description '
    'the import carries, the library it belongs in, in_library when the library already holds it, similar '
    'library parts to judge, and what is missing), passives (swaps: every resistor and capacitor already matched to a '
    'FireFli part by value and size, ready for swap_part; unmatched: what has no match and why), and '
    'option_parts (every 0 ohm link and jumper, the nets it joins and whether it is fitted: which are '
    'fitted is his to say). An import copy lists every ERC error, not only new ones, and its schematic '
    'cannot be approved while any part is not on the FireFli library (library_first). '
    'import_needs_friedl: the pages sit side by side with no root sheet, which only the KiCad window joins; '
    'tell him what detail says. The copy comes in FireFli\'s format (formatted says so): the client\'s frame '
    'off, FireFli\'s title block and font, every value shown, references and values placed clear; the '
    'circuit, fitted and not fitted included, stays as the client drew it until a fix is asked for.',
    obj({'project_dir': S}, ('project_dir',)),
    obj({**_CHECKED_FIELDS, 'library': MAP, 'import': MAP, 'formatted': MAP}, (*_CHECKED_FIELDS, 'import')),
    SideEffect.NONE, FAILURES)
MATCH_PASSIVES = CapabilityDefinition('match_passives',
    'A board copy\'s resistors and capacitors not yet on FireFli parts, matched by value and size with any '
    'rated voltage, dielectric and tolerance the drawing gives (passives.swaps, ready for swap_part swaps), '
    'and what has no match and why (passives.unmatched: add a capacitor with add_passive from find_part\'s '
    'JLC candidates, then match again). parts_to_take: the other parts\' intake plan, as start_import gives '
    'it. option_parts: every 0 ohm link and jumper with its nets. Reads only.',
    obj({'work_copy_id': S}, ('work_copy_id',)),
    obj({'work_copy_id': S, 'work_copy_revision': S, 'passives': MAP, 'parts_to_take': array(MAP),
         'option_parts': array(MAP), 'next': S},
        ('work_copy_id', 'work_copy_revision', 'passives')),
    SideEffect.NONE, FAILURES)
TAKE_IMPORT_PARTS = CapabilityDefinition('take_import_parts',
    'Take an import\'s parts into a copy_library work copy (library_copy_id) as the import drew them, the '
    'way P0005 was converted: the symbol from the schematic, the footprint as placed on the board with its '
    '3D model, renamed after the part number, with only FireFli\'s fields. work_copy_id is the board copy. '
    'all_parts true does the whole intake in one call: every part of the intake plan (start_import or '
    'match_passives parts_to_take) that names a part number is taken with the number, maker, datasheet and '
    'description the import carries (a part the library already holds is used, never made again), the '
    'library copy is saved and the schematic swapped to them (finished says so); to_check lists the '
    'footprints to compare with their datasheets. Holes and test points are not parts: holes leave the BOM '
    'as drawn; each test point gets his largest FireFli test point part that has room on the board, '
    'otherwise stays the client\'s plain pad out of the BOM (not_parts says which). test_pads names more '
    'refs the client uses as test points (J1, J3). parts adds or corrects entries: '
    'up to 150 {refs, library?, mpn?, manufacturer?, description?, datasheet?, lcsc?, note?}, each field '
    'given overriding the import\'s; refs on one drawing only. A part the import names no number for is '
    'refused saying so: look it up and give mpn. Each taken part says whether it is complete (missing '
    'datasheet, maker, LCSC number or 3D model listed, for later). Then save_library (no approval), '
    'swap_part with swaps, and check the footprints against their datasheets with check_layout: only '
    'those that differ go to him. footprints_unified lists part numbers the client placed on several '
    'footprints, now all on the one library part: a line for his client report.',
    obj({'work_copy_id': S, 'library_copy_id': S, 'all_parts': B, 'parts': array(MAP), 'test_pads': array(S)},
        ('work_copy_id', 'library_copy_id')),
    obj({'taken': array(MAP), 'refused': array(MAP), 'library_copy_id': S, 'work_copy_revision': S,
         'swaps': array(MAP), 'finished': MAP, 'to_check': array(S), 'left': array(MAP), 'not_parts': MAP, 'footprints_unified': array(MAP),
         'next': S},
        ('taken', 'refused', 'library_copy_id')),
    SideEffect.NONE, FAILURES)

ADD_PART = CapabilityDefinition('add_part',
    'Add a part that is not in the FireFli library to a copy_library work copy (work_copy_id), built from '
    'its datasheet, the source of truth: never from another library. library: FireFli library name (ICs, '
    'Semiconductors, Connectors, Misc, ...); mpn (exact orderable part number), manufacturer, description, '
    'datasheet (URL), reference (letter: U, IC, D, Q, ...), lcsc (when JLC stocks it), note. pins: the '
    'datasheet pin table, [{number, name, type, side?}]; type: input, output, bidirectional, tri_state, '
    'passive, power_in, power_out, open_collector, no_connect ...; side left/right/top/bottom only where '
    'the datasheet groups them (default: first half down the left, rest up the right); one symbol, one unit. '
    'footprint: the datasheet land pattern in mm, {package: two_row (SOIC, SOT, SON, DFN: pins, pitch, '
    'pad_width, pad_length, row_spacing = pad centre to pad centre across) | quad (QFN: pins, pins_per_side? '
    '[left, bottom], pitch, pad_width, pad_length, row_spacing_x, row_spacing_y) | pads (every pad from the '
    'datasheet table: [{number, x, y, width, height, shape?, rotation?, drill?, kind?}], x right, y down, '
    'origin the package centre), body: [width, height], exposed_pad?: {width, height, number?}, shape?: '
    'rect|roundrect}; pin 1 at the top of the left side, numbered '
    'counter-clockwise from above. 3D body (needed for his enclosure design): files names a maker or '
    'SamacSys download in Parts-Inbox (a zip or folder Friedl saved there; ask him for one when the '
    'maker\'s site will not give it to you); its STEP is used when its size matches the datasheet body '
    '(model_file picks one, model_placement {offset: [x, y, z], rotate: [x, y, z]} places it when the '
    'download does not). A standard package with no maker STEP takes KiCad\'s own model: model_file names it '
    '(R_2010_5025Metric.step, SOT-23.step); the maker\'s replaces it later. A box drawn from the datasheet size '
    'is refused. SPICE (needed '
    'for simulation): spice {file (in the download or Parts-Inbox), model (its .model or .subckt name), '
    'pins: {symbol pin number: model node (A/K for a diode, D/G/S for a MOSFET, C/B/E for a BJT, the '
    'subcircuit node names)}}, loaded in ngspice before the part is written; or spice_none: why the '
    'maker publishes none (logic chips often have only IBIS). A part is not added without both. '
    'share_footprint instead of footprint uses a footprint already in that library (a reel variant of the '
    'same package). Then measure the footprint against the datasheet drawing with check_kicad_layout, '
    'correct it if it differs, and save_library the copy (no approval).',
    obj({'work_copy_id': S, 'library': S, 'mpn': S, 'manufacturer': S, 'description': S, 'datasheet': S,
         'reference': S, 'lcsc': S, 'note': S, 'pins': array(MAP), 'footprint': MAP, 'share_footprint': S,
         'files': S, 'model_file': S, 'model_placement': MAP, 'spice': MAP, 'spice_none': S},
        ('work_copy_id', 'library', 'mpn', 'manufacturer', 'description', 'datasheet', 'reference', 'pins')),
    obj({'symbol': S, 'footprint': S, 'catalogue': MAP, 'built': MAP, 'work_copy_id': S, 'work_copy_revision': S,
         'next': S},
        ('symbol', 'footprint', 'work_copy_id', 'work_copy_revision')),
    SideEffect.EFFECTFUL, FAILURES)

INSPECT_SCHEMATIC = CapabilityDefinition('inspect_schematic',
    "Read a work copy's schematic (work_copy_id), or one of his projects where it is (project_dir, "
    "e.g. P0020), as facts, changing nothing: every part (reference, value, "
    'footprint, sheet, place and rotation) with each pin number, pin name and net; every net '
    "with the pins it joins, from KiCad's own netlist across every sheet; and each sheet's "
    'labels. With refs, each pin also gives at (its point, mm), points (left/right/up/down) and '
    'wired (wiring already ends there). library_symbols (LIBRARY:NAME, up to 10) gives each such symbol\'s pins (number, '
    'name, type, and the part\'s own notes) before it is placed, for a swap. original true reads his project as your copy was made from it. refs, nets and '
    'contains (text in a reference, value or footprint) narrow it; limit (default 200) bounds '
    'each list. For a compact read use sheet (file, optionally area [x0,y0,x1,y1] mm) for local '
    'parts and labels, net for just one exact net and all its members, or ref for just one exact '
    'symbol with pin geometry and connections. Use these reads for schematics and read_reference for evidence files.',
    obj({'work_copy_id': S, 'project_dir': S, 'original': B, 'refs': array(S), 'nets': array(S), 'contains': S,
         'sheet': S, 'area': array(N), 'net': S, 'ref': S, 'limit': I, 'library_symbols': array(S)}, ()),
    obj({'sheets': array(MAP), 'parts': array(MAP), 'nets': array(MAP), 'library_symbols': array(MAP),
         'truncated': MAP}), SideEffect.NONE, FAILURES)
RENDER = CapabilityDefinition('render',
    "KiCad's own drawing of a board work copy as a PDF in ALX_Storage, to read with look "
    '(whole page first, then a section for detail). what: schematic (every sheet, one page '
    'each), board (copper, silkscreen, fab with every pad outline and number, edges) or '
    'placement (the same without copper: where each part sits and where its pins point). '
    'original true draws his project as your copy was made from it. Look at your work before '
    'you show it or report it.',
    obj({'work_copy_id': S, 'what': S, 'original': B}, ('work_copy_id', 'what')),
    obj({'path': S, 'pages': I, 'what': S, 'original': B}), SideEffect.NONE, FAILURES)
OPEN_IN_KICAD = CapabilityDefinition('open_in_kicad',
    "Show Friedl your copy in KiCad's own window on his screen, in front: what is schematic or "
    'board. beside_original true also opens his design as it is, for when he wants to compare '
    '(windows lists them in order). Each is a fresh copy made for looking, so nothing done in '
    'those windows changes his project or your copy (when he saves an edit there and asks, take_edits '
    'brings it into your copy); windows from an earlier call are closed first. A screenshot of his screen comes back as a path: look at it before you say anything '
    'about it. This is how each step of a board job (schematic, placement, routing) is shown to '
    'him. If he saved an edit in the last window that is not in your copy, a new window is refused '
    'until you take_edits, or he says to drop it (discard_saved_edits true). A board whose antenna feed '
    'turns, or has a shunt part off its line, is refused until it is straight; only if it cannot be, '
    'rf_feed_reason says why, and rf_feed comes back for you to tell him.',
    obj({'work_copy_id': S, 'what': S, 'beside_original': B, 'discard_saved_edits': B, 'rf_feed_reason': S},
        ('work_copy_id', 'what')),
    obj({'opened': array(S), 'windows': array(S), 'screenshot': S,
         'rf_feed': obj({'findings': array(S), 'reason': S, 'tell_him': S})},
        ('opened', 'windows', 'screenshot')),
    SideEffect.NONE, FAILURES)

TAKE_EDITS = CapabilityDefinition('take_edits',
    "When Friedl has changed your copy himself in the KiCad window open_in_kicad showed him, and "
    'saved it, and asks you to take his edits: they go into your copy as one kept edit (revert_to '
    'can go back over it), and the parts he moved are listed. Only while your copy is as it was '
    'when that window opened. Go on from his edit; do not redo it.',
    obj({'work_copy_id': S}, ('work_copy_id',)),
    obj({'changed': array(S), 'deleted': array(S), 'moved': array(S), 'moved_total': I, 'work_copy_revision': S,
         'note': S}, ('changed', 'moved', 'work_copy_revision')),
    SideEffect.NONE, FAILURES)


MAKE_HIERARCHICAL = CapabilityDefinition('make_hierarchical',
    "Join a copy's separate top-level schematic sheets (an Altium import) into one "
    'hierarchical design: a new top sheet placing every sheet, symbols and board parts '
    'relinked; then a global label used on more than one sheet becomes pins on those '
    "sheets' blocks with wires (buses for bus labels) between them, as Altium showed "
    "(connected lists them). The sheet that shares signals with the others stands in the "
    "middle and each other block beside it, close in, pins level, so every connection is one "
    "straight wire with its net name on a stub clear of the pins; other patterns are drawn in "
    "two columns with tracks between. top_sheet_crossings counts any crossings. Net labels on "
    "the top sheet are plain labels, as KiCad intends, so those nets take KiCad's hierarchical "
    "name (HALO becomes /HALO); the board, its design rules and net classes are renamed to "
    "match (renamed_nets), as Update PCB from Schematic would. "
    "Works on a design already hierarchical too. Proven by KiCad's "
    "netlist before and after; if any connection or net name "
    'changes, the copy is put back and verification_failed names the nets. Part of every '
    'import; write it back with his approval, and ask him to open it once in KiCad.',
    obj({'work_copy_id': S}),
    obj({'converted': B, 'reason': S, 'connected': array(S), 'carried_by_buses': array(S), 'bus_aliases_renamed': MAP,
         'sheets': array(S),
         'renamed': MAP, 'footprints_relinked': I, 'top_sheet_crossings': I, 'renamed_nets': MAP, 'rename_counts': MAP,
         'footprints_not_found': array(S), 'nets': I, 'netlist_identical': B, 'work_copy_id': S,
         'work_copy_revision': S, 'schematic_parity': array(GROUP), 'erc': ERC},
        ('converted', 'reason', 'connected', 'sheets', 'renamed', 'footprints_relinked', 'footprints_not_found')),
    SideEffect.NONE, FAILURES)


class KiCadAction(str, Enum):
    """Every KiCad job, a closed list like the repository operations (D-074)."""

    INSPECT = 'inspect'
    CHECK = 'check'
    EDIT = 'edit'
    EXPORT = 'export'
    READ_REFERENCE = 'read_reference'
    WRITE_BACK = 'write_back'
    ANALYSE_COPPER = 'analyse_copper'
    SIMULATE = 'simulate'
    CHECK_LAYOUT = 'check_layout'
    CONFIRM_LAYOUT_READINGS = 'confirm_layout_readings'
    MAKE_HIERARCHICAL = 'make_hierarchical'
    COPY_LIBRARY = 'copy_library'
    FETCH_DATASHEET = 'fetch_datasheet'
    APPROVE_STEP = 'approve_step'
    RENDER = 'render'
    INSPECT_SCHEMATIC = 'inspect_schematic'
    SELECT = 'select'
    FIND_PART = 'find_part'
    ADD_PART = 'add_part'
    OPEN_IN_KICAD = 'open_in_kicad'
    TAKE_EDITS = 'take_edits'
    SWAP_PART = 'swap_part'
    ADD_PASSIVE = 'add_passive'
    PART_FACTS = 'part_facts'
    CHANGE_ORDER = 'change_order'
    SAVE_LIBRARY = 'save_library'
    SET_MODEL = 'set_model'
    CHECK_STOCK = 'check_stock'
    COMPARE_PARTS = 'compare_parts'
    SEARCH_JLC = 'search_jlc'
    ADD_ALTERNATIVE = 'add_alternative'
    START_IMPORT = 'start_import'
    MATCH_PASSIVES = 'match_passives'
    TAKE_IMPORT_PARTS = 'take_import_parts'


# Each action keeps its own contract; the capability is one (D-074).
CONTRACTS = {
    KiCadAction.INSPECT: INSPECT,
    KiCadAction.CHECK: _ACTION_DEFINITIONS[0],
    KiCadAction.EDIT: _ACTION_DEFINITIONS[1],
    KiCadAction.EXPORT: _ACTION_DEFINITIONS[2],
    KiCadAction.READ_REFERENCE: _ACTION_DEFINITIONS[3],
    KiCadAction.WRITE_BACK: _ACTION_DEFINITIONS[4],
    KiCadAction.ANALYSE_COPPER: _ACTION_DEFINITIONS[5],
    KiCadAction.SIMULATE: _ACTION_DEFINITIONS[6],
    KiCadAction.CHECK_LAYOUT: CHECK_LAYOUT,
    KiCadAction.CONFIRM_LAYOUT_READINGS: CONFIRM_READINGS,
    KiCadAction.MAKE_HIERARCHICAL: MAKE_HIERARCHICAL,
    KiCadAction.COPY_LIBRARY: COPY_LIBRARY,
    KiCadAction.FETCH_DATASHEET: FETCH_DATASHEET,
    KiCadAction.APPROVE_STEP: APPROVE_STEP,
    KiCadAction.RENDER: RENDER,
    KiCadAction.INSPECT_SCHEMATIC: INSPECT_SCHEMATIC,
    KiCadAction.SELECT: SELECT,
    KiCadAction.FIND_PART: FIND_PART,
    KiCadAction.ADD_PART: ADD_PART,
    KiCadAction.OPEN_IN_KICAD: OPEN_IN_KICAD,
    KiCadAction.TAKE_EDITS: TAKE_EDITS,
    KiCadAction.SWAP_PART: SWAP_PART,
    KiCadAction.ADD_PASSIVE: ADD_PASSIVE,
    KiCadAction.PART_FACTS: PART_FACTS,
    KiCadAction.CHANGE_ORDER: CHANGE_ORDER,
    KiCadAction.SAVE_LIBRARY: SAVE_LIBRARY,
    KiCadAction.SET_MODEL: SET_MODEL,
    KiCadAction.CHECK_STOCK: CHECK_STOCK,
    KiCadAction.COMPARE_PARTS: COMPARE_PARTS,
    KiCadAction.SEARCH_JLC: SEARCH_JLC,
    KiCadAction.ADD_ALTERNATIVE: ADD_ALTERNATIVE,
    KiCadAction.START_IMPORT: START_IMPORT,
    KiCadAction.MATCH_PASSIVES: MATCH_PASSIVES,
    KiCadAction.TAKE_IMPORT_PARTS: TAKE_IMPORT_PARTS,
}
# What changes nothing of Friedl's: reads, and edits of her own work copies.
FREE_ACTIONS = tuple(item.value for item in (
    KiCadAction.INSPECT, KiCadAction.CHECK, KiCadAction.EDIT, KiCadAction.READ_REFERENCE,
    KiCadAction.ANALYSE_COPPER, KiCadAction.SIMULATE, KiCadAction.CHECK_LAYOUT,
    KiCadAction.MAKE_HIERARCHICAL, KiCadAction.COPY_LIBRARY, KiCadAction.FETCH_DATASHEET,
    KiCadAction.RENDER, KiCadAction.OPEN_IN_KICAD, KiCadAction.INSPECT_SCHEMATIC, KiCadAction.TAKE_EDITS,
    KiCadAction.SELECT, KiCadAction.FIND_PART, KiCadAction.ADD_PART, KiCadAction.SWAP_PART,
    KiCadAction.ADD_PASSIVE, KiCadAction.PART_FACTS, KiCadAction.CHANGE_ORDER, KiCadAction.SAVE_LIBRARY,
    KiCadAction.SET_MODEL, KiCadAction.CHECK_STOCK, KiCadAction.SEARCH_JLC, KiCadAction.ADD_ALTERNATIVE,
    KiCadAction.COMPARE_PARTS, KiCadAction.START_IMPORT, KiCadAction.MATCH_PASSIVES,
    KiCadAction.TAKE_IMPORT_PARTS))
# Free calls: every free action, and an export without drop-ins (1 Dec: an export needs no yes; a
# drop-in on a build does). A routing approval does not exist (D-085) and is refused: as a read it
# never takes his yes, which a later write_back needs.
FREE_WHEN = (tuple((('action', name),) for name in FREE_ACTIONS)
             + ((('action', 'export'), ('substitutes', None)),))
KICAD = 'kicad'
FAILURES += ('board_unavailable', 'section_failed', 'section_too_large', 'document_unavailable',
             'page_failed')

# One schema for every action's fields. A name two actions define differently (add_part's pins
# and part_facts' pins; check_layout's footprint name and add_part's footprint spec) is left
# open here and checked by its own action's contract in invoke: a plain update() let the last
# definition win, and every add_part with pin types was refused (1 Dec: 14 hand-built edits).
_FIELDS = {}
for _definition in CONTRACTS.values():
    for _name, _schema in _definition.input_schema.properties.items():
        _FIELDS[_name] = (_schema if _FIELDS.get(_name, _schema) == _schema
                          else StructuredSchema(ValueKind.ANY))

DEFINITION = CapabilityDefinition(KICAD,
    "KiCad PCB or schematic: inspect the board, read the part's datasheet in the project's "
    'datasheets folder (read_reference) before judging or searching the web, show layout '
    'findings with show_on_screen. inspect gives every part with its value and part number, '
    'nets and keep-outs; read_reference reads PDFs page by page. Then edit a work copy, '
    'check it (DRC), analyse copper, simulate a circuit, export manufacturing files or apply '
    'an approved copy to his project. action names which; its fields are listed per action '
    'below. A board job stops for his yes on the schematic, then on the placement, then on one '
    'change_order that writes it all back (D-085). '
    'write_back, approve_step, confirm_layout_readings and an export with substitutes need his '
    'approval of the exact call; every other action is free, save_library and export included '
    '(an export goes into a new folder and never overwrites). Each action below lists its fields and the ones it requires. ' + ' '.join(
        f'[{name.value}] fields: {", ".join(definition.input_schema.properties) or "none"}; '
        f'required: {", ".join(definition.input_schema.required) or "none"}. {definition.purpose}'
        for name, definition in CONTRACTS.items()),
    StructuredSchema(ValueKind.OBJECT, {'action': S, **_FIELDS}, ('action',), extra_properties=False),
    obj({'action': S, 'result': MAP, 'image_sha256s': array(S)}, ('action', 'result')),
    SideEffect.EFFECTFUL, FAILURES,
    trace_fields=('action',),
    # A routing approval does not exist (D-085) and is refused: as a read it never takes his yes,
    # which a later write_back needs (1 Dec: "approve the routing" spent it and write_back was refused).
    read_only_when=FREE_WHEN + ((('action', KiCadAction.APPROVE_STEP.value), ('step', 'routing')),),
)
DEFINITIONS = (DEFINITION,)


def definition_for(actions):
    """The kicad capability as an agent holding only these actions reads it (D-083).

    The same capability and dispatch; only the description lists less, so an
    agent re-reads its own actions at every step and not all of hers.
    """
    chosen = {name: definition for name, definition in CONTRACTS.items() if name.value in actions}
    return replace(DEFINITION, purpose=(
        "KiCad PCB or schematic, on your work copies. action names which; each action below lists "
        "its fields and the ones it requires. " + ' '.join(
            f'[{name.value}] fields: {", ".join(definition.input_schema.properties) or "none"}; '
            f'required: {", ".join(definition.input_schema.required) or "none"}. {definition.purpose}'
            for name, definition in chosen.items())))


def build_kicad_executors(provider, call_id_source):
    methods = {KiCadAction.INSPECT: provider.inspect, KiCadAction.CHECK: provider.check,
               KiCadAction.EDIT: provider.edit, KiCadAction.EXPORT: provider.export,
               KiCadAction.READ_REFERENCE: provider.read_reference,
               KiCadAction.WRITE_BACK: provider.write_back,
               KiCadAction.ANALYSE_COPPER: provider.analyse_copper,
               KiCadAction.SIMULATE: provider.simulate_circuit,
               KiCadAction.CHECK_LAYOUT: provider.check_layout,
               KiCadAction.CONFIRM_LAYOUT_READINGS: provider.confirm_layout_readings,
               KiCadAction.MAKE_HIERARCHICAL: provider.make_hierarchical,
               KiCadAction.COPY_LIBRARY: provider.copy_library,
               KiCadAction.FETCH_DATASHEET: provider.fetch_datasheet,
               KiCadAction.APPROVE_STEP: provider.approve_step,
               KiCadAction.RENDER: provider.render,
               KiCadAction.INSPECT_SCHEMATIC: provider.inspect_schematic,
               KiCadAction.SELECT: provider.select,
               KiCadAction.FIND_PART: provider.find_part,
               KiCadAction.ADD_PART: provider.add_part,
               KiCadAction.OPEN_IN_KICAD: provider.open_in_kicad,
               KiCadAction.TAKE_EDITS: provider.take_edits,
               KiCadAction.SWAP_PART: provider.swap_part,
               KiCadAction.START_IMPORT: provider.start_import,
               KiCadAction.MATCH_PASSIVES: provider.match_passives,
               KiCadAction.TAKE_IMPORT_PARTS: provider.take_import_parts,
               KiCadAction.ADD_PASSIVE: provider.add_passive,
               KiCadAction.PART_FACTS: provider.part_facts,
               KiCadAction.CHANGE_ORDER: provider.change_order,
               KiCadAction.SAVE_LIBRARY: provider.save_library,
               KiCadAction.SET_MODEL: provider.set_model,
               KiCadAction.CHECK_STOCK: provider.check_stock,
               KiCadAction.COMPARE_PARTS: provider.compare_parts,
               KiCadAction.SEARCH_JLC: provider.search_jlc,
               KiCadAction.ADD_ALTERNATIVE: provider.add_alternative}

    def invoke(arguments):
        code = 'arguments_unusable'
        failure = {}
        try:
            action = KiCadAction(arguments.get('action'))
        except ValueError:
            action = None
        contract = CONTRACTS.get(action)
        values = {key: value for key, value in arguments.items() if key != 'action'}
        if contract is not None and contract.input_schema.accepts(values):
            try:
                result = methods[action](values)
                if not contract.output_schema.accepts(result):
                    raise ValueError('invalid_report')
                envelope = {'action': action.value, 'result': result}
                if action == KiCadAction.EDIT:
                    digests = [i['image_sha256'] for i in result['change_report'].get('drawings', ())
                               if 'image_sha256' in i]
                    if digests:
                        envelope['image_sha256s'] = digests
                return CapabilityResult(call_id_source(), KICAD, CapabilityResultState.SUCCEEDED, envelope)
            except Exception as error:
                code = (str(error) if str(error) in FAILURES else
                        'unsupported_project' if isinstance(error, (KeyError, ValueError, TypeError, IndexError))
                        else 'unavailable')
                recovery = getattr(error, 'recovery', None)
                if recovery is not None:
                    failure['recovery'] = recovery
                elif str(error) not in FAILURES:
                    # An unexpected fault says what it was, so it is not guessed at
                    # (15 Nov: seven bare unsupported_project replies in a row).
                    failure['fault'] = ('%s: %s' % (type(error).__name__, error))[:300]
                # Every refusal says the way forward (P0026 rerun, 4 Dec 2026).
                given = failure.get('recovery') if isinstance(failure.get('recovery'), Mapping) else {}
                if not given.get('detail'):
                    failure['recovery'] = {**given, 'detail': NEXT_STEPS.get(code, NEXT_STEPS['unavailable'])}
        elif contract is None:
            failure['reason'] = 'action must be one of ' + ', '.join(item.value for item in KiCadAction)
        else:
            # Which fields are wrong, so they are not guessed at (16 Nov: a dozen bare
            # arguments_unusable replies, mostly project_dir or original sent where they are not taken).
            schema = contract.input_schema
            allowed = sorted(getattr(schema, 'properties', {}) or {})
            unknown = sorted(set(values) - set(allowed))
            missing = sorted(set(getattr(schema, 'required', ()) or ()) - set(values))
            parts = []
            if unknown:
                parts.append('not taken by %s: %s' % (action.value, ', '.join(unknown)))
            if missing:
                parts.append('needed: %s' % ', '.join(missing))
            if not parts:
                parts.append('a field has the wrong type')
            failure['recovery'] = {'detail': '; '.join(parts) + '. %s takes: %s' % (action.value, ', '.join(allowed))}
        return CapabilityResult(call_id_source(), KICAD, CapabilityResultState.FAILED,
                                failure=dict(failure, code=code))
    return {KICAD: invoke}
