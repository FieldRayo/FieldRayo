import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import contribution_graph as graph


def labels(image):
    return [node.text for node in ElementTree.fromstring(image).iterfind('.//{*}text')]


class ContributionGraphTest(unittest.TestCase):
    def test_in_progress_day_keeps_yesterdays_streak_but_not_an_older_one(self):
        self.assertEqual(graph._streaks([1, 3, 0, 5, 0]), (1, range(0, 2)))
        self.assertEqual(graph._streaks([1, 3, 0, 0]), (0, range(0, 2)))
        self.assertEqual(graph._streaks([0, 1, 1, 3]), (3, range(1, 4)))

    def test_fractional_shares_neither_lose_nor_invent_squares(self):
        self.assertEqual(graph._tile_counts([1, 1, 1]), [34, 33, 33])
        self.assertEqual(graph._tile_counts([1] * 6), [17, 17, 17, 17, 16, 16])

    def test_empty_profile_does_not_claim_activity_or_a_dominant_language(self):
        profile = graph.Profile({
            'totalCommitContributions': 0,
            'totalPullRequestContributions': 0,
            'totalIssueContributions': 0,
            'contributionCalendar': {'weeks': [], 'totalContributions': 0},
        }, 0, 0, {})
        charts = graph.render(profile, dark=False)
        self.assertEqual(labels(charts['stats']).count('0'), 5)
        self.assertEqual(labels(charts['streak']).count('0 days'), 2)
        self.assertIn('No language data', labels(charts['languages']))

    def test_zero_byte_files_do_not_get_a_waffle_share(self):
        chart = graph._languages({'Java': 0}, dark=True)
        self.assertIn('No language data', labels(chart))
        self.assertNotIn('Java', labels(chart))

    def test_other_includes_the_entire_tail_and_uses_the_full_denominator(self):
        sizes = {'A&B': 40, 'B': 20, 'C': 15, 'D': 10, 'E': 8, 'F': 4, 'G': 3}
        legend = labels(graph._languages(sizes, dark=False))
        self.assertTrue({'A&B', '40.0%', 'Other', '7.0%'}.issubset(legend))
        self.assertNotIn('F', legend)
        self.assertNotIn('G', legend)

    def test_partial_graphql_data_never_replaces_real_counts(self):
        with patch('subprocess.run') as command:
            command.return_value.stdout = '{"data":{"user":null},"errors":[{"message":"rate limit"}]}'
            with self.assertRaisesRegex(RuntimeError, 'rate limit'):
                graph.fetch('example')

    def test_multiple_pages_count_each_star_once_and_combine_language_bytes(self):
        def page(name, size, cursor=None):
            return {
                'edges': [{'size': size, 'node': {'name': name}}],
                'pageInfo': {'hasNextPage': bool(cursor), 'endCursor': cursor},
            }

        def github(query, **variables):
            if variables.get('cursor') == 'more-languages':
                return {'node': {'languages': page('C++', 30)}}
            if variables.get('cursor') == 'more-repos':
                return {'user': {'repositories': {
                    'pageInfo': {'hasNextPage': False},
                    'nodes': [{'id': 'b', 'stargazerCount': 2, 'languages': page('Java', 50)}],
                }}}
            return {'user': {
                'contributionsCollection': {
                    'totalCommitContributions': 1300,
                    'totalPullRequestContributions': 11,
                    'totalIssueContributions': 3,
                    'contributionCalendar': {'totalContributions': 1, 'weeks': [
                        {'contributionDays': [{'date': '2026-01-31', 'weekday': 6,
                                               'contributionCount': 1, 'contributionLevel': 'FIRST_QUARTILE'}]},
                        {'contributionDays': [{'date': '2026-02-01', 'weekday': 0,
                                               'contributionCount': 0, 'contributionLevel': 'NONE'}]},
                    ]},
                },
                'repositories': {
                    'pageInfo': {'hasNextPage': True, 'endCursor': 'more-repos'},
                    'nodes': [{'id': 'a', 'stargazerCount': 5,
                               'languages': page('Java', 20, 'more-languages')}],
                },
            }}

        with patch.object(graph, '_graphql', github):
            profile = graph.fetch('example')
        charts = graph.render(profile, dark=True)
        self.assertTrue({'1,300', '11', '3', '7', '2'}.issubset(labels(charts['stats'])))
        self.assertTrue({'Java', '70.0%', 'C++', '30.0%'}.issubset(labels(charts['languages'])))
        self.assertEqual(labels(charts['streak']).count('1 day'), 2)
        self.assertIn('Feb', labels(charts['streak']))
