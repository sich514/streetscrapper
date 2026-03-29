from __future__ import annotations

import argparse

from osm2arma.pipeline import build_game_world


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Преобразование city_osm.json в game_world.json для Arma 3"
    )
    parser.add_argument("--input", default="city_osm.json", help="Путь к входному JSON")
    parser.add_argument("--output", default="game_world.json", help="Путь к выходному JSON")
    parser.add_argument(
        "--projection",
        choices=["local", "web_mercator"],
        default="local",
        help="Тип проекции координат",
    )
    parser.add_argument("--origin-lat", type=float, default=None, help="Ручная широта origin")
    parser.add_argument("--origin-lon", type=float, default=None, help="Ручная долгота origin")

    args = parser.parse_args()

    origin = None
    if args.origin_lat is not None and args.origin_lon is not None:
        origin = (args.origin_lat, args.origin_lon)

    result = build_game_world(
        input_path=args.input,
        output_path=args.output,
        projection=args.projection,
        default_origin=origin,
    )

    print("[SUCCESS] game_world.json создан")
    print(f"Roads: {len(result['roads'])}")
    print(f"Road graph nodes: {len(result['road_graph']['nodes'])}")
    print(f"Road graph edges: {len(result['road_graph']['edges'])}")
    print(f"Buildings: {len(result['buildings'])}")
    print(f"Water zones: {len(result['zones']['water'])}")
    print(f"Landuse zones: {len(result['zones']['landuse'])}")


if __name__ == "__main__":
    main()
