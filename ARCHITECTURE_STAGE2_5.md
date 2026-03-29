# Архитектура конвейера OSM → Arma 3 (Этапы 2–5)

## Модули

1. `osm2arma/geo.py`
   - `latlon_to_game_coords(...)`
   - Две проекции: `local` (быстрая локальная) и `web_mercator`.

2. `osm2arma/normalize.py`
   - Нормализация слоёв `roads/buildings/water/landuse` в игровые координаты (метры).
   - Вычисление центров зданий и высоты по тегам (`height`, `building:levels`, default).
   - Единая точка origin (из bbox или усреднение данных).

3. `osm2arma/road_graph.py`
   - Поиск пересечений дорог через spatial hash (grid), чтобы масштабироваться на большой город.
   - Разбиение полилиний дорог в точках пересечения.
   - Экспорт графа: `nodes + edges`, где `weight` — длина сегмента в метрах.

4. `osm2arma/io.py`
   - Загрузка `city_osm.json` и сохранение `game_world.json`.

5. `osm2arma/pipeline.py`
   - Оркестратор полного конвейера.
   - Формирует финальную структуру `game_world.json`.

6. `build_game_world.py`
   - CLI-скрипт запуска конвейера.

## Поток данных

- `city_osm.json`
  → `derive_origin`
  → `normalize_layers` (все координаты в метры)
  → `build_road_graph`
  → `game_world.json`

## Формат результата

```json
{
  "terrain_origin": {"x": 0, "y": 0},
  "geo_origin": {"lat": ..., "lon": ...},
  "projection": "local",
  "roads": [...],
  "road_graph": {"nodes": [...], "edges": [...]},
  "buildings": [...],
  "zones": {"water": [...], "landuse": [...]}
}
```

## Ограничения и особенности

- Конвейер не вызывает API, работает только с локальным JSON.
- Если в элементах есть только `center` без `geometry`, такие объекты используются ограниченно:
  - для дорог/полигонов недостаточно геометрии (они пропускаются);
  - это видно в `meta.normalization_stats`.
- Для стабильности графа координаты узлов квантуются до 0.001 м при создании node ID.
