import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from route import targets


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / '.upstream'
DIST = ROOT / 'dist'
LOCK = json.loads((ROOT / 'pstack.lock').read_text())


def export_pstack(destination):
    if not SOURCE.exists():
        subprocess.run(['git', 'clone', '--no-checkout', LOCK['repo'], SOURCE], check=True)
    archive = ['git', '-C', SOURCE, 'archive', LOCK['commit'], LOCK['source']]
    with tempfile.TemporaryFile() as stream:
        subprocess.run(archive, stdout=stream, check=True)
        stream.seek(0)
        subprocess.run(['tar', '-xf', '-', '-C', destination], stdin=stream, check=True)
    plugin = destination / LOCK['source']
    if json.loads((plugin / 'plugin.json').read_text())['version'] != LOCK['version']:
        raise ValueError('Pinned version mismatch')
    return plugin


def prepare(plugin, host):
    for filename in ['adapter.md', 'profiles.json', 'route.py']:
        shutil.copy2(ROOT / filename, plugin)
    for filename in ['plugin.json', '.claude-plugin/plugin.json']:
        manifest = plugin / filename
        manifest.write_text(json.dumps({
            'name': 'rstack', 'version': '0.1.0',
            'author': {'name': 'sabuto'},
            'description': 'T3-aware workflows derived from Lauren Tan’s pstack',
        }, indent=2) + '\n')
    for path in (plugin / 'docs').rglob('*.md'):
        path.write_text(path.read_text().replace('pstack:', 'rstack:'))
    for path in (plugin / 'agents').glob('*.md'):
        lines = path.read_text().splitlines()
        path.write_text('\n'.join('model: inherit' if line.startswith('model:') else line for line in lines) + '\n')
    skills = plugin / 'skills'
    setup = skills / 'setup-pstack' / 'SKILL.md'
    setup.write_text('''---
name: setup-pstack
description: Inspect rstack profiles and propose model routing changes without overwriting upstream rules.
---
Review available providers against profiles.json. Show missing roles and models. Propose changes to the source profiles.json in the rstack repository, not generated files. Ask before editing or reinstalling.
''')
    for path in skills.glob('*/SKILL.md'):
        header, body = path.read_text().split('\n---\n', 1)
        if host == 'codex':
            header = header.replace('\nname: ', '\nname: rstack-', 1)
        body = '\n'.join(line for line in body.splitlines() if not line.startswith('In Claude Code, read [the Claude Code adapter]'))
        directive = 'First read [rstack dispatch](../../adapter.md). Its routing rules replace tool and model instructions below. Resolve symlinks before following relative paths.'
        path.write_text(header + '\n---\n\n' + directive + '\n\n' + body.replace('pstack:', 'rstack:').strip() + '\n')


def build():
    config = json.loads((ROOT / 'profiles.json').read_text())
    if config['default'] not in config['profiles']:
        raise ValueError('Unknown default profile')
    for profile, roles in config['profiles'].items():
        for role in roles:
            if not targets(config, profile, role):
                raise ValueError(f'Empty role {profile}/{role}')
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIST) as folder:
        staging = Path(folder)
        source = export_pstack(staging)
        for host in ['claude', 'codex']:
            plugin = staging / host
            shutil.copytree(source, plugin)
            prepare(plugin, host)
            output = DIST / host
            if output.exists():
                if not (output / '.rstack-generated').is_file() or output.is_symlink():
                    raise ValueError(f'Refusing to replace {output}')
                output.rename(staging / ('previous-' + host))
            (plugin / '.rstack-generated').touch()
            plugin.rename(output)
        print('Built', len(list((source / 'skills').glob('*/SKILL.md'))), 'skills per host')


def install_codex(home):
    directory = home / '.agents' / 'skills'
    sources = sorted((DIST / 'codex' / 'skills').glob('*/SKILL.md'))
    if not sources:
        raise ValueError('Run build first')
    pending = []
    for skill in sources:
        link = directory / ('rstack-' + skill.parent.name)
        if link.is_symlink() and link.resolve() == skill.parent:
            continue
        if os.path.lexists(link):
            raise ValueError(f'Refusing to overwrite {link}')
        pending.append((link, skill.parent))
    directory.mkdir(parents=True, exist_ok=True)
    for link, target in pending:
        link.symlink_to(target, target_is_directory=True)
    print(f'Added {len(pending)} links under {directory}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['build', 'install-codex'])
    args = parser.parse_args()
    if args.command == 'build':
        build()
    else:
        install_codex(Path.home())
