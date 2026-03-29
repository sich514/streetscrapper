from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from .geo import latlon_to_game_coords

Point = Tuple[float, float]


@dataclass(slots=True)
class NormalizationStats:
    roads_total: int = 0
    roads_used: int = 0
    buildings_total: int = 0
    buildings_used: int = 0
    water_total: int = 0
    water_used: int = 0
    landuse_total: int = 0
    landuse_used: int = 0


DEFAULT_BUILDING_HEIGHT_M = 9.0


def derive_origin(city_data: Dict[str, Any]) -> Tuple[float, float]:
    bbox = city_data.get("bbox", {})
    if all(k in bbox for k in ("s", "w", "n", "e")):
        return (bbox["s"] + bbox["n"]) / 2, (bbox["w"] + bbox["e"]) / 2

    coords = []
    for layer_name in ("roads", "buildings", "water", "landuse"):
        for element in city_data.get("layers", {}).get(layer_name, []):
            points = _extract_latlon_points(element)
            coords.extend(points)

    if not coords:
        raise ValueError("Не удалось вычислить origin: нет координат в JSON")

    avg_lat = sum(p[0] for p in coords) / len(coords)
    avg_lon = sum(p[1] for p in coords) / len(coords)
    return avg_lat, avg_lon


def normalize_layers(
    city_data: Dict[str, Any],
    origin_lat: float,
    origin_lon: float,
    projection: str = "local",
) -> Tuple[Dict[str, Any], NormalizationStats]:
    layers = city_data.get("layers", {})
    stats = NormalizationStats(
        roads_total=len(layers.get("roads", [])),
        buildings_total=len(layers.get("buildings", [])),
        water_total=len(layers.get("water", [])),
        landuse_total=len(layers.get("landuse", [])),
    )

    roads = _normalize_roads(layers.get("roads", []), origin_lat, origin_lon, projection)
    stats.roads_used = len(roads)

    buildings = _normalize_buildings(
        layers.get("buildings", []), origin_lat, origin_lon, projection
    )
    stats.buildings_used = len(buildings)

    water = _normalize_polygons(layers.get("water", []), origin_lat, origin_lon, projection)
    stats.water_used = len(water)

    landuse = _normalize_polygons(
        layers.get("landuse", []), origin_lat, origin_lon, projection
    )
    stats.landuse_used = len(landuse)

    return {
        "roads": roads,
        "buildings": buildings,
        "zones": {
            "water": water,
            "landuse": landuse,
        },
    }, stats


def _normalize_roads(
    items: Sequence[Dict[str, Any]], origin_lat: float, origin_lon: float, projection: str
) -> List[Dict[str, Any]]:
    out = []
    for element in items:
        latlon = _extract_latlon_points(element)
        if len(latlon) < 2:
            continue
        pts = [
            latlon_to_game_coords(lat, lon, origin_lat, origin_lon, projection)
            for lat, lon in latlon
        ]
        out.append(
            {
                "id": element.get("id"),
                "tags": element.get("tags", {}),
                "points": pts,
            }
        )
    return out


def _normalize_buildings(
    items: Sequence[Dict[str, Any]], origin_lat: float, origin_lon: float, projection: str
) -> List[Dict[str, Any]]:
    out = []
    for element in items:
        latlon = _extract_latlon_points(element)
        if len(latlon) < 3:
            continue

        points = [
            latlon_to_game_coords(lat, lon, origin_lat, origin_lon, projection)
            for lat, lon in latlon
        ]

        if points[0] != points[-1]:
            points.append(points[0])

        centroid = polygon_centroid(points)
        tags = element.get("tags", {})
        out.append(
            {
                "id": element.get("id"),
                "center": {"x": centroid[0], "y": centroid[1]},
                "contour": points,
                "height": parse_building_height(tags),
                "tags": tags,
            }
        )
    return out


def _normalize_polygons(
    items: Sequence[Dict[str, Any]], origin_lat: float, origin_lon: float, projection: str
) -> List[Dict[str, Any]]:
    out = []
    for element in items:
        latlon = _extract_latlon_points(element)
        if len(latlon) < 3:
            continue
        points = [
            latlon_to_game_coords(lat, lon, origin_lat, origin_lon, projection)
            for lat, lon in latlon
        ]
        if points[0] != points[-1]:
            points.append(points[0])

        out.append(
            {
                "id": element.get("id"),
                "tags": element.get("tags", {}),
                "polygon": points,
            }
        )
    return out


def _extract_latlon_points(element: Dict[str, Any]) -> List[Tuple[float, float]]:
    geometry = element.get("geometry")
    if isinstance(geometry, list) and geometry:
        out = []
        for p in geometry:
            if "lat" in p and "lon" in p:
                out.append((float(p["lat"]), float(p["lon"])))
        if out:
            return out

    center = element.get("center")
    if isinstance(center, dict) and "lat" in center and "lon" in center:
        return [(float(center["lat"]), float(center["lon"]))]

    return []


def parse_building_height(tags: Dict[str, Any]) -> float:
    if "height" in tags:
        value = _extract_float(tags.get("height"))
        if value and value > 0:
            return value

    if "building:levels" in tags:
        levels = _extract_float(tags.get("building:levels"))
        if levels and levels > 0:
            return levels * 3.0

    return DEFAULT_BUILDING_HEIGHT_M


def _extract_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)

    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    if not match:
        return None
    return float(match.group(0))


def polygon_centroid(points: Sequence[Point]) -> Point:
    if len(points) < 3:
        return points[0]

    area2 = 0.0
    cx = 0.0
    cy = 0.0

    for (x1, y1), (x2, y2) in pairwise(points):
        cross = x1 * y2 - x2 * y1
        area2 += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross

    if math.isclose(area2, 0.0, abs_tol=1e-9):
        sx = sum(x for x, _ in points)
        sy = sum(y for _, y in points)
        return sx / len(points), sy / len(points)

    factor = 1.0 / (3.0 * area2)
    return cx * factor, cy * factor


def pairwise(points: Sequence[Point]) -> Iterable[Tuple[Point, Point]]:
    for i in range(len(points) - 1):
        yield points[i], points[i + 1]
