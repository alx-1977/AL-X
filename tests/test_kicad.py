"""D-058: isolated board mechanics, bounded files and exact write authority."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
from kicad_actions import kicad_call  # noqa: E402
import json
import shutil
import os
import pwd
from datetime import UTC, datetime, timedelta
from pathlib import Path
import sys
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from alx.bootstrap.kicad import build_kicad_runtime
from alx.capabilities import CapabilityBroker, CapabilityRegistry
from alx.config.settings import KiCadSettings, ConfigurationError
from alx.contracts import (Approval, ApprovalScope, ApprovalLifecycle, CapabilityCall,
                           CapabilityResultState, SideEffect)
from alx.core.model_reasoner import _capability_details, _catalogue_payload
from alx.providers.coding_process import kicad_containment_available as REAL_CONTAINMENT, run_kicad_cli
from alx.providers.kicad import KiCadProvider, KiCadError, inventory, board_facts, structural_diff
from alx.safety import AuthorityContext, SafetyGate
from alx.tools.kicad import DEFINITIONS


BOARD = '''(kicad_pcb
  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "B.Fab" user) (50 "User.1" user))
  (gr_line (start 0 0) (end 1 1) (layer "B.Fab") (uuid "graphic-id"))
  (footprint "Test:Small"
    (uuid "footprint-id")
    (property "Reference" "U1" (layer "F.SilkS")
      (effects (font (size 0.5 0.7) (thickness 0.08))))
    (pad "1" smd rect (at 1 2) (size 1 1) (layers "F.Cu") (uuid "pad-id")))
  (gr_text "copper" (layer "F.Cu") (effects (font (size 0.4 0.4) (thickness 0.05))))
  (segment (start 1 2) (end 3 4) (width 0.25) (layer "F.Cu")))'''
PROJECT = {'board': {'design_settings': {'rules': {'silk_text_height': 1,
    'silk_text_thickness': 0.15}, 'rule_severities': {'clearance': 'error'}}},
    'unrelated': {'keep': True}}


EDIT_SCRIPT = '''
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text().replace('(size 0.5 0.7)', '(size 1 1)').replace('(layer "B.Fab")', '(layer "User.1")'))
'''
TWO_FILE_SCRIPT = r'''
p.with_suffix('.kicad_pro').write_text(p.with_suffix('.kicad_pro').read_text() + '\n')
'''


class BoardFactsTests(unittest.TestCase):
    def test_layer_move_uses_direct_uuid_and_saved_layer_name(self):
        before = '''(kicad_pcb
          (layers (5 "F.SilkS" user "F.Silkscreen") (50 "User.1" user))
          (gr_line (start 0 0) (end 1 1)
            (layer "F.SilkS") (uuid "graphic-id"))
          (footprint "Test:Nested"
            (property "Reference" "U1" (layer "F.SilkS") (uuid "property-id"))
            (layer "F.Cu") (uuid "footprint-id")))'''
        after = '''(kicad_pcb
          (layers (5 "F.SilkS" user "F.Silkscreen") (50 "User.1" user))
          (footprint "Test:Nested"
            (property "Reference" "U1" (layer "F.SilkS") (uuid "property-id"))
            (layer "F.Cu") (uuid "footprint-id"))
          (gr_line (start 0 0) (end 1 1)
            (layer "User.1") (uuid "graphic-id")))'''
        left, right = board_facts(before), board_facts(after)
        self.assertEqual(left['items']['footprint-id']['layers'], ['F.Cu'])
        self.assertEqual(left['items']['property-id']['layers'], ['F.SilkS'])
        report = structural_diff(left, right)
        self.assertEqual(report['layer_moves'], [{
            'id': 'graphic-id', 'kind': 'gr_line',
            'before': ['F.SilkS'], 'after': ['User.1']}])
        self.assertEqual(report['items_added'], [])
        self.assertEqual(report['items_removed'], [])
        self.assertEqual(report['per_layer_before']['F.SilkS'], 2)
        self.assertEqual(report['per_layer_after']['F.SilkS'], 1)
        self.assertEqual(report['per_layer_after']['User.1'], 1)


class KiCadTests(unittest.TestCase):
    def setUp(self):
        # Unit tests replace the sandboxed runner, so they run on any OS;
        # the fail-closed check itself is tested against the real function.
        containment = patch('alx.providers.coding_process.kicad_containment_available', return_value=True)
        containment.start()
        self.addCleanup(containment.stop)
        self.temp = tempfile.TemporaryDirectory(dir=tempfile.gettempdir())
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.design = self.root / 'designs'
        self.project = self.design / 'board'
        self.project.mkdir(parents=True)
        (self.project / 'test.kicad_pcb').write_text(BOARD)
        (self.project / 'test.kicad_pro').write_text(json.dumps(PROJECT))
        self.environment = {
            'ALX_KICAD_DESIGN_ROOTS': str(self.design),
        }
        self.storage = self.root / 'storage'
        self.calls = []
        self.runtime = build_kicad_runtime(lambda: 'call', self.environment, self.storage, self.run_cli)
        self.settings = KiCadSettings.from_environment(self.environment, self.storage)

    def execute_cli(self, executable, arguments):
        return self.run_cli([executable, *arguments])

    def run_cli(self, argv, **kwargs):
        self.calls.append(argv)
        if argv[0] == '/usr/bin/sandbox-exec':
            import contextlib
            import io
            out, err = io.StringIO(), io.StringIO()
            # The tested helpers ahead of every script import pcbnew at the top;
            # here a stand-in carries only the layer numbers they read at load.
            fake_pcbnew = SimpleNamespace(F_Cu=0, B_Cu=31, F_SilkS=37, B_SilkS=36, F_Fab=49, B_Fab=48,
                                          F_CrtYd=47, B_CrtYd=46)
            with patch.object(sys, 'argv', [argv[-2], argv[-1]]), patch.dict(sys.modules, {'pcbnew': fake_pcbnew}), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                exec(compile(Path(argv[-2]).read_text(), argv[-2], 'exec'), {})
            return SimpleNamespace(returncode=0, stdout=out.getvalue(), stderr=err.getvalue())
        if argv[1:4] == ['sch', 'export', 'netlist']:
            target = Path(argv[argv.index('--output') + 1])
            nets = self.netlists.pop(0) if getattr(self, 'netlists', None) else [('N1', 'R1', '1')]
            target.write_text('(export (components ' + ' '.join(
                f'(comp (libsource (lib "Lib") (part "Test")) (ref "{ref}") (value "10k") (footprint "R_0603"))'
                for ref in sorted({ref for _name, ref, _pin in nets})) + ') (nets ' + ' '.join(
                f'(net\n(code "1") (name "{name}") (node (ref "{ref}") (pin "{pin}")))'
                for name, ref, pin in nets) + '))')
            return SimpleNamespace(returncode=0)
        if argv[2:4] == ['export', 'pdf']:
            self.exported = getattr(self, 'exported', []) + [argv]
            Path(argv[argv.index('--output') + 1]).write_bytes(b'%PDF-1.7 /Type /Pages /Type /Page /Type /Page')
            return SimpleNamespace(returncode=0)
        if argv[1:3] == ['sch', 'erc']:
            target = Path(argv[argv.index('--output') + 1])
            target.write_text(json.dumps(getattr(self, 'erc_report', None) or {'sheets': [
                {'path': '/', 'violations': [
                    {'type': 'pin_not_connected', 'severity': 'error', 'description': 'Pin not connected',
                     'items': [{'description': 'Symbol C62 Pin 2 [Passive, Line]', 'pos': {'x': 1, 'y': 2}}]},
                    {'type': 'endpoint_off_grid', 'severity': 'warning', 'description': 'Off grid',
                     'items': [{'description': 'Wire', 'pos': {'x': 3, 'y': 4}}]}]}]}))
            return SimpleNamespace(returncode=0)
        board = Path(argv[-1])
        self.assertTrue(board.is_relative_to(self.storage))
        self.assertFalse(board.is_relative_to(self.project))
        target = Path(argv[argv.index('--output') + 1])
        if argv[2] == 'drc' and getattr(self, 'report', None) is not None:
            target.write_text(json.dumps(self.report))
        elif argv[2] == 'drc':
            self.assertEqual(argv[3:7], ['--format', 'json', '--severity-all', '--refill-zones'])
            pro = json.loads(board.with_suffix('.kicad_pro').read_text())
            ignored = pro['board']['design_settings']['rule_severities'].get('lib_footprint_mismatch') == 'ignore'
            finding = {'type': 'lib_footprint_mismatch', 'severity': 'warning',
                       'description': 'Mismatch', 'items': [{'uuid': 'pad-id',
                       'description': 'Pad 1 of U1', 'pos': {'x': 1.0, 'y': 2.0}}]}
            target.write_text(json.dumps({'violations': [] if ignored else [finding],
                'unconnected_items': [dict(finding, type='unconnected_items', severity='error')],
                'schematic_parity': []}))
        else:
            self.assertEqual(argv[1:4], ['pcb', 'export', 'svg'])
            (target / 'front.svg').write_text('<svg/>')
        return SimpleNamespace(returncode=0)

    def call(self, name, **arguments):
        if name == 'edit_kicad_work_copy' and 'script' in arguments:
            arguments.setdefault('intent', [])
        if name == 'approve_step' and arguments.get('work_copy_id'):
            # He approves what he was shown (17 Nov): the copy is opened for him first.
            self.shown(arguments['work_copy_id'], 'schematic' if arguments.get('step') == 'schematic' else 'board')
        if name == 'write_back_kicad_board' and 'change_order_id' not in arguments and arguments.get('work_copy_id'):
            # His one yes is to the change order of what he was shown (D-085).
            order = self.change_order(arguments['work_copy_id'])
            if order is not None:
                arguments['change_order_id'] = order['change_order_id']
        return kicad_call(self.runtime.executors, name, arguments)

    def ordered(self, args):
        """Write-back arguments with the change order of their revision (D-085)."""
        return dict(args, change_order_id=self.change_order(args['work_copy_id'])['change_order_id'])

    def change_order(self, work_copy_id, **arguments):
        self.shown(work_copy_id, 'board')
        result = kicad_call(self.runtime.executors, 'change_order', {'work_copy_id': work_copy_id, **arguments})
        return result.values if result.state == CapabilityResultState.SUCCEEDED else None

    def shown(self, work_copy_id, what='board'):
        provider = self.runtime.provider
        provider.render_folder = self.root / 'renders'
        provider.viewer_settle_seconds = 0
        provider.open_viewer = lambda what, path, index: type('V', (), {'terminate': lambda self: None})()
        provider.capture_screen = lambda target: Path(target).write_bytes(b'png')
        return kicad_call(self.runtime.executors, 'open_in_kicad', {'work_copy_id': work_copy_id, 'what': what})

    def test_a_step_is_approved_only_on_a_view_that_opened_and_shows_that_step(self):
        """18 Nov review: a failed launch, or a schematic view, counted as showing him the board."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))')
        checked = self.check()
        moved = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.MOVE_U1)
        self.shown(moved['work_copy_id'], 'schematic')
        wrong = kicad_call(self.runtime.executors, 'approve_step', {
            'step': 'placement', 'work_copy_id': moved['work_copy_id'],
            'work_copy_revision': moved['work_copy_revision']})
        self.assertEqual(wrong.state, CapabilityResultState.FAILED)
        self.assertIn('approved on the board', wrong.failure['recovery']['detail'])
        provider = self.runtime.provider

        def broken(what, path, index):
            raise OSError('KiCad did not start')
        provider.open_viewer = broken
        failed = kicad_call(self.runtime.executors, 'open_in_kicad',
                            {'work_copy_id': moved['work_copy_id'], 'what': 'board'})
        self.assertEqual(failed.state, CapabilityResultState.FAILED)
        root, meta = provider._load(moved['work_copy_id'])
        self.assertEqual(meta['view']['what'], 'schematic')

    def test_a_view_counts_only_once_the_screen_was_taken(self):
        """19 Nov recheck: a failed screen capture still marked the revision as shown."""
        checked = self.check()
        self.shown(checked['work_copy_id'], 'board')
        self.runtime.provider.capture_screen = lambda target: None
        failed = kicad_call(self.runtime.executors, 'open_in_kicad', {'work_copy_id': checked['work_copy_id'],
                                                                      'what': 'board'})
        self.assertIn('screen could not be taken', failed.failure['recovery']['detail'])
        # The window is still tracked: an edit he saves there is protected, but it is not "shown".
        root = self.runtime.provider._load(checked['work_copy_id'])[0]
        window = next((root / 'views').glob('*/amended/test.kicad_pcb'))
        window.write_text(BOARD.replace('(kicad_pcb', '(kicad_pcb ', 1))
        self.runtime.provider.capture_screen = lambda target: Path(target).write_bytes(b'png')
        again = kicad_call(self.runtime.executors, 'open_in_kicad', {'work_copy_id': checked['work_copy_id'],
                                                                     'what': 'board'})
        self.assertIn('take_edits first', again.failure['recovery']['detail'])

    def test_an_edit_he_saved_in_the_window_is_taken_before_approval(self):
        """19 Nov recheck: the approval covered the board before his saved adjustment; a KiCad lock
        file alone counted as an edit."""
        checked = self.check()
        window = Path(self.shown(checked['work_copy_id'], 'board').values['opened'][0])
        # A lock file while the window is open is not an edit: a new window opens.
        (window.parent / ('~' + window.name + '.lck')).write_text('{}')
        window = Path(self.shown(checked['work_copy_id'], 'board').values['opened'][0])
        window.write_text(BOARD.replace('(kicad_pcb', '(kicad_pcb ', 1))
        refused = kicad_call(self.runtime.executors, 'approve_step', {
            'step': 'placement', 'work_copy_id': checked['work_copy_id'],
            'work_copy_revision': checked['work_copy_revision']})
        self.assertIn('take_edits first', refused.failure['recovery']['detail'])

    def test_a_step_is_approved_only_once_he_was_shown_that_version(self):
        checked = self.check()
        moved = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.MOVE_U1)
        unshown = kicad_call(self.runtime.executors, 'approve_step', {
            'step': 'placement', 'work_copy_id': moved['work_copy_id'],
            'work_copy_revision': moved['work_copy_revision']})
        self.assertEqual(unshown.state, CapabilityResultState.FAILED)
        self.assertIn('open_in_kicad', unshown.failure['recovery']['detail'])
        self.success('approve_step', step='placement', work_copy_id=moved['work_copy_id'],
                     work_copy_revision=moved['work_copy_revision'])

    def test_the_routing_has_no_approval_of_its_own(self):
        """D-085: the routing goes to him in the change order; the schematic and placement stops stay."""
        checked = self.check()
        refused = self.call('approve_step', step='routing', work_copy_id=checked['work_copy_id'],
                            work_copy_revision=checked['work_copy_revision'])
        self.assertEqual(refused.failure['code'], 'arguments_unusable')
        self.assertIn('change order', refused.failure['recovery']['detail'])
        # Refused as a read: it never takes his yes, which the write_back needs (1 Dec).
        from alx.contracts import SideEffect
        from alx.tools.kicad import DEFINITION
        self.assertIs(DEFINITION.effect_for({'action': 'approve_step', 'step': 'routing'}), SideEffect.NONE)
        self.assertIs(DEFINITION.effect_for({'action': 'approve_step', 'step': 'placement'}), SideEffect.EFFECTFUL)

    def success(self, name, **arguments):
        result = self.call(name, **arguments)
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
        return result.values

    def failure(self, code, name, **arguments):
        result = self.call(name, **arguments)
        self.assertEqual(result.state, CapabilityResultState.FAILED)
        self.assertEqual(result.failure['code'], code)

    def check(self):
        return self.success('check_kicad_board', project_dir=str(self.project))

    def test_one_kicad_capability_reads_freely_and_changes_with_approval(self):
        """D-074: one capability; write_back changes his project. An export into a new folder
        needs no yes (D-085, 1 Dec)."""
        from alx.contracts.capabilities import arguments_match
        registry = CapabilityRegistry(self.runtime.definitions)
        self.assertEqual([d.capability_id for d in registry.list_definitions()], ['kicad'])
        self.assertEqual(set(self.runtime.executors), {'kicad'})
        payload = json.loads(_catalogue_payload(self.runtime.definitions))
        [line] = payload['capabilities']
        # Her always-present line: the board, the project's own datasheet
        # before judging or the web, and findings on screen (2026-11-09).
        self.assertEqual(
            line['purpose'],
            "KiCad PCB or schematic: inspect the board, read the part's datasheet in the "
            "project's datasheets folder (read_reference) before judging or searching the "
            "web, show layout findings with show_on_screen.")
        self.assertLessEqual(len(line['purpose']), 200)
        definition = DEFINITIONS[0]
        policy = self.runtime.policies['kicad']
        for action in ('inspect', 'check', 'edit', 'read_reference', 'analyse_copper', 'simulate', 'export'):
            self.assertIs(definition.effect_for({'action': action}), SideEffect.NONE)
            self.assertTrue(arguments_match(policy.approval_exempt_when, {'action': action}))
        for action in ('write_back',):
            self.assertIs(definition.effect_for({'action': action}), SideEffect.EFFECTFUL)
            self.assertFalse(arguments_match(policy.approval_exempt_when, {'action': action}))
        live = (Path(__file__).parents[1] / 'src/alx/bootstrap/live_voice.py').read_text()
        self.assertEqual(live.count('kicad_runtime = build_kicad_runtime('), 1)

    def test_write_back_catalogue_describes_partial_failure_recovery(self):
        payload = json.loads(_capability_details(self.runtime.definitions, ['kicad']))
        description = next(d['purpose'] for d in payload['capabilities'] if d['id'] == 'kicad')
        description = description[description.index('[write_back]'):]
        self.assertNotIn('rolls back on failure', description)
        self.assertIn('already replaced files may remain', description)
        self.assertIn('returned backups and evidence', description)
        self.assertIn('no automatic undo', description)

    def test_a_check_result_is_bounded_per_check_type(self):
        """D-057a: a full DRC report rode on every later Core call."""
        from alx.providers import kicad as provider
        def finding(kind, severity, index, items):
            return {'type': kind, 'severity': severity, 'description': f'{kind} {index}',
                    'items': [{'description': f'item {index}.{n}', 'pos': {'x': 1.0, 'y': 2.0}}
                              for n in range(items)]}
        real = provider.FINDINGS_PER_CHECK_TYPE + 3
        noise = provider.NOISE_EXAMPLES + 4
        self.report = {
            'violations': [finding('clearance', 'error', i, provider.ITEMS_PER_FINDING + 2)
                           for i in range(real)]
                          + [finding('lib_footprint_mismatch', 'warning', i, 1) for i in range(noise)],
            'unconnected_items': [], 'schematic_parity': []}
        result = self.check()
        groups = {group['check_type']: group for group in result['violations']}
        clearance, mismatch = groups['clearance'], groups['lib_footprint_mismatch']
        self.assertFalse(clearance['noise'])
        self.assertTrue(mismatch['noise'])
        self.assertEqual(clearance['count'], real)
        self.assertEqual([f['description'] for f in clearance['findings']],
                         [f'clearance {i}' for i in range(provider.FINDINGS_PER_CHECK_TYPE)])
        self.assertEqual(clearance['omitted_findings'], 3)
        self.assertEqual([i['description'] for i in clearance['findings'][0]['items']],
                         [f'item 0.{n}' for n in range(provider.ITEMS_PER_FINDING)])
        self.assertEqual(mismatch['count'], noise)
        self.assertEqual(len(mismatch['findings']), provider.NOISE_EXAMPLES)
        self.assertEqual(mismatch['omitted_findings'], 4)
        self.assertEqual(result['totals'],
                         {'error': real, 'warning': noise, 'ignore': 0, 'total': real + noise})

    def test_copy_only_grouping_and_restart(self):
        original = inventory(self.project)
        result = self.check()
        self.assertEqual(inventory(self.project), original)
        group = result['violations'][0]
        self.assertEqual((group['check_type'], group['count'], group['noise']),
                         ('lib_footprint_mismatch', 1, True))
        item = group['findings'][0]['items'][0]
        self.assertEqual((item['designator'], item['pad_number']), ('U1', '1'))
        self.assertEqual(item['position'], {'x': 1.0, 'y': 2.0})
        self.assertFalse(result['unconnected_items'][0]['noise'])
        self.assertEqual(result['totals']['total'], 2)
        restarted = KiCadProvider(self.settings, self.execute_cli)
        self.assertEqual(restarted._load(result['work_copy_id'])[1]['source'], str(self.project))

    def test_paths_credentials_symlinks_and_ambiguous_boards(self):
        self.failure('path_denied', 'check_kicad_board', project_dir=str(self.root))
        for name in ('.env', 'nested/credentials.json', 'cert.key', '.alx/state'):
            path = self.project / name
            path.parent.mkdir(exist_ok=True)
            path.write_text('private')
            self.failure('path_denied', 'check_kicad_board', project_dir=str(self.project))
            path.unlink()
            if path.parent != self.project:
                path.parent.rmdir()
        link = self.project / 'escape'
        link.symlink_to(self.root, target_is_directory=True)
        self.failure('path_denied', 'check_kicad_board', project_dir=str(self.project))
        link.unlink()
        (self.project / 'second.kicad_pcb').write_text(BOARD)
        self.failure('unsupported_project', 'check_kicad_board', project_dir=str(self.project))
        self.assertEqual(self.calls, [])


    def test_kicads_own_save_history_is_skipped_and_git_elsewhere_still_refused(self):
        """2026-11-05: KiCad's `.history/.git` made Friedl's saved project look
        like a credential path, and every check of it was refused."""
        history = self.project / '.history' / '.git'
        history.mkdir(parents=True)
        (history / 'config').write_text('[core]')
        checked = self.check()
        copy = self.storage / 'kicad.nosync' / checked['work_copy_id'] / 'project'
        self.assertTrue((copy / 'test.kicad_pcb').exists())
        self.assertFalse((copy / '.history').exists())
        # KiCad saving its history meanwhile does not block writing back.
        fixed = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                             script=EDIT_SCRIPT)
        (history / 'HEAD').write_text('ref: refs/heads/master')
        self.success('write_back_kicad_board', **self.write_args(fixed))
        # Exports cannot be put into it (review of #208), and it is never entered.
        self.failure('path_denied', 'export_kicad_manufacturing', work_copy_id=checked['work_copy_id'],
                     work_copy_revision=fixed['work_copy_revision'], output_dir='.history/gerbers')
        from unittest.mock import patch as patched
        import os as os_module
        entered = []
        real_walk = os_module.walk

        def watching(top, *args, **kwargs):
            for directory, folders, files in real_walk(top, *args, **kwargs):
                entered.append(Path(directory).name)
                yield directory, folders, files
        with patched('alx.providers.kicad.os.walk', watching):
            self.check()
        self.assertNotIn('.history', entered)
        self.assertNotIn('.git', entered)
        # Only that one folder at the top of the design is skipped.
        for name in ('.git/config', 'sub/.history/.git/config', '.history-old/.git/config'):
            path = self.project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('[core]')
            with self.subTest(name=name):
                self.failure('path_denied', 'check_kicad_board', project_dir=str(self.project))
            import shutil
            shutil.rmtree(self.project / name.split('/')[0])

    def test_cli_failure_diagnostics_never_include_board_content(self):
        private = '(gr_text "private board text")'
        for outcome in (SimpleNamespace(returncode=2, stderr=private),
                        subprocess.TimeoutExpired('kicad-cli', 600, stderr=private)):
            execute = Mock(**({'side_effect': outcome} if isinstance(outcome, Exception)
                              else {'return_value': outcome}))
            provider = KiCadProvider(self.settings, execute)
            with self.assertLogs('alx.providers.kicad', level='WARNING') as logs:
                with self.assertRaises(KiCadError):
                    provider._run('pcb', 'export', 'svg')
            self.assertNotIn(private, str(logs.output))
            self.assertTrue(all(record.exc_info is None for record in logs.records))


    def fixed(self):
        checked = self.check()
        return self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                            script=EDIT_SCRIPT)

    def write_args(self, result):
        return {'work_copy_id': result['work_copy_id'], 'work_copy_revision': result['work_copy_revision'],
                'project_dir': str(self.project)}

    def test_what_kicad_keeps_beside_the_design_is_never_copied_or_compared(self):
        """2026-11-12: backups bloated every work copy; a settings rewrite refused write-backs."""
        (self.project / 'backups').mkdir()
        (self.project / 'backups' / 'test-2026-11-12_100000.zip').write_bytes(b'zip')
        (self.project / 'test-backups').mkdir()
        (self.project / 'test-backups' / 'old.zip').write_bytes(b'zip')
        (self.project / 'test.kicad_prl').write_text('{"board": {"active_layer": 0}}')
        result = self.fixed()
        root = self.storage / 'kicad.nosync' / result['work_copy_id'] / 'project'
        self.assertFalse((root / 'backups').exists())
        self.assertFalse((root / 'test-backups').exists())
        self.assertFalse((root / 'test.kicad_prl').exists())
        # KiCad rewriting its settings or adding a backup is not a changed board.
        (self.project / 'test.kicad_prl').write_text('{"board": {"active_layer": 31}}')
        (self.project / 'backups' / 'test-2026-11-12_110000.zip').write_bytes(b'zip2')
        from alx.providers.kicad import design_inventory, not_design
        self.assertEqual({path.name for path in not_design(self.project)},
                         {'.history', 'backups', 'test-backups', 'test.kicad_prl'})
        names = set(design_inventory(self.project))
        self.assertIn('test.kicad_pcb', names)
        self.assertFalse(any(name.startswith(('backups', 'test-backups')) or name == 'test.kicad_prl'
                             for name in names))
        written = self.success('write_back_kicad_board', **self.write_args(result))
        self.assertTrue(written)
        # His settings file and backups are untouched by the write-back.
        self.assertEqual((self.project / 'test.kicad_prl').read_text(), '{"board": {"active_layer": 31}}')
        self.assertTrue((self.project / 'backups' / 'test-2026-11-12_110000.zip').exists())

    def test_common_script_failures_say_what_they_mean(self):
        """2026-11-13: DRC run from inside a script, and a guessed pcbnew name, five times."""
        from alx.providers.kicad import script_hint
        self.assertIn('action check', script_hint('PermissionError: [Errno 1] Operation not permitted'))
        # 1 Dec: a file outside the copy is not a DRC run.
        self.assertIn('set_model', script_hint("PermissionError: [Errno 1] Operation not permitted: '/x/Parts-Inbox/a.stp'"))
        self.assertIn('set_field', script_hint("AttributeError: 'FOOTPRINT' object has no attribute 'GetFieldByName'"))
        self.assertEqual(script_hint('ValueError: mine'), '')

    def test_a_kicad_crash_is_reported_as_a_crash_with_its_usual_cause(self):
        checked = self.check()
        original = self.run_cli

        def crash(argv, **kwargs):
            if argv[0] == '/usr/bin/sandbox-exec':
                return SimpleNamespace(returncode=-11, stdout='', stderr='')
            return original(argv, **kwargs)
        self.runtime = build_kicad_runtime(lambda: 'call', self.environment, self.storage, crash)
        result = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.assertEqual(result.failure['code'], 'script_failed')
        self.assertIn('KiCad crashed', result.failure['recovery']['crashed'])
        self.assertIn('remove_graphic', result.failure['recovery']['crashed'])

    def test_every_edit_script_starts_with_the_tested_helpers(self):
        from alx.providers.kicad_helpers import HELPERS, NAMES, script_runner
        checked = self.check()
        seen = []
        original = self.run_cli

        def capture(argv, **kwargs):
            if argv[0] == '/usr/bin/sandbox-exec':
                seen.append(Path(argv[-2]).read_text())
            return original(argv, **kwargs)
        self.runtime = build_kicad_runtime(lambda: 'call', self.environment, self.storage, capture)
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.assertTrue(seen[0].startswith(HELPERS))
        self.assertIn(repr(EDIT_SCRIPT), seen[0])
        # Her script is compiled on its own: a __future__ import still runs
        # (review of 66c4b3b), and its line numbers are her own.
        future = 'from __future__ import annotations\nprint("ran", __name__)\nraise ValueError("x")\n'
        out = subprocess.run([sys.executable, '-c', 'import sys, types; sys.modules["pcbnew"] = '
                              'types.SimpleNamespace(F_Cu=0, B_Cu=31, F_SilkS=37, B_SilkS=36, F_Fab=49, '
                              'B_Fab=48, F_CrtYd=47, B_CrtYd=46); exec(sys.stdin.read())', 'board.kicad_pcb'],
                             input=HELPERS + script_runner(future), capture_output=True, text=True)
        self.assertIn('ran __main__', out.stdout)
        self.assertIn('File "script", line 3', out.stderr)
        description = (Path(__file__).parents[1] / 'src/alx/tools/kicad.py').read_text()
        for name in NAMES:
            if name not in ('mm', 'point', 'xy', 'layer'):
                self.assertIn(name, description)

    def test_a_copy_made_while_his_board_was_open_writes_back_once_it_is_closed(self):
        """29 Nov: P0009 was open in KiCad when the copy was made; its lock files were
        recorded, and once KiCad closed every write-back was refused as a changed original."""
        lock = self.project / '~test.kicad_pcb.lck'
        lock.write_text('open')
        result = self.fixed()
        root = self.storage / 'kicad.nosync' / result['work_copy_id']
        self.assertFalse((root / 'project' / lock.name).exists())
        self.assertNotIn(lock.name, json.loads((root / 'metadata.json').read_text())['hashes'])
        lock.unlink()
        self.success('write_back_kicad_board', **self.write_args(result))

    def test_a_copy_that_recorded_lock_files_still_writes_back(self):
        # Copies made before the fix hold the lock files in their records and their project.
        result = self.fixed()
        root = self.storage / 'kicad.nosync' / result['work_copy_id']
        meta = json.loads((root / 'metadata.json').read_text())
        meta['hashes']['~test.kicad_pcb.lck'] = 'f' * 64
        (root / 'metadata.json').write_text(json.dumps(meta))
        (root / 'project' / '~test.kicad_pcb.lck').write_text('open')
        self.success('write_back_kicad_board', **self.write_args(result))
        self.assertFalse((self.project / '~test.kicad_pcb.lck').exists())

    def test_a_copy_recorded_before_keepouts_were_placement_gets_its_originals_keepouts(self):
        # Review of #257: its record has no keepouts; they are read from his original as it was.
        from alx.providers.kicad_steps import keepouts_digest, rule_areas
        checked = self.check()
        provider = self.runtime.provider
        root, meta = provider._load(checked['work_copy_id'])
        recorded = dict(meta['original_steps'])
        self.assertIn('keepouts', recorded)
        recorded.pop('keepouts')
        (root / 'metadata.json').write_text(json.dumps(dict(meta, original_steps=recorded)))
        root, meta = provider._load(checked['work_copy_id'])
        board = (self.project / meta['board']).read_text()
        self.assertEqual(provider._original_steps(root, meta)['keepouts'], keepouts_digest(rule_areas(board)))

    def test_write_locks_original_inventory_and_revision_refusals(self):
        result = self.fixed()
        args = self.write_args(result)
        lock = self.project / '~test.kicad_pcb.lck'
        lock.write_text('open')
        self.failure('board_open', 'write_back_kicad_board', **args)
        lock.unlink()
        (self.project / 'new.txt').write_text('changed inventory')
        self.failure('original_changed', 'write_back_kicad_board', **args)
        (self.project / 'new.txt').unlink()
        (self.project / 'test.kicad_pcb').write_text(BOARD + '\n')
        self.failure('original_changed', 'write_back_kicad_board', **args)
        (self.project / 'test.kicad_pcb').write_text(BOARD)
        args['work_copy_revision'] = 'stale'
        self.failure('work_copy_changed', 'write_back_kicad_board', **args)

    def test_a_copy_goes_back_by_its_project_number_and_a_wrong_place_is_named(self):
        """27 Nov: his approved via fix, written back to "P0009", was refused with no reason."""
        provider = self.runtime.provider
        numbered = self.design / 'P0777-demo'
        shutil.copytree(self.project, numbered)
        self.assertTrue(provider._names_source('P0777', str(numbered.resolve())))
        self.assertFalse(provider._names_source('P0778', str(numbered.resolve())))
        self.assertTrue(provider._names_source(str(self.project), str(self.project.resolve())))
        args = dict(self.write_args(self.fixed()), project_dir=str(numbered))
        refused = self.call('write_back_kicad_board', **args)
        self.assertEqual(refused.failure['code'], 'path_denied')
        self.assertIn(str(self.project.resolve()), str(refused.failure['recovery']))

    def test_exact_broker_approval_backup_before_write_and_read_back(self):
        fixed = self.fixed()
        args = self.ordered(self.write_args(fixed))
        broker = CapabilityBroker(CapabilityRegistry(DEFINITIONS), SafetyGate(self.runtime.policies), self.runtime.executors)
        now = datetime.now(UTC)
        context = AuthorityContext('friedl', self.runtime.permissions, now)
        args = {'action': 'write_back', **args}
        call = CapabilityCall('call', 'kicad', args)
        self.assertEqual(broker.dispatch(call, context).state.value, 'rejected')
        self.assertEqual((self.project / 'test.kicad_pcb').read_text(), BOARD)
        approval = Approval('approved', ApprovalScope(call.capability_id, args),
                            ApprovalLifecycle.GRANTED, now + timedelta(minutes=1))
        context = AuthorityContext('friedl', self.runtime.permissions, now, (approval,))
        changed = dict(args, work_copy_revision='different')
        self.assertEqual(broker.dispatch(CapabilityCall('call', call.capability_id, changed, 'approved'), context).state.value, 'rejected')
        import shutil
        copy = shutil.copy2
        events = []
        def copying(source, target):
            events.append(str(target))
            if Path(target).is_relative_to(self.project):
                backups = list(self.settings.work_root.rglob('backups/*/test.kicad_pcb'))
                self.assertEqual(len(backups), 1)
                self.assertEqual(backups[0].read_text(), BOARD)
            return copy(source, target)
        with patch('alx.providers.kicad.shutil.copy2', side_effect=copying):
            outcome = broker.dispatch(CapabilityCall('call', call.capability_id, args, 'approved'), context)
        self.assertEqual(outcome.result.state, CapabilityResultState.SUCCEEDED, outcome.result.failure)
        self.assertTrue(outcome.result.values['result']['written'])
        self.assertIn('backups', events[0])
        self.assertIn('(size 1 1)', (self.project / 'test.kicad_pcb').read_text())
        self.assertFalse(any(p.suffix in ('.json', '.svg') for p in self.project.iterdir()))

    def test_invalid_work_ids_cli_and_reports(self):
        self.failure('path_denied', 'edit_kicad_work_copy', work_copy_id='../outside', script='pass')
        provider = KiCadProvider(self.settings, lambda *a, **k: SimpleNamespace(returncode=1))
        with self.assertRaisesRegex(KiCadError, 'cli_failed'):
            provider.check({'project_dir': str(self.project)})

        def malformed(executable, arguments):
            Path(arguments[arguments.index('--output') + 1]).write_text('{malformed')
            return SimpleNamespace(returncode=0)
        provider = KiCadProvider(self.settings, malformed)
        with self.assertRaisesRegex(KiCadError, 'invalid_report'):
            provider.check({'project_dir': str(self.project)})

    def test_provider_forwards_executable_and_string_arguments(self):
        execute_cli = Mock(return_value=SimpleNamespace(returncode=0))
        provider = KiCadProvider(self.settings, execute_cli)
        board = self.project / 'board with spaces.kicad_pcb'
        provider._run('pcb', 'drc', '--output', board)
        execute_cli.assert_called_once_with(
            str(self.settings.kicad_cli), ['pcb', 'drc', '--output', str(board)])

    def test_cli_uses_approved_site_with_fixed_argv_and_options(self):
        arguments = ['pcb', 'drc', 'board with spaces;$(echo test).kicad_pcb']
        for runner in (None, Mock()):
            with self.subTest(default_runner=runner is None), \
                    patch('alx.providers.coding_process.run_coding_subprocess') as execute:
                result = run_kicad_cli('/path with spaces/kicad-cli', arguments, runner=runner)
                execute.assert_called_once_with(
                    subprocess.run if runner is None else runner,
                    ['/path with spaces/kicad-cli', *arguments],
                    shell=False, check=False, timeout=600, capture_output=True, text=True,
                    stop_descendants=True)
                self.assertIs(result, execute.return_value)

    def test_cli_os_error_and_timeout_are_distinct(self):
        for error, code in ((OSError('missing CLI'), 'unavailable'),
                            (subprocess.TimeoutExpired('kicad-cli', 600, stderr=b'export stalled'), 'cli_timeout')):
            with self.subTest(error=type(error).__name__):
                runner = Mock(side_effect=error)
                provider = KiCadProvider(self.settings,
                    lambda executable, arguments: run_kicad_cli(executable, arguments, runner=runner))
                with self.assertLogs('alx.providers.kicad', level='WARNING') as logs:
                    with self.assertRaisesRegex(KiCadError, code) as caught:
                        provider._run('pcb', 'export', 'svg')
                self.assertIn('pcb export svg', logs.output[0])
                if code == 'cli_timeout':
                    self.assertIn('timed out', logs.output[0])
                    self.assertNotIn('export stalled', logs.output[0])
                self.assertIs(caught.exception.__cause__, error)
                runtime = build_kicad_runtime(lambda: 'call', self.environment, self.storage, runner)
                result = kicad_call(runtime.executors, 'check_kicad_board', {'project_dir': str(self.project)})
                self.assertEqual(result.state, CapabilityResultState.FAILED)
                self.assertEqual(result.failure['code'], code)

    def test_timeout_configuration_and_failed_cli_diagnostics(self):
        self.assertEqual(self.settings.cli_timeout_seconds, 600)
        environment = dict(self.environment, ALX_KICAD_CLI_TIMEOUT_SECONDS='875')
        runner = Mock(return_value=SimpleNamespace(returncode=2, stderr='x' * 3000 + '\npassword=private-value\x1b'))
        runtime = build_kicad_runtime(lambda: 'call', environment, self.storage, runner)
        with self.assertLogs('alx.providers.kicad', level='WARNING') as logs:
            result = kicad_call(runtime.executors, 'check_kicad_board', {'project_dir': str(self.project)})
        self.assertEqual(result.failure['code'], 'cli_failed')
        self.assertEqual(runner.call_args.kwargs['timeout'], 875)
        self.assertIn('pcb drc failed (2)', logs.output[0])
        self.assertNotIn('private-value', logs.output[0])
        self.assertNotIn('\x1b', logs.output[0])
        self.assertLess(len(logs.output[0]), 2200)
        for invalid in ('0', '-1', 'nan', '1.2'):
            with self.assertRaises(ConfigurationError):
                KiCadSettings.from_environment(dict(environment, ALX_KICAD_CLI_TIMEOUT_SECONDS=invalid), self.storage)


    def test_rule_citations_require_loaded_name_closing_boundary(self):
        (self.project / 'test.kicad_dru').write_text(
            '(version 1)\n(rule "U1" (constraint clearance (min 0.1mm)))')
        self.report = {'violations': [{'type': 'clearance', 'severity': 'error', 'items': [],
            'description': "rule 'U1's pads'; rule 'U1 extended'; rule 'U1'"}],
            'unconnected_items': [], 'schematic_parity': []}
        self.assertEqual([dict(c) for c in self.check()['custom_rule_citations']], [
            {'name': 'U1', 'count': 1}, {'name': 'U1 extended', 'count': 1},
            {'name': "U1's pads", 'count': 1}])

    def test_rule_citations_prefer_loaded_names_and_keep_multiple_citations_separate(self):
        names = ['U1', "U1'; pads", "U1'; tracks", "Nested rule 'pads'"]
        (self.project / 'test.kicad_dru').write_text('(version 1)\n' + '\n'.join(
            f'(rule {json.dumps(name)} (constraint clearance (min 0.1mm)))'
            for name in names))
        finding = {'type': 'clearance', 'severity': 'error', 'items': []}
        # Loaded names take precedence over unrelated quoted diagnostic text.
        self.report = {'violations': [dict(finding,
            description="rule 'U1'; diagnostic 'unrelated'")],
            'unconnected_items': [dict(finding, description='; '.join(
                f"rule '{name}'" for name in names))],
            'schematic_parity': [dict(finding, description="rule 'U1'; pads'")]}
        self.assertEqual([dict(c) for c in self.check()['custom_rule_citations']], [
            {'name': "Nested rule 'pads'", 'count': 1}, {'name': 'U1', 'count': 2},
            {'name': "U1'; pads", 'count': 2}, {'name': "U1'; tracks", 'count': 1}])

    def test_custom_noise_configuration_is_the_only_flag_source(self):
        environment = dict(self.environment, ALX_KICAD_NOISE_CHECKS='unconnected_items')
        runtime = build_kicad_runtime(lambda: 'call', environment, self.storage, self.run_cli)
        result = kicad_call(runtime.executors, 'check_kicad_board', {'project_dir': str(self.project)})
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED)
        self.assertFalse(result.values['violations'][0]['noise'])
        self.assertTrue(result.values['unconnected_items'][0]['noise'])


    def test_late_original_change_and_corrupted_write_are_detected(self):
        fixed = self.fixed()
        args = self.write_args(fixed)
        import shutil
        copy = shutil.copy2
        def concurrent(source, target):
            result = copy(source, target)
            if 'backups' in Path(target).parts:
                (self.project / 'test.kicad_pcb').write_text(BOARD + '\n')
            return result
        with patch('alx.providers.kicad.shutil.copy2', side_effect=concurrent):
            self.failure('verification_failed', 'write_back_kicad_board', **args)
        (self.project / 'test.kicad_pcb').write_text(BOARD)
        def corrupt(source, target):
            result = copy(source, target)
            if Path(target).is_relative_to(self.project):
                Path(target).write_text('corrupt')
            return result
        with patch('alx.providers.kicad.shutil.copy2', side_effect=corrupt):
            self.failure('verification_failed', 'write_back_kicad_board', **args)
        backups = list(self.settings.work_root.rglob('backups/*/test.kicad_pcb'))
        self.assertTrue(backups)
        self.assertTrue(all(p.read_text() == BOARD for p in backups))

    def test_a_written_review_is_saved_with_the_write_back(self):
        """Friedl, 13 Nov: a review ends on screen and with a short report in the project."""
        (self.design / 'project.json').write_text('{}')
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.failure('arguments_unusable', 'write_back_kicad_board', **self.write_args(edited), report='  ')
        written = self.success('write_back_kicad_board', **self.write_args(edited),
                               report='# AE2 review\n\nC62 and C66 moved to Würth p.2.')
        report = Path(written['report_path'])
        self.assertEqual(report.parent, self.design / 'docs' / 'reviews')
        self.assertTrue(report.name.endswith('-AE2-review.md'))
        self.assertIn('C62 and C66', report.read_text())
        # A second review with the same title never replaces the first.
        self.assertEqual(self.provider_review('# AE2 review\nagain').name, report.stem + '-2.md')

    def test_a_numbered_write_back_writes_the_board_and_the_review_into_that_project(self):
        """Review of #252: a project number refused as a path outside home, or a review saved
        under the runtime's working folder."""
        numbered = self.design / 'P0777-demo'
        shutil.copytree(self.project, numbered)
        (numbered / 'project.json').write_text('{}')
        self.project = numbered
        edited = self.fixed()
        elsewhere = tempfile.TemporaryDirectory()
        self.addCleanup(elsewhere.cleanup)
        (Path(elsewhere.name) / 'P0777').mkdir()
        here = os.getcwd()
        os.chdir(elsewhere.name)
        self.addCleanup(os.chdir, here)
        written = self.success('write_back_kicad_board', **dict(self.write_args(edited), project_dir='P0777'),
                               report='# Via review\n\nMoved.')
        self.assertEqual(Path(written['report_path']).parent, numbered.resolve() / 'docs' / 'reviews')
        self.assertNotEqual((numbered / 'test.kicad_pcb').read_text(), BOARD)

    def provider_review(self, text):
        return KiCadProvider(self.settings, self.execute_cli)._save_review(str(self.project), text)

    def test_drc_compares_the_board_with_its_schematic_when_there_is_one(self):
        """2026-11-13: the option was never passed, so parity was always empty."""
        self.check()
        self.assertNotIn('--schematic-parity', [a for call in self.calls for a in call])
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        self.calls.clear()
        self.check()
        drc = [call for call in self.calls if call[1:3] == ['pcb', 'drc']]
        self.assertIn('--schematic-parity', drc[0])

    def two_top_level_sheets(self):
        (self.project / 'test.kicad_sch').write_text(
            '(kicad_sch\n\t(symbol\n\t\t(lib_id "Device:R")\n\t\t(uuid "s1")\n\t\t(path "/a")\n\t)\n)\n')
        (self.project / 'b.kicad_sch').write_text('(kicad_sch)\n')
        pro = dict(PROJECT, schematic={'top_level_sheets': [
            {'filename': 'test.kicad_sch', 'name': 'A', 'uuid': 'a'},
            {'filename': 'b.kicad_sch', 'name': 'B', 'uuid': 'b'}]})
        (self.project / 'test.kicad_pro').write_text(json.dumps(pro))

    def forget_netlists(self, checked):
        for kept in (self.settings.work_root / checked['work_copy_id'] / 'artifacts').glob('netlist-*.json'):
            kept.unlink()

    def test_make_hierarchical_is_kept_only_when_the_netlist_is_unchanged(self):
        """2026-11-13: proven by KiCad's netlist; any change puts the copy back."""
        self.two_top_level_sheets()
        checked = self.check()
        root = self.settings.work_root / checked['work_copy_id'] / 'project'
        before = {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}
        self.forget_netlists(checked)
        self.netlists = [[('N1', 'R1', '1')], [('N1', 'R1', '2')]]
        result = self.call('make_hierarchical', work_copy_id=checked['work_copy_id'])
        self.assertEqual(result.failure['code'], 'verification_failed')
        self.assertEqual(list(result.failure['recovery']['nets_differing']), ['N1'])
        self.assertEqual({path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}, before)
        # A failed check after converting puts the copy back too (review of #239). The fake KiCad
        # gives other connections for the same files, which KiCad itself never does: forget them.
        self.forget_netlists(checked)
        self.netlists = [[('N1', 'R1', '1')], [('N1', 'R1', '1')]]
        with patch.object(KiCadProvider, '_erc', side_effect=KiCadError('cli_failed')):
            failed = self.call('make_hierarchical', work_copy_id=checked['work_copy_id'])
        self.assertEqual(failed.failure['code'], 'cli_failed')
        self.assertEqual({path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}, before)
        self.forget_netlists(checked)
        self.netlists = [[('N1', 'R1', '1')], [('N1', 'R1', '1')]]
        done = self.success('make_hierarchical', work_copy_id=checked['work_copy_id'])
        self.assertTrue(done['converted'] and done['netlist_identical'])
        self.assertEqual(done['top_sheet_crossings'], 0)
        self.assertTrue((root / 'A.kicad_sch').is_file())
        # A kept change like any edit: revert_to goes back over it (18 Nov review: no history).
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], revert_to='start')
        self.assertEqual({path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}, before)

    def test_an_edited_schematic_gets_its_erc_again(self):
        """Review of #239: ERC ran only on the first copy, never after a schematic edit."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        checked = self.check()
        board_only = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.assertNotIn('erc', board_only['change_report'])
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=(
            EDIT_SCRIPT + "p.with_suffix('.kicad_sch').write_text('(kicad_sch (version 2))\\n')\n"))
        self.assertEqual(edited['change_report']['erc']['totals']['error'], 1)

    def test_erc_identity_is_an_order_independent_multiset_of_pins(self):
        def item(ref, number, uuid, x, details):
            return {'description': f'Symbol {ref} Pin {number} [{details}]',
                    'uuid': uuid, 'pos': {'x': x, 'y': 1}}

        old = {'type': 'pin_to_pin', 'severity': 'error', 'sheet': '/Before/',
               'description': 'Pins of type Open collector and Power output are connected',
               'items': [item('U3', '4', 'old-u', 1, 'PG, Open collector, Line'),
                         item('#FLG03', '1', 'old-p', 2, 'Power output, Line')]}
        moved = dict(old, sheet='/After/', items=[
            item('#FLG03', '1', 'new-p', 10, 'Power output, Line'),
            item('U3', '4', 'new-u', 11, 'PGOOD, Open collector, Line')])
        different_pin = dict(moved, items=[moved['items'][0], item('U3', '5', 'new-v', 11, 'PG, Open collector')])
        self.assertEqual(KiCadProvider._new_findings([old], [moved, moved, different_pin], (None, None)),
                         [moved, different_pin])

    def test_an_undriven_net_can_be_reported_at_another_pin_on_another_sheet(self):
        model = {"components": [], "nets": [{"name": name, "nodes": []} for name in ("GND", "3V3")]}
        def marker(net, sheet, uid):
            return {"type": "power_pin_not_driven", "severity": "error", "sheet": sheet,
                    "description": "Input Power pin not driven by any Output Power pins",
                    "items": [{"uuid": uid, "description": f"Symbol #PWR? Hidden pin  [{net}, Power input, Line]"}]}
        old = marker("GND", "/Power/", "a")
        moved = marker("GND", "/Radio/", "b")
        fresh = marker("3V3", "/Radio/", "c")
        self.assertEqual(KiCadProvider._new_findings([old], [moved, fresh], (model, model)), [fresh])
        self.assertEqual(KiCadProvider._new_findings([old], [moved, old], (model, model)), [old])

    def test_new_erc_errors_restore_the_copy_and_warnings_are_kept(self):
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))')
        checked = self.check()
        work = checked['work_copy_id']
        copy = next(self.storage.rglob(work + '/project/test.kicad_sch'))
        original = copy.read_bytes()
        # KiCad reports the same described fault on independent pins. Preserve occurrence
        # counts and severity even when the original design already had this fault.
        provider = self.runtime.provider
        run = provider.execute_cli
        severity = 'error'
        def reports(cli, args):
            if args[:2] == ['sch', 'erc']:
                source = Path(args[-1])
                violations = [] if source.read_bytes() == original else [
                    {'type':'pin_conflict', 'severity':severity, 'description':'Pin conflict',
                     'items':[{'description':'Symbol U3 Pin 2', 'uuid':'pin-id'}]}]
                self.erc_report = {'sheets':[{'path':'/Child', 'violations':violations}]}
            return run(cli, args)
        with patch.object(provider, 'execute_cli', reports):
            bad = self.call('edit_kicad_work_copy', work_copy_id=work, script=self.CHANGE_SCHEMATIC)
            self.assertEqual(bad.failure['code'], 'change_unmet')
            self.assertIn('Symbol U3 Pin 2', str(bad.failure['recovery']['unmet']))
            self.assertEqual(copy.read_bytes(), original)
            severity = 'warning'
            good = self.success('edit_kicad_work_copy', work_copy_id=work, script=self.CHANGE_SCHEMATIC)
            warning, = good['change_report']['gate']['erc']
            self.assertEqual((warning['sheet'], warning['severity']), ('/Child', 'warning'))

    def test_the_check_counts_top_level_sheets(self):
        """An Altium import makes one top-level sheet per Altium sheet (KiCad 10)."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch)')
        pro = dict(PROJECT, schematic={'top_level_sheets': [
            {'filename': 'test.kicad_sch', 'name': 'A', 'uuid': 'a'},
            {'filename': 'b.kicad_sch', 'name': 'B', 'uuid': 'b'}]})
        (self.project / 'test.kicad_pro').write_text(json.dumps(pro))
        self.assertEqual(self.check()['erc']['top_level_sheets'], 2)

    def test_the_check_runs_the_schematic_erc_errors_first(self):
        """Friedl, 13 Nov: errors and warnings both, aiming for a clean result."""
        self.assertFalse(self.check()['erc']['checked'])
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        erc = self.check()['erc']
        self.assertEqual(erc['totals'], {'error': 1, 'warning': 1, 'ignore': 0, 'total': 2})
        self.assertEqual([group['check_type'] for group in erc['groups']],
                         ['pin_not_connected', 'endpoint_off_grid'])
        self.assertEqual(erc['groups'][0]['findings'][0]['items'][0]['designator'], 'C62')

    def test_a_schematic_change_writes_back_and_a_stray_file_is_named(self):
        """2026-11-13: a part change on C62 and C66 edited two schematic sheets."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))')
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=(
            EDIT_SCRIPT + "p.with_suffix('.kicad_sch').write_text('(kicad_sch (version 2))\\n')\n"))
        self.shown(edited['work_copy_id'])
        self.failure('step_not_approved', 'change_order', work_copy_id=edited['work_copy_id'])
        self.success('approve_step', step='schematic', work_copy_id=edited['work_copy_id'],
                     work_copy_revision=edited['work_copy_revision'])
        written = self.success('write_back_kicad_board', **self.write_args(edited))
        self.assertIn(str(self.project / 'test.kicad_sch'), written['written'])
        self.assertIn('version 2', (self.project / 'test.kicad_sch').read_text())
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=(
            EDIT_SCRIPT + "p.with_name('notes.txt').write_text('mine')\n"))
        result = self.call('write_back_kicad_board', **self.write_args(edited))
        self.assertEqual(result.failure['code'], 'unsupported_project')
        self.assertEqual(list(result.failure['recovery']['not_design_files']), ['notes.txt'])
        self.assertFalse((self.project / 'notes.txt').exists())

    def two_file_write(self):
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                              script=EDIT_SCRIPT + TWO_FILE_SCRIPT)
        return self.ordered(self.write_args(edited))

    def test_second_copy_failure_cannot_leave_mixed_originals(self):
        import shutil
        args = self.two_file_write()
        original = inventory(self.project)
        copy = shutil.copy2
        count = 0
        def copying(source, target):
            nonlocal count
            if Path(target).parent == self.project:
                count += 1
                if count == 2:
                    raise OSError('second file failed')
            return copy(source, target)
        with patch('alx.providers.kicad.shutil.copy2', side_effect=copying):
            result = self.call('write_back_kicad_board', **args)
        self.assertEqual(result.state, CapabilityResultState.FAILED)
        self.assertEqual(inventory(self.project), original)
        self.assertIn('recovery', result.failure)

    def test_partial_failure_preserves_files_and_recovery_evidence(self):
        import os
        for fault in ('replace', 'lock', 'readback'):
            with self.subTest(fault=fault):
                args = self.two_file_write()
                replace = os.replace
                count = 0
                def replacing(source, target):
                    nonlocal count
                    if '.stage-' in Path(source).name:
                        count += 1
                        if count == 2 and fault == 'replace':
                            raise OSError('second replace failed')
                        result = replace(source, target)
                        if count == 1 and fault == 'lock':
                            (self.project / '~test.lck').write_text('open')
                        if count == 1 and fault == 'readback':
                            Path(target).write_text('corrupt')
                        return result
                    return replace(source, target)
                with patch('alx.providers.kicad.os.replace', side_effect=replacing):
                    result = self.call('write_back_kicad_board', **args)
                self.assertEqual(result.state, CapabilityResultState.FAILED)
                recovery = result.failure['recovery']
                self.assertEqual(len(recovery['written']), 1)
                self.assertEqual(len(recovery['backed_up']), 2)
                self.assertEqual(recovery['rollback_status'], 'failed')
                self.assertEqual(recovery['remaining_changed'], recovery['written'])
                self.assertFalse(recovery['restorations'][0]['restored'])
                reason = ('write_digest_mismatch' if fault == 'readback'
                          else 'atomic_recovery_unavailable')
                self.assertEqual(recovery['conflicts'][0]['reason'], reason)
                (self.project / '~test.lck').unlink(missing_ok=True)
                for backup in recovery['backed_up']:
                    target = self.project / Path(backup).name
                    self.assertTrue(Path(backup).is_file())
                    target.write_bytes(Path(backup).read_bytes())

    def test_staging_failure_never_changes_originals(self):
        import shutil
        for fault in ('copy', 'readback'):
            args = self.two_file_write()
            original = inventory(self.project)
            copy = shutil.copy2
            def copying(source, target):
                if '.stage-' in Path(target).name:
                    if fault == 'copy':
                        raise OSError('staging failed')
                    copy(source, target)
                    Path(target).write_text('corrupt')
                    return target
                return copy(source, target)
            with patch('alx.providers.kicad.shutil.copy2', side_effect=copying):
                result = self.call('write_back_kicad_board', **args)
            self.assertEqual(result.state, CapabilityResultState.FAILED)
            self.assertFalse(result.failure['recovery']['written'])
            self.assertEqual(inventory(self.project), original)

    def test_original_hash_is_rechecked_between_replacements(self):
        import os
        args = self.two_file_write()
        replace = os.replace
        changed = []
        def replacing(source, target):
            result = replace(source, target)
            if '.stage-' in Path(source).name:
                changed.append(str(target))
                other = next(p for p in self.project.glob('test.*') if p != Path(target))
                other.write_text('concurrent edit')
            return result
        with patch('alx.providers.kicad.os.replace', side_effect=replacing):
            result = self.call('write_back_kicad_board', **args)
        self.assertEqual(result.failure['code'], 'original_changed')
        self.assertEqual(len(changed), 1)
        self.assertIn('(size 1 1)', Path(changed[0]).read_text())
        self.assertIn(b'concurrent edit', [p.read_bytes() for p in self.project.iterdir()])
        recovery = result.failure['recovery']
        self.assertEqual(recovery['rollback_status'], 'failed')
        self.assertEqual(len(recovery['remaining_changed']), 2)
        self.assertIn(changed[0], recovery['remaining_changed'])

    def test_recovery_preserves_new_custom_rules_without_atomic_delete(self):
        import os
        args = self.two_file_write()
        provider = KiCadProvider(self.settings, self.execute_cli)
        root = self.settings.work_root / args['work_copy_id']
        (root / 'project' / 'test.kicad_dru').write_text('(version 1)')
        args['work_copy_revision'] = provider._revision(root)
        args = self.ordered(args)
        replace = os.replace
        def replacing(source, target):
            result = replace(source, target)
            if Path(target).suffix == '.kicad_dru':
                (self.project / '~test.lck').write_text('open')
            return result
        with patch('alx.providers.kicad.os.replace', side_effect=replacing):
            result = self.call('write_back_kicad_board', **args)
        self.assertEqual(result.failure['code'], 'board_open')
        recovery = result.failure['recovery']
        self.assertEqual(len(recovery['written']), 3)
        self.assertEqual(len(recovery['backed_up']), 2)
        self.assertEqual(recovery['rollback_status'], 'failed')
        self.assertCountEqual(recovery['remaining_changed'], recovery['written'])
        self.assertTrue((self.project / 'test.kicad_dru').is_file())
        (self.project / '~test.lck').unlink()

    def test_provider_reports_every_deferred_restoration(self):
        import os
        args = self.two_file_write()
        provider = KiCadProvider(self.settings, self.execute_cli)
        root = self.settings.work_root / args['work_copy_id']
        (root / 'project' / 'test.kicad_dru').write_text('(version 1)')
        args['work_copy_revision'] = provider._revision(root)
        args = self.ordered(args)
        replace = os.replace
        replaced = []
        def replacing(source, target):
            if '.stage-' in Path(source).name:
                if len(replaced) == 2:
                    raise OSError('third file failed')
                replaced.append(str(target))
            return replace(source, target)
        with patch('alx.providers.kicad.os.replace', side_effect=replacing):
            with self.assertRaises(KiCadError) as caught:
                provider.write_back(args)
        recovery = caught.exception.recovery
        self.assertEqual(recovery['written'], replaced)
        self.assertEqual(len(recovery['restorations']), 2)
        self.assertEqual([r['restored'] for r in recovery['restorations']], [False, False])
        self.assertCountEqual(recovery['remaining_changed'], replaced)
        self.assertEqual(recovery['rollback_status'], 'failed')
        self.assertEqual(recovery['error']['type'], 'OSError')

    def test_recovery_preserves_external_edits_to_replaced_and_new_files(self):
        import os
        for name in ('test.kicad_pcb', 'test.kicad_dru'):
            with self.subTest(name=name):
                args = self.two_file_write()
                provider = KiCadProvider(self.settings, self.execute_cli)
                root = self.settings.work_root / args['work_copy_id']
                (root / 'project' / 'test.kicad_dru').write_text('(version 1)')
                args['work_copy_revision'] = provider._revision(root)
                args = self.ordered(args)
                replace = os.replace
                def replacing(source, target):
                    result = replace(source, target)
                    if '.stage-' in Path(source).name and Path(target).name == name:
                        Path(target).write_text('external edit')
                    return result
                with patch('alx.providers.kicad.os.replace', side_effect=replacing):
                    with self.assertRaises(KiCadError) as caught:
                        provider.write_back(args)
                recovery = caught.exception.recovery
                self.assertEqual((self.project / name).read_text(), 'external edit')
                self.assertIn(str(self.project / name), recovery['remaining_changed'])
                conflict = next(c for c in recovery['conflicts']
                                if c['original'] == str(self.project / name))
                self.assertEqual(conflict['reason'], 'write_digest_mismatch')
                self.assertNotEqual(conflict['expected_digest'], conflict['current_digest'])
                self.assertEqual(recovery['rollback_status'], 'failed')
                (self.project / 'test.kicad_dru').unlink(missing_ok=True)
                (self.project / 'test.kicad_pcb').write_text(BOARD)
                (self.project / 'test.kicad_pro').write_text(json.dumps(PROJECT))

    def test_transaction_temporaries_do_not_consume_inventory_limits(self):
        for limit in ('MAX_PROJECT_ENTRIES', 'MAX_PROJECT_BYTES'):
            with self.subTest(limit=limit):
                args = self.two_file_write()
                provider = KiCadProvider(self.settings, self.execute_cli)
                real = inventory(self.project)
                budget = (len(real) if limit.endswith('ENTRIES') else
                          sum(p.stat().st_size for p in (self.settings.work_root /
                              args['work_copy_id'] / 'project').iterdir()) + 100)
                real_inventory = inventory
                def limited(root, **kwargs):
                    if root == self.project:
                        with patch('alx.providers.kicad.' + limit, budget):
                            return real_inventory(root, **kwargs)
                    return real_inventory(root, **kwargs)
                with patch('alx.providers.kicad.inventory', side_effect=limited):
                    provider.write_back(args)
                # Similar names belonging to users must still count.
                user = self.project / '.test.kicad_pcb.stage-user'
                user.write_bytes(b'x' * (budget + 1))
                with patch('alx.providers.kicad.' + limit, budget):
                    with self.assertRaisesRegex(KiCadError, 'project_too_large'):
                        inventory(self.project)
                user.unlink()
                (self.project / 'test.kicad_pcb').write_text(BOARD)
                (self.project / 'test.kicad_pro').write_text(json.dumps(PROJECT))

    def test_recovery_does_not_mutate_after_digest_observation(self):
        import os
        from alx.providers.kicad import sha
        args = self.two_file_write()
        replace = os.replace
        written = []
        recovering = False
        def replacing(source, target):
            nonlocal recovering
            if '.stage-' in Path(source).name:
                if written:
                    recovering = True
                    raise OSError('second replacement failed')
                written.append(Path(target))
            return replace(source, target)
        def reading(path):
            digest = sha(path)
            if recovering and path in written:
                path.write_text('edit after digest observation')
            return digest
        with patch('alx.providers.kicad.os.replace', side_effect=replacing), \
                patch('alx.providers.kicad.sha', side_effect=reading):
            result = self.call('write_back_kicad_board', **args)
        self.assertEqual(written[0].read_text(), 'edit after digest observation')
        recovery = result.failure['recovery']
        self.assertEqual(recovery['rollback_status'], 'failed')
        self.assertFalse(any(r['restored'] for r in recovery['restorations']))

    def test_exact_temp_exclusions_still_validate_real_files(self):
        baseline = inventory(self.project)
        stage = self.project / '.test.kicad_pcb.stage-owned'
        backup = self.project / '.test.kicad_pcb.backup-owned'
        for path in (stage, backup):
            path.write_bytes(b'x' * 1000)
        excluded = {stage, backup}
        budget = sum((self.project / name).stat().st_size for name in baseline)
        with patch('alx.providers.kicad.MAX_PROJECT_BYTES', budget), \
                patch('alx.providers.kicad.MAX_PROJECT_ENTRIES', len(baseline)):
            self.assertEqual(inventory(self.project, exclude=excluded), baseline)
        real = self.project / 'test.kicad_pro'
        real.unlink()
        real.symlink_to(stage)
        with self.assertRaisesRegex(KiCadError, 'path_denied'):
            inventory(self.project, exclude=excluded)

    def test_recovery_keeps_unverifiable_paths(self):
        import os
        read_bytes = Path.read_bytes
        for kind in ('missing', 'symlink', 'directory', 'unreadable'):
            with self.subTest(kind=kind):
                replace = os.replace
                replaced = False
                target = self.project / 'test.kicad_pcb'
                other = self.project / 'external.txt'
                other.write_text('external contents')
                def replacing(source, destination):
                    nonlocal replaced
                    result = replace(source, destination)
                    if Path(destination) == target and '.stage-' in Path(source).name:
                        replaced = True
                        if kind != 'unreadable':
                            target.unlink()
                            if kind == 'symlink':
                                target.symlink_to(other)
                            elif kind == 'directory':
                                target.mkdir()
                    return result
                def reading(path):
                    if kind == 'unreadable' and replaced and path == target:
                        raise PermissionError('simulated unreadable replaced board')
                    return read_bytes(path)
                # Include the user file in the approved snapshot.
                args = self.two_file_write()
                with patch('alx.providers.kicad.os.replace', side_effect=replacing), \
                        patch.object(Path, 'read_bytes', reading):
                    result = self.call('write_back_kicad_board', **args)
                recovery = result.failure['recovery']
                self.assertEqual(recovery['rollback_status'], 'failed')
                self.assertEqual(recovery['conflicts'][0]['reason'],
                                 'current_contents_unverifiable')
                self.assertEqual(other.read_text(), 'external contents')
                if kind == 'directory':
                    target.rmdir()
                else:
                    target.unlink(missing_ok=True)
                target.write_text(BOARD)
                other.unlink()

    def test_settings_defaults_and_storage_bound(self):
        defaults = KiCadSettings.from_environment({}, self.storage)
        self.assertEqual(defaults.kicad_cli.name, 'kicad-cli')
        self.assertEqual(defaults.design_roots[0], Path('~/Desktop').expanduser().resolve())
        self.assertEqual(defaults.noise_checks, ('lib_footprint_mismatch', 'malformed_courtyard'))
        with self.assertRaises(ConfigurationError):
            KiCadSettings.from_environment({'ALX_KICAD_WORK_ROOT': str(self.design)}, self.storage)

    def test_removed_mechanical_path_is_absent_from_production(self):
        import ast
        source = Path(__file__).parents[1] / 'src/alx'
        for path in source.rglob('*.py'):
            self.assertNotIn('apply_kicad_mechanical_fixes', path.read_text(), str(path))
        provider = ast.parse((source / 'providers/kicad.py').read_text())
        cls = next(n for n in provider.body if isinstance(n, ast.ClassDef) and n.name == 'KiCadProvider')
        self.assertNotIn('fix', [n.name for n in cls.body if isinstance(n, ast.FunctionDef)])

    def test_edit_reports_graphic_layer_move_and_new_revision_then_writes_back(self):
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.assertNotEqual(checked['work_copy_revision'], edited['work_copy_revision'])
        report = edited['change_report']
        self.assertEqual(report['files_changed'], ('test.kicad_pcb',))
        move = next(m for m in report['board']['layer_moves'] if m['id'] == 'graphic-id')
        self.assertEqual(move['before'], ('B.Fab',))
        self.assertEqual(move['after'], ('User.1',))
        self.assertEqual(report['board']['per_layer_after']['User.1'], 1)
        self.assertEqual(edited['before']['total'], edited['after']['total'])
        self.assertEqual((self.project / 'test.kicad_pcb').read_text(), BOARD)
        self.success('write_back_kicad_board', **self.write_args(edited))
        self.assertIn('(layer "User.1")', (self.project / 'test.kicad_pcb').read_text())

    # D-082: schematic, placement, routing, each approved by Friedl before the next.
    MOVE_U1 = """
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text().replace('(uuid "footprint-id")', '(at 5 5) (uuid "footprint-id")', 1))
"""
    ADD_TRACK = """
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text()[:-1] + ' (segment (start 3 4) (end 6 4) (width 0.25) (layer "F.Cu")))')
"""
    CHANGE_SCHEMATIC = """
import sys
from pathlib import Path
Path(sys.argv[1]).with_suffix('.kicad_sch').write_text('(kicad_sch (version 2))\\n')
"""

    def approve(self, result, step):
        return self.success('approve_step', step=step, work_copy_id=result['work_copy_id'],
                            work_copy_revision=result['work_copy_revision'])

    def test_board_work_goes_placement_then_routing_then_write_back(self):
        checked = self.check()
        copy = checked['work_copy_id']
        # The parts may move at once; copper may not be added before he approves the placement.
        moved = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.MOVE_U1)
        self.assertEqual(dict(moved['steps']), {'schematic': 'unchanged', 'placement': 'needs_approval',
                                                'routing': 'unchanged'})
        result = self.call('edit_kicad_work_copy', work_copy_id=copy, script=self.ADD_TRACK)
        self.assertEqual(result.failure['code'], 'step_not_approved')
        self.assertEqual(result.failure['recovery']['needs'], 'placement')
        self.assertEqual(result.failure['recovery']['rollback_status'], 'restored')
        self.assertNotIn('(start 3 4) (end 6 4)', next(self.storage.rglob('project/test.kicad_pcb')).read_text())
        self.approve(moved, 'placement')
        routed = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.ADD_TRACK)
        self.assertEqual(routed['steps']['routing'], 'changed')
        # No routing approval: his one yes to the change order writes it all (D-085).
        self.success('write_back_kicad_board', **self.write_args(routed))
        board = (self.project / 'test.kicad_pcb').read_text()
        self.assertIn('(at 5 5)', board)
        self.assertIn('(start 3 4) (end 6 4)', board)

    def test_a_placed_board_goes_back_after_his_placement_approval(self):
        # 25 Nov: Friedl routes for now, so a placed board is written back before any routing.
        copy = self.check()['work_copy_id']
        moved = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.MOVE_U1)
        self.shown(copy)
        early = self.call('change_order', work_copy_id=copy)
        self.assertEqual((early.failure['code'], early.failure['recovery']['needs']), ('step_not_approved', 'placement'))
        self.approve(moved, 'placement')
        self.success('write_back_kicad_board', **self.write_args(moved))
        self.assertIn('(at 5 5)', (self.project / 'test.kicad_pcb').read_text())

    def test_write_back_needs_the_change_order_of_this_revision(self):
        """D-085: his last yes is to a change order code built from exactly this copy."""
        copy = self.check()['work_copy_id']
        moved = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.MOVE_U1)
        self.approve(moved, 'placement')
        args = self.write_args(moved)
        missing = self.call('write_back_kicad_board', **dict(args, change_order_id=''))
        self.assertEqual(missing.failure['code'], 'change_order_required')
        # As the broker hands them over: read-only, a tuple (1 Dec: refused twice as "not a list").
        from types import MappingProxyType
        order = self.change_order(copy, reasons=MappingProxyType({'U1': 'clear of the antenna'}),
                                  unsure=(MappingProxyType({'item': 'U1 rotation', 'suggestion': 'leave as is'}),))
        self.assertEqual(list(order['files_to_write']), ['test.kicad_pcb'])
        self.assertEqual(order['steps']['placement'], 'approved')
        self.assertEqual(order['unsure'][0]['item'], 'U1 rotation')
        self.assertEqual(self.call('write_back_kicad_board', **dict(args, change_order_id='0' * 16)).failure['code'],
                         'change_order_required')
        # A later edit voids it, and a new one is built only on what he is shown.
        nudged = self.success('edit_kicad_work_copy', work_copy_id=copy, script="""
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text().replace('(at 5 5)', '(at 6 5)'))
""")
        stale = self.call('write_back_kicad_board', **dict(self.write_args(nudged),
                                                           change_order_id=order['change_order_id']))
        self.assertEqual(stale.failure['code'], 'change_order_required')
        unshown = kicad_call(self.runtime.executors, 'change_order', {'work_copy_id': copy})
        self.assertIn('open_in_kicad', unshown.failure['recovery']['detail'])
        self.assertIn('(uuid "footprint-id")', (self.project / 'test.kicad_pcb').read_text())
        self.success('write_back_kicad_board', **self.write_args(nudged))
        self.assertIn('(at 6 5)', (self.project / 'test.kicad_pcb').read_text())

    def test_icloud_conflict_copies_in_a_work_copy_stay_out_of_his_project(self):
        # 25 Nov: iCloud made "fp-lib-table 2", "test 2.kicad_pcb" and the like in a work copy.
        (self.project / 'notes.txt').write_text('his own')
        copy = self.check()['work_copy_id']
        root = self.settings.work_root / copy / 'project'
        (root / 'test 2.kicad_pcb').write_text((root / 'test.kicad_pcb').read_text())
        (root / 'notes 3.txt').write_text('stale')
        moved = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.MOVE_U1)
        self.success('write_back_kicad_board', **self.write_args(self.approve(moved, 'placement')))
        self.assertIn('(at 5 5)', (self.project / 'test.kicad_pcb').read_text())
        self.assertFalse((self.project / 'test 2.kicad_pcb').exists())
        self.assertFalse((self.project / 'notes 3.txt').exists())

    def test_a_new_sheet_the_hierarchy_names_is_not_taken_for_an_icloud_copy(self):
        from alx.providers.kicad import icloud_copies
        folder = self.project
        (folder / 'Sensor.kicad_sch').write_text('(kicad_sch)')
        (folder / 'Sensor 2.kicad_sch').write_text('(kicad_sch)')
        (folder / 'Old 2.kicad_sch').write_text('(kicad_sch)')
        (folder / 'Old.kicad_sch').write_text('(kicad_sch)')
        (folder / 'Root.kicad_sch').write_text('(property "Sheetfile" "Sensor 2.kicad_sch")')
        names = ['Sensor.kicad_sch', 'Sensor 2.kicad_sch', 'Old.kicad_sch', 'Old 2.kicad_sch', 'Root.kicad_sch']
        self.assertEqual(icloud_copies(names, folder), {'Old 2.kicad_sch'})

    REMOVE_TRACKS = """
import re, sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(re.sub(r' \\(segment [^()]*(\\([^()]*\\)[^()]*)*\\)', '', p.read_text()))
"""

    def test_copper_removed_after_the_placement_approval_goes_in_the_change_order(self):
        board = self.project / 'test.kicad_pcb'
        board.write_text(board.read_text()[:-1] + ' (segment (start 3 4) (end 6 4) (width 0.25) (layer "F.Cu")))')
        copy = self.check()['work_copy_id']
        moved = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.MOVE_U1)
        self.approve(moved, 'placement')
        stripped = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.REMOVE_TRACKS)
        self.assertEqual(stripped['steps']['routing'], 'changed')
        self.success('write_back_kicad_board', **self.write_args(stripped))
        self.assertNotIn('segment', board.read_text())

    def test_a_part_moved_after_the_placement_approval_is_adjusted_and_may_be_routed(self):
        # 17 Nov: C1 nudged 0.2 mm for Würth's gap while routing; D-085: shown in the change order.
        copy = self.check()['work_copy_id']
        moved = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.MOVE_U1)
        self.approve(moved, 'placement')
        nudged = self.success('edit_kicad_work_copy', work_copy_id=copy, script="""
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text().replace('(at 5 5)', '(at 6 5)'))
""")
        self.assertEqual(nudged['steps']['placement'], 'adjusted')
        routed = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.ADD_TRACK)
        self.success('write_back_kicad_board', **self.write_args(routed))

    def test_icloud_copies_need_the_plain_name_beside_them(self):
        from alx.providers.kicad import icloud_copies
        self.assertEqual(icloud_copies(['fp-lib-table', 'fp-lib-table 2', 'a.pretty/x.kicad_mod',
                                        'a 12.pretty/x.kicad_mod', 'R 2.kicad_sch', 'b.json',
                                        'b 3.json', 'Board 1.kicad_pcb', 'Board.kicad_pcb']),
                         {'fp-lib-table 2', 'a 12.pretty/x.kicad_mod', 'b 3.json'})

    def test_nothing_on_the_board_changes_before_the_schematic_is_approved(self):
        """Friedl, 30 Nov: every part change goes in on the schematic first, and the board changes
        only after he approved it."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        copy = self.check()['work_copy_id']
        result = self.call('edit_kicad_work_copy', work_copy_id=copy, script=self.CHANGE_SCHEMATIC + self.MOVE_U1)
        self.assertEqual(result.failure['code'], 'step_not_approved')
        self.assertEqual(result.failure['recovery']['needs'], 'schematic')
        drawn = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.CHANGE_SCHEMATIC)
        self.assertEqual(dict(drawn['steps']), {'schematic': 'needs_approval', 'placement': 'unchanged',
                                                'routing': 'unchanged'})
        self.failure('step_not_approved', 'approve_step', step='placement', work_copy_id=copy,
                     work_copy_revision=drawn['work_copy_revision'])
        self.approve(drawn, 'schematic')
        moved = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.MOVE_U1)
        self.assertEqual(dict(moved['steps']), {'schematic': 'approved', 'placement': 'needs_approval',
                                                'routing': 'unchanged'})
        approved = self.approve(moved, 'placement')
        self.assertEqual(approved['steps']['placement'], 'approved')
        routed = self.success('edit_kicad_work_copy', work_copy_id=copy, script=self.ADD_TRACK)
        self.assertEqual(routed['steps']['routing'], 'changed')
        # An approval is of the revision he saw.
        self.failure('work_copy_changed', 'approve_step', step='placement', work_copy_id=copy,
                     work_copy_revision=moved['work_copy_revision'])
        self.success('write_back_kicad_board', **self.write_args(routed))

    def test_a_schematic_only_change_is_compared_afresh_before_write_back(self):
        """Review of #247: the board DRC is reused after a schematic-only edit; the schematic
        comparison is not, so a break the edit made still stops write-back."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        self.netlists = [[('A', 'U1', '1')], [('A', 'U1', '1'), ('A', 'U9', '1')]]
        # The added part is intentional on the schematic and still absent from the board.
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                              intent=[{'op': 'add', 'ref':'U9','part':'Lib:Test'},
                                      {'op': 'wire', 'from':'U9.1','to':'U1.1'}], script=self.CHANGE_SCHEMATIC)
        # KiCad's netlist of the edited schematic: it now has a part the board does not.
        self.netlists = [[('A', 'U1', '1'), ('A', 'U9', '1')]] * 4
        drc_runs = len([c for c in self.calls if c[1:3] == ['pcb', 'drc']])
        self.approve(edited, 'schematic')
        result = self.call('write_back_kicad_board', **self.write_args(edited))
        self.assertEqual(result.failure['code'], 'schematic_board_differ')
        self.assertTrue(result.failure['recovery']['new_mismatches'])
        self.assertEqual(len([c for c in self.calls if c[1:3] == ['pcb', 'drc']]), drc_runs)

    def test_a_board_not_compared_with_its_schematic_is_not_written(self):
        """18 Nov review: an unavailable comparison passed write-back as "nothing new"."""
        (self.project / 'other.kicad_sch').write_text('(kicad_sch (version 1))\n')
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        result = self.call('write_back_kicad_board', **self.write_args(edited))
        self.assertEqual(result.failure['code'], 'schematic_board_differ')
        self.assertIn('could not be compared', result.failure['recovery']['detail'])

    def test_a_sheet_outside_the_project_stops_the_comparison(self):
        """19 Nov recheck: a sheet outside the project could change while the netlist was reused."""
        (self.project / 'test.kicad_sch').write_text(
            '(kicad_sch (sheet (property "Sheetname" "X") (property "Sheetfile" "../elsewhere.kicad_sch")))\n')
        checked = self.call('check_kicad_board', project_dir=str(self.project))
        self.assertEqual(checked.failure['code'], 'unsupported_project')
        self.assertIn('outside the project', checked.failure['recovery']['detail'])

    def test_the_drill_place_origin_needs_its_plot_setting_whatever_its_spacing(self):
        """19 Nov recheck: '(useauxorigin  no)' passed the guard and escaped the rewrite."""
        board = BOARD.replace('(kicad_pcb\n', '(kicad_pcb\n  (setup (aux_axis_origin  95 150) '
                              '(pcbplotparams (useauxorigin  no)))\n', 1)
        (self.project / 'test.kicad_pcb').write_text(board)
        plotted = []

        def runner(argv, **kwargs):
            if argv[2] == 'drc':
                return self._drc_under(argv)
            target = Path(argv[argv.index('--output') + 1])
            if argv[3] == 'gerbers':
                plotted.append(Path(argv[-1]).read_text())
                (target / 'test-F_Cu.gbr').write_text('X1Y2D01*\n')
            else:
                (target / 'test.drl').write_text('M48\n')
            return SimpleNamespace(returncode=0)
        runtime = build_kicad_runtime(lambda: 'export', self.environment, self.storage, runner)
        checked = kicad_call(runtime.executors, 'check_kicad_board', {'project_dir': str(self.project)}).values
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
            'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'],
            'output_dir': 'production/o'})
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
        self.assertIn('(useauxorigin yes)', plotted[0])

    def test_an_unchanged_step_needs_no_approval_and_approving_it_records_nothing(self):
        # A schematic to show him: approval needs a view that actually opened (18 Nov review).
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.assertEqual(set(edited['steps'].values()), {'unchanged'})
        self.assertEqual(self.approve(edited, 'placement')['steps']['placement'], 'unchanged')
        self.success('write_back_kicad_board', **self.write_args(edited))

    def test_a_board_that_disagrees_with_the_schematic_is_not_written(self):
        board = BOARD.replace('(pad "1" smd rect (at 1 2) (size 1 1) (layers "F.Cu") (uuid "pad-id")))',
                              '(pad "1" smd rect (at 1 2) (size 1 1) (layers "F.Cu") (net 1 "A") (uuid "pad-id"))'
                              ' (pad "2" smd rect (at 3 2) (size 1 1) (layers "F.Cu") (net 2 "B")))')
        (self.project / 'test.kicad_pcb').write_text(board)
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        # Original and copy: U1 pins 1 and 2 on nets of their own in the schematic.
        self.netlists = [[('A', 'U1', '1'), ('B', 'U1', '2')] for _ in range(6)]
        checked = self.check()
        # Her copy joins them on the board.
        joined = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                              intent=[{'op': 'disconnect', 'side': 'board', 'pin': 'U1.2'},
                                      {'op': 'label', 'side': 'board', 'pin': 'U1.2', 'net': 'A'}], script="""
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text().replace('(net 2 "B")', '(net 1 "A")'))
""")
        self.assertEqual(list(joined['change_report']['compared_to_original']['schematic_vs_board_new']),
                         ['board only: U1.1, U1.2'])
        self.assertTrue(joined['change_report']['compared_to_original']['schematic_vs_board_available'])
        result = self.call('write_back_kicad_board', **self.write_args(joined))
        self.assertEqual(result.failure['code'], 'schematic_board_differ')
        self.assertEqual(list(result.failure['recovery']['new_mismatches']), ['board only: U1.1, U1.2'])
        self.assertIn('(net 2 "B")', (self.project / 'test.kicad_pcb').read_text())

    def test_an_edit_reports_what_the_drc_finds_that_his_original_did_not(self):
        checked = self.check()
        self.report = {'violations': [{'type': 'clearance', 'severity': 'error', 'description': 'Clearance',
                                       'items': [{'description': 'Track [A] on F.Cu'}]}],
                       'unconnected_items': [], 'schematic_parity': []}
        result = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.assertEqual(result.failure['code'], 'change_unmet')
        recovery = result.failure['recovery']
        self.assertEqual(recovery['gate']['drc'][0]['type'], 'clearance')
        self.assertEqual(recovery['rollback_status'], 'restored')

    def test_an_edit_gets_the_library_footprints_it_names(self):
        """Her script cannot read his library; the footprints it names go in with it."""
        (self.project / 'local.pretty').mkdir()
        (self.project / 'local.pretty' / 'TwoPad.kicad_mod').write_text('(footprint "TwoPad")\n')
        (self.project / 'fp-lib-table').write_text(
            '(fp_lib_table\n\t(lib (name "Local") (type "KiCad") (uri "${KIPRJMOD}/local.pretty") (options "") (descr ""))\n)\n')
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                              footprints=['Local/TwoPad'], script='print(sorted(_LIBRARY_FOOTPRINTS))')
        self.assertIn("['Local/TwoPad']", edited['stdout'])
        for wrong in (['Nowhere/TwoPad'], ['Local/Missing'], ['Local/../x'], ['no-slash']):
            self.failure('arguments_unusable', 'edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                         footprints=wrong, script='pass')

    def test_an_edit_gets_the_library_symbols_it_names(self):
        (self.project / 'local.kicad_sym').write_text(
            '(kicad_symbol_lib\n\t(version 20251024)\n\t(symbol "Other"\n\t)\n\t(symbol "TwoPin"\n\t\t(pin_numbers)\n\t)\n)\n')
        (self.project / 'sym-lib-table').write_text(
            '(sym_lib_table\n\t(lib (name "Local") (type "KiCad") (uri "${KIPRJMOD}/local.kicad_sym") (options "") (descr ""))\n)\n')
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], symbols=['Local:TwoPin'],
                              script='print(_LIBRARY_SYMBOLS)')
        self.assertIn("{'Local:TwoPin': '(symbol \"TwoPin\"\\n\\t\\t(pin_numbers)\\n\\t)'}", edited['stdout'])
        for wrong in (['Local:Missing'], ['Nowhere:TwoPin'], ['Local/TwoPin']):
            self.failure('arguments_unusable', 'edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                         symbols=wrong, script='pass')

    def test_render_draws_the_copy_or_his_original_for_looking(self):
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        checked = self.check()
        self.runtime.provider.render_folder = self.root / 'renders'
        placed = self.success('render', work_copy_id=checked['work_copy_id'], what='placement')
        self.assertTrue(Path(placed['path']).is_file())
        self.assertEqual(placed['pages'], 2)
        argv = self.exported[-1]
        layers = argv[argv.index('--layers') + 1].split(',')
        self.assertNotIn('F.Cu', layers)
        self.assertIn('F.Fab', layers)
        self.assertIn('--sketch-pads-on-fab-layers', argv)
        board = self.success('render', work_copy_id=checked['work_copy_id'], what='board')
        self.assertIn('F.Cu', self.exported[-1][self.exported[-1].index('--layers') + 1].split(','))
        original = self.success('render', work_copy_id=checked['work_copy_id'], what='schematic', original=True)
        self.assertTrue(original['path'].endswith('schematic-original.pdf'))
        self.assertIn('original-view', self.exported[-1][-1])
        self.assertNotEqual(board['path'], placed['path'])
        self.failure('arguments_unusable', 'render', work_copy_id=checked['work_copy_id'], what='gerber')

    def test_open_in_kicad_shows_his_design_beside_her_copy_and_takes_a_screenshot(self):
        checked = self.check()
        provider = self.runtime.provider
        provider.render_folder = self.root / 'renders'
        provider.viewer_settle_seconds = 0
        opened, closed = [], []

        class Viewer:
            def __init__(self, path):
                self.path = path

            def terminate(self):
                closed.append(self.path)

        def open_viewer(what, path, index):
            opened.append((what, Path(path).parent.name))
            return Viewer(path)
        provider.open_viewer = open_viewer
        provider.capture_screen = lambda target: Path(target).write_bytes(b'png')
        alone = self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board')
        self.assertEqual(opened, [('board', 'amended')])
        self.assertEqual(list(alone['windows']), ['amended (your copy)'])
        opened.clear()
        shown = self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board',
                             beside_original=True)
        self.assertEqual(opened, [('board', 'current'), ('board', 'amended')])
        self.assertTrue(Path(shown['screenshot']).is_file())
        self.assertEqual(Path(shown['opened'][0]).read_text(), BOARD)
        # The windows of an earlier call are closed first.
        self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board')
        self.assertEqual(len(closed), 3)

    def test_a_board_with_a_jogged_antenna_feed_is_not_shown_without_a_reason(self):
        """29 Nov: the PA.760.A was shown to him with its feed jogged and C97 off the line."""
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_kicad_rf_feed import board as rf_board
        checked = self.check()
        provider = self.runtime.provider
        provider.render_folder = self.root / 'renders'
        provider.viewer_settle_seconds = 0
        provider.open_viewer = lambda what, path, index: type('V', (), {'terminate': lambda self: None})()
        provider.capture_screen = lambda target: Path(target).write_bytes(b'png')
        root = provider.work_root / checked['work_copy_id']
        name = json.loads((root / 'metadata.json').read_text())['board']
        (root / 'project' / name).write_text(rf_board(antenna_x=138.57, c1_x=138.57, c97=(143.5, 136.9),
                                                      l1_x=139.47))
        refused = self.call('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board')
        self.assertIn('not one straight line', refused.failure['recovery']['detail'])
        self.assertEqual(len(refused.failure['recovery']['rf_feed']), 2)
        shown = self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board',
                             rf_feed_reason='the switch pin faces away from the antenna')
        self.assertEqual(shown['rf_feed']['reason'], 'the switch pin faces away from the antenna')
        self.assertEqual(len(shown['rf_feed']['findings']), 2)
        # Straightened, it is shown with nothing to say.
        (root / 'project' / name).write_text(rf_board(antenna_x=142.05, c1_x=142.05))
        self.assertNotIn('rf_feed', self.success('open_in_kicad', work_copy_id=checked['work_copy_id'],
                                                 what='board'))

    def test_his_edit_saved_in_the_kicad_window_is_taken_into_her_copy(self):
        """17 Nov: he placed parts his way in the window and wanted her to go on from there."""
        checked = self.check()
        provider = self.runtime.provider
        provider.render_folder = self.root / 'renders'
        provider.viewer_settle_seconds = 0
        provider.open_viewer = lambda what, path, index: type('V', (), {'terminate': lambda self: None})()
        provider.capture_screen = lambda target: Path(target).write_bytes(b'png')
        self.failure('arguments_unusable', 'take_edits', work_copy_id=checked['work_copy_id'])
        shown = self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board')
        window_board = Path(shown['opened'][0])
        self.assertEqual(list(self.success('take_edits', work_copy_id=checked['work_copy_id'])['changed']), [])
        # He saves an edit in the window: a new window waits until it is taken or dropped
        # (19 Nov recheck: a kept view was deleted by the window after next).
        window_board.write_text(BOARD.replace('(kicad_pcb', '(kicad_pcb ', 1))
        refused = self.call('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board')
        self.assertIn('take_edits first', refused.failure['recovery']['detail'])
        self.assertTrue(window_board.is_file())
        again = self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board',
                             discard_saved_edits=True)
        self.assertFalse(window_board.is_file())
        taken_from = Path(again['opened'][0])
        taken_from.write_text(BOARD.replace('(kicad_pcb', '(kicad_pcb ', 1))
        (taken_from.parent / ('~' + taken_from.name + '.lck')).write_text('{}')
        # KiCad keeps its own history, a git store, beside a file it saves.
        (taken_from.parent / '.history' / '.git').mkdir(parents=True)
        (taken_from.parent / '.history' / '.git' / 'HEAD').write_text('ref')
        self.success('check_kicad_board', work_copy_id=checked['work_copy_id'])
        taken = self.success('take_edits', work_copy_id=checked['work_copy_id'])
        self.assertEqual(list(taken['changed']), [window_board.name])
        work = next(self.storage.rglob(checked['work_copy_id'] + '/project'))
        self.assertEqual((work / window_board.name).read_text(), taken_from.read_text())
        # It is a kept edit: revert_to goes back over it.
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], revert_to='start')
        self.assertEqual((work / window_board.name).read_text(), BOARD)

    def test_a_step_he_changed_himself_counts_as_approved(self):
        """26 Nov: he moved four parts in KiCad and saved, then had to approve his own placement
        before a clearance fix could go in. Only the steps he changed: hers still need his yes."""
        checked = self.check()
        provider = self.runtime.provider
        provider.render_folder = self.root / 'renders'
        provider.viewer_settle_seconds = 0
        provider.open_viewer = lambda what, path, index: type('V', (), {'terminate': lambda self: None})()
        provider.capture_screen = lambda target: Path(target).write_bytes(b'png')
        shown = Path(self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board')['opened'][0])
        shown.write_text(BOARD.replace('(uuid "footprint-id")', '(at 5 5) (uuid "footprint-id")', 1))
        taken = self.success('take_edits', work_copy_id=checked['work_copy_id'])
        self.assertEqual(list(taken['moved']), ['U1'])
        # Copper may go on at once: his placement needs no approval of his own.
        routed = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                              script=self.ADD_TRACK, intent=[])
        self.assertEqual(routed['steps']['placement'], 'approved')
        self.assertEqual(routed['steps']['routing'], 'changed')

    def test_taking_his_edits_is_all_or_nothing_and_includes_deletions(self):
        """18 Nov review: a failure part-way left half his edit in; a file he deleted stayed."""
        (self.project / 'notes.kicad_dru').write_text('(version 1)')
        checked = self.check()
        provider = self.runtime.provider
        provider.render_folder = self.root / 'renders'
        provider.viewer_settle_seconds = 0
        provider.open_viewer = lambda what, path, index: type('V', (), {'terminate': lambda self: None})()
        provider.capture_screen = lambda target: Path(target).write_bytes(b'png')
        shown = Path(self.success('open_in_kicad', work_copy_id=checked['work_copy_id'], what='board')['opened'][0])
        shown.write_text(BOARD.replace('(kicad_pcb', '(kicad_pcb ', 1))
        (shown.parent / 'notes.kicad_dru').unlink()
        work = next(self.storage.rglob(checked['work_copy_id'] + '/project'))
        real_copy = shutil.copy2

        def failing(source, target, *args, **kwargs):
            if Path(target).parent == work:
                raise OSError('disk full')
            return real_copy(source, target, *args, **kwargs)
        with patch('alx.providers.kicad.shutil.copy2', side_effect=failing):
            failed = self.call('take_edits', work_copy_id=checked['work_copy_id'])
        self.assertEqual(failed.state, CapabilityResultState.FAILED)
        self.assertEqual((work / shown.name).read_text(), BOARD)
        self.assertTrue((work / 'notes.kicad_dru').is_file())
        # KiCad saving again during the copy: what was taken would not be what he saved.
        def saving_again(source, target, *args, **kwargs):
            done = real_copy(source, target, *args, **kwargs)
            if Path(target).parent == work:
                Path(source).write_text(Path(source).read_text() + ' ')
            return done
        with patch('alx.providers.kicad.shutil.copy2', side_effect=saving_again):
            raced = self.call('take_edits', work_copy_id=checked['work_copy_id'])
        self.assertIn('saved again', raced.failure['recovery']['detail'])
        self.assertEqual((work / shown.name).read_text(), BOARD)
        shown.write_text(BOARD.replace('(kicad_pcb', '(kicad_pcb ', 1))
        taken = self.success('take_edits', work_copy_id=checked['work_copy_id'])
        self.assertEqual((list(taken['changed']), list(taken['deleted'])), ([shown.name], ['notes.kicad_dru']))
        self.assertFalse((work / 'notes.kicad_dru').exists())
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], revert_to='start')
        self.assertTrue((work / 'notes.kicad_dru').is_file())
        self.assertEqual((work / shown.name).read_text(), BOARD)

    def test_her_copy_can_be_checked_again_against_his_original(self):
        checked = self.check()
        self.assertEqual(checked['compared_to_original']['new'], 0)
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.report = {'violations': [{'type': 'clearance', 'severity': 'error', 'description': 'Clearance',
                                       'items': [{'description': 'Track [A] on F.Cu'}]}],
                       'unconnected_items': [], 'schematic_parity': []}
        again = self.success('check_kicad_board', work_copy_id=checked['work_copy_id'])
        self.assertEqual(again['work_copy_id'], checked['work_copy_id'])
        self.assertEqual(again['compared_to_original']['new'], 1)
        # Every error is counted for him, each with a close-up where KiCad gave a position.
        self.assertEqual(again['errors_to_show']['count'], 1)
        self.failure('arguments_unusable', 'check_kicad_board')
        self.failure('arguments_unusable', 'check_kicad_board', work_copy_id=checked['work_copy_id'],
                     project_dir=str(self.project))

    def test_there_are_no_trial_runs(self):
        """26 Nov: 61 of 105 edits in one job were trial runs, each then done again for real.
        A refused edit is undone with the reason, so a trial run adds nothing."""
        checked = self.check()
        copy = next(self.storage.rglob(checked['work_copy_id'] + '/project/test.kicad_pcb'))
        self.failure('arguments_unusable', 'edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                     script=EDIT_SCRIPT, dry_run=True)
        self.assertEqual(copy.read_text(), BOARD)
        # Copper before the placement is approved: refused, undone, and says which step he must see.
        refused = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                            script=self.MOVE_U1 + self.ADD_TRACK.split('\n', 3)[3])
        self.assertEqual(refused.failure['code'], 'step_not_approved')
        self.assertEqual(refused.failure['recovery']['needs'], 'placement')
        self.assertEqual(copy.read_text(), BOARD)

    def test_an_edit_that_leaves_the_board_alone_runs_no_drc(self):
        """15 Nov: each schematic edit ran the whole-board DRC twice, 25 s an edit."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        checked = self.check()
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        self.calls.clear()
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.CHANGE_SCHEMATIC,
                     intent=[])
        self.assertEqual([call for call in self.calls if call[1:3] == ['pcb', 'drc']], [])
        self.calls.clear()
        # A change to the rules is a change to the result.
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script="""
import sys
from pathlib import Path
Path(sys.argv[1]).with_suffix('.kicad_dru').write_text('(version 1)')
""")
        self.assertEqual(len([call for call in self.calls if call[1:3] == ['pcb', 'drc']]), 1)

    def test_the_netlist_is_exported_once_per_schematic_revision(self):
        """18 Nov review: five places exported and read the netlist their own way, each time."""
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        checked = self.check()
        exports = (lambda: [c for c in self.calls if c[1:4] == ['sch', 'export', 'netlist']])
        first = len(exports())
        self.success('inspect_schematic', work_copy_id=checked['work_copy_id'])
        self.success('check_kicad_board', work_copy_id=checked['work_copy_id'])
        self.assertEqual(len(exports()), first)
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.CHANGE_SCHEMATIC)
        self.success('inspect_schematic', work_copy_id=checked['work_copy_id'])
        self.assertEqual(len(exports()), first + 1)

    def test_the_schematic_is_read_as_parts_pins_and_nets_in_one_call(self):
        """15 Nov: the board agent spent 26 previews reading its way around a schematic."""
        (self.project / 'test.kicad_sch').write_text(
            '(kicad_sch (symbol (lib_id "Device:R") (at 10 20 90) (property "Reference" "R1" (at 0 0 0)))'
            ' (label "OUT" (at 1 2 0)))\n')
        # One netlist per schematic revision (18 Nov): the first check reads it, the rest reuse it.
        self.netlists = [[('OUT', 'R1', '1'), ('GND', 'R1', '2')]]
        checked = self.check()
        read = self.success('inspect_schematic', work_copy_id=checked['work_copy_id'], refs=['R1'])
        part = read['parts'][0]
        self.assertEqual((part['ref'], part['sheet'], tuple(part['at']), part['rotation']),
                         ('R1', 'test.kicad_sch', (10.0, 20.0), 90.0))
        self.assertEqual([(pin['number'], pin['net']) for pin in part['pins']], [('1', 'OUT'), ('2', 'GND')])
        self.assertEqual(list(read['sheets'][0]['labels']), ['OUT'])

    def test_compact_schematic_reads_select_region_net_or_symbol(self):
        (self.project / 'test.kicad_sch').write_text(
            '(kicad_sch (symbol (lib_id "Device:R") (at 10 20 90) (property "Reference" "R1"))'
            ' (symbol (lib_id "Device:R") (at 30 40 0) (property "Reference" "R2"))'
            ' (label "OUT" (at 9 19 0)) (label "GND" (at 30 40 0)))')
        self.netlists = [[('OUT', 'R1', '1'), ('OUT', 'R2', '1'), ('GND', 'R2', '2')]]
        work = self.check()['work_copy_id']

        def inspect(**filters):
            return self.success('inspect_schematic', work_copy_id=work, **filters)

        region = inspect(sheet='test.kicad_sch', area=[9, 19, 20, 30])
        self.assertEqual([item['ref'] for item in region['parts']], ['R1'])
        self.assertEqual(region['sheets'][0]['labels'], ('OUT',))
        self.assertEqual(region['nets'], ())
        net = inspect(net='OUT')
        self.assertEqual(net['parts'], ())
        self.assertEqual(net['sheets'], ())
        self.assertEqual([pin for match in net['nets'] for pin in match['nodes']], ['R1.1', 'R2.1'])
        part, = inspect(ref='R2')['parts']
        self.assertEqual([(p['number'], p['net']) for p in part['pins']], [('1', 'OUT'), ('2', 'GND')])
        self.assertEqual(inspect(ref='R2')['nets'], ())
        self.failure('arguments_unusable', 'inspect_schematic', work_copy_id=work, area=[0, 0, 1, 1])
        self.failure('unsupported_project', 'inspect_schematic', work_copy_id=work, sheet='../outside.kicad_sch')

    def test_project_folder_lookup_prefers_kicad_tree_and_reports_candidates(self):
        projects = self.root / 'ALX_Storage' / 'Projects'
        project = projects / 'P0005-TEST-original'
        kicad = project / 'hardware' / 'kicad'
        target = kicad / 'Design'
        target.parent.mkdir(parents=True)
        shutil.copytree(self.project, target)
        backups = kicad / 'backups'
        backups.mkdir()
        (backups / 'old.kicad_pcb').write_text(BOARD)
        self.runtime.provider.design_roots = (projects,)
        for name in (project.name, str(project), '~/ALX_Storage/Projects/' + project.name):
            checked = self.success('check', project_dir=name)
            _, meta = self.runtime.provider._load(checked['work_copy_id'])
            self.assertEqual(meta['source'], str(target))
        second = kicad / 'second.kicad_pcb'
        second.write_text(BOARD)
        failed = self.call('check', project_dir=project.name)
        self.assertEqual(failed.failure['code'], 'unsupported_project')
        detail = failed.failure['recovery']['detail']
        self.assertIn(str(target / 'test.kicad_pcb'), detail)
        self.assertIn(str(second), detail)
        self.assertNotIn(str(backups), detail)

    def test_edit_documents_schematic_helper_signatures_and_exposes_help(self):
        text = self.success('edit', work_copy_id=self.check()['work_copy_id'], intent=[],
                            script='print(help("split_sheet"))\nprint(help("Sheet.symbols"))')
        self.assertIn('Return references and item count', text['stdout'])
        self.assertIn('lib_id, value', text['stdout'])
        from alx.tools.kicad import CONTRACTS, KiCadAction
        description = CONTRACTS[KiCadAction.EDIT].purpose
        for helper in ('new_sheet(', 'move_region(', 'split_sheet(', 'copy_layout(', 'sheet(', 'sheets()',
                       'Sheet.symbols()', 'Sheet.symbol(', 'Sheet.wires()', 'Sheet.labels()'):
            self.assertIn(helper, description)

    def test_a_script_that_only_reads_pays_for_no_checks(self):
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        checked = self.check()
        self.calls.clear()
        read = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script="print('look')")
        self.assertEqual(read['change_report']['files_changed'], ())
        self.assertEqual([call[1:4] for call in self.calls if call[0] != '/usr/bin/sandbox-exec'], [])

    def test_symbols_are_found_in_kicads_own_libraries_and_among_the_projects_own(self):
        """15 Nov: the agent guessed five library names for a GND symbol; every one was refused."""
        shared = self.root / 'kicad-shared'
        (shared / 'symbols').mkdir(parents=True)
        (shared / 'symbols' / 'power.kicad_sym').write_text('(kicad_symbol_lib (symbol "GND" (power)))\n')
        self.runtime.provider.kicad_shared = shared
        (self.project / 'test.kicad_sch').write_text(
            '(kicad_sch (lib_symbols (symbol "Import:GND_POWER_GROUND" (power))) (symbol (lib_id "Import:GND_POWER_GROUND")))\n')
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                              symbols=['power:GND', 'Import:GND_POWER_GROUND'], script='print(sorted(_LIBRARY_SYMBOLS.items()))')
        # One already on a sheet needs nothing copied in; one from KiCad's own library does.
        # A symbol only the project keeps goes in as the sheet keeps it (16 Nov: library
        # parts are now always read fresh from the library, so a bare stored copy is replaced).
        self.assertIn("('Import:GND_POWER_GROUND', '(symbol \"GND_POWER_GROUND\" (power))')", edited['stdout'])
        self.assertIn("('power:GND', '(symbol \"GND\" (power))')", edited['stdout'])
        self.assertEqual(self.runtime.provider._cached_symbol(
            next(self.storage.rglob(checked['work_copy_id'] + '/project')), 'Import:GND_POWER_GROUND'),
            '(symbol "GND_POWER_GROUND" (power))')
        result = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], symbols=['Nowhere:GND'],
                           script='pass')
        self.assertIn('inspect_schematic', result.failure['recovery']['detail'])

    def test_a_copy_made_before_the_steps_takes_his_project_as_its_original(self):
        checked = self.check()
        metadata = next(self.storage.rglob(checked['work_copy_id'] + '/metadata.json'))
        meta = json.loads(metadata.read_text())
        meta.pop('original_steps')
        metadata.write_text(json.dumps(meta))
        moved = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.MOVE_U1)
        self.assertEqual(moved['steps']['placement'], 'needs_approval')

    def test_history_is_kept_only_for_a_settled_change(self):
        """18 Nov review: a history entry written before the taint was cleared stayed for a change
        that was undone; a revert lost its history if it failed after deleting it."""
        checked = self.check()
        root = self.settings.work_root / checked['work_copy_id']
        first = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=EDIT_SCRIPT)
        entries = (lambda: sorted(p.name for p in (root / 'history').iterdir()))
        self.assertEqual(len(entries()), 1)
        real_save = KiCadProvider._save_metadata
        failures = [1]

        def failing(provider, where, meta):
            # Once: the save that would settle the change fails; the undo's own save works.
            if not meta.get('taint') and failures:
                failures.pop()
                raise OSError('disk full')
            return real_save(provider, where, meta)
        with patch.object(KiCadProvider, '_save_metadata', failing):
            failed = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                               script=EDIT_SCRIPT.replace("'(kicad_pcb ", "'(kicad_pcb  "))
        self.assertEqual(failed.state, CapabilityResultState.FAILED)
        self.assertEqual(len(entries()), 1)
        # A revert that fails puts its history back.
        with patch.object(KiCadProvider, '_board_drc', side_effect=KiCadError('cli_failed')):
            reverted = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], revert_to='start')
        self.assertEqual(reverted.state, CapabilityResultState.FAILED)
        self.assertEqual(len(entries()), 1)
        self.assertEqual(KiCadProvider(self.settings, self.execute_cli)._revision(root), first['work_copy_revision'])
        # A revert takes nothing else, so nothing else is carried out with it.
        self.failure('arguments_unusable', 'edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                     revert_to='start', script=EDIT_SCRIPT)
        self.assertEqual(len(entries()), 1)

    def test_failed_edit_restores_entire_copy_and_absent_files(self):
        checked = self.check()
        root = self.settings.work_root / checked['work_copy_id']
        original = inventory(root / 'project')
        script = EDIT_SCRIPT + "\np.with_suffix('.kicad_dru').write_text('(version 1)')\nraise RuntimeError('failed')"
        result = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=script)
        self.assertEqual(result.state, CapabilityResultState.FAILED)
        self.assertEqual(result.failure['recovery']['rollback_status'], 'restored')
        self.assertEqual(inventory(root / 'project'), original)
        restarted = KiCadProvider(self.settings, self.execute_cli)
        self.assertEqual(restarted._revision(root), checked['work_copy_revision'])

    def test_failed_restore_retains_durable_taint_and_blocks_write_and_edit(self):
        checked = self.check()
        root = self.settings.work_root / checked['work_copy_id']
        import shutil
        rmtree = shutil.rmtree
        def remove(path, *args, **kwargs):
            if Path(path) == root / 'project':
                raise OSError('restore failed')
            return rmtree(path, *args, **kwargs)
        with patch('alx.providers.kicad.shutil.rmtree', side_effect=remove):
            result = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                               script=EDIT_SCRIPT + "\nraise RuntimeError('failed')")
        self.assertTrue(result.failure['recovery']['work_copy_tainted'])
        self.assertTrue(json.loads((root / 'metadata.json').read_text())['taint'])
        self.failure('work_copy_tainted', 'edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script='pass')
        provider = KiCadProvider(self.settings, self.execute_cli)
        self.failure('work_copy_tainted', 'write_back_kicad_board', **dict(
            self.write_args(checked), work_copy_revision=provider._revision(root)))

    def test_python_execution_is_confined_and_bounded_at_approved_site(self):
        from alx.providers.coding_process import run_kicad_python
        script = self.root / 'edit.py'
        script.write_text('pass')
        result = SimpleNamespace(returncode=0, stdout='x' * 20000, stderr='')
        with patch('alx.providers.coding_process.run_coding_subprocess', return_value=result) as run:
            outcome = run_kicad_python('python', script, self.project / 'test.kicad_pcb', timeout_seconds=999)
        self.assertEqual(len(outcome.stdout), 16000)
        argv = run.call_args.args[1]
        self.assertEqual(argv[:2], ['/usr/bin/sandbox-exec', '-p'])
        self.assertIn('(allow default)', argv[2])
        self.assertIn('(deny file-write*)', argv[2])
        self.assertIn('(deny network*)', argv[2])
        self.assertIn('(allow file-write* (subpath ' + json.dumps(str(self.project))
                      + ') (literal "/dev/null") (literal "/dev/tty") (regex #"^/dev/fd/"))', argv[2])
        home = Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()
        self.assertIn('(deny file-read* (subpath ' + json.dumps(str(home)) + '))', argv[2])
        self.assertIn('(allow file-read* (subpath ' + json.dumps(str(self.project)) + ') (literal '
                      + json.dumps(str(script.resolve())) + '))', argv[2])
        self.assertIn('(deny process-fork)', argv[2])
        self.assertEqual(run.call_args.kwargs['env']['HOME'], str(self.project))
        self.assertEqual(run.call_args.kwargs['env']['TMPDIR'], str(self.project))
        self.assertEqual(argv[-1], str(self.project / 'test.kicad_pcb'))
        self.assertEqual(run.call_args.kwargs['timeout'], 600)
        self.assertTrue(run.call_args.kwargs['stop_descendants'])
        with patch('alx.providers.coding_process.kicad_containment_available', REAL_CONTAINMENT), \
                patch('alx.providers.coding_process.platform.system', return_value='Linux'):
            with self.assertRaises(OSError):
                run_kicad_python('python', script, self.project / 'test.kicad_pcb')

    def manufacturing_runtime(self):
        def runner(argv, **kwargs):
            if argv[2] == 'drc':
                return self.run_cli(argv, **kwargs)
            target = Path(argv[argv.index('--output') + 1])
            if argv[3] == 'gerbers':
                (target / 'test-User_1.gbr').write_text('G04 Created today*\n%TF.CreationDate,new*%\n%TF.GenerationSoftware,new*%\nX123Y456D01*\n')
                (target / 'test-F_Cu.gbr').write_text('X987Y654D01*\n')
            else:
                (target / 'test.drl').write_text('M48\nT1C0.25\n')
            return SimpleNamespace(returncode=0)
        return build_kicad_runtime(lambda: 'export', self.environment, self.storage, runner)

    def test_manufacturing_renames_zip_and_add_only_preflight(self):
        import zipfile
        runtime = self.manufacturing_runtime()
        checked = self.check()
        args = {'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'], 'output_dir': 'production/test',
                'renames': {'User.1': 'pib_0.15.gbr', 'test-F_Cu.gbr': 'top.gbr'}, 'zip_name': 'maker.zip'}
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', args)
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
        dest = self.project / 'manufacturing/kicad-outputs/production/test'
        self.assertEqual(set(p.name for p in dest.iterdir()), {'pib_0.15.gbr', 'top.gbr', 'test.drl', 'maker.zip'})
        self.assertEqual(set(map(Path, result.values['files_written'])), set(dest.iterdir()))
        with zipfile.ZipFile(dest / 'maker.zip') as bundle:
            self.assertEqual(set(bundle.namelist()), {'pib_0.15.gbr', 'top.gbr', 'test.drl'})
        before = inventory(dest)
        (dest / 'top.gbr').unlink()
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', args)
        self.assertEqual(result.failure['code'], 'export_would_overwrite')
        self.assertFalse((dest / 'top.gbr').exists())
        self.assertEqual(inventory(dest), {k: v for k, v in before.items() if k != 'top.gbr'})

    def test_manufacturing_uses_the_nearest_project_root(self):
        runtime = self.manufacturing_runtime()
        cases = (
            ('projects', 'ALX_Storage/Projects/P0009', None, 'ALX_Storage/Projects/P0009'),
            ('markers', 'P0009', 'P0009', 'P0009'),
            ('nearer-markers', 'Projects/outer/P0009', 'Projects/outer/P0009', 'Projects/outer/P0009'),
            ('nearer-projects', 'outer/Projects/P0009', 'outer', 'outer/Projects/P0009'),
        )
        for case, folder, markers, expected in cases:
            with self.subTest(case=case):
                base = self.design / case
                source = base / folder / 'hardware/kicad/X'
                shutil.copytree(self.project, source)
                if markers is not None:
                    (base / markers / 'hardware').mkdir(exist_ok=True)
                    (base / markers / 'manufacturing').mkdir()
                checked = kicad_call(runtime.executors, 'check_kicad_board', {'project_dir': str(source)})
                self.assertEqual(checked.state, CapabilityResultState.SUCCEEDED, checked.failure)
                result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
                    'work_copy_id': checked.values['work_copy_id'],
                    'work_copy_revision': checked.values['work_copy_revision'], 'output_dir': 'release'})
                self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
                dest = base / expected / 'manufacturing/kicad-outputs/release'
                self.assertEqual(set(map(Path, result.values['files_written'])), set(dest.iterdir()))
                self.assertFalse((source / 'manufacturing').exists())
                metadata = self.settings.work_root / checked.values['work_copy_id'] / 'metadata.json'
                self.assertFalse(json.loads(metadata.read_text()).get('exports'))

    def test_manufacturing_project_root_respects_write_boundary(self):
        home = self.root / 'home'
        home.mkdir()
        for base, use_project_root in ((self.root / 'external', False), (home, True)):
            with self.subTest(base=base.name):
                project = base / 'Projects/P0009'
                source = project / 'hardware/kicad'
                shutil.copytree(self.project, source)
                with patch.dict(os.environ, HOME=str(home)), \
                        patch.dict(self.environment, ALX_KICAD_DESIGN_ROOTS=str(source)):
                    runtime = self.manufacturing_runtime()
                    checked = kicad_call(runtime.executors, 'check_kicad_board', {'project_dir': str(source)})
                    self.assertEqual(checked.state, CapabilityResultState.SUCCEEDED, checked.failure)
                    result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
                        'work_copy_id': checked.values['work_copy_id'],
                        'work_copy_revision': checked.values['work_copy_revision'], 'output_dir': 'release'})
                self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
                destination_root, unused_root = (project, source) if use_project_root else (source, project)
                relative = Path('manufacturing/kicad-outputs/release')
                dest = destination_root / relative
                self.assertTrue((dest / 'test.drl').is_file())
                self.assertEqual(set(map(Path, result.values['files_written'])), set(dest.iterdir()))
                self.assertFalse((unused_root / relative).exists())

    def test_manufacturing_refuses_a_directory_claimed_after_staging(self):
        checked = self.check()
        dest = self.project / 'manufacturing/kicad-outputs/production'
        real_mkdir = os.mkdir

        def mkdir(path, mode=0o777, *, dir_fd=None):
            if path == dest.name and dir_fd is not None:
                real_mkdir(path, mode, dir_fd=dir_fd)
                (dest / 'existing.txt').write_text('another export')
            return real_mkdir(path, mode, dir_fd=dir_fd)

        runtime = self.manufacturing_runtime()
        with patch('alx.providers.kicad.os.mkdir', side_effect=mkdir):
            result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
                'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'],
                'output_dir': 'production'})
        self.assertEqual(result.failure['code'], 'export_would_overwrite')
        self.assertEqual(list(dest.iterdir()), [dest / 'existing.txt'])
        self.assertEqual((dest / 'existing.txt').read_text(), 'another export')

    def test_manufacturing_saved_plot_settings_and_separate_drills(self):
        checked = self.check()
        for option in (None, False, True):
            calls = []
            def runner(argv, **kwargs):
                calls.append(argv)
                target = Path(argv[argv.index('--output') + 1])
                if argv[3] == 'gerbers':
                    (target / 'test-F_Cu.gtl').write_text('%TF.FileFunction,Copper,L1,Top*%\nX1Y2D01*\n')
                else:
                    names = ('test-PTH.drl', 'test-NPTH.drl') if '--excellon-separate-th' in argv else ('test.drl',)
                    for name in names:
                        (target / name).write_text('M48\nT1C0.25\n')
                return SimpleNamespace(returncode=0)
            runtime = build_kicad_runtime(lambda: 'export', self.environment, self.storage, runner)
            args = {'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'], 'output_dir': 'production/' + str(option),
                    'renames': {'F.Cu': 'top.gbr'}}
            if option is not None:
                args['separate_drills'] = option
            result = kicad_call(runtime.executors, 'export_kicad_manufacturing', args)
            self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
            gerbers, drill = calls
            self.assertIn('--board-plot-params', gerbers)
            self.assertNotIn('--layers', gerbers)
            self.assertNotIn('--no-protel-ext', gerbers)
            self.assertEqual('--excellon-separate-th' in drill, option is True)
            expected = {'top.gbr', 'test-PTH.drl', 'test-NPTH.drl'} if option else {'top.gbr', 'test.drl'}
            self.assertEqual({Path(p).name for p in result.values['files_written']}, expected)
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', dict(args, separate_drills='yes'))
        self.assertEqual(result.failure['code'], 'arguments_unusable')

    def test_assembly_files_share_the_gerbers_origin_and_apply_library_corrections(self):
        """18 Nov: JLC BOM and positions from KiCad's own exports, beside the zip, with each part's
        JLC correction from its library footprint, all on the board's drill/place origin."""
        import zipfile
        board = BOARD.replace('(kicad_pcb\n', '(kicad_pcb\n  (setup (aux_axis_origin 95 150) '
                              '(pcbplotparams (useauxorigin no)))\n', 1)
        (self.project / 'test.kicad_pcb').write_text(board)
        (self.project / 'test.kicad_sch').write_text('(kicad_sch (version 1))\n')
        (self.project / 'Test.pretty').mkdir()
        (self.project / 'Test.pretty' / 'Small.kicad_mod').write_text(
            '(footprint "Small"\n\t(property "JLC Rotation Offset" "90"))\n')
        (self.project / 'fp-lib-table').write_text(
            '(fp_lib_table\n\t(lib (name "Test") (type "KiCad") (uri "${KIPRJMOD}/Test.pretty") (options "") (descr ""))\n)\n')
        calls = []

        def runner(argv, **kwargs):
            calls.append(argv)
            if argv[2] == 'drc':
                return self.run_cli(argv, **kwargs)
            target = Path(argv[argv.index('--output') + 1])
            if argv[3] == 'gerbers':
                self.assertIn('(useauxorigin yes)', Path(argv[-1]).read_text())
                (target / 'test-F_Cu.gbr').write_text('X1Y2D01*\n')
            elif argv[3] == 'drill':
                (target / 'test.drl').write_text('M48\n')
            elif argv[3] == 'bom':
                target.write_text('"Comment","Designator","Footprint","LCSC Part #","Quantity"\n'
                                  '"10k","U1","Test:Small","","1"\n')
            else:
                target.write_text('Ref,Val,Package,PosX,PosY,Rot,Side\n"U1","10k","Small",1.0,2.0,0.0,top\n')
            return SimpleNamespace(returncode=0)
        runtime = build_kicad_runtime(lambda: 'export', self.environment, self.storage, runner)
        checked = self.check()
        args = {'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'], 'output_dir': 'production/jlc', 'zip_name': 'gerbers.zip',
                'assembly': True, 'work_copy_revision': checked['work_copy_revision'], 'boards': 2}
        runtime.provider.jlc_lookup = lambda code: None
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', args)
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
        drill = next(c for c in calls if c[3] == 'drill')
        self.assertEqual(drill[drill.index('--drill-origin') + 1], 'plot')
        self.assertIn('--use-drill-file-origin', next(c for c in calls if c[3] == 'pos'))
        self.assertEqual(result.values['origin'], 'drill/place origin')
        assembly = result.values['assembly']
        self.assertEqual((list(assembly['missing_lcsc']), list(assembly['corrected'])), (['U1'], ['U1']))
        dest = self.project / 'manufacturing/kicad-outputs/production/jlc'
        self.assertIn('U1,1.0000,2.0000,Top,90', (dest / 'positions.csv').read_text())
        self.assertEqual((dest / 'bom.csv').read_text().splitlines()[1], '10k,U1,Small,')
        # 1 Dec: every build carries its ECO; a line without an LCSC number is not fitted by JLC.
        self.assertIn('| **⚠** U1 |', (dest / 'gerbers_ECO.md').read_text())
        self.assertIn('no LCSC', (dest / 'gerbers_ECO.csv').read_text())
        with zipfile.ZipFile(dest / 'gerbers.zip') as bundle:
            self.assertEqual(set(bundle.namelist()), {'test-F_Cu.gbr', 'test.drl'})
        stale = kicad_call(runtime.executors, 'export_kicad_manufacturing',
                           dict(args, output_dir='production/again', work_copy_revision='0' * 64))
        self.assertEqual(stale.failure['code'], 'work_copy_changed')

    def test_export_works_from_her_real_storage_under_dot_alx(self):
        """18 Nov: her work copies live under .alx/runtime/kicad; the export read its own staged
        files through the reference reader, which refuses every path under .alx."""
        storage = self.root / '.alx' / 'runtime'

        def runner(argv, **kwargs):
            if argv[2] == 'drc':
                return self._drc_under(argv)
            target = Path(argv[argv.index('--output') + 1])
            if argv[3] == 'gerbers':
                (target / 'test-F_Cu.gbr').write_text('X1Y2D01*\n')
            else:
                (target / 'test.drl').write_text('M48\n')
            return SimpleNamespace(returncode=0)
        runtime = build_kicad_runtime(lambda: 'export', self.environment, storage, runner)
        checked = kicad_call(runtime.executors, 'check_kicad_board', {'project_dir': str(self.project)})
        self.assertEqual(checked.state, CapabilityResultState.SUCCEEDED, checked.failure)
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
            'work_copy_id': checked.values['work_copy_id'], 'work_copy_revision': checked.values['work_copy_revision'], 'output_dir': 'production/jlc', 'zip_name': 'g.zip'})
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
        self.assertTrue((self.project / 'manufacturing/kicad-outputs/production/jlc/g.zip').is_file())

    def _drc_under(self, argv):
        Path(argv[argv.index('--output') + 1]).write_text(json.dumps(
            {'violations': [], 'unconnected_items': [], 'schematic_parity': []}))
        return SimpleNamespace(returncode=0)

    def test_manufacturing_comparison_ignores_dates_comments_and_generator(self):
        from alx.providers.kicad import compare_manufacturing
        import zipfile
        old = self.root / 'previous'
        old.mkdir()
        (old / 'top.gbr').write_text('G04 old comment*\n%TF.CreationDate,yesterday*%\n%TF.GenerationSoftware,old*%\nX123Y456D01*\n')
        (old / 'gone.gbr').write_text('gone')
        new = {'top.gbr': b'G04 anything*\n%TF.CreationDate,today*%\nX123Y456D01*\n', 'new.gbr': b'new'}
        with patch('alx.providers.reference_file.Path.home', return_value=self.root):
            first = compare_manufacturing(new, old)
            archive = self.root / 'previous.zip'
            with zipfile.ZipFile(archive, 'w') as bundle:
                for p in old.iterdir():
                    bundle.write(p, p.name)
            self.assertEqual(compare_manufacturing(new, archive), first)
            self.assertEqual({f['name']: f['status'] for f in first['files']},
                             {'top.gbr': 'identical', 'gone.gbr': 'only_in_previous', 'new.gbr': 'only_in_new'})
            new['top.gbr'] += b'X9Y9D01*\n'
            changed = compare_manufacturing(new, old)
            self.assertEqual(changed['files'][-1]['status'], 'differs')
            self.assertEqual(changed['files'][-1]['differing_lines'], 1)

    def test_export_rejects_path_escape_renaming_collision_and_symlink(self):
        runtime = self.manufacturing_runtime()
        checked = self.check()
        for output, renames in (('../escape', {}), ('/absolute', {}), ('production', {'User.1': '../escape'}),
                                ('production', {'User.1': 'test-F_Cu.gbr'})):
            result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
                'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'], 'output_dir': output, 'renames': renames})
            self.assertEqual(result.state, CapabilityResultState.FAILED)
        (self.project / 'manufacturing').symlink_to(self.root)
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
            'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'], 'output_dir': 'production'})
        self.assertEqual(result.failure['code'], 'path_denied')

    def test_references_text_zip_folder_pdf_image_altium_and_icloud(self):
        import zipfile
        import struct
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, NameObject, DictionaryObject
        with patch('alx.providers.reference_file.Path.home', return_value=self.root):
            reference = self.root / 'Library/Mobile Documents/com~apple~CloudDocs/references'
            reference.mkdir(parents=True)
            text = reference / 'notes.txt'
            text.write_text('coverlay 0.05 mm')
            self.assertEqual(self.success('read_reference_file', path=str(text))['text'], 'coverlay 0.05 mm')
            self.assertEqual(self.success('read_reference_file', path=str(reference))['kind'], 'folder')
            archive = reference / 'previous.zip'
            with zipfile.ZipFile(archive, 'w') as bundle:
                bundle.writestr('top.gbr', 'X1Y2D01*')
            self.assertEqual(self.success('read_reference_file', path=str(archive))['entries'][0]['name'], 'top.gbr')
            self.assertEqual(self.success('read_reference_file', path=str(archive), entry='top.gbr')['text'], 'X1Y2D01*')
            pdf = reference / 'report.pdf'
            writer = PdfWriter()
            page = writer.add_blank_page(100, 100)
            font = DictionaryObject({NameObject('/Type'): NameObject('/Font'),
                NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
            page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):
                DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
            stream = DecodedStreamObject()
            stream.set_data(b'BT /F1 12 Tf (Coverlay) Tj ET')
            page[NameObject('/Contents')] = writer._add_object(stream)
            with pdf.open('wb') as file:
                writer.write(file)
            self.assertIn('Coverlay', self.success('read_reference_file', path=str(pdf))['pages'][0]['text'])
            image = reference / 'board.png'
            image.write_bytes(b'\x89PNG\r\n\x1a\n' + b'\x00' * 8 + struct.pack('>II', 320, 200))
            self.assertEqual(self.success('read_reference_file', path=str(image))['width'], 320)
            project = reference / 'board.PrjPcb'
            project.write_text('[Document1]\nDocumentPath=board.PcbDoc\n')
            self.assertEqual(self.success('read_reference_file', path=str(project))['documents'], ('board.PcbDoc',))
            (reference / '.board.PcbDoc.icloud').write_text('placeholder')
            self.assertEqual(self.success('read_reference_file', path=str(reference / 'board.PcbDoc'))['kind'], 'not_downloaded')
            self.assertEqual(self.success('read_reference_file', path=str(reference / '.board.PcbDoc.icloud'))['kind'], 'not_downloaded')

    def test_reference_credential_refusal_and_symlink_escape(self):
        with patch('alx.providers.reference_file.Path.home', return_value=self.root):
            for name in ('.ssh/id_rsa', '.env', 'Library/Keychains/login.keychain-db', 'tokens.json', '.env.local'):
                self.failure('path_denied', 'read_reference_file', path=str(self.root / name))
            self.failure('path_denied', 'read_reference_file', path='/etc/passwd')
            link = self.root / 'link'
            link.symlink_to('/etc/passwd')
            self.failure('path_denied', 'read_reference_file', path=str(link))

    def test_altium_ole_returns_hierarchical_stream_names(self):
        import struct
        header = bytearray(512)
        header[:8] = bytes.fromhex('d0cf11e0a1b11ae1')
        struct.pack_into('<H', header, 30, 9)
        struct.pack_into('<I', header, 48, 1)
        struct.pack_into('<II', header, 68, 0xfffffffe, 0)
        struct.pack_into('<109I', header, 76, 0, *([0xffffffff] * 108))
        fat = bytearray(b'\xff' * 512)
        struct.pack_into('<II', fat, 0, 0xfffffffd, 0xfffffffe)
        directory = bytearray(512)
        for index, (name, kind, child) in enumerate((('Root Entry', 5, 1), ('Board6', 1, 2), ('Data', 2, 0xffffffff))):
            offset = index * 128
            encoded = (name + '\0').encode('utf-16-le')
            directory[offset:offset + len(encoded)] = encoded
            struct.pack_into('<H', directory, offset + 64, len(encoded))
            directory[offset + 66] = kind
            struct.pack_into('<III', directory, offset + 68, 0xffffffff, 0xffffffff, child)
        board = self.root / 'board.PcbDoc'
        board.write_bytes(header + fat + directory)
        with patch('alx.providers.reference_file.Path.home', return_value=self.root):
            result = self.success('read_reference_file', path=str(board))
        self.assertEqual(result['streams'], ('Board6/Data',))
        self.assertFalse(result['board_records_decoded'])

    def test_own_exports_do_not_block_later_guarded_writeback(self):
        edited = self.fixed()
        runtime = self.manufacturing_runtime()
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
            'work_copy_id': edited['work_copy_id'], 'work_copy_revision': edited['work_copy_revision'], 'output_dir': 'production'})
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
        self.success('write_back_kicad_board', **self.write_args(edited))
        self.assertIn('(layer "User.1")', (self.project / 'test.kicad_pcb').read_text())

    LONG_EDIT = ("import sys\nfrom pathlib import Path\n"
                 "(Path(sys.argv[1]).parent / 'notes.txt').write_text(''.join('line %d\\n' % i for i in range(5000)))\n")

    def test_cut_short_edit_report_keeps_full_diff_and_before_after_copies(self):
        checked = self.check()
        edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.LONG_EDIT)
        report = edited['change_report']
        self.assertTrue(report['diffs_truncated'])
        self.assertIn('+line 4999', Path(report['full_diff_path']).read_text())
        before, after = Path(report['before_copy_path']), Path(report['after_copy_path'])
        self.assertEqual((before / 'test.kicad_pcb').read_text(), BOARD)
        self.assertFalse((before / 'notes.txt').exists())
        self.assertIn('line 4999', (after / 'notes.txt').read_text())
        # A later edit with a short report keeps the earlier evidence.
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                     script="import sys\nfrom pathlib import Path\n(Path(sys.argv[1]).parent / 'notes.txt').write_text('short')\n")
        self.assertIn('line 4999', (after / 'notes.txt').read_text())
        self.assertTrue((before / 'test.kicad_pcb').is_file())
        # The before copy is the edit's own snapshot, moved rather than duplicated.
        self.assertEqual(list((self.settings.work_root / checked['work_copy_id']).glob('snapshot-*')), [])

    def test_failing_to_keep_evidence_or_mark_clean_undoes_the_edit(self):
        from alx.providers.kicad import KiCadProvider
        real_rename, real_save = Path.rename, KiCadProvider._save_metadata
        def rename(path, target):
            if path.name.startswith('snapshot-'):
                raise OSError('disk full')
            return real_rename(path, target)
        def save(provider, root, meta):
            if not meta.get('taint') and any(root.glob('evidence/*/before')):
                raise OSError('disk full')
            return real_save(provider, root, meta)
        for name, patched in (('rename', patch.object(Path, 'rename', rename)),
                              ('mark clean', patch.object(KiCadProvider, '_save_metadata', save))):
            with self.subTest(failing=name):
                checked = self.check()
                root = self.settings.work_root / checked['work_copy_id']
                with patched:
                    result = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                                       script=self.LONG_EDIT)
                self.assertEqual(result.state, CapabilityResultState.FAILED)
                if name == 'rename':
                    self.assertEqual(result.failure['recovery']['rollback_status'], 'restored')
                    self.assertFalse((root / 'project' / 'notes.txt').exists())
                    self.assertEqual(list((root / 'evidence').iterdir()), [])
                    self.assertEqual(list(root.glob('snapshot-*')), [])
                    self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                                 script="print('ok')\n")
                else:
                    # Restoring also needs metadata, so the copy stays tainted with its evidence.
                    self.assertTrue(result.failure['recovery']['work_copy_tainted'])
                    self.assertFalse((root / 'project' / 'notes.txt').exists())
                    self.assertEqual(len(list(root.glob('evidence/*/before/test.kicad_pcb'))), 1)
                    self.failure('work_copy_tainted', 'edit_kicad_work_copy',
                                 work_copy_id=checked['work_copy_id'], script="print('ok')\n")

    def test_full_diff_reads_to_the_end_through_reference_reading(self):
        checked = self.check()
        report = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                              script=self.LONG_EDIT)['change_report']
        text, offset = '', 0
        while True:
            page = self.success('read_reference_file', path=report['full_diff_path'], offset=offset)
            text += page['text']
            offset += len(page['text'])
            if not page['truncated']:
                break
        self.assertEqual(text, Path(report['full_diff_path']).read_text())
        self.assertGreater(offset, 24000)
        listed = self.success('read_reference_file', path=report['before_copy_path'])
        self.assertIn('test.kicad_pcb', [e['name'] for e in listed['entries']])
        # A folder pages on from an offset (2 Dec 2026: 386 datasheets, one page of them seen).
        self.assertEqual(self.success('read_reference_file', path=report['before_copy_path'], offset=1)['kind'], 'folder')
        # Elsewhere in AL/X storage nothing is readable, including the work copy itself.
        root = Path(report['full_diff_path']).parents[2]
        for path in (root / 'metadata.json', root / 'project' / 'test.kicad_pcb', root.parent):
            self.failure('path_denied', 'read_reference_file', path=str(path))

    def test_retained_evidence_does_not_count_towards_project_limits(self):
        checked = self.check()
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.LONG_EDIT)
        root = self.settings.work_root / checked['work_copy_id']
        project_bytes = sum(p.stat().st_size for p in (root / 'project').rglob('*') if p.is_file())
        with patch('alx.providers.kicad.MAX_PROJECT_BYTES', project_bytes + 20000):
            edited = self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                                  script=self.LONG_EDIT.replace("'line", "'row"))
            self.assertTrue(edited['change_report']['diffs_truncated'])
            self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'],
                         script="print('unchanged')\n")

    def test_evidence_over_its_own_limit_undoes_the_edit(self):
        checked = self.check()
        root = self.settings.work_root / checked['work_copy_id']
        with patch('alx.providers.kicad.MAX_EVIDENCE_BYTES', 1000):
            result = self.call('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script=self.LONG_EDIT)
        self.assertEqual(result.failure['code'], 'evidence_full')
        self.assertEqual(result.failure['recovery']['rollback_status'], 'restored')
        self.assertFalse((root / 'project' / 'notes.txt').exists())
        self.assertEqual(list((root / 'evidence').iterdir()), [])
        self.success('edit_kicad_work_copy', work_copy_id=checked['work_copy_id'], script="print('ok')\n")

    def test_job_file_is_found_before_renames(self):
        checked = self.check()
        def runner(argv, **kwargs):
            if argv[2] == 'drc':
                return self.run_cli(argv, **kwargs)
            target = Path(argv[argv.index('--output') + 1])
            if argv[3] == 'gerbers':
                (target / 'test-F_Cu.gbr').write_text('X1Y2D01*\n')
                (target / 'test-B_Cu.gbr').write_text('X3Y4D01*\n')
                (target / 'test-job.gbrjob').write_text(json.dumps({'FilesAttributes': [
                    {'Path': 'test-F_Cu.gbr'}, {'Path': 'test-B_Cu.gbr'}]}))
            else:
                (target / 'test.drl').write_text('M48\n')
            return SimpleNamespace(returncode=0)
        runtime = build_kicad_runtime(lambda: 'export', self.environment, self.storage, runner)
        result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
            'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'], 'output_dir': 'production',
            'renames': {'test-job.gbrjob': 'maker.json', 'test-F_Cu.gbr': 'top.gbr',
                        'test-B_Cu.gbr': 'bottom.gbrjob'}})
        self.assertEqual(result.state, CapabilityResultState.SUCCEEDED, result.failure)
        dest = self.project / 'manufacturing/kicad-outputs/production'
        job = json.loads((dest / 'maker.json').read_text())
        self.assertEqual([e['Path'] for e in job['FilesAttributes']], ['top.gbr', 'bottom.gbrjob'])
        self.assertEqual((dest / 'bottom.gbrjob').read_text(), 'X3Y4D01*\n')

    def test_failed_export_keeps_digests_of_completed_files(self):
        checked = self.check()
        runtime = self.manufacturing_runtime()
        real_fsync, calls = os.fsync, []
        def fsync(fd):
            calls.append(fd)
            if len(calls) == 2:
                raise OSError('disk full')
            return real_fsync(fd)
        with patch('alx.providers.kicad.os.fsync', fsync):
            result = kicad_call(runtime.executors, 'export_kicad_manufacturing', {
                'work_copy_id': checked['work_copy_id'], 'work_copy_revision': checked['work_copy_revision'], 'output_dir': 'production'})
        self.assertEqual(result.state, CapabilityResultState.FAILED)
        metadata = json.loads((self.storage / 'kicad.nosync' / checked['work_copy_id'] / 'metadata.json').read_text())
        self.assertEqual(len(metadata['exports']), 1)
        (name, digest), = metadata['exports'].items()
        import hashlib
        self.assertEqual(hashlib.sha256((self.project / name).read_bytes()).hexdigest(), digest)

    def test_edit_timeout_restores_before_return_and_unstoppable_writer_taints(self):
        from alx.contracts.coding import CodingError
        for unstoppable in (False, True):
            checked = self.check()
            root = self.settings.work_root / checked['work_copy_id']
            initial = inventory(root / 'project')
            def execute(executable, script, board):
                Path(board).write_text(BOARD + '\n')
                if unstoppable:
                    raise CodingError('session_interrupted', reason_code='session_unstoppable')
                raise subprocess.TimeoutExpired('python', 120)
            provider = KiCadProvider(self.settings, self.execute_cli, execute)
            with self.assertRaises(KiCadError) as caught:
                provider.edit({'work_copy_id': checked['work_copy_id'], 'script': 'pass'})
            self.assertEqual(inventory(root / 'project'), initial)
            self.assertEqual(caught.exception.recovery['work_copy_tainted'], unstoppable)
            self.assertEqual(bool(json.loads((root / 'metadata.json').read_text()).get('taint')), unstoppable)

    def test_comparison_preserves_geometry_on_same_line_as_comment(self):
        from alx.providers.kicad import normalized_manufacturing
        self.assertEqual(normalized_manufacturing(b'G04 ignored*X1Y2D01*\n'), ['X1Y2D01*'])
        self.assertNotEqual(normalized_manufacturing(b'G04 ignored*X1Y2D01*\n'),
                            normalized_manufacturing(b'G04 ignored*X3Y4D01*\n'))

    def test_reference_zip_rejects_unsafe_entries_and_reports_truncation(self):
        import zipfile
        archive = self.root / 'unsafe.zip'
        with patch('alx.providers.reference_file.Path.home', return_value=self.root):
            for name in ('../outside.txt', '/absolute.txt', '.ssh/id_rsa'):
                with zipfile.ZipFile(archive, 'w') as bundle:
                    bundle.writestr(name, 'refused')
                self.failure('path_denied', 'read_reference_file', path=str(archive))
            text = self.root / 'large.txt'
            text.write_text('x' * 25000)
            result = self.success('read_reference_file', path=str(text))
            self.assertTrue(result['truncated'])
            self.assertEqual(len(result['text']), 24000)

    def test_home_icloud_project_is_checkable_without_configured_design_root(self):
        import shutil
        icloud = self.root / 'Library/Mobile Documents/com~apple~CloudDocs/RoomReader'
        shutil.copytree(self.project, icloud)
        with patch('alx.providers.reference_file.Path.home', return_value=self.root):
            result = self.success('check_kicad_board', project_dir=str(icloud))
        self.assertTrue(result['work_copy_id'])

    def test_copy_mutations_are_serialized_across_provider_instances(self):
        checked = self.check()
        provider = KiCadProvider(self.settings, self.execute_cli)
        with provider._locked(checked['work_copy_id']):
            self.failure('work_copy_busy', 'edit_kicad_work_copy',
                         work_copy_id=checked['work_copy_id'], script='pass')

    def test_reference_tilde_path_and_credential_symlink(self):
        with patch.dict('os.environ', {'HOME': str(self.root)}):
            (self.root / 'reference.txt').write_text('reference')
            result = self.success('read_reference_file', path='~/reference.txt')
            self.assertEqual(result['text'], 'reference')
            private = self.root / 'tokens.txt'
            private.write_text('never read')
            (self.root / 'innocent.txt').symlink_to(private)
            self.failure('path_denied', 'read_reference_file', path='~/innocent.txt')


class FlatSymbolTests(unittest.TestCase):
    def test_a_derived_library_part_is_stored_whole_under_its_own_name(self):
        from alx.providers.kicad import flat_symbol, sexpr
        library = (
            '(kicad_symbol_lib (version 20241209)\n'
            '\t(symbol "C" (pin_names (offset 0.254)) (in_bom yes) (on_board yes)\n'
            '\t\t(property "Reference" "C" (at 0 0 0))\n\t\t(property "Value" "C" (at 0 0 0))\n'
            '\t\t(property "ki_keywords" "cap" (at 0 0 0))\n'
            '\t\t(symbol "C_0_1" (polyline (pts (xy -2 -0.7) (xy 2 -0.7))))\n'
            '\t\t(symbol "C_1_1" (pin passive line (at 0 3.8 270) (length 3) (name "~") (number "1"))))\n'
            '\t(symbol "CC36" (extends "C")\n\t\t(property "Reference" "C" (at 0 0 0))\n'
            '\t\t(property "Value" "36p" (at 0 0 0))\n\t\t(property "MPN" "CC36" (at 0 0 0)))\n)\n')
        tree = sexpr(library)
        node = [n for n in tree.named('symbol') if n.children[1] == 'CC36'][0]
        flat = flat_symbol(library, tree, node, 'CC36')
        self.assertNotIn('extends', flat)
        self.assertIn('(symbol "CC36_0_1"', flat)
        self.assertIn('(symbol "CC36_1_1"', flat)
        self.assertIn('"MPN" "CC36"', flat)
        self.assertIn('"Value" "36p"', flat)
        self.assertNotIn('"Value" "C"', flat)
        self.assertIn('"ki_keywords" "cap"', flat)
        self.assertEqual(sexpr(flat).children[1], 'CC36')


if __name__ == '__main__':
    unittest.main()
