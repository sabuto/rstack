import importlib.machinery
import importlib.util
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True  # keep __pycache__ out of skills/, which the build copies

PATH = Path(__file__).resolve().parent / 'skills' / 'babysit-pr' / 'scripts' / 'pr-wait'
loader = importlib.machinery.SourceFileLoader('pr_wait', str(PATH))
spec = importlib.util.spec_from_loader('pr_wait', loader)
pr_wait = importlib.util.module_from_spec(spec)
loader.exec_module(pr_wait)


class FakeForgejo(pr_wait.Forgejo):
    def __init__(self, responses):
        super().__init__('forge.example', 'team/app', 'token')
        self.responses = responses

    def get(self, path, allow_404=False):
        return self.responses.get(path.split('?')[0])


def user(login):
    return {'login': login}


class ForgejoTest(unittest.TestCase):
    def test_remote_and_alias(self):
        self.assertEqual(pr_wait.parse_remote('ssh://git@forge.example:2222/Team/app.git'), ('forge.example:2222', 'Team/app'))
        self.assertEqual(pr_wait.parse_remote('git@github.com:sabuto/rstack.git'), ('github.com', 'sabuto/rstack'))
        self.assertEqual(pr_wait.parse_remote('https://forge.example/Team/app'), ('forge.example', 'Team/app'))
        keys = {'hosts': {'forge.example': {}}, 'aliases': {'forge.example:2222': 'forge.example'}}
        self.assertEqual(pr_wait.forgejo_host('forge.example:2222', keys), 'forge.example')
        self.assertIsNone(pr_wait.forgejo_host('github.com', keys))

    def test_required_patterns_and_mergeable(self):
        names = ['CI / Web (pull_request)', 'CI / Web (push)']
        self.assertEqual(pr_wait.expand_required({'CI / Web (pull_request)', 'Lint*'}, names), {'CI / Web (pull_request)', 'Lint*'})
        self.assertEqual(pr_wait.expand_required({'CI / *'}, names), set(names))
        self.assertEqual(pr_wait.forgejo_unmergeable(False, 'abc', None), ('UNKNOWN', 'abc'))
        self.assertEqual(pr_wait.forgejo_unmergeable(False, 'abc', 'abc'), ('DIRTY', 'abc'))
        self.assertEqual(pr_wait.forgejo_unmergeable(True, 'abc', 'abc'), ('CLEAN', None))

    def test_pull_request_shape(self):
        repo = 'repos/team/app'
        forge = FakeForgejo({
            f'{repo}/pulls/7': {'html_url': 'https://forge.example/team/app/pulls/7', 'state': 'open', 'merged': False,
                                'mergeable': True, 'head': {'sha': 'h' * 40}, 'base': {'ref': 'main'}, 'user': user('rob')},
            'user': user('rob'),
            f'{repo}/branches/main': {'commit': {'id': 'b' * 40}},
            f'{repo}/compare/{"h" * 40}...{"b" * 40}': {'total_commits': 2},
            f'{repo}/issues/7/comments': [{'id': 5, 'html_url': 'u5', 'body': 'hi', 'user': user('ann')}],
            f'{repo}/pulls/7/reviews': [
                {'id': 9, 'state': 'REQUEST_CHANGES', 'body': 'fix', 'commit_id': 'h' * 40, 'user': user('ann'), 'comments_count': 2},
                {'id': 10, 'state': 'PENDING', 'body': '', 'commit_id': '', 'user': user('rob'), 'comments_count': 0},
            ],
            f'{repo}/pulls/7/reviews/9/comments': [
                {'id': 12, 'path': 'a.py', 'position': 3, 'body': 'reply', 'user': user('ann'), 'resolver': None},
                {'id': 11, 'path': 'a.py', 'position': 3, 'body': 'first', 'user': user('ann'), 'resolver': None},
            ],
            f'{repo}/commits/{"h" * 40}/status': {'statuses': [
                {'context': 'CI / Web', 'status': 'failure', 'target_url': '/team/app/actions/runs/1/jobs/0'},
            ]},
        })
        pr = forge.fetch_pr(7)
        self.assertEqual((pr['state'], pr['mergeStateStatus'], pr['viewer']), ('OPEN', 'BEHIND', 'rob'))
        self.assertEqual([r['state'] for r in pr['reviews']['nodes']], ['CHANGES_REQUESTED'])
        thread, = pr['reviewThreads']['nodes']
        self.assertEqual([c['body'] for c in thread['comments']['nodes']], ['first', 'reply'])
        self.assertFalse(thread['isResolved'])
        checks = forge.fetch_checks('h' * 40)
        self.assertEqual(checks['CI / Web']['bucket'], 'fail')
        self.assertEqual(checks['CI / Web']['link'], 'https://forge.example/team/app/actions/runs/1/jobs/0')


if __name__ == '__main__':
    unittest.main()
