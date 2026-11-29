"""Generate project pages from explicitly selected public repositories."""
import html
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

MARKER = 'generated_from_github: true'


def fetch_repos(user, token=None):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'project-site-builder'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    repos = []
    page = 1
    while True:
        # This endpoint only lists public repositories, even with authentication.
        request = Request(f'https://api.github.com/users/{user}/repos?type=owner&per_page=100&page={page}', headers=headers)
        with urlopen(request, timeout=30) as response:
            data = json.load(response)
        if not isinstance(data, list):
            raise ValueError('Expected a repository list')
        repos.extend(data)
        if len(data) < 100:
            return repos
        page += 1


def safe_text(value):
    # Repository metadata is text, not HTML or a Liquid template.
    return html.escape(value or '', quote=True).replace('{', '&#123;').replace('}', '&#125;')


def generate(repos, user, root):
    config = root / 'project-selection.json'
    selection = json.loads(config.read_text()) if config.exists() else {}
    included = {n.lower() for n in selection.get('include', [])}
    excluded = {n.lower() for n in selection.get('exclude', [])}
    planned = {}
    for repo in repos:
        name = repo['name']
        if (repo.get('private', True) or repo.get('archived') or repo.get('fork') or repo.get('is_template')
                or repo.get('owner', {}).get('login', '').lower() != user.lower()
                or name.lower() == f'{user.lower()}.github.io' or name.lower() not in included
                or name.lower() in excluded):
            continue
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
        date = repo['created_at'][:10]
        path = root / '_posts' / f'{date}-{slug}.md'
        if path in planned:
            raise ValueError(f'Project URL collision: {name}')
        title = json.dumps(safe_text(name.replace('_', ' ').replace('-', ' ')))
        url = f'https://github.com/{user}/{name}'
        content = f'''---
{MARKER}
title: {title}
date: {date}
repo: {url}
layout: project
repository: {json.dumps(name)}
project_description: {json.dumps(safe_text(repo.get('description')))}
last_github_update: {json.dumps(repo.get('pushed_at') or '')}
---

{safe_text(repo.get('description'))}

[View project files and README on GitHub]({url})
'''
        if path.exists():
            parts = path.read_text().split('---', 2)
            if len(parts) != 3 or MARKER not in parts[1]:
                raise ValueError(f'Refusing to overwrite an authored page: {path}')
        planned[path] = content
    posts = root / '_posts'
    posts.mkdir(exist_ok=True)
    for path in posts.glob('*.md'):
        parts = path.read_text().split('---', 2)
        if len(parts) == 3 and MARKER in parts[1] and path not in planned:
            path.unlink()
    for path, content in planned.items():
        path.write_text(content, encoding='utf-8')
    data = root / '_data'
    data.mkdir(exist_ok=True)
    (data / 'project_selection.json').write_text(json.dumps({'include': sorted(included - excluded)}) + '\n')
    return len(planned)


def main():
    user = os.environ.get('GH_USER', 'crnchwrpsupreem')
    if not re.fullmatch(r'[A-Za-z0-9-]+', user):
        raise ValueError('Invalid GitHub username')
    repos = fetch_repos(user, os.environ.get('GH_TOKEN'))
    count = generate(repos, user, Path(__file__).resolve().parents[1])
    print(f'Generated {count} public project pages')


if __name__ == '__main__':
    main()
