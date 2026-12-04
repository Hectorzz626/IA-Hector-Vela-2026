#!/usr/bin/env python3
"""A* sobre el grafo de 1,000 ciudades de México.

Uso:
    python3 astar_mexico.py --from-city Mérida --to "Mexico City"
    python3 astar_mexico.py --from-city Mérida --to "Mexico City" --verify

El grafo es `mexico_cities_graph.json` (mismo directorio): nodos con lat/lon
reales y aristas con costo = distancia haversine entre las ciudades vecinas.

Heurística h(n) = distancia haversine de n al destino. Es admisible (nunca
sobreestima el costo real: por la desigualdad del triángulo, la distancia
directa es una cota inferior de cualquier camino) y consistente, así que A*
devuelve el camino óptimo en km. Con --verify se compara contra Dijkstra
(h = 0); ambos deben dar el mismo costo total.
"""

from __future__ import annotations

import argparse
import heapq
import json
import math
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GRAPH_PATH = ROOT / "mexico_cities_graph.json"
EARTH_KM = 6371.0


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_KM * math.asin(min(1.0, math.sqrt(a)))


def fold(text: str) -> str:
    """Minúsculas sin acentos, para comparar nombres de ciudad."""
    norm = unicodedata.normalize("NFKD", text)
    return "".join(c for c in norm if not unicodedata.combining(c)).casefold()


def load_graph() -> dict:
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    adj: dict[int, list[tuple[int, float]]] = {n["id"]: [] for n in graph["nodes"]}
    for e in graph["edges"]:
        adj[e["source"]].append((e["target"], e["km"]))
        adj[e["target"]].append((e["source"], e["km"]))
    return graph, adj


def find_node(nodes: list[dict], name: str, state: str | None) -> dict:
    matches = [n for n in nodes if fold(n["name"]) == fold(name)]
    if state:
        matches = [n for n in matches if fold(n["state"]) == fold(state)]
    if not matches:
        raise SystemExit(f'No existe una ciudad llamada "{name}"'
                         + (f' en {state}' if state else '') + '.')
    if len(matches) > 1:
        options = ", ".join(f'{n["name"]} ({n["state"]})' for n in matches)
        raise SystemExit(
            f'Hay varias ciudades llamadas "{name}": {options}.\n'
            "Repite con --from-state / --to-state para desambiguar."
        )
    return matches[0]


def search(adj, nodes, start: int, goal: int, heuristic: bool):
    """A* si heuristic=True, Dijkstra si False. Devuelve (camino, costo, expandidos, generados)."""
    goal_node = nodes[goal]
    h = (lambda i: haversine(nodes[i]["lat"], nodes[i]["lon"],
                             goal_node["lat"], goal_node["lon"])) if heuristic else (lambda i: 0.0)
    g = {start: 0.0}
    came_from: dict[int, int] = {}
    closed: set[int] = set()
    frontier = [(h(start), 0, start)]  # (f, contador, nodo)
    counter = 1
    expanded = 0
    generated = 1
    while frontier:
        _, _, u = heapq.heappop(frontier)
        if u in closed:
            continue
        closed.add(u)
        expanded += 1
        if u == goal:
            break
        for v, km in adj[u]:
            ng = g[u] + km
            if ng < g.get(v, math.inf):
                g[v] = ng
                came_from[v] = u
                heapq.heappush(frontier, (ng + h(v), counter, v))
                counter += 1
                generated += 1
    if goal not in g:
        return None, math.inf, expanded, generated
    path = []
    cur = goal
    while cur != start:
        path.append(cur)
        cur = came_from[cur]
    path.append(start)
    path.reverse()
    return path, g[goal], expanded, generated


def main() -> None:
    ap = argparse.ArgumentParser(description="A* entre dos ciudades del mapa de México.")
    ap.add_argument("--from-city", required=True, help="Ciudad origen, p. ej. Mérida")
    ap.add_argument("--to", required=True, help="Ciudad destino, p. ej. \"Mexico City\"")
    ap.add_argument("--from-state", default=None, help="Estado del origen, si el nombre se repite")
    ap.add_argument("--to-state", default=None, help="Estado del destino, si el nombre se repite")
    ap.add_argument("--verify", action="store_true",
                    help="Compara el costo con Dijkstra (h = 0)")
    args = ap.parse_args()

    graph, adj = load_graph()
    nodes = graph["nodes"]
    origin = find_node(nodes, args.from_city, args.from_state)
    dest = find_node(nodes, args.to, args.to_state)

    if origin["id"] == dest["id"]:
        print("Origen y destino son la misma ciudad.")
        return

    path, cost, expanded, generated = search(adj, nodes, origin["id"], dest["id"], heuristic=True)
    if path is None:
        print(f'No hay camino entre {origin["name"]} y {dest["name"]}.')
        sys.exit(1)

    print(f'A*  {origin["name"]} ({origin["state"]})  →  {dest["name"]} ({dest["state"]})')
    print(f'Costo total: {cost:.1f} km · {len(path) - 1} tramos · {len(path)} ciudades')
    print(f'Nodos expandidos: {expanded} · generados: {generated}')
    print()
    for k in range(len(path) - 1):
        a, b = nodes[path[k]], nodes[path[k + 1]]
        leg = next(km for v, km in adj[a["id"]] if v == b["id"])
        print(f'  {k + 1:>2}. {a["name"]} ({a["state"]}) → {b["name"]} ({b["state"]}): {leg:.1f} km')
    print()
    print("Camino: " + " → ".join(n["name"] for n in (nodes[i] for i in path)))

    if args.verify:
        _, dcost, dexp, _ = search(adj, nodes, origin["id"], dest["id"], heuristic=False)
        ok = abs(dcost - cost) < 1e-6
        print()
        print(f'Verificación Dijkstra: costo {dcost:.1f} km, expandidos {dexp} '
              f'→ {"coincide con A* ✓" if ok else "¡DIFIERE DE A*!"}')
        print(f'A* expandió {expanded} nodos frente a {dexp} de Dijkstra '
              f'({100 * (1 - expanded / dexp):.0f}% menos).')
        if not ok:
            sys.exit(2)


if __name__ == "__main__":
    main()
