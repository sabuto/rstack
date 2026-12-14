import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from lifecycle import manage
from route import setup

from route import targets
from rstack import DIST, ROOT, install_codex


class Routing(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / 'profiles.json').read_text())
        self.capabilities = {'providers': []}
        for instance, model, option in [('claudeAgent', 'claude-opus-5-5', 'effort'),
                                        ('codex', 'gpt-6.3-astra', 'reasoningEffort')]:
            self.capabilities['providers'].append({
                'providerInstanceId': instance, 'driverKind': instance,
                'canRunChildTask': True, 'canRunCrossProviderChildTask': True,
                'models': [{'id': model, 'options': [{'id': option, 'values': ['high']}]}],
            })

    def test_provider_options(self):
        seats = targets(self.config, 'balanced', 'arena', self.capabilities)
        self.assertEqual([seat['options'] for seat in seats], [{'effort': 'high'}, {'reasoningEffort': 'high'}])

    def test_disabled(self):
        self.capabilities['providers'][1]['canRunChildTask'] = False
        with self.assertRaises(ValueError):
            targets(self.config, 'balanced', 'feature', self.capabilities)

    def test_missing_model(self):
        with self.assertRaises(KeyError):
            targets(self.config, 'balanced', 'swarm', self.capabilities)

    def test_original(self):
        self.assertEqual(targets(self.config, 'original-pstack', 'arena')[-1], {})


class Installation(unittest.TestCase):
    def test_managed_codex_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(Path, 'home', return_value=Path(folder)):
            store = Path(folder) / 'store'
            manage('install', DIST, 'codex', store=store)
            original = (store / 'current').resolve()
            links = list((Path(folder) / '.agents/skills').iterdir())
            self.assertEqual(len(links), 62)
            for link in links:
                self.assertIn('name: ' + link.name + '\n', (link / 'SKILL.md').read_text())
            manage('update', DIST, store=store)
            self.assertNotEqual(original, (store / 'current').resolve())
            manage('rollback', DIST, store=store)
            self.assertEqual(original, (store / 'current').resolve())
            manage('uninstall', DIST, store=store)
            self.assertFalse(any(link.is_symlink() for link in links))

    def test_setup_recovers_stale_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Path(folder) / 'settings.json'
            settings.write_text('{"default":"cheap","models":{"obsolete":["old","old"]}}')
            with patch('builtins.input', side_effect=['economy', '', '', '', '', 'y']):
                setup(settings)
            self.assertEqual(json.loads(settings.read_text()), {'default': 'economy', 'models': {}})

    def test_marketplace_failure_restores_plugin(self):
        with tempfile.TemporaryDirectory() as folder, patch('lifecycle.claude') as cli:
            store = Path(folder) / 'store'
            cli.return_value = '[]'
            manage('install', DIST, 'claude', store=store)
            original = (store / 'current').resolve()
            registry = json.dumps([{'name': 'rstack-local', 'installLocation': str(original)}])
            cli.side_effect = [registry, '', OSError('remove failed'), '']
            with self.assertRaises(OSError):
                manage('update', DIST, store=store)
            self.assertEqual((store / 'current').resolve(), original)
            cli.assert_called_with('install', 'rstack@rstack-local', '--scope', 'user')

    def test_generated_skills(self):
        for host in ['claude', 'codex']:
            plugin = DIST / host
            self.assertIn('Lauren Tan', (plugin / 'LICENSE').read_text())
            skills = list(plugin.glob('skills/*/SKILL.md'))
            self.assertEqual(len(skills), 62)
            for skill in skills:
                self.assertIn('../../adapter.md', skill.read_text())

    def test_no_clobber_and_repeat_install(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            directory = home / '.agents/skills'
            directory.mkdir(parents=True)
            conflict = directory / 'rstack-swarm'
            conflict.touch()
            with self.assertRaises(ValueError):
                install_codex(home)
            self.assertEqual(list(directory.iterdir()), [conflict])
            conflict.unlink()
            install_codex(home)
            install_codex(home)
            self.assertEqual(len(list(directory.iterdir())), 62)
            self.assertTrue((directory / 'rstack-arena/SKILL.md').is_file())
