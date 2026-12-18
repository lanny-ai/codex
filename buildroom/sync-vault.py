"""Keep downloaded helpers self contained, including legacy single-file installs."""
from pathlib import Path

base = Path(__file__).parent
for skill, file in [('event-launcher','launch_tracker'), ('website-design-studio','taste_vault'), ('os','vault_notes'), ('os','member_home'), ('autopilot','answer'), ('autopilot','autopilot'), ('book-builder','booklib'), ('discovery-engine','discover')]:
    path = base / f'skills/buildroom-{skill}/scripts/{file}.py'
    src = path.read_text()
    start, end = '# BEGIN vault policy', '# END vault policy'
    policy = (base / 'shared/vault_policy.py').read_text()
    updated = src.split(start)[0] + start + '\n' + policy + end + src.split(end)[1]
    if updated != src:
        path.write_text(updated)
