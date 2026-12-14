import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import accounts
import repository
from route import load_config, targets


STORE = Path.home() / '.local/share/rstack'
MARKET = 'rstack-local'
PLUGIN = 'rstack@' + MARKET


def claude(*args):
    return subprocess.check_output(['claude', 'plugin', *args], text=True)


def skills(release):
    return {path.parent.name for path in release.glob('codex/skills/*/SKILL.md')}


def doctor(store, check, routing=None, repo='.'):
    config = repository.apply(load_config(), repo)
    profile = config['default']
    print('Profile:', profile)
    policy = config['repository']
    print('Repository:', policy['root'], 'Configured:', policy['configured'])
    print('Concurrency:', policy['max_parallel_agents'], 'Automatic escalation:', policy['automatic_escalation'])
    print('Verification:', policy['verification_skill'] or 'not pinned', 'Required:', policy['required_before_completion'])
    problems = []
    active = store / 'current'
    if not (active / 'hosts.json').is_file():
        problems.append('No managed installation')
    else:
        hosts = json.loads((active / 'hosts.json').read_text())
        print('Release:', active.resolve().name, 'Hosts:', ', '.join(hosts))
        for host in hosts:
            paths = list(active.glob(host + '/skills/*/SKILL.md'))
            print(host, len(paths), 'skills')
            if not paths or not (active / host / 'adapter.md').is_file():
                problems.append('Incomplete ' + host + ' distribution')
            if host == 'codex':
                for path in paths:
                    link = Path.home() / '.agents/skills' / ('rstack-' + path.parent.name)
                    if link.resolve() != path.parent.resolve():
                        problems.append(f'Broken link: {link}')
            elif not any(item['id'] == PLUGIN and item.get('enabled') for item in json.loads(claude('list', '--json'))):
                problems.append('Claude plugin not enabled')
    if check:
        catalog = json.load(sys.stdin)
        for role in config['profiles'][profile]:
            try:
                seats = targets(config, profile, role, catalog, routing)
                instances = [seat.get('providerInstanceId', catalog.get('inheritedProviderInstanceId')) for seat in seats]
                providers = accounts.providers_by_id(catalog)
                names = [f"{providers[item].get('displayName') or item} ({item}) {seat.get('model', 'inherit')} "
                         f"{next(iter(seat.get('options', {}).values()), 'inherit')}" for item, seat in zip(instances, seats)]
                print(role + (' pool' if role in ('judge', 'review') else '') + ':', ', '.join(names))
            except (KeyError, ValueError, TypeError) as error:
                problems.append(f'{role}: {error}')
    else:
        print('Live T3 availability not checked; use --check with capabilities on stdin')
    for problem in problems:
        print('Problem:', problem)
    if problems:
        raise SystemExit(1)


def switch(link, destination):
    if destination is None:
        link.unlink(missing_ok=True)
    else:
        with tempfile.TemporaryDirectory(dir=link.parent) as folder:
            temporary = Path(folder) / 'next'
            temporary.symlink_to(destination, target_is_directory=True)
            temporary.replace(link)


def manage(command, dist, host='both', check=False, store=STORE):
    if command == 'doctor':
        return doctor(store, check)
    if store.is_symlink() or (store.exists() and not (store / '.managed').is_file()):
        raise ValueError('Refusing unmanaged store')
    store = store.resolve()
    active = store / 'current'
    previous = store / 'previous'
    for link in [active, previous]:
        if os.path.lexists(link) and not (link.is_symlink() and link.resolve().parent == store and (link / 'hosts.json').is_file()):
            raise ValueError(f'Invalid release link: {link}')
    old = active.resolve() if active.exists() else None
    if command == 'install' and old:
        raise ValueError('Already installed; use update')
    if command != 'install' and not old:
        raise ValueError('Install first')
    hosts = ['codex', 'claude'] if host == 'both' else [host]
    if old:
        hosts = json.loads((old / 'hosts.json').read_text())
    if command == 'rollback' and not previous.exists():
        raise ValueError('No previous release')
    if 'claude' in hosts:
        markets = json.loads(claude('marketplace', 'list', '--json'))
        registered = next((item for item in markets if item['name'] == MARKET), None)
        if not old and registered:
            raise ValueError('Marketplace name already taken')
        if old and (not registered or Path(registered['installLocation']).resolve() != active.resolve()):
            raise ValueError('Claude marketplace missing or belongs to another install')
    directory = Path.home() / '.agents/skills'
    source = previous.resolve() if command == 'rollback' else dist
    before = skills(old) if old and 'codex' in hosts else set()
    after = skills(source) if command != 'uninstall' and 'codex' in hosts else set()
    links = {}
    for name in before | after:
        link = directory / ('rstack-' + name)
        target = active / 'codex/skills' / name
        if os.path.lexists(link) and not (name in before and link.is_symlink() and link.readlink() == target):
            raise ValueError(f'Refusing to replace {link}')
        links[name] = (link, target)
    store.mkdir(parents=True, exist_ok=True)
    (store / '.managed').touch()
    new = None
    if command == 'rollback':
        new = source
    elif command != 'uninstall':
        new = Path(tempfile.mkdtemp(prefix='release-', dir=store))
        for item in hosts:
            shutil.copytree(dist / item, new / item)
        (new / 'hosts.json').write_text(json.dumps(hosts))
        if 'claude' in hosts:
            manifest = new / '.claude-plugin/marketplace.json'
            manifest.parent.mkdir()
            manifest.write_text(json.dumps({'name': MARKET, 'owner': {'name': 'sabuto'},
                                             'plugins': [{'name': 'rstack', 'source': './claude'}]}))
    added = []
    removed_plugin = False
    unregistered = False
    registered_new = False
    try:
        if 'claude' in hosts and old:
            claude('uninstall', PLUGIN, '--keep-data')
            removed_plugin = True
            claude('marketplace', 'remove', MARKET, '--scope', 'user')
            unregistered = True
        switch(active, new)
        for name in after:
            link, target = links[name]
            if not os.path.lexists(link):
                directory.mkdir(parents=True, exist_ok=True)
                link.symlink_to(target, target_is_directory=True)
                added.append(link)
        if 'claude' in hosts and new:
            claude('marketplace', 'add', str(new), '--scope', 'user')
            registered_new = True
            claude('install', PLUGIN, '--scope', 'user')
    except Exception:
        switch(active, old)
        for link in added:
            link.unlink(missing_ok=True)
        if registered_new:
            claude('marketplace', 'remove', MARKET, '--scope', 'user')
        if unregistered:
            claude('marketplace', 'add', str(old), '--scope', 'user')
        if removed_plugin:
            claude('install', PLUGIN, '--scope', 'user')
        raise
    for name in before - after:
        links[name][0].unlink(missing_ok=True)
    switch(previous, old if new else None)
    print(command, ', '.join(hosts), new or 'inactive; snapshots and preferences retained')


def run_doctor(args):
    try:
        print('Target project:', args.project or 'unspecified')
        doctor(STORE, args.check, accounts.context(args), args.repo)
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as error:
        raise SystemExit(f'Cannot verify routing: {error}') from error


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    accounts.add_arguments(parser)
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--check', action='store_true')
    run_doctor(parser.parse_args())
