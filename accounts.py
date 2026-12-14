import json
from pathlib import Path
import tempfile


ACCOUNT_FILE = Path.home() / '.config/rstack/accounts.json'
DRIVERS = ('codex', 'claudeAgent')


def add_arguments(parser):
    parser.add_argument('--project', help='Exact target T3 project ID on this machine')
    parser.add_argument('--account', action='append', default=[], metavar='DRIVER=ALIAS')
    parser.add_argument('--t3-default', metavar='DRIVER=INSTANCE', help='Target project default from T3')


def pairs(values):
    result = {}
    for value in values:
        driver, _, name = value.partition('=')
        if driver not in DRIVERS or not name.strip() or driver in result:
            raise ValueError(f'Expected one DRIVER=VALUE per provider, got {value!r}')
        result[driver] = name
    return result


def read_accounts(path=ACCOUNT_FILE):
    if path.is_symlink():
        raise ValueError('Refusing symlinked account settings')
    if not path.exists():
        return {'aliases': {}, 'projects': {}}
    data = json.loads(path.read_text())
    for section in ('aliases', 'projects'):
        for name, bindings in data[section].items():
            if not name.strip() or not isinstance(bindings, dict) or not bindings:
                raise ValueError(f'Invalid {section} entry: {name}')
            for driver, value in bindings.items():
                if driver not in DRIVERS or not isinstance(value, str) or not value.strip():
                    raise ValueError(f'Invalid {driver} binding for {name}')
    return data


def providers_by_id(catalog):
    return {item['providerInstanceId']: item for item in catalog['providers']}


def validate_instance(providers, driver, instance):
    provider = providers.get(instance)
    if not provider or provider['driverKind'] != driver or not provider.get('canRunChildTask'):
        raise ValueError(f'{driver} instance {instance!r} is missing, disabled or the wrong provider')
    return provider


def configure(args, catalog, path=ACCOUNT_FILE):
    data = read_accounts(path)
    providers = providers_by_id(catalog)
    if args.bind:
        driver, alias, instance = args.bind
        if driver not in DRIVERS or not alias.strip():
            raise ValueError('Expected provider, alias and instance ID')
        validate_instance(providers, driver, instance)
        bindings = data['aliases'].setdefault(alias, {})
        if driver in bindings and bindings[driver] != instance:
            raise ValueError('Alias already bound; choose another name to avoid changing other projects')
        bindings[driver] = instance
    if args.account or args.clear:
        if not args.project or not args.project.strip():
            raise ValueError('Saving project accounts requires --project ID')
        bindings = data['projects'].setdefault(args.project, {})
        if args.clear:
            bindings.pop(args.clear, None)
        for driver, alias in pairs(args.account).items():
            validate_instance(providers, driver, data['aliases'][alias][driver])
            bindings[driver] = alias
        if not bindings:
            del data['projects'][args.project]
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n')
    Path(stream.name).replace(path)
    print(f'Saved account preferences: {path}')


def context(args, path=ACCOUNT_FILE):
    data = read_accounts(path)
    if data['projects'] and not (args.project or '').strip():
        raise ValueError('Supply --project ID to avoid bypassing project account preferences')
    selected = {**data['projects'].get(args.project, {}), **pairs(args.account)}
    return {
        'selected': {driver: data['aliases'][alias][driver] for driver, alias in selected.items()},
        'defaults': pairs([args.t3_default]) if args.t3_default else {},
    }


def resolve(driver, fallback, routing, providers, parent):
    if driver in routing['selected']:
        return routing['selected'][driver]
    if driver in routing['defaults']:
        return routing['defaults'][driver]
    if parent and parent not in providers:
        raise ValueError('Parent instance missing from catalog; cannot safely select account')
    if parent and providers.get(parent, {}).get('driverKind') == driver:
        return parent
    return fallback
