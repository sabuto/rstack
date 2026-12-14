import re
from pathlib import Path


LEVELS = ('low', 'medium', 'high', 'xhigh', 'max', 'ultra', 'persistent', 'ultrathink')
SECTIONS = {
    'orchestration': {'max_parallel_agents', 'automatic_escalation', 'maximum_automatic_effort', 'independent_review'},
    'verification': {'skill', 'required_before_completion'},
    'safety': {'production_changes', 'deployment'},
    'effort': set(),
}
ROLE_NAMES = {'implementation': 'feature', 'complex_debugging': 'complex-debugging'}


def root_for(start):
    start = Path(start).resolve(strict=True)
    if not start.is_dir():
        raise ValueError('Expected repository directory')
    for directory in (start, *start.parents):
        if (directory / '.git').exists():
            return directory
    return start


def read_preferences(root):
    path = root / '.rstack.yaml'
    if path.is_symlink():
        raise ValueError('Refusing symlinked .rstack.yaml')
    if not path.exists():
        return {}
    if not path.is_file() or path.stat().st_size > 16384:
        raise ValueError('Expected a small regular .rstack.yaml file')
    data = {}
    section = None
    for number, raw in enumerate(path.read_text().splitlines(), 1):
        line = raw.partition('#')[0].rstrip()
        if not line:
            continue
        match = re.fullmatch(r'(  )?([a-z][a-z0-9_-]*):(?: +([a-zA-Z0-9_-]+))?', line)
        if not match:
            raise ValueError(f'{path}:{number}: expected a simple key: value with zero or two spaces of indentation')
        indent, key, value = match.groups()
        if not indent:
            section = None
            if key in data or key not in {'version', 'profile', *SECTIONS}:
                raise ValueError(f'Unknown or duplicate repository key: {key}')
            if key in SECTIONS and value is None:
                section = key
                data[key] = {}
            elif key not in SECTIONS and value:
                data[key] = value
            else:
                raise ValueError(f'Invalid value for {key}')
        else:
            if not section or not value or key in data[section] or (section != 'effort' and key not in SECTIONS[section]):
                raise ValueError(f'Unknown, empty or duplicate option: {key}')
            data[section][key] = value
    if data.get('version') != '1':
        raise ValueError('Expected version: 1 in .rstack.yaml')
    return data


def boolean(values, key, default):
    if key not in values:
        return default
    if values[key] not in ('true', 'false'):
        raise ValueError(f'{key} must be true or false')
    return values[key] == 'true'


def verification_skills(root):
    return sorted(str(path.relative_to(root)) for directory in ('.claude', '.agents', '.codex')
                  for path in (root / directory / 'skills').glob('verify-*/SKILL.md')
                  if path.is_file() and path.resolve().is_relative_to(root))


def apply(config, start, profile=None, failures=0):
    root = root_for(start)
    data = read_preferences(root)
    selected = profile or data.get('profile', config['default'])
    if selected not in config['profiles'] or data.get('profile', selected) not in config['profiles'] or failures < 0:
        raise ValueError('Expected a known profile and non-negative failure count')
    everyday = selected == 'everyday'
    options = data.get('orchestration', {})
    limit = {'economy': 2, 'everyday': 3}.get(selected, 4)
    parallel = int(options.get('max_parallel_agents', limit))
    if not 1 <= parallel <= 4:
        raise ValueError('max_parallel_agents must be 1 through 4')
    ceiling = options.get('maximum_automatic_effort', 'high')
    if ceiling not in LEVELS[:3]:
        raise ValueError('Automatic effort cannot exceed high')
    automatic = boolean(options, 'automatic_escalation', everyday)
    if any(value != 'approval_required' for value in data.get('safety', {}).values()):
        raise ValueError('Repository settings cannot grant approval')
    verification = data.get('verification', {})
    skill = verification.get('skill')
    found = verification_skills(root)
    matches = [path for path in found if Path(path).parent.name == skill]
    required = boolean(verification, 'required_before_completion', False)
    if (skill or required) and len(matches) != 1:
        raise ValueError('Select exactly one existing repository verification.skill')
    roles = config['profiles'][selected]
    overrides = {}
    for key, value in data.get('effort', {}).items():
        role = ROLE_NAMES.get(key, key)
        if role in overrides or (role != 'default' and not any(role in mapping for mapping in config['profiles'].values())):
            raise ValueError(f'Unknown or duplicate effort role: {key}')
        if value not in LEVELS[:3]:
            raise ValueError('Repository effort must be low, medium or high')
        overrides[role] = value
    resolved = {}
    cap_effort = everyday or 'maximum_automatic_effort' in options or (data.get('profile') == 'maximum' and not profile)
    for role, seats in roles.items():
        resolved[role] = []
        for seat in seats:
            if seat == 'inherit-parent':
                resolved[role].append(seat)
                continue
            alias, level = seat.split()
            level = overrides.get(role, overrides.get('default', level))
            if automatic and failures >= 2 and LEVELS.index(level) < LEVELS.index(ceiling):
                level = LEVELS[LEVELS.index(level) + 1]
            if cap_effort:
                level = LEVELS[min(LEVELS.index(level), LEVELS.index(ceiling))]
            resolved[role].append(f'{alias} {level}')
    config = {**config, 'default': selected, 'profiles': {**config['profiles'], selected: resolved}}
    config['repository'] = {
        'root': str(root), 'configured': bool(data), 'max_parallel_agents': min(limit, parallel),
        'automatic_escalation': automatic, 'maximum_automatic_effort': ceiling,
        'independent_review': boolean(options, 'independent_review', everyday),
        'verification_skill': matches[0] if matches else None, 'required_before_completion': required,
        'available_verification': found, 'approval_required': ['production_changes', 'deployment'],
    }
    return config


def template(root, profile):
    found = verification_skills(root)
    lines = ['version: 1', f'profile: {profile}']
    if len(found) == 1:
        name = Path(found[0]).parent.name
        if re.fullmatch('verify-[a-zA-Z0-9_-]+', name):
            lines.extend(['verification:', f'  skill: {name}', '  required_before_completion: true'])
    return '\n'.join(lines) + '\n'
