import os
import json
from unittest.mock import patch, MagicMock

from monitor.scraper import fetch_and_parse, parse_refurb_data

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), 'fixtures')


def _load_fixture():
    with open(os.path.join(FIXTURES_DIR, 'refurb_page.html'), 'r', encoding='utf-8') as f:
        return f.read()


class TestParseRefurbData:
    def test_finds_mac_minis(self):
        html = _load_fixture()
        all_minis, filtered = parse_refurb_data(html, "https://example.com", 0, 99999)
        assert len(all_minis) > 0, "Should find at least one Mac Mini on the page"

    def test_price_filtering(self):
        html = _load_fixture()
        all_minis, filtered = parse_refurb_data(html, "https://example.com", 0, 100)
        # No Mac Mini costs less than $100
        assert len(filtered) == 0
        assert len(all_minis) > 0, "Mac Minis exist but none match the $0-$100 filter"

    def test_wide_price_range_returns_all(self):
        html = _load_fixture()
        all_minis, filtered = parse_refurb_data(html, "https://example.com", 0, 99999)
        assert len(filtered) == len(all_minis), "With max price range, all Mac Minis should match"

    def test_missing_bootstrap_data(self):
        html = "<html><body>No data here</body></html>"
        all_minis, filtered = parse_refurb_data(html, "https://example.com", 0, 99999)
        assert all_minis == []
        assert filtered == []

    def test_empty_tiles_array(self):
        html = "window.REFURB_GRID_BOOTSTRAP = {\"tiles\": []};"
        all_minis, filtered = parse_refurb_data(html, "https://example.com", 0, 99999)
        assert all_minis == []
        assert filtered == []

    def test_non_macmini_tiles_filtered_out(self):
        html = '''window.REFURB_GRID_BOOTSTRAP = {"tiles": [
            {
                "title": "MacBook Pro 16",
                "filters": {"dimensions": {"refurbClearModel": "macbookpro"}},
                "price": {"currentPrice": {"raw_amount": "2999.00"}},
                "productDetailsUrl": "/ca/shop/product/test"
            }
        ]};'''
        all_minis, filtered = parse_refurb_data(html, "https://example.com", 0, 99999)
        assert all_minis == []
        assert filtered == []

    def test_parsed_item_structure(self):
        html = '''window.REFURB_GRID_BOOTSTRAP = {"tiles": [
            {
                "title": "Mac mini M4",
                "filters": {"dimensions": {"refurbClearModel": "macmini"}},
                "price": {"currentPrice": {"raw_amount": "799.00"}},
                "productDetailsUrl": "/ca/shop/product/test123"
            }
        ]};'''
        all_minis, filtered = parse_refurb_data(html, "https://example.com", 0, 99999)
        assert len(filtered) == 1
        assert filtered[0]['title'] == "Mac mini M4"
        assert filtered[0]['price'] == 799.0
        assert filtered[0]['link'] == "https://www.apple.com/ca/shop/product/test123"


class TestFetchAndParse:
    @patch('monitor.scraper.requests.get')
    def test_http_error_returns_empty(self, mock_get):
        mock_get.return_value = MagicMock(status_code=403)
        all_minis, filtered = fetch_and_parse("https://example.com", 0, 99999)
        assert all_minis == []
        assert filtered == []

    @patch('monitor.scraper.requests.get')
    def test_success_delegates_to_parser(self, mock_get):
        mock_response = MagicMock(status_code=200)
        mock_response.text = '''window.REFURB_GRID_BOOTSTRAP = {"tiles": [
            {
                "title": "Mac mini Test",
                "filters": {"dimensions": {"refurbClearModel": "macmini"}},
                "price": {"currentPrice": {"raw_amount": "1200.00"}},
                "productDetailsUrl": "/ca/shop/product/xyz"
            }
        ]};'''
        mock_get.return_value = mock_response
        all_minis, filtered = fetch_and_parse("https://example.com", 0, 99999)
        assert len(filtered) == 1
        assert filtered[0]['title'] == "Mac mini Test"
