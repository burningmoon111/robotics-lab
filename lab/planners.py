import heapq
import math
import random
from functools import lru_cache

import numpy as np

W, H = 54, 36
start, goal = (3, 17), (50, 17)
maps = {
    "Aisle": [
        (12, 2, 16, 14),
        (12, 21, 16, 33),
        (34, 2, 38, 14),
        (34, 21, 38, 33),
        (23, 8, 27, 11),
        (23, 25, 27, 28),
    ],
    "Slalom": [(12, 0, 15, 26), (25, 9, 28, 35), (38, 0, 41, 26)],
    "Trap": [
        (10, 9, 31, 12),
        (28, 13, 31, 23),
        (10, 23, 31, 26),
        (40, 0, 43, 13),
        (40, 23, 43, 35),
    ],
}


def arena(name):
    blocked = {
        (x, y)
        for a, b, c, d in maps[name]
        for x in range(a, c + 1)
        for y in range(b, d + 1)
    }
    free = [(x, y) for x in range(W) for y in range(H) if (x, y) not in blocked]
    return set(free), free


# Cover every cell touched by a centre-to-centre segment, including both sides at corners.
@lru_cache(None)
def cover(dx, dy):
    a, b = abs(dx), abs(dy)
    sx, sy = (1 if dx >= 0 else -1), (1 if dy >= 0 else -1)
    x = y = 0
    cells = []
    while x < a or y < b:
        t = (2 * x + 1) * b - (2 * y + 1) * a
        if t == 0:
            cells.extend([((x + 1) * sx, y * sy), (x * sx, (y + 1) * sy)])
        x += int(t <= 0)
        y += int(t >= 0)
        cells.append((x * sx, y * sy))
    return tuple(cells)


def clear(p, q, free):
    return all((p[0] + i, p[1] + j) in free for i, j in cover(q[0] - p[0], q[1] - p[1]))


def trace(parent):
    if goal not in parent:
        return []
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path[::-1]


def length(path):
    return sum(math.dist(u, v) for u, v in zip(path, path[1:])) if path else np.nan


def grid(free, astar):
    def h(p):
        a, b = sorted(abs(x - y) for x, y in zip(p, goal))
        return b + (math.sqrt(2) - 1) * a if astar else 0

    queue = [(h(start), h(start), 0, start)]
    parent = {start: None}
    cost = {start: 0}
    events = []
    while queue:
        _, _, g, p = heapq.heappop(queue)
        if g != cost[p]:
            continue
        events.append((parent[p], p))
        if p == goal:
            return trace(parent), events, len(events)
        for i, j in moves:
            q = (p[0] + i, p[1] + j)
            ng = g + math.hypot(i, j)
            if ng + 1e-10 < cost.get(q, math.inf) and clear(p, q, free):
                cost[q], parent[q] = ng, p
                heapq.heappush(queue, (ng + h(q), h(q), ng, q))
    return [], events, len(events)


moves = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]


def rrt(free, points, seed, budget=1200, bias=0.10, step=5):
    rng = random.Random(seed)
    parent = {start: None}
    events = []
    for attempt in range(1, budget + 1):
        target = goal if rng.random() < bias else rng.choice(points)
        p = min(parent, key=lambda v: (target[0] - v[0]) ** 2 + (target[1] - v[1]) ** 2)
        dist = math.dist(p, target)
        if not dist:
            continue
        q = tuple(round(a + (b - a) * min(1, step / dist)) for a, b in zip(p, target))
        if q in parent or not clear(p, q, free):
            continue
        parent[q] = p
        events.append((p, q))
        if goal != q and math.dist(q, goal) <= step and clear(q, goal, free):
            parent[goal] = q
            events.append((q, goal))
        if goal in parent:
            return trace(parent), events, attempt
    return [], events, budget


def simplify(path, free):
    # A directed acyclic graph: an edge skips to a later visible waypoint.
    if not path:
        return []
    costs = [0.0] + [math.inf] * (len(path) - 1)
    prev = [None] * len(path)
    for j, v in enumerate(path[1:], 1):
        for i in range(j):
            u = path[i]
            c = costs[i] + math.dist(u, v)
            if c < costs[j] - 1e-10 and clear(u, v, free):
                costs[j], prev[j] = c, i
    idx = len(path) - 1
    chain = []
    while idx is not None:
        chain.append(path[idx])
        idx = prev[idx]
    return chain[::-1]


def check_route(path, free):
    assert path[0] == start and path[-1] == goal
    assert all(clear(p, q, free) and clear(q, p, free) for p, q in zip(path, path[1:]))
