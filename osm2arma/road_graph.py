from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import Dict, Iterable, List, Sequence, Set, Tuple

Point = Tuple[float, float]
EPS = 1e-6


@dataclass(slots=True)
class SegmentRef:
    road_idx: int
    seg_idx: int
    a: Point
    b: Point


def build_road_graph(roads: Sequence[Dict], cell_size: float = 120.0) -> Dict:
    segments = _build_segments(roads)
    intersections = _find_intersections(segments, cell_size)
    node_ids, edges = _split_segments_to_graph(segments, intersections)

    nodes_export = [
        {"id": nid, "x": coord[0], "y": coord[1]} for coord, nid in node_ids.items()
    ]
    return {"nodes": nodes_export, "edges": edges}


def _build_segments(roads: Sequence[Dict]) -> List[SegmentRef]:
    out: List[SegmentRef] = []
    for road_idx, road in enumerate(roads):
        pts = road["points"]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if math.dist(a, b) <= EPS:
                continue
            out.append(SegmentRef(road_idx, i, a, b))
    return out


def _find_intersections(segments: Sequence[SegmentRef], cell_size: float) -> Dict[Tuple[int, int], Set[Point]]:
    by_cell: Dict[Tuple[int, int], List[int]] = defaultdict(list)
    for idx, seg in enumerate(segments):
        minx = min(seg.a[0], seg.b[0])
        maxx = max(seg.a[0], seg.b[0])
        miny = min(seg.a[1], seg.b[1])
        maxy = max(seg.a[1], seg.b[1])

        cx0 = math.floor(minx / cell_size)
        cx1 = math.floor(maxx / cell_size)
        cy0 = math.floor(miny / cell_size)
        cy1 = math.floor(maxy / cell_size)

        for cx in range(cx0, cx1 + 1):
            for cy in range(cy0, cy1 + 1):
                by_cell[(cx, cy)].append(idx)

    out: Dict[Tuple[int, int], Set[Point]] = defaultdict(set)

    for idx_list in by_cell.values():
        if len(idx_list) < 2:
            continue
        for ia, ib in combinations(idx_list, 2):
            if segments[ia].road_idx == segments[ib].road_idx:
                continue
            p = segment_intersection(segments[ia].a, segments[ia].b, segments[ib].a, segments[ib].b)
            if p is None:
                continue
            ka = (segments[ia].road_idx, segments[ia].seg_idx)
            kb = (segments[ib].road_idx, segments[ib].seg_idx)
            out[ka].add(p)
            out[kb].add(p)

    for seg in segments:
        key = (seg.road_idx, seg.seg_idx)
        out[key].add(seg.a)
        out[key].add(seg.b)

    return out


def _split_segments_to_graph(
    segments: Sequence[SegmentRef], intersections: Dict[Tuple[int, int], Set[Point]]
) -> Tuple[Dict[Point, int], List[Dict]]:
    node_ids: Dict[Point, int] = {}
    edges: List[Dict] = []

    def get_node_id(p: Point) -> int:
        key = (round(p[0], 3), round(p[1], 3))
        if key not in node_ids:
            node_ids[key] = len(node_ids)
        return node_ids[key]

    for seg in segments:
        key = (seg.road_idx, seg.seg_idx)
        pts = list(intersections.get(key, {seg.a, seg.b}))

        pts.sort(key=lambda p: projected_t(seg.a, seg.b, p))

        for i in range(len(pts) - 1):
            p1 = pts[i]
            p2 = pts[i + 1]
            dist = math.dist(p1, p2)
            if dist <= EPS:
                continue
            n1 = get_node_id(p1)
            n2 = get_node_id(p2)
            edges.append(
                {
                    "from": n1,
                    "to": n2,
                    "weight": dist,
                    "road_index": seg.road_idx,
                }
            )

    return node_ids, edges


def projected_t(a: Point, b: Point, p: Point) -> float:
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    denom = dx * dx + dy * dy
    if denom <= EPS:
        return 0.0
    return ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / denom


def segment_intersection(a: Point, b: Point, c: Point, d: Point) -> Point | None:
    # Пересечение только непараллельных отрезков; коллинеарные сложные случаи пропускаем.
    x1, y1 = a
    x2, y2 = b
    x3, y3 = c
    x4, y4 = d

    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if math.isclose(den, 0.0, abs_tol=EPS):
        return None

    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / den
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / den

    if _inside(px, py, a, b) and _inside(px, py, c, d):
        return (px, py)
    return None


def _inside(px: float, py: float, a: Point, b: Point) -> bool:
    return (
        min(a[0], b[0]) - EPS <= px <= max(a[0], b[0]) + EPS
        and min(a[1], b[1]) - EPS <= py <= max(a[1], b[1]) + EPS
    )
