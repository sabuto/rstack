import argparse
import json
import sys
from pathlib import Path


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
    parser.add_argument('role')
    parser.add_argument('--profile')
    parser.add_argument('--check', action='store_true', help='Validate all seats against T3 capability JSON on stdin')
    args = parser.parse_args()
    config = json.loads(Path(__file__).with_name('profiles.json').read_text())
    try:
        capabilities = json.load(sys.stdin) if args.check else None
        print(json.dumps(targets(config, args.profile or config['default'], args.role, capabilities), indent=2))
    except (KeyError, ValueError, TypeError) as error:
        parser.error(f'Cannot resolve routing: {error}. Check profile and available providers.')
