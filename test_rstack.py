import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from argparse import Namespace
import accounts
from lifecycle import manage
from route import setup

from route import targets
from rstack import DIST, MATT_LOCK, ROOT, add_matt, install_codex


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

    def test_antigravity_thought_level(self):
        self.capabilities['providers'].append({
            'providerInstanceId': 'antigravity', 'driverKind': 'antigravity',
            'canRunChildTask': True, 'canRunCrossProviderChildTask': True,
            'models': [{'id': 'gemini-4-neon', 'options': [{'id': 'thought_level', 'values': ['low', 'medium', 'high']}]}]})
        config = json.loads(json.dumps(self.config))
        config['profiles']['everyday']['feature'] = ['neon medium']
        self.assertEqual(targets(config, 'everyday', 'feature', self.capabilities),
                         [{'providerInstanceId': 'antigravity', 'model': 'gemini-4-neon',
                           'options': {'thought_level': 'medium'}}])
        config['profiles']['everyday']['feature'] = ['neon xhigh']
        with self.assertRaises(ValueError):
            targets(config, 'everyday', 'feature', self.capabilities)

    def test_everyday_review_pool_includes_neon(self):
        pool = self.config['profiles']['everyday']['review']
        self.assertEqual(pool, ['opus56 high', 'neon medium', 'astra medium'])

    def test_everyday_cross_model_roles_use_neon_not_astra(self):
        profile = self.config['profiles']['everyday']
        for role in ('arena', 'interrogate', 'judge'):
            self.assertEqual(profile[role], ['opus56 medium', 'neon medium'])

    def test_disabled(self):
        self.capabilities['providers'][1]['canRunChildTask'] = False
        with self.assertRaises(ValueError):
            targets(self.config, 'balanced', 'feature', self.capabilities)

    def test_missing_model(self):
        with self.assertRaises(KeyError):
            targets(self.config, 'balanced', 'swarm', self.capabilities)

    def test_original(self):
        self.assertEqual(targets(self.config, 'original-pstack', 'arena')[-1], {})

    def test_project_account_precedence(self):
        catalog = self.capabilities
        codex = catalog['providers'][1]
        catalog['providers'].extend(dict(codex, providerInstanceId=name) for name in ['work-id', 'other-id'])
        catalog['inheritedProviderInstanceId'] = 'other-id'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'accounts.json'
            args = Namespace(project='project-one', account=['codex=work'], t3_default='codex=codex',
                             bind=['codex', 'work', 'work-id'], clear=None)
            accounts.configure(args, catalog, path)
            args.account = []
            args.bind = ['codex', 'personal', 'codex']
            accounts.configure(args, catalog, path)

            def selected():
                seats = targets(self.config, 'balanced', 'arena', catalog, accounts.context(args, path))
                self.assertEqual(seats[0]['providerInstanceId'], 'claudeAgent')
                return seats[1]['providerInstanceId']

            self.assertEqual(selected(), 'work-id')
            args.account = ['codex=personal']
            self.assertEqual(selected(), 'codex')
            args.account = []
            self.assertEqual(selected(), 'work-id')
            args.project = 'project-two'
            self.assertEqual(selected(), 'codex')
            args.t3_default = None
            self.assertEqual(selected(), 'other-id')
            catalog['inheritedProviderInstanceId'] = 'claudeAgent'
            self.assertEqual(selected(), 'codex')
            args.project = None
            with self.assertRaises(ValueError):
                selected()
            args.project = 'project-one'
            args.bind = None
            args.clear = 'codex'
            accounts.configure(args, catalog, path)
            self.assertEqual(selected(), 'codex')

    def test_no_fallback_on_bad_account(self):
        self.capabilities['providers'].append(dict(self.capabilities['providers'][1],
                                                   providerInstanceId='disabled', canRunChildTask=False))
        for instance in ['missing', 'disabled', 'claudeAgent']:
            with self.subTest(instance=instance), self.assertRaises(ValueError):
                targets(self.config, 'balanced', 'feature', self.capabilities,
                        {'selected': {'codex': instance}, 'defaults': {}})

    def test_inheritance_cannot_escape_project(self):
        self.capabilities['inheritedProviderInstanceId'] = 'codex'
        self.config['profiles']['balanced']['test'] = ['inherit-parent']
        with self.assertRaisesRegex(ValueError, 'Parent conflicts'):
            targets(self.config, 'balanced', 'test', self.capabilities,
                    {'selected': {'codex': 'other'}, 'defaults': {}})

    def test_claude_parent_only_affects_claude(self):
        self.capabilities['providers'].append(dict(self.capabilities['providers'][0], providerInstanceId='second'))
        self.capabilities['inheritedProviderInstanceId'] = 'second'
        seats = targets(self.config, 'balanced', 'arena', self.capabilities)
        self.assertEqual([seat['providerInstanceId'] for seat in seats], ['second', 'codex'])


class Installation(unittest.TestCase):
    def test_managed_codex_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(Path, 'home', return_value=Path(folder)):
            store = Path(folder) / 'store'
            manage('install', DIST, 'codex', store=store)
            original = (store / 'current').resolve()
            links = list((Path(folder) / '.agents/skills').iterdir())
            self.assertEqual(len(links), 98)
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
            models = json.loads((ROOT / 'profiles.json').read_text())['models']
            answers = ['economy'] + [''] * len(models) + ['y']
            with patch('builtins.input', side_effect=answers):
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
            self.assertEqual(len(skills), 98)
            for skill in skills:
                self.assertIn('../../adapter.md', skill.read_text())

    def test_matt_skills(self):
        quiet = {'matt-tdd', 'code-review', 'research', 'prototype'}
        automatic = {'grilling', 'domain-modeling', 'codebase-design', 'writing-for-agents'}
        for host, prefix in [('claude', ''), ('codex', 'rstack-')]:
            skills = DIST / host / 'skills'
            for item in MATT_LOCK['skills']:
                original = Path(item).name
                name = MATT_LOCK['rename'].get(original, original)
                header, body = (skills / name / 'SKILL.md').read_text().split('\n---\n', 1)
                policy = (skills / name / 'agents/openai.yaml').read_text()
                with self.subTest(host=host, name=name):
                    self.assertIn(f'\nname: {prefix}{name}\n', header)
                    self.assertIn('Matt Pocock skills section', body)
                    self.assertIn('Matt Pocock', (skills / name / 'LICENSE').read_text())
                    self.assertEqual('disable-model-invocation: true' in header, name not in automatic)
                    self.assertEqual('allow_implicit_invocation: false' in policy, name not in automatic)
            self.assertTrue(quiet <= {path.name for path in skills.iterdir()})
            self.assertNotIn('Matt Pocock', (skills / 'tdd/SKILL.md').read_text())
            self.assertTrue((skills / 'setup-matt-pocock-skills/issue-tracker-forgejo.md').is_file())

    def test_matt_skills_never_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            taken = Path(folder) / Path(MATT_LOCK['skills'][0]).name
            taken.mkdir()
            (taken / 'SKILL.md').write_text('original')
            with self.assertRaisesRegex(ValueError, 'already taken'):
                add_matt(Path(folder), Path(folder))
            self.assertEqual((taken / 'SKILL.md').read_text(), 'original')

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
            self.assertEqual(len(list(directory.iterdir())), 98)
            self.assertTrue((directory / 'rstack-arena/SKILL.md').is_file())
