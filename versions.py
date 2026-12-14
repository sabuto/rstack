import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
STAMP = '.rstack-build.json'
NUMBER = r'(?:0|[1-9][0-9]*)'
VERSION_PATTERN = rf'{NUMBER}\.{NUMBER}\.{NUMBER}'


def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=ROOT, text=True).strip()


def source_info():
    version = (ROOT / 'VERSION').read_text().strip()
    if not re.fullmatch(VERSION_PATTERN, version):
        raise ValueError('VERSION must contain a stable major.minor.patch number')
    if not (ROOT / '.git').exists():
        return {'version': version, 'commit': None, 'dirty': None}
    return {'version': version, 'commit': git('rev-parse', 'HEAD'),
            'dirty': bool(git('status', '--porcelain', '--untracked-files=all'))}


def installed_info(release):
    if not (release / 'hosts.json').is_file():
        return {}
    result = {}
    for host in json.loads((release / 'hosts.json').read_text()):
        stamp = release / host / STAMP
        if stamp.exists():
            result[host] = json.loads(stamp.read_text())
        else:
            manifest = json.loads((release / host / 'plugin.json').read_text())
            result[host] = {'version': manifest['version'], 'commit': None, 'dirty': None}
    return result


def remote_info(output):
    refs = {}
    for line in output.splitlines():
        commit, ref = line.split()
        refs[ref] = commit
    tags = [ref for ref in refs if re.fullmatch('refs/tags/v' + VERSION_PATTERN, ref)]
    latest = None
    if tags:
        tag = max(tags, key=lambda ref: tuple(map(int, ref.split('/v')[1].split('.'))))
        latest = {'version': tag.split('/v')[1], 'commit': refs.get(tag + '^{}', refs[tag])}
    return {'main': refs['refs/heads/main'], 'latest_release': latest}


def report(store, remote=False):
    result = {'source': source_info(), 'installed': installed_info(store / 'current'),
              'previous': installed_info(store / 'previous')}
    if remote:
        result['origin'] = remote_info(git('ls-remote', 'origin', 'refs/heads/main', 'refs/tags/v*'))
    return result


def require_revision(info, revision):
    if not re.fullmatch('[0-9a-f]{40}', revision) or info['commit'] != revision or info['dirty'] is not False:
        raise ValueError('Expected a clean checkout at the approved full commit SHA')
