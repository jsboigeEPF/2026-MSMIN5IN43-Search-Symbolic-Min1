"""Moteur du jeu Rush Hour.

Conventions
-----------
* Grille carrée N x N ; case (ligne, colonne), (0, 0) en haut à gauche.
* Le véhicule ``A`` est la voiture rouge. Il est horizontal et la sortie se
  trouve sur le bord droit de sa ligne.
* **Un coup = glisser un seul véhicule d'autant de cases qu'on veut** (coût 1).
* Victoire : la voiture rouge touche le bord droit de la grille.

Représentation
--------------
Ce qui ne bouge jamais (orientation, ligne ou colonne fixe, longueur, murs) est
stocké une seule fois dans :class:`Puzzle`. Une *position* (ou état) n'est
qu'un tuple d'entiers : pour chaque véhicule, la colonne de sa case la plus à
gauche s'il est horizontal, la ligne de sa case la plus haute s'il est
vertical. Un tuple est hachable et léger : on peut en stocker des centaines de
milliers dans un dictionnaire pendant une recherche.

Format texte
------------
Une grille s'écrit comme une chaîne de N*N caractères lue ligne par ligne
(espaces, retours à la ligne et ``/`` ignorés) : ``.`` ou ``o`` case vide,
``x`` mur, une lettre majuscule par véhicule (``A`` = voiture rouge).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import isqrt

Etat = tuple[int, ...]
Coup = tuple[int, int]  # (indice du véhicule, déplacement signé en cases)

VIDES = frozenset(".o")
MURS = frozenset("x#")
MUR = 255  # valeur d'une case mur dans la grille d'occupation


class LimiteDepassee(Exception):
    """L'espace d'états à explorer dépasse la limite fixée."""


@dataclass(frozen=True)
class Vehicule:
    lettre: str
    horizontal: bool
    fixe: int  # ligne (horizontal) ou colonne (vertical) : ne change jamais
    longueur: int

    def cases(self, position: int) -> list[tuple[int, int]]:
        if self.horizontal:
            return [(self.fixe, position + k) for k in range(self.longueur)]
        return [(position + k, self.fixe) for k in range(self.longueur)]


class Puzzle:
    """Partie statique d'une grille : taille, véhicules, murs."""

    def __init__(self, taille: int, vehicules, murs=()):
        if taille < 3:
            raise ValueError("la grille doit faire au moins 3 x 3")
        vehicules = tuple(vehicules)
        if not vehicules:
            raise ValueError("il faut au moins la voiture rouge")
        if not vehicules[0].horizontal:
            raise ValueError("la voiture rouge (premier véhicule) doit être horizontale")
        lettres = [v.lettre for v in vehicules]
        if len(set(lettres)) != len(lettres):
            raise ValueError("deux véhicules portent la même lettre")
        for v in vehicules:
            if not 2 <= v.longueur <= taille:
                raise ValueError(f"{v.lettre} : longueur {v.longueur} invalide")
            if not 0 <= v.fixe < taille:
                raise ValueError(f"{v.lettre} : hors de la grille")
        murs = frozenset(murs)
        for ligne, col in murs:
            if not (0 <= ligne < taille and 0 <= col < taille):
                raise ValueError(f"mur hors de la grille : {(ligne, col)}")

        self.taille = taille
        self.vehicules = vehicules
        self.murs = murs
        self.rouge = vehicules[0]
        self.ligne_sortie = self.rouge.fixe
        self.position_but = taille - self.rouge.longueur
        self._fond = bytearray(taille * taille)
        for ligne, col in murs:
            self._fond[ligne * taille + col] = MUR

    # ------------------------------------------------------------------ texte

    @classmethod
    def depuis_texte(cls, texte: str) -> tuple["Puzzle", Etat]:
        """Lit une grille texte et renvoie ``(puzzle, position_initiale)``."""
        brut = "".join(ch for ch in texte if not ch.isspace() and ch != "/")
        n = isqrt(len(brut))
        if n * n != len(brut) or n < 3:
            raise ValueError(f"{len(brut)} caractères : ce n'est pas une grille carrée")
        cases: dict[str, list[tuple[int, int]]] = {}
        murs = []
        for k, ch in enumerate(brut):
            ligne, col = divmod(k, n)
            if ch in VIDES:
                continue
            if ch in MURS:
                murs.append((ligne, col))
            elif "A" <= ch <= "Z":
                cases.setdefault(ch, []).append((ligne, col))
            else:
                raise ValueError(f"caractère inconnu {ch!r}")
        if "A" not in cases:
            raise ValueError("pas de voiture rouge 'A'")

        vehicules, etat = [], []
        for lettre in sorted(cases, key=lambda x: (x != "A", x)):
            pos = sorted(cases[lettre])
            lignes = {ligne for ligne, _ in pos}
            cols = {col for _, col in pos}
            if len(pos) < 2:
                raise ValueError(f"{lettre} : un véhicule occupe au moins 2 cases")
            if len(lignes) == 1:
                horizontal, fixe, debut, fin = True, pos[0][0], min(cols), max(cols)
            elif len(cols) == 1:
                horizontal, fixe, debut, fin = False, pos[0][1], min(lignes), max(lignes)
            else:
                raise ValueError(f"{lettre} : les cases ne sont pas alignées")
            if fin - debut + 1 != len(pos):
                raise ValueError(f"{lettre} : les cases ne sont pas contiguës")
            vehicules.append(Vehicule(lettre, horizontal, fixe, len(pos)))
            etat.append(debut)
        return cls(n, vehicules, murs), tuple(etat)

    def texte(self, etat: Etat) -> str:
        """Grille au format texte (une seule ligne de N*N caractères)."""
        n = self.taille
        g = ["x" if m else "." for m in self._fond]
        for v, p in zip(self.vehicules, etat):
            for ligne, col in v.cases(p):
                g[ligne * n + col] = v.lettre
        return "".join(g)

    def afficher(self, etat: Etat) -> str:
        """Grille lisible sur plusieurs lignes, la sortie marquée par ``>``."""
        t, n = self.texte(etat), self.taille
        lignes = []
        for ligne in range(n):
            fin = " >" if ligne == self.ligne_sortie else ""
            lignes.append(" ".join(t[ligne * n:(ligne + 1) * n]) + fin)
        return "\n".join(lignes)

    def restreindre(self, indices) -> "Puzzle":
        """Même grille en ne gardant que certains véhicules (le 0 en premier)."""
        indices = list(indices)
        if not indices or indices[0] != 0:
            raise ValueError("la voiture rouge (indice 0) doit être gardée en premier")
        return Puzzle(self.taille, [self.vehicules[i] for i in indices], self.murs)

    # -------------------------------------------------------------- positions

    def valider(self, etat: Etat) -> None:
        """Lève ``ValueError`` si la position est impossible."""
        if len(etat) != len(self.vehicules):
            raise ValueError("nombre de positions différent du nombre de véhicules")
        n = self.taille
        vues = {(c // n, c % n) for c, m in enumerate(self._fond) if m}
        for v, p in zip(self.vehicules, etat):
            for case in v.cases(p):
                if not (0 <= case[0] < n and 0 <= case[1] < n):
                    raise ValueError(f"{v.lettre} sort de la grille")
                if case in vues:
                    raise ValueError(f"{v.lettre} chevauche un autre véhicule ou un mur")
                vues.add(case)

    def est_but(self, etat: Etat) -> bool:
        return etat[0] == self.position_but

    def occupation(self, etat: Etat) -> bytearray:
        """Grille aplatie : 0 = vide, MUR = mur, i + 1 = véhicule d'indice i."""
        n = self.taille
        g = bytearray(self._fond)
        for i, (v, p) in enumerate(zip(self.vehicules, etat)):
            marque = i + 1
            if v.horizontal:
                base = v.fixe * n + p
                for k in range(v.longueur):
                    g[base + k] = marque
            else:
                base = p * n + v.fixe
                for k in range(v.longueur):
                    g[base + k * n] = marque
        return g

    def voisins(self, etat: Etat) -> list[tuple[Coup, Etat]]:
        """Toutes les positions atteignables en un coup, avec le coup joué."""
        n = self.taille
        g = self.occupation(etat)
        res = []
        for i, (v, p) in enumerate(zip(self.vehicules, etat)):
            lg = v.longueur
            if v.horizontal:
                base = v.fixe * n
                q = p - 1
                while q >= 0 and not g[base + q]:
                    res.append(((i, q - p), etat[:i] + (q,) + etat[i + 1:]))
                    q -= 1
                q = p + lg
                while q < n and not g[base + q]:
                    nouv = q - lg + 1
                    res.append(((i, nouv - p), etat[:i] + (nouv,) + etat[i + 1:]))
                    q += 1
            else:
                col = v.fixe
                q = p - 1
                while q >= 0 and not g[q * n + col]:
                    res.append(((i, q - p), etat[:i] + (q,) + etat[i + 1:]))
                    q -= 1
                q = p + lg
                while q < n and not g[q * n + col]:
                    nouv = q - lg + 1
                    res.append(((i, nouv - p), etat[:i] + (nouv,) + etat[i + 1:]))
                    q += 1
        return res

    def coups(self, etat: Etat) -> list[Coup]:
        return [coup for coup, _ in self.voisins(etat)]

    def jouer(self, etat: Etat, coup: Coup) -> Etat:
        """Joue un coup (en vérifiant qu'il est légal) et renvoie la nouvelle position."""
        i, delta = coup
        if not 0 <= i < len(self.vehicules):
            raise ValueError(f"véhicule {i} inexistant")
        for c, suivant in self.voisins(etat):
            if c == (i, delta):
                return suivant
        raise ValueError(f"coup illégal : {self.decrire_coup(coup)}")

    def rejouer(self, etat: Etat, coups) -> list[Etat]:
        """Liste des positions successives (départ compris)."""
        positions = [etat]
        for coup in coups:
            etat = self.jouer(etat, coup)
            positions.append(etat)
        return positions

    def decrire_coup(self, coup: Coup) -> str:
        i, delta = coup
        v = self.vehicules[i]
        if v.horizontal:
            fleche = "→" if delta > 0 else "←"
        else:
            fleche = "↓" if delta > 0 else "↑"
        return f"{v.lettre}{fleche}{abs(delta)}"

    def coup_en_lettres(self, coup: Coup) -> tuple[str, int]:
        """Format attendu par l'arbitre : (lettre, déplacement signé)."""
        return self.vehicules[coup[0]].lettre, coup[1]


# ---------------------------------------------------------------- composantes

def distances_au_but(puzzle: Puzzle, depart: Etat, limite: int | None = None) -> dict[Etat, int]:
    """Nombre minimal de coups vers la victoire pour TOUTES les positions
    atteignables depuis ``depart`` (sa composante connexe).

    Les coups sont réversibles (on peut toujours glisser un véhicule en sens
    inverse), donc le graphe est non orienté : un BFS lancé simultanément depuis
    toutes les positions gagnantes donne les distances exactes. Le dictionnaire
    est vide si la victoire est inatteignable.

    Lève :class:`LimiteDepassee` si la composante dépasse ``limite`` positions.
    """
    vus = {depart}
    file = deque([depart])
    buts = []
    while file:
        etat = file.popleft()
        if puzzle.est_but(etat):
            buts.append(etat)
        for _, suivant in puzzle.voisins(etat):
            if suivant not in vus:
                vus.add(suivant)
                if limite is not None and len(vus) > limite:
                    raise LimiteDepassee(f"plus de {limite} positions")
                file.append(suivant)

    dist = {b: 0 for b in buts}
    file = deque(buts)
    while file:
        etat = file.popleft()
        d = dist[etat] + 1
        for _, suivant in puzzle.voisins(etat):
            if suivant not in dist:
                dist[suivant] = d
                file.append(suivant)
    return dist
