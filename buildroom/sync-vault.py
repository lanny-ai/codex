"""Keep downloaded helpers self contained, including legacy single-file installs."""
from pathlib import Path

base = Path(__file__).parent
for skill, file in [('os','vault_notes'), ('event-launcher','launch_tracker'), ('website-design-studio','taste_vault'),
                    ('book-builder','booklib'), ('discovery-engine','discover'), ('os','my_work'), ('autopilot','answer'), ('autopilot','autopilot'),
                    ('continuity','project_page'), ('obsidian','vault_page'), ('boardroom','board_minutes'), ('customer-care','care')]:
    path = base / f'skills/buildroom-{skill}/scripts/{file}.py'
    src = path.read_text()
    start, end = '# BEGIN vault policy', '# END vault policy'
    policy = (base / 'shared/vault_policy.py').read_text()
    updated = src.split(start)[0] + start + '\n' + policy + end + src.split(end)[1]
    if updated != src:
        path.write_text(updated)
