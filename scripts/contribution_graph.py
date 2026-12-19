"""Read one GitHub snapshot with gh and render both themes from the same data."""
import json
import subprocess
from collections import Counter
from dataclasses import dataclass
from datetime import date
from math import log1p

from art import heading, palette, rect, reveal, svg, text

LANGUAGES = '''
  edges { size node { name } }
  pageInfo { hasNextPage endCursor }
'''
PROFILE_QUERY = '''
query ($login: String!, $cursor: String, $first: Boolean!) {
  user(login: $login) {
    contributionsCollection @include(if: $first) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel weekday } }
      }
    }
    repositories(first: 100, after: $cursor, privacy: PUBLIC, isFork: false,
                 ownerAffiliations: [OWNER]) {
      nodes {
        id
        stargazerCount
        languages(first: 100) { %s }
      }
      pageInfo { hasNextPage endCursor }
    }
  }
}
''' % LANGUAGES
LANGUAGE_QUERY = '''
query ($id: ID!, $cursor: String!) {
  node(id: $id) {
    ... on Repository { languages(first: 100, after: $cursor) { %s } }
  }
}
''' % LANGUAGES


@dataclass(frozen=True)
class Profile:
    contributions: dict
    repositories: int
    stars: int
    languages: dict[str, int]


def _graphql(query, **variables):
    # gh handles GH_TOKEN or the local login; credentials never enter argv.
    result = subprocess.run(
        ['gh', 'api', 'graphql', '--input', '-'],
        input=json.dumps({'query': query, 'variables': variables}),
        stdout=subprocess.PIPE, text=True, check=True, timeout=30,
    )
    payload = json.loads(result.stdout)
    if payload.get('errors'):
        raise RuntimeError(f"GitHub GraphQL: {payload['errors'][0]['message']}")
    return payload['data']


def _language_edges(repo):
    page = repo['languages']
    while True:
        yield from page['edges']
        info = page['pageInfo']
        if not info['hasNextPage']:
            return
        data = _graphql(LANGUAGE_QUERY, id=repo['id'], cursor=info['endCursor'])
        page = data['node']['languages']


def fetch(login: str) -> Profile:
    cursor = None
    repositories = stars = 0
    languages = Counter()
    while True:
        user = _graphql(PROFILE_QUERY, login=login, cursor=cursor, first=cursor is None)['user']
        if user is None:
            raise RuntimeError(f'GitHub user not found: {login}')
        if cursor is None:
            contributions = user['contributionsCollection']
        page = user['repositories']
        repositories += len(page['nodes'])
        for repo in page['nodes']:
            stars += repo['stargazerCount']
            for edge in _language_edges(repo):
                languages[edge['node']['name']] += edge['size']
        if not page['pageInfo']['hasNextPage']:
            return Profile(contributions, repositories, stars, languages)
        cursor = page['pageInfo']['endCursor']


def _stats(data, dark):
    _, fg, muted, red, line = palette(dark)
    contributions = data.contributions
    values = (
        ('commits', contributions['totalCommitContributions']),
        ('PRs', contributions['totalPullRequestContributions']),
        ('issues', contributions['totalIssueContributions']),
        ('stars', data.stars), ('repos', data.repositories),
    )
    parts = [heading('stats', 'log scale', dark)]
    peak = max(count for _, count in values)
    for i, (label, count) in enumerate(values):
        x = 52 + i * 84
        blocks = max(1, round(10 * log1p(count) / log1p(peak))) if count else 0
        for row in range(blocks):
            bar = rect(x-26, 171-row*12, 52, 10, red)
            shade = .54 + .46 * (row+1) / blocks
            parts.append(reveal(f'<g opacity="{shade:.2f}">{bar}</g>', i*.18 + row*.13))
        parts.append(reveal(text(x, 174-blocks*12, f'{count:,}', 16, fg, True, 'middle'),
                            i*.18 + blocks*.13))
        parts.append(text(x, 199, label, 15, fg, anchor='middle'))
    for x, width, scope in ((12, 248, 'last year'), (272, 156, 'public · no forks')):
        parts.append(rect(x, 207, width, 1, line))
        parts.append(text(x+width//2, 224, scope, 13, muted, anchor='middle'))
    return svg(440, 235, ''.join(parts), 'GitHub stats · logarithmic bars')


def _tile_counts(sizes):
    """Largest remainders keep the waffle at exactly 100 squares, even on ties."""
    total = sum(sizes)
    whole = [100 * size // total for size in sizes]
    order = sorted(range(len(sizes)), key=lambda i: 100 * sizes[i] % total, reverse=True)
    extra = order[:100 - sum(whole)]
    return [count + (i in extra) for i, count in enumerate(whole)]


def _languages(languages, dark):
    _, fg, muted, red, line = palette(dark)
    colors = ((red, '#ff929d', fg, '#b11c36', '#ffc9cc', '#768492') if dark else
              (red, '#ff7585', fg, '#800e27', '#ffb8c0', '#7d8895'))
    parts = [heading('languages', 'public · no forks · bytes', dark)]
    measured = ((name, size) for name, size in languages.items() if size > 0)
    ranked = sorted(measured, key=lambda pair: (-pair[1], pair[0]))
    if len(ranked) > len(colors):
        cutoff = len(colors) - 1
        ranked = ranked[:cutoff] + [('Other', sum(size for _, size in ranked[cutoff:]))]
    sizes = [size for _, size in ranked]
    total = sum(sizes)
    if not total:
        parts.append(text(210, 141, 'No language data', 15, muted))
        fills = [line] * 100
    else:
        tiles = _tile_counts(sizes)
        fills = [color for color, count in zip(colors, tiles) for _ in range(count)]
    for i, color in enumerate(fills):
        row, col = divmod(i, 10)
        parts.append(reveal(rect(12+col*17, 52+row*17, 14, 14, color), i*.019))
    for i, ((name, size), color) in enumerate(zip(ranked, colors)):
        y = 141 + round(29 * (i - (len(ranked)-1)/2))
        share = size / total
        percentage = '<0.1%' if share < .001 else f'{share:.1%}'
        label = name if len(name) <= 16 else name[:15] + '…'
        key = (rect(204, y-11, 11, 11, color) + text(226, y, label, 15, fg)
               + text(428, y, percentage, 15, muted, anchor='end'))
        parts.append(reveal(key, .2 + .24*i))
    return svg(440, 235, ''.join(parts), 'Languages by bytes in public, non-fork repositories')


def _streaks(counts):
    """GitHub returns contiguous days. Today is still open, so allow an empty final day."""
    current = 0
    best = range(0)
    for index, count in enumerate(counts):
        if count:
            current += 1
            if current > len(best):
                best = range(index+1-current, index+1)
        elif index < len(counts)-1:
            current = 0
    return current, best


LEVELS = ('NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE')
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')


def _streak(calendar, dark):
    _, fg, muted, red, _ = palette(dark)
    colors = (('#1c242e', '#611b2a', '#ab2239', red, '#ff9a9e') if dark else
              ('#e8edf1', '#ffc8cb', '#ff777e', red, '#790e22'))
    days = [(week, day) for week, item in enumerate(calendar['weeks'])
            for day in item['contributionDays']]
    current, best = _streaks([day['contributionCount'] for _, day in days])
    parts = [heading('streak', 'last year', dark)]
    for weekday, name in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
        parts.append(text(12, 74+weekday*15, name, 13, muted))
    highlights = []
    for index, (week, day) in enumerate(days):
        x, y = 46 + week*13, 64 + day['weekday']*15
        when = date.fromisoformat(day['date'])
        if when.day == 1:
            parts.append(text(x, 54, MONTHS[when.month-1], 13, muted))
        color = colors[LEVELS.index(day['contributionLevel'])]
        title = f"<title>{when}: {day['contributionCount']:,}</title>"
        parts.append(reveal('<g>' + title + rect(x, y, 11, 11, color) + '</g>',
                            week*.033 + day['weekday']*.025))
        if index in best:
            highlights.append(rect(x, y, 11, 11, 'none'))
    if highlights:
        parts.append(reveal(f'<g stroke="{fg}">' + ''.join(highlights) + '</g>', 2))
    total = calendar['totalContributions']
    summaries = ((f'{total:,}', 'contributions'),
                 (f"{current} day{'s' if current != 1 else ''}", 'current streak'),
                 (f"{len(best)} day{'s' if len(best) != 1 else ''}", 'best streak'))
    for i, (value, label) in enumerate(summaries):
        y = 42 + i*52
        metric = (text(759, y, value, 22, red if i == 0 else fg, True)
                  + text(759, y+18, label, 13, muted))
        parts.append(reveal(metric, 1.35 + i*.3))
    return svg(900, 180, ''.join(parts), 'Last year of contributions · best streak outlined')


def render(data: Profile, dark: bool) -> dict[str, str]:
    return {
        'stats': _stats(data, dark),
        'languages': _languages(data.languages, dark),
        'streak': _streak(data.contributions['contributionCalendar'], dark),
    }
