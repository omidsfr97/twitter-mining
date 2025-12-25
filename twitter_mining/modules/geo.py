"""
Geolocation utilities (modules implementation).

Provides `export_geojson(input_path, out_geo, out_map)` which writes GeoJSON
and an HTML Leaflet map.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Iterable, Dict, Any, Optional


def load_raw_tweets(path: str) -> Iterable[Dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    with p.open('r', encoding='utf-8') as fh:
        for lineno, line in enumerate(fh, start=1):
            raw = line.strip()
            if not raw:
                continue
            try:
                yield json.loads(raw)
            except json.JSONDecodeError as exc:
                snippet = raw[:200] + ('...' if len(raw) > 200 else '')
                logging.warning("Skipping malformed JSON line %s: %s; error=%s", lineno, snippet, exc)


def extract_coordinates(tweet: Dict[str, Any]) -> Optional[tuple]:
    coords = tweet.get('coordinates')
    if isinstance(coords, dict):
        # Twitter `coordinates` is typically [lon, lat]
        c = coords.get('coordinates')
        if isinstance(c, (list, tuple)) and len(c) >= 2:
            # return as (lat, lon)
            return (c[1], c[0])
    geo = tweet.get('geo')
    if isinstance(geo, dict):
        c = geo.get('coordinates') or geo.get('center')
        if isinstance(c, (list, tuple)) and len(c) >= 2:
            # some sources provide [lat, lon]
            return (c[0], c[1])
    place = tweet.get('place')
    if isinstance(place, dict):
        bbox = place.get('bounding_box', {}).get('coordinates')
        if bbox and isinstance(bbox, list):
            try:
                coords_list = bbox[0]
                lats = [p[1] for p in coords_list]
                lons = [p[0] for p in coords_list]
                return (sum(lats)/len(lats), sum(lons)/len(lons))
            except Exception:
                pass
    return None


def build_geojson(tweets: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    features = []
    for t in tweets:
        coord = extract_coordinates(t)
        if not coord:
            continue
        lat, lon = coord
        props = {
            'text': t.get('text'),
            'created_at': t.get('created_at')
        }
        feat = {
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [lon, lat]
            },
            'properties': props
        }
        features.append(feat)
    return {'type': 'FeatureCollection', 'features': features}


LEAFLET_HTML_TEMPLATE = '''<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Tweet locations</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <style>#map {{ height: 100vh; }}</style>
</head>
<body>
  <div id="map"></div>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const map = L.map('map').setView([35.7, 51.4], 5);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {{ maxZoom: 19 }}).addTo(map);
    fetch('{geojson_filename}')
      .then(r => r.json())
      .then(data => {{
        L.geoJSON(data, {{
          pointToLayer: (feature, latlng) => L.circleMarker(latlng, {{ radius:6, color:'red' }}),
          onEachFeature: (f, layer) => {{
            const p = f.properties || {{}};
            const text = p.text || ''; 
            const created = p.created_at || '';
            layer.bindPopup(`<b>${{created}}</b><br>${{text}}`);
          }}
        }}).addTo(map);
      }}).catch(e => console.error(e));
  </script>
</body>
</html>
'''


def export_geojson(input_path: str, out_geo: str, out_map: str):
    tweets = list(load_raw_tweets(input_path))
    geo = build_geojson(tweets)

    outp = Path(out_geo)
    outp.parent.mkdir(parents=True, exist_ok=True)
    with outp.open('w', encoding='utf-8') as fo:
        json.dump(geo, fo, ensure_ascii=False, indent=2)
    logging.info('GeoJSON written to %s (%d features)', out_geo, len(geo.get('features', [])))

    # Write map HTML. By default we reference the geojson filename in the same
    # directory as the HTML. For small datasets embedding is convenient; for
    # large datasets keep embed=False and serve as separate files.
    map_path = Path(out_map)
    map_path.parent.mkdir(parents=True, exist_ok=True)

    # Use relative filename so the HTML can open the GeoJSON when served together
    geo_filename = outp.name
    html_content = LEAFLET_HTML_TEMPLATE.format(geojson_filename=geo_filename)
    with map_path.open('w', encoding='utf-8') as fm:
        fm.write(html_content)
    logging.info('Map HTML written to %s', out_map)


__all__ = ['export_geojson', 'build_geojson', 'load_raw_tweets']
