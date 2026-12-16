import argparse
import json
import sys
from pathlib import Path

import accounts
import repository


SETTINGS = Path.home() / '.config/rstack/settings.json'


def load_config(settings=SETTINGS):
    config = json.loads(Path(__file__).with_name('profiles.json').read_text())
    if settings.exists():
        local = json.loads(settings.read_text())
        config['default'] = local['default']
        config['models'].update(local.get('models', {}))
    if config['default'] not in config['profiles']:
        raise ValueError('Invalid local profile')
    return config


def setup(settings=SETTINGS):
    defaults = json.loads(Path(__file__).with_name('profiles.json').read_text())
    try:
        config = load_config(settings)
    except (KeyError, ValueError, TypeError):
        print('Invalid saved settings; proposing shipped defaults')
        config = defaults
    print('Profiles:', ', '.join(config['profiles']))
    profile = input(f"Default [{config['default']}]: ").strip() or config['default']
    if profile not in config['profiles']:
        raise ValueError('Unknown profile')
    models = {}
    for alias, shipped in defaults['models'].items():
        current = config['models'][alias]
        if not isinstance(current, list) or len(current) != 2 or not all(isinstance(item, str) for item in current):
            current = shipped
        choice = input(f"{alias}: provider ID and model ID [{' '.join(current)}]: ").split() or current
        if len(choice) != 2:
            raise ValueError('Expected provider ID and model ID')
        if choice != defaults['models'][alias]:
            models[alias] = choice
    value = json.dumps({'default': profile, 'models': models}, indent=2) + '\n'
    print(value)
    if input('Save user preferences? [y/N] ').lower() == 'y':
        settings.parent.mkdir(parents=True, exist_ok=True)
        if settings.is_symlink():
            raise ValueError('Refusing to replace symlink')
        settings.write_text(value)


def targets(config, profile, role, capabilities=None, routing=None):
    seats = config['profiles'][profile][role]
    providers = accounts.providers_by_id(capabilities) if capabilities is not None else {}
    parent = (capabilities or {}).get('inheritedProviderInstanceId')
    routing = routing or {'selected': {}, 'defaults': {}}
    result = []
    for seat in seats:
        if seat == 'inherit-parent':
            if capabilities is not None:
                if parent not in providers:
                    raise ValueError('No local parent to inherit')
                driver = providers[parent]['driverKind']
                accounts.validate_instance(providers, driver, parent)
                if accounts.resolve(driver, parent, routing, providers, parent) != parent:
                    raise ValueError('Parent conflicts with selected account; change the parent or profile')
            result.append({})
            continue
        alias, effort = seat.split()
        instance, model = config['models'][alias]
        driver = config['drivers'][alias]
        instance = accounts.resolve(driver, instance, routing, providers, parent)
        if capabilities is None:
            result.append({'providerInstanceId': instance, 'model': model, 'effort': effort})
            continue
        provider = accounts.validate_instance(providers, driver, instance)
        if instance != capabilities.get('inheritedProviderInstanceId') and not provider.get('canRunCrossProviderChildTask'):
            raise ValueError(f'{instance} cannot run cross-provider tasks')
        catalog = {item['id']: item for item in provider['models']}
        options = {item['id']: item['values'] for item in catalog[model]['options']}
        key = {'codex': 'reasoningEffort', 'claudeAgent': 'effort', 'antigravity': 'thought_level'}[provider['driverKind']]
        if effort not in options[key]:
            raise ValueError(f'{model} does not offer {effort}')
        result.append({'providerInstanceId': instance, 'model': model, 'options': {key: effort}})
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Preview rstack seats; never launches agents')
    parser.add_argument('role', nargs='?')
    parser.add_argument('--setup', action='store_true')
    parser.add_argument('--show', action='store_true')
    accounts.add_arguments(parser)
    parser.add_argument('--discover', action='store_true')
    parser.add_argument('--bind', nargs=3, metavar=('DRIVER', 'ALIAS', 'INSTANCE'))
    parser.add_argument('--clear', choices=accounts.DRIVERS)
    parser.add_argument('--profile')
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--failures', type=int, default=0, help='Verified failed attempts at the same task')
    parser.add_argument('--template', action='store_true', help='Print a suggested .rstack.yaml without writing it')
    parser.add_argument('--status', action='store_true')
    parser.add_argument('--dry-run', action='store_true', help='Show policy and targets without launching agents')
    parser.add_argument('--check', action='store_true', help='Validate all seats against T3 capability JSON on stdin')
    args = parser.parse_args()
    try:
        if sum(bool(mode) for mode in (args.template, args.dry_run, args.status, args.show, args.discover, args.setup)) > 1:
            parser.error('Choose only one management operation')
        if args.discover:
            for provider in json.load(sys.stdin)['providers']:
                if provider['driverKind'] in accounts.DRIVERS:
                    print(provider['driverKind'], provider['providerInstanceId'], provider.get('displayName'),
                          'enabled' if provider.get('canRunChildTask') else 'unavailable')
            sys.exit()
        if args.bind or args.clear or (args.setup and args.account):
            if not args.setup or not args.check:
                parser.error('Account changes require --setup --check with T3 capabilities on stdin')
            accounts.configure(args, json.load(sys.stdin))
            sys.exit()
        if args.setup:
            if args.project:
                parser.error('Specify --account or --clear for project setup')
            setup()
            sys.exit()
        config = repository.apply(load_config(), args.repo, args.profile, args.failures)
        profile = config['default']
        if args.template:
            print(repository.template(Path(config['repository']['root']), args.profile or 'everyday'), end='')
            sys.exit()
        if args.status:
            print(json.dumps({'profile': profile, **config['repository'], 'roles': config['profiles'][profile]}, indent=2))
            sys.exit()
        if args.show:
            config['accounts'] = accounts.read_accounts()
            print(json.dumps(config, indent=2))
            sys.exit()
        if not args.role and not args.dry_run:
            parser.error('Specify a role or --dry-run')
        capabilities = json.load(sys.stdin) if args.check else None
        routing = accounts.context(args)
        roles = [args.role] if args.role else config['profiles'][profile]
        plan = {role: targets(config, profile, role, capabilities, routing) for role in roles}
        if args.dry_run:
            print(json.dumps({'profile': profile, 'checked': args.check, 'policy': config['repository'], 'roles': plan}, indent=2))
        else:
            print(json.dumps(plan[args.role], indent=2))
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as error:
        parser.error(f'Cannot resolve routing: {error}. Check profile and available providers.')
