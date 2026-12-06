"""Représentation minimale d'un graphe simple non orienté et lecture du format DIMACS."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Graph:
    """Graphe simple : sommets 0..n-1, arêtes sans boucle ni doublon (u < v)."""

    n: int
    edges: tuple[tuple[int, int], ...]
    name: str = "graph"
    meta: dict = field(default_factory=dict, compare=False, hash=False)

    @staticmethod
    def from_edges(n: int, edges, name: str = "graph", meta: dict | None = None) -> "Graph":
        """Normalise les arêtes (u<v, doublons retirés). Rejette boucles et sommets hors plage."""
        seen: set[tuple[int, int]] = set()
        for u, v in edges:
            if u == v:
                raise ValueError(f"boucle sur le sommet {u} : aucune coloration propre n'existe")
            if not (0 <= u < n and 0 <= v < n):
                raise ValueError(f"arête ({u},{v}) hors de 0..{n - 1}")
            seen.add((min(u, v), max(u, v)))
        return Graph(n, tuple(sorted(seen)), name, dict(meta or {}))

    @property
    def m(self) -> int:
        return len(self.edges)

    def adjacency(self) -> list[set[int]]:
        adj: list[set[int]] = [set() for _ in range(self.n)]
        for u, v in self.edges:
            adj[u].add(v)
            adj[v].add(u)
        return adj

    def density(self) -> float:
        return 0.0 if self.n < 2 else 2 * self.m / (self.n * (self.n - 1))


def parse_dimacs(text: str, name: str = "dimacs") -> Graph:
    """Lit un fichier DIMACS .col (`p edge N M`, lignes `e u v` en base 1)."""
    n = None
    edges = []
    for line in text.splitlines():
        parts = line.split()
        if not parts or parts[0] == "c":
            continue
        if parts[0] == "p":
            n = int(parts[2])
        elif parts[0] == "e":
            edges.append((int(parts[1]) - 1, int(parts[2]) - 1))
    if n is None:
        raise ValueError("ligne 'p edge N M' absente")
    return Graph.from_edges(n, edges, name=name)
