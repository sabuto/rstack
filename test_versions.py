import tempfile
import unittest
from pathlib import Path

import versions


class Versions(unittest.TestCase):
    def test_remote_picks_highest_numeric_tag(self):
        out = '\n'.join(['a' * 40 + ' refs/heads/main',
                         'b' * 40 + ' refs/tags/v0.9.0', 'c' * 40 + ' refs/tags/v0.10.0',
                         'd' * 40 + ' refs/tags/v0.10.0^{}', 'e' * 40 + ' refs/tags/v1.0.0-rc1'])
        info = versions.remote_info(out)
        self.assertEqual(info['main'], 'a' * 40)
        self.assertEqual(info['latest_release'], {'version': '0.10.0', 'commit': 'd' * 40})

    def test_require_revision(self):
        sha = 'a' * 40
        versions.require_revision({'commit': sha, 'dirty': False}, sha)
        for info, rev in [({'commit': sha, 'dirty': True}, sha), ({'commit': sha, 'dirty': False}, 'a' * 7),
                          ({'commit': 'b' * 40, 'dirty': False}, sha), ({'commit': None, 'dirty': None}, sha)]:
            with self.assertRaises(ValueError):
                versions.require_revision(info, rev)

    def test_installed_info_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(versions.installed_info(Path(folder) / 'nope'), {})

    def test_version_file_is_stable_semver(self):
        self.assertRegex(versions.source_info()['version'], versions.VERSION_PATTERN)


if __name__ == '__main__':
    unittest.main()
