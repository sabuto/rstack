import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import repository
from route import targets


ROOT = Path(__file__).resolve().parent


class RepositoryRouting(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        (self.root / '.git').mkdir()
        self.path = self.root / '.rstack.yaml'
        self.config = json.loads((ROOT / 'profiles.json').read_text())
        # Pin the default and roles under test so editing shipped preferences cannot break routing tests.
        self.config['default'] = 'balanced'
        self.config['profiles']['everyday'].update({
            'feature': ['astra medium'], 'research': ['haiku medium'], 'bug-fix': ['sonnet low'],
            'complex-debugging': ['opus high']})

    def preferences(self, extra=''):
        self.path.write_text('version: 1\nprofile: everyday\n' + extra)

    def test_opt_in_and_override(self):
        before = repository.apply(self.config, self.root)
        self.assertEqual(before['default'], 'balanced')
        self.preferences()
        nested = self.root / 'src'
        nested.mkdir()
        result = repository.apply(self.config, nested)
        self.assertEqual(result['default'], 'everyday')
        self.assertEqual(result['repository']['max_parallel_agents'], 3)
        self.assertEqual(repository.apply(self.config, nested, 'economy')['default'], 'economy')
        self.assertEqual(self.config['default'], 'balanced')
        (nested / '.git').touch()
        self.assertEqual(repository.apply(self.config, nested)['default'], 'balanced')

    def test_effort_and_account_are_independent(self):
        self.preferences('effort:\n  default: medium\n  research: low\n  implementation: high\n')
        config = repository.apply(self.config, self.root)
        routing = {'selected': {'codex': 'work-instance'}, 'defaults': {}}
        self.assertEqual(targets(config, 'everyday', 'feature', routing=routing)[0],
                         {'providerInstanceId': 'work-instance', 'model': 'gpt-6.3-astra', 'effort': 'high'})
        self.assertEqual(config['profiles']['everyday']['research'], ['haiku low'])

    def test_escalation_and_ceiling(self):
        self.preferences()
        for failures, expected in [(0, 'medium'), (1, 'medium'), (2, 'high'), (9, 'high')]:
            result = repository.apply(self.config, self.root, failures=failures)
            self.assertEqual(result['profiles']['everyday']['feature'], ['astra ' + expected])
        self.preferences('orchestration:\n  automatic_escalation: false\n  maximum_automatic_effort: medium\n')
        roles = repository.apply(self.config, self.root, failures=5)['profiles']['everyday']
        self.assertEqual(roles['bug-fix'], ['sonnet low'])
        self.assertEqual(roles['complex-debugging'], ['opus medium'])

    def test_reject_unsafe_or_ambiguous_preferences(self):
        for extra in ['accounts: other', 'profile: maximum', 'orchestration:\n  max_parallel_agents: 8',
                      'safety:\n  deployment: allowed', 'effort:\n  feature: max', 'effort:\n  unknown: low',
                      'verification:\n  required_before_completion: true', 'verification:\n  skill: ../escape',
                      'orchestration:\n  automatic_escalation: yes', 'command: !!tag']:
            self.preferences(extra)
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                repository.apply(self.config, self.root)

    def test_no_symlink_config(self):
        self.path.symlink_to(self.root / 'elsewhere')
        with self.assertRaises(ValueError):
            repository.apply(self.config, self.root)

    def test_sonnsturant_pilot_both_distributions(self):
        skill = self.root / '.claude/skills/verify-sonnsturant/SKILL.md'
        skill.parent.mkdir(parents=True)
        skill.write_text('Fixture only; do not execute')
        self.path.write_text(repository.template(self.root, 'everyday'))
        for host in ['codex', 'claude']:
            command = [sys.executable, '-B', ROOT / 'dist' / host / 'route.py', '--repo', self.root, '--dry-run']
            result = json.loads(subprocess.check_output(command, env={**os.environ, 'HOME': str(self.root)}))
            self.assertEqual(result['policy']['verification_skill'], str(skill.relative_to(self.root)))
            self.assertTrue(result['policy']['required_before_completion'])
            self.assertEqual([seat['effort'] for seat in result['roles']['arena']], ['medium', 'medium'])
            for role, model, effort in [('research', 'claude-haiku-5-5', 'medium'),
                                        ('complex-debugging', 'claude-opus-5-6', 'high'),
                                        ('refactoring', 'claude-opus-5-6', 'medium')]:
                self.assertEqual(result['roles'][role], [
                    {'providerInstanceId': 'claudeAgent', 'model': model, 'effort': effort}])
            self.assertEqual(result['roles']['feature'][0]['effort'], 'medium')
            self.assertFalse(result['checked'])
        skill.unlink()
        with self.assertRaises(ValueError):
            repository.apply(self.config, self.root)
