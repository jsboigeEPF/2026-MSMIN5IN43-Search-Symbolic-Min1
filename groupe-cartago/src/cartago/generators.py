"""Générateurs d'instances synthétiques (déterministes via `seed`).

- `radio_interference_graph` : modèle simplifié d'allocation de fréquences (cœur du sujet B1).
- `gnp` : graphes aléatoires d'Erdős-Rényi G(n, p).
- `apollonian` : graphes planaires (triangulations par insertion de sommets dans une face).
- `mycielski`, `queen`, `petersen`, `complete`, `cycle` : familles à nombre chromatique connu.
"""
from __future__ import annotations

import math
import random

from .graph import Graph


def gnp(n: int, p: float, seed: int) -> Graph:
    rng = random.Random(seed)
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]
    return Graph.from_edges(n, edges, f"gnp_{n}_{p}_s{seed}", {"family": "gnp", "p": p, "seed": seed})


def radio_interference_graph(
    n: int,
    seed: int,
    area_km: float = 20.0,
    tx_power_dbm: float = 43.0,
    threshold_dbm: float = -65.0,
    path_loss_exp: float = 3.5,
    ref_loss_db: float = 91.0,
    clusters: int = 0,
    shadowing_db: float = 0.0,
) -> Graph:
    """Graphe d'interférence d'émetteurs placés dans un carré `area_km` x `area_km`.

    Modèle de propagation log-distance sans évanouissement ni relief :
        P_rx(d) = tx_power_dbm - ref_loss_db - 10 * path_loss_exp * log10(d / 1 km)
    Deux émetteurs sont en conflit (arête) si P_rx(d) > threshold_dbm, c'est-à-dire si
    d < d_max = 10 ** ((tx_power_dbm - ref_loss_db - threshold_dbm) / (10 * path_loss_exp)) km.
    `shadowing_db > 0` ajoute un terme gaussien (écart-type en dB, symétrique par paire) à la perte :
    les conflits ne sont plus purement géométriques (graphe moins « facile » qu'un disque unité).
    `clusters > 0` concentre les émetteurs autour de centres gaussiens (zones urbaines denses).
    Défauts : 43 dBm (20 W), perte de référence 91 dB à 1 km (espace libre vers 900 MHz),
    exposant 3,5 (milieu urbain/suburbain), seuil -65 dBm  =>  d_max ~ 3,1 km dans 20 x 20 km.
    Valeurs plausibles mais NON calibrées sur un réseau réel.
    """
    rng = random.Random(seed)
    d_max = 10 ** ((tx_power_dbm - ref_loss_db - threshold_dbm) / (10 * path_loss_exp))
    centers = [(rng.uniform(0, area_km), rng.uniform(0, area_km)) for _ in range(clusters)]
    pts = []
    for _ in range(n):
        if centers:
            cx, cy = rng.choice(centers)
            x = min(max(rng.gauss(cx, area_km / 12), 0.0), area_km)
            y = min(max(rng.gauss(cy, area_km / 12), 0.0), area_km)
        else:
            x, y = rng.uniform(0, area_km), rng.uniform(0, area_km)
        pts.append((x, y))
    edges = []
    for i in range(n):
        for j in range(i + 1, n):
            d = max(math.dist(pts[i], pts[j]), 1e-3)
            loss = ref_loss_db + 10 * path_loss_exp * math.log10(d)
            if shadowing_db > 0:
                loss += rng.gauss(0.0, shadowing_db)
            if tx_power_dbm - loss > threshold_dbm:
                edges.append((i, j))
    meta = {"family": "radio", "seed": seed, "d_max_km": round(d_max, 4), "pts": pts,
            "clusters": clusters, "shadowing_db": shadowing_db}
    return Graph.from_edges(n, edges, f"radio_{n}_c{clusters}_sh{shadowing_db:g}_s{seed}", meta)


def apollonian(n: int, seed: int) -> Graph:
    """Triangulation planaire aléatoire (réseau apollonien), n >= 3. chi = 4 dès que n >= 4."""
    if n < 3:
        raise ValueError("n >= 3 requis")
    rng = random.Random(seed)
    edges = [(0, 1), (1, 2), (0, 2)]
    faces = [(0, 1, 2)]  # la face extérieure n'est volontairement pas subdivisée
    for v in range(3, n):
        a, b, c = faces.pop(rng.randrange(len(faces)))
        edges += [(a, v), (b, v), (c, v)]
        faces += [(a, b, v), (b, c, v), (a, c, v)]
    return Graph.from_edges(n, edges, f"apollonian_{n}_s{seed}", {"family": "planar", "seed": seed})


def complete(n: int) -> Graph:
    return Graph.from_edges(n, [(i, j) for i in range(n) for j in range(i + 1, n)], f"K{n}")


def cycle(n: int) -> Graph:
    return Graph.from_edges(n, [(i, (i + 1) % n) for i in range(n)], f"C{n}")


def petersen() -> Graph:
    e = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0), (0, 5), (1, 6), (2, 7), (3, 8), (4, 9),
         (5, 7), (7, 9), (9, 6), (6, 8), (8, 5)]
    return Graph.from_edges(10, e, "petersen")


def mycielski(g: Graph) -> Graph:
    """Transformée de Mycielski : chi(M(G)) = chi(G) + 1, sans créer de triangle."""
    n = g.n
    edges = list(g.edges)
    edges += [(u, n + v) for u, v in g.edges] + [(v, n + u) for u, v in g.edges]
    edges += [(n + i, 2 * n) for i in range(n)]
    return Graph.from_edges(2 * n + 1, edges, f"M({g.name})", {"family": "mycielski"})


def mycielski_k(k: int) -> Graph:
    """Graphe de Mycielski M_k : chi = k, clique maximale = 2 (k >= 2). M_2 = K2, M_3 = C5."""
    g = Graph.from_edges(2, [(0, 1)], "M2")
    for i in range(3, k + 1):
        g = mycielski(g)
        g = Graph(g.n, g.edges, f"M{i}", g.meta)
    return g


def queen(rows: int, cols: int | None = None) -> Graph:
    """Graphe des reines : cases d'un échiquier, arêtes si attaque (ligne, colonne, diagonale)."""
    cols = rows if cols is None else cols
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    idx = {cell: i for i, cell in enumerate(cells)}
    edges = []
    for (r1, c1) in cells:
        for (r2, c2) in cells:
            if idx[(r1, c1)] < idx[(r2, c2)] and (
                r1 == r2 or c1 == c2 or abs(r1 - r2) == abs(c1 - c2)
            ):
                edges.append((idx[(r1, c1)], idx[(r2, c2)]))
    return Graph.from_edges(rows * cols, edges, f"queen{rows}_{cols}", {"family": "queen"})
