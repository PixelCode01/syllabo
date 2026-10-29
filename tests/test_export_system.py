import json
import os

from src.export_system import ExportSystem


def test_resource_urls():
    url = ExportSystem()._get_resource_url
    assert url({'url': 'https://x.test/v'}) == 'https://x.test/v'
    assert url({'id': 'abc'}) == 'https://www.youtube.com/watch?v=abc'
    assert url({'id': 'PL1', 'type': 'playlist'}) == 'https://www.youtube.com/playlist?list=PL1'
    assert url({'video_id': 'v1'}) == 'https://www.youtube.com/watch?v=v1'
    assert url({}) == 'URL not available'


def test_export_to_file_accepts_filename(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    videos = [{'id': 'abc', 'title': 'Paging explained', 'channel': 'OS', 'relevance_score': 8.0}]
    path = ExportSystem().export_to_file(videos, 'Paging', 'json', 'out.json')
    assert path == os.path.join('exports', 'out.json')
    assert 'Paging explained' in (tmp_path / path).read_text()


def test_export_comprehensive_every_format(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = {'Paging': [{'id': 'abc', 'title': 'Paging explained', 'channel': 'OS', 'relevance_score': 8.5}],
            'Scheduling': []}
    exporter = ExportSystem()
    for fmt in ('json', 'csv', 'md', 'html'):
        path = exporter.export_comprehensive(data, fmt, f'os.{fmt}')
        text = (tmp_path / path).read_text(encoding='utf-8')
        assert 'Paging explained' in text, fmt
    md = (tmp_path / 'exports' / 'os.md').read_text()
    assert 'https://www.youtube.com/watch?v=abc' in md
