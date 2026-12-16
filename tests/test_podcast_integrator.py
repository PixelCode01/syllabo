from unittest import mock

import requests

from src.podcast_integrator import PodcastIntegrator, parse_arxiv_feed, parse_itunes_episode

ARXIV_SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/1234.5678v1</id>
    <title>Graph Neural
      Networks: A Review</title>
    <summary>  A survey of   GNNs. </summary>
    <author><name>Ada Lovelace</name></author>
    <author><name>Alan Turing</name></author>
  </entry>
  <entry><id>x</id><title> </title></entry>
</feed>"""


def test_parse_arxiv_feed():
    papers = parse_arxiv_feed(ARXIV_SAMPLE)
    assert papers == [{
        'type': 'academic_paper',
        'title': 'Graph Neural Networks: A Review',
        'description': 'A survey of GNNs.',
        'authors': 'Ada Lovelace, Alan Turing',
        'url': 'http://arxiv.org/abs/1234.5678v1',
        'source': 'arXiv',
        'difficulty': 'advanced',
    }]


def test_parse_itunes_episode():
    episode = parse_itunes_episode({
        'trackName': 'Paging explained',
        'collectionName': 'OS Weekly',
        'shortDescription': 'x' * 250,
        'trackViewUrl': 'https://podcasts.apple.com/ep',
        'releaseDate': '2026-01-02T10:00:00Z',
        'trackTimeMillis': 75 * 60000,
    })
    assert episode['title'] == 'Paging explained'
    assert episode['podcast_name'] == 'OS Weekly'
    assert episode['description'].endswith('...') and len(episode['description']) == 203
    assert episode['published'] == '2026-01-02'
    assert episode['duration'] == '1h 15m'
    assert parse_itunes_episode({'trackName': 'a'})['duration'] == 'Unknown'


def fake_response(json_data=None, content=b''):
    response = mock.Mock()
    response.json.return_value = json_data
    response.content = content
    response.raise_for_status.return_value = None
    return response


def test_search_podcasts_passes_topic_as_param():
    integrator = PodcastIntegrator()
    with mock.patch.object(integrator.session, 'get', return_value=fake_response(
            {'results': [{'trackName': 'Ep 1: pointers'}, {'wrapperType': 'no-name'}]})) as get:
        results = integrator.search_podcasts('C++ & pointers', max_results=3)
    assert [r['title'] for r in results] == ['Ep 1: pointers']
    assert get.call_args.kwargs['params']['term'] == 'C++ & pointers'
    assert get.call_args.kwargs['timeout']


def test_search_podcasts_drops_unrelated_and_duplicate_episodes():
    integrator = PodcastIntegrator()
    results = {'results': [
        {'trackName': 'The Music Show S2 Ep 35', 'shortDescription': 'songs'},
        {'trackName': 'Page replacement in OS', 'trackViewUrl': 'u1'},
        {'trackName': 'Page replacement in OS', 'trackViewUrl': 'u2'},
        {'trackName': 'Episode 4', 'shortDescription': 'We cover LRU and other replacement algorithms.'},
    ]}
    with mock.patch.object(integrator.session, 'get', return_value=fake_response(results)):
        episodes = integrator.search_podcasts('page replacement algorithms', max_results=5)
    assert [e['title'] for e in episodes] == ['Page replacement in OS', 'Episode 4']


def test_search_podcasts_network_error_returns_empty():
    integrator = PodcastIntegrator()
    with mock.patch.object(integrator.session, 'get', side_effect=requests.ConnectionError):
        assert integrator.search_podcasts('anything') == []


def test_search_arxiv():
    integrator = PodcastIntegrator()
    with mock.patch.object(integrator.session, 'get', return_value=fake_response(content=ARXIV_SAMPLE)) as get:
        papers = integrator.search_papers('graphs', 2)
    assert len(papers) == 1
    assert get.call_args.kwargs['params']['search_query'] == 'all:graphs'
    assert integrator.search_papers('graphs', 0) == []


def test_platform_fallbacks_are_search_links_not_unrelated_courses():
    import asyncio
    from src.platform_integrator import PlatformIntegrator
    p = PlatformIntegrator()
    coursera = p._get_coursera_courses_from_database('linear algebra', 3)
    assert len(coursera) == 1 and 'search?query=linear+algebra' in coursera[0]['url']
    assert 'Python' in p._get_coursera_courses_from_database('python basics', 3)[0]['title']
    khan = asyncio.run(p.search_khan_academy('linear algebra'))
    assert khan[0]['type'] == 'search' and 'rating' not in khan[0]


def test_resource_fallback_has_no_invented_items():
    from src.resource_finder import ResourceFinder
    assert ResourceFinder.__dict__['_generate_fallback_resources'](None, 'x', 'all') == {'books': [], 'courses': [], 'resources': []}


def test_coursera_list_matches_whole_phrases():
    from src.platform_integrator import PlatformIntegrator
    p = PlatformIntegrator()
    structures = p._get_coursera_courses_from_database('data structures', 3)
    assert [c['type'] for c in structures] == ['search']
    assert all('rating' not in c for c in p._get_coursera_courses_from_database('machine learning', 3))


def test_search_all_platforms_falls_back_to_links():
    import asyncio
    from src.platform_integrator import PlatformIntegrator
    p = PlatformIntegrator()
    with mock.patch.object(p.session, 'get', side_effect=OSError('offline')):
        results = asyncio.run(p.search_all_platforms('graph theory'))
    assert [r[0]['type'] for r in results.values()] == ['search', 'search', 'search']
    assert 'edx.org/search?q=graph+theory' in results['edx'][0]['url']
