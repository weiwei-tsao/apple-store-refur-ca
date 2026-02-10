import json
import re

import requests

from monitor.config import HEADERS, logger


def fetch_and_parse(url, price_min, price_max):
    """Fetch Apple refurbished page and return (all_mac_minis, filtered_items)."""
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        logger.warning(f"Failed to fetch page. Status: {response.status_code}")
        return [], []

    return parse_refurb_data(response.text, url, price_min, price_max)


def parse_refurb_data(html, base_url, price_min, price_max):
    """Parse REFURB_GRID_BOOTSTRAP JSON from raw HTML.

    Returns (all_mac_minis, filtered_items) where filtered_items
    are Mac Minis within the given price range.
    """
    match = re.search(r'window\.REFURB_GRID_BOOTSTRAP\s*=\s*(\{.*?\});', html, re.DOTALL)
    if not match:
        logger.warning("Could not find REFURB_GRID_BOOTSTRAP data in page source.")
        return [], []

    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse REFURB_GRID_BOOTSTRAP JSON: {e}")
        return [], []

    all_mac_minis = []
    found_items = []
    for tile in data.get('tiles', []):
        try:
            model = tile.get('filters', {}).get('dimensions', {}).get('refurbClearModel', '')
            if model != 'macmini':
                continue

            title = tile.get('title', '')
            price_info = tile.get('price', {})
            raw_amount = price_info.get('currentPrice', {}).get('raw_amount', 0)
            price = float(raw_amount) if raw_amount else 0.0
            detail_url = tile.get('productDetailsUrl', '')
            link = "https://www.apple.com" + detail_url if detail_url else base_url

            all_mac_minis.append(title)
            if price_min <= price <= price_max:
                found_items.append({"title": title, "price": price, "link": link})
        except Exception as e:
            logger.error(f"Error parsing tile: {e}")

    return all_mac_minis, found_items
