from __future__ import annotations

import math
from typing import Literal, Tuple

EARTH_RADIUS_M = 6378137.0


ProjectionName = Literal["local", "web_mercator"]


def latlon_to_game_coords(
    lat: float,
    lon: float,
    origin_lat: float,
    origin_lon: float,
    projection: ProjectionName = "local",
) -> Tuple[float, float]:
    """Преобразует GPS-координаты в игровые метры относительно origin.

    Args:
        lat: Широта точки.
        lon: Долгота точки.
        origin_lat: Широта центра карты (будет (0, 0)).
        origin_lon: Долгота центра карты (будет (0, 0)).
        projection: "local" (equirectangular локальная) или "web_mercator".

    Returns:
        (x, y) в метрах.
    """
    if projection == "web_mercator":
        return _web_mercator_relative(lat, lon, origin_lat, origin_lon)

    return _local_equirectangular(lat, lon, origin_lat, origin_lon)


def _local_equirectangular(
    lat: float, lon: float, origin_lat: float, origin_lon: float
) -> Tuple[float, float]:
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    origin_lat_rad = math.radians(origin_lat)
    origin_lon_rad = math.radians(origin_lon)

    x = (lon_rad - origin_lon_rad) * EARTH_RADIUS_M * math.cos(origin_lat_rad)
    y = (lat_rad - origin_lat_rad) * EARTH_RADIUS_M
    return x, y


def _web_mercator_relative(
    lat: float, lon: float, origin_lat: float, origin_lon: float
) -> Tuple[float, float]:
    # Web Mercator недопустим для полюсов; ограничиваем как в EPSG:3857.
    lat = max(min(lat, 85.05112878), -85.05112878)
    origin_lat = max(min(origin_lat, 85.05112878), -85.05112878)

    x = EARTH_RADIUS_M * math.radians(lon)
    y = EARTH_RADIUS_M * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

    x0 = EARTH_RADIUS_M * math.radians(origin_lon)
    y0 = EARTH_RADIUS_M * math.log(math.tan(math.pi / 4 + math.radians(origin_lat) / 2))

    return x - x0, y - y0
