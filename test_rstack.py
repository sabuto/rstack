import json
from pathlib import Path
import tempfile
import unittest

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
    def test_generated_skills(self):
        for host in ['claude', 'codex']:
            plugin = DIST / host
            self.assertIn('Lauren Tan', (plugin / 'LICENSE').read_text())
            skills = list(plugin.glob('skills/*/SKILL.md'))
            self.assertEqual(len(skills), 60)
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
            self.assertEqual(len(list(directory.iterdir())), 60)
            self.assertTrue((directory / 'rstack-arena/SKILL.md').is_file())
