import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import accounts
import versions
from route import setup, targets
from lifecycle import STORE, manage, run_doctor


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / '.upstream'
DIST = ROOT / 'dist'
LOCK = json.loads((ROOT / 'pstack.lock').read_text())
MATT_SOURCE = ROOT / '.upstream-matt'
MATT_LOCK = json.loads((ROOT / 'mattpocock.lock').read_text())
EXPLICIT_POLICY = 'policy:\n  allow_implicit_invocation: false\n'


def export(lock, cache, paths, destination):
    if not cache.exists():
        subprocess.run(['git', 'clone', '--no-checkout', lock['repo'], cache], check=True)
    archive = ['git', '-C', cache, 'archive', lock['commit'], *paths]
    with tempfile.TemporaryFile() as stream:
        subprocess.run(archive, stdout=stream, check=True)
        stream.seek(0)
        subprocess.run(['tar', '-xf', '-', '-C', destination], stdin=stream, check=True)


def check_version(manifest, lock):
    if json.loads(manifest.read_text())['version'] != lock['version']:
        raise ValueError('Pinned version mismatch')


def export_pstack(destination):
    export(LOCK, SOURCE, [LOCK['source']], destination)
    plugin = destination / LOCK['source']
    check_version(plugin / 'plugin.json', LOCK)
    return plugin


def export_matt(destination):
    destination.mkdir()
    export(MATT_LOCK, MATT_SOURCE, [MATT_LOCK['source'], 'LICENSE', '.claude-plugin/plugin.json'], destination)
    check_version(destination / '.claude-plugin/plugin.json', MATT_LOCK)
    return destination


def add_matt(source, skills):
    names = set()
    for item in MATT_LOCK['skills']:
        original = Path(item).name
        name = MATT_LOCK['rename'].get(original, original)
        target = skills / name
        if (target / 'SKILL.md').exists():
            raise ValueError(f'Skill name already taken: {name}')
        shutil.copytree(source / MATT_LOCK['source'] / item, target, dirs_exist_ok=True)
        shutil.copy2(source / 'LICENSE', target)
        path = target / 'SKILL.md'
        header, body = path.read_text().split('\n---\n', 1)
        header = header.replace(f'\nname: {original}', f'\nname: {name}', 1)
        if original in MATT_LOCK['explicit_only']:
            header += '\ndisable-model-invocation: true'
            policy = target / 'agents/openai.yaml'
            if 'policy:' in policy.read_text():
                raise ValueError(f'Unexpected Codex policy: {name}')
            policy.write_text(policy.read_text().rstrip() + '\n' + EXPLICIT_POLICY)
        path.write_text(header + '\n---\n' + body)
        names.add(name)
    return names


def prepare(plugin, host, info, matt):
    (plugin / versions.STAMP).write_text(json.dumps(info) + '\n')
    for filename in ['adapter.md', 'profiles.json', 'route.py', 'accounts.py', 'repository.py']:
        shutil.copy2(ROOT / filename, plugin)
    for filename in ['plugin.json', '.claude-plugin/plugin.json']:
        manifest = plugin / filename
        manifest.write_text(json.dumps({
            'name': 'rstack', 'version': info['version'],
            'author': {'name': 'sabuto'},
            'description': 'T3-aware workflows derived from Lauren Tan’s pstack, with planning skills from Matt Pocock',
        }, indent=2) + '\n')
    for path in (plugin / 'docs').rglob('*.md'):
        path.write_text(path.read_text().replace('pstack:', 'rstack:'))
    for path in (plugin / 'agents').glob('*.md'):
        lines = path.read_text().splitlines()
        path.write_text('\n'.join('model: inherit' if line.startswith('model:') else line for line in lines) + '\n')
    skills = plugin / 'skills'
    shutil.copytree(ROOT / 'skills', skills, dirs_exist_ok=True)
    matt_names = add_matt(matt, skills)
    shutil.copy2(ROOT / 'lifecycle.py', plugin)
    setup = skills / 'setup-pstack' / 'SKILL.md'
    setup.write_text('''---
name: setup-pstack
description: Inspect rstack profiles and propose model routing changes without overwriting upstream rules.
---
Read the sibling setup skill and follow its instructions. Do not edit upstream pstack rules.
''')
    for path in skills.glob('*/SKILL.md'):
        header, body = path.read_text().split('\n---\n', 1)
        if host == 'codex':
            header = header.replace('\nname: ', '\nname: rstack-', 1)
        body = '\n'.join(line for line in body.splitlines() if not line.startswith('In Claude Code, read [the Claude Code adapter]'))
        directive = 'First read [rstack dispatch](../../adapter.md). Its routing rules replace tool and model instructions below. Resolve symlinks before following relative paths.'
        if path.parent.name in matt_names:
            directive += ' Follow its Matt Pocock skills section.'
        path.write_text(header + '\n---\n\n' + directive + '\n\n' + body.replace('pstack:', 'rstack:').strip() + '\n')


def build():
    info = versions.source_info()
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
        matt = export_matt(staging / 'matt')
        for host in ['claude', 'codex']:
            plugin = staging / host
            shutil.copytree(source, plugin)
            prepare(plugin, host, info, matt)
            output = DIST / host
            if output.exists():
                if not (output / '.rstack-generated').is_file() or output.is_symlink():
                    raise ValueError(f'Refusing to replace {output}')
                output.rename(staging / ('previous-' + host))
            (plugin / '.rstack-generated').touch()
            plugin.rename(output)
        print('Built', len(list((output / 'skills').glob('*/SKILL.md'))), 'skills per host')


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


def validate():
    build()
    subprocess.run([sys.executable, '-m', 'unittest'], cwd=ROOT, check=True)
    if shutil.which('claude'):
        subprocess.run(['claude', 'plugin', 'validate', str(DIST / 'claude')], cwd=ROOT, check=True)


def update_revision(revision):
    info = versions.source_info()
    versions.require_revision(info, revision)
    current = versions.installed_info(STORE / 'current')
    if current and all(item == info for item in current.values()):
        print('Already installed:', revision)
        return
    validate()
    versions.require_revision(versions.source_info(), revision)
    for host in ('codex', 'claude'):
        if json.loads((DIST / host / versions.STAMP).read_text()) != info:
            raise ValueError('Build revision changed during validation')
    manage('update', DIST)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    accounts.add_arguments(parser)
    parser.add_argument('--repo', type=Path, default=Path.cwd(), help='Target checkout for doctor')
    parser.add_argument('command', choices=['build', 'validate', 'version', 'install-codex', 'setup', 'doctor', 'install', 'update', 'rollback', 'uninstall'])
    parser.add_argument('--remote', action='store_true', help='Version: compare with origin without fetching')
    parser.add_argument('--revision', help='Update: require this clean HEAD SHA and validate before installing')
    parser.add_argument('--host', choices=['claude', 'codex', 'both'], default='both')
    parser.add_argument('--check', action='store_true', help='Doctor: read T3 capabilities JSON on stdin')
    args = parser.parse_args()
    if args.remote and args.command != 'version':
        parser.error('--remote requires version')
    if args.revision is not None and args.command != 'update':
        parser.error('--revision requires update')
    if args.command != 'doctor' and (args.project or args.account or args.t3_default):
        parser.error('Use route.py --setup --check for project configuration')
    if args.command == 'version':
        print(json.dumps(versions.report(STORE, args.remote), indent=2))
    elif args.command == 'validate':
        validate()
    elif args.command == 'update' and args.revision is not None:
        update_revision(args.revision)
    elif args.command == 'doctor':
        run_doctor(args)
    elif args.command == 'build':
        build()
    elif args.command == 'install-codex':
        install_codex(Path.home())
    elif args.command == 'setup':
        setup()
    else:
        if args.command in ('install', 'update'):
            build()
        manage(args.command, DIST, args.host, args.check)
