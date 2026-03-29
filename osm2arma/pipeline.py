from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict

from .io import load_city_osm, save_game_world
from .normalize import derive_origin, normalize_layers
from .road_graph import build_road_graph


def build_game_world(
    input_path: str,
    output_path: str,
    projection: str = "local",
    default_origin: tuple[float, float] | None = None,
) -> Dict[str, Any]:
    city_data = load_city_osm(input_path)

    if default_origin is None:
        origin_lat, origin_lon = derive_origin(city_data)
    else:
        origin_lat, origin_lon = default_origin

    normalized, stats = normalize_layers(
        city_data=city_data,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        projection=projection,
    )

    road_graph = build_road_graph(normalized["roads"])

    game_world = {
        "terrain_origin": {"x": 0.0, "y": 0.0},
        "geo_origin": {"lat": origin_lat, "lon": origin_lon},
        "projection": projection,
        "roads": normalized["roads"],
        "road_graph": road_graph,
        "buildings": normalized["buildings"],
        "zones": normalized["zones"],
        "meta": {
            "city": city_data.get("city"),
            "normalization_stats": asdict(stats),
        },
    }

    save_game_world(game_world, output_path)
    return game_world
