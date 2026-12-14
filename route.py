import argparse
import json
import sys
from pathlib import Path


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


def targets(config, profile, role, capabilities=None):
    seats = config['profiles'][profile][role]
    providers = {} if capabilities is None else {
        entry['providerInstanceId']: entry for entry in capabilities['providers']
    }
    result = []
    for seat in seats:
        if seat == 'inherit-parent':
            if capabilities is not None and not capabilities.get('inheritedProviderInstanceId'):
                raise ValueError('No local parent to inherit')
            result.append({})
            continue
        alias, effort = seat.split()
        instance, model = config['models'][alias]
        if capabilities is None:
            result.append({'providerInstanceId': instance, 'model': model, 'effort': effort})
            continue
        provider = providers[instance]
        if not provider.get('canRunChildTask'):
            raise ValueError(f'{instance} cannot run child tasks')
        if instance != capabilities.get('inheritedProviderInstanceId') and not provider.get('canRunCrossProviderChildTask'):
            raise ValueError(f'{instance} cannot run cross-provider tasks')
        catalog = {item['id']: item for item in provider['models']}
        options = {item['id']: item['values'] for item in catalog[model]['options']}
        key = {'codex': 'reasoningEffort', 'claudeAgent': 'effort'}[provider['driverKind']]
        if effort not in options[key]:
            raise ValueError(f'{model} does not offer {effort}')
        result.append({'providerInstanceId': instance, 'model': model, 'options': {key: effort}})
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Preview rstack seats; never launches agents')
    parser.add_argument('role', nargs='?')
    parser.add_argument('--setup', action='store_true')
    parser.add_argument('--show', action='store_true')
    parser.add_argument('--profile')
    parser.add_argument('--check', action='store_true', help='Validate all seats against T3 capability JSON on stdin')
    args = parser.parse_args()
    try:
        if args.setup:
            setup()
            sys.exit()
        config = load_config()
        if args.show:
            print(json.dumps(config, indent=2))
            sys.exit()
        if not args.role:
            parser.error('Specify a role')
        capabilities = json.load(sys.stdin) if args.check else None
        print(json.dumps(targets(config, args.profile or config['default'], args.role, capabilities), indent=2))
    except (KeyError, ValueError, TypeError) as error:
        parser.error(f'Cannot resolve routing: {error}. Check profile and available providers.')
