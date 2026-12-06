"""
Rush Hour - etape 1 : le jeu (grille, voitures, coups, victoire)

Conventions
-----------
- Grille TAILLE x TAILLE, coordonnees (ligne, colonne), (0, 0) = coin haut gauche.
- Voitures V0, V1, ..., VN. V0 est la voiture principale (horizontale).
- Le trou de sortie est a droite, sur la ligne de V0. Seule V0 peut sortir.
- Un coup = (voiture, direction, longueur, etat) avec
    direction : "H" haut, "B" bas, "G" gauche, "D" droite
    etat      : "non gagnant" ou "gagné" (etat de la partie APRES le coup)
"""

from dataclasses import dataclass, replace
from typing import NamedTuple

TAILLE = 6
DEPLACEMENTS = {"H": (-1, 0), "B": (1, 0), "G": (0, -1), "D": (0, 1)}
NON_GAGNANT = "non gagnant"
GAGNE = "gagné"


class Coup(NamedTuple):
    voiture: str      # "V0", "V1", ...
    direction: str    # "H", "B", "G", "D"
    longueur: int     # nombre de cases
    etat: str         # NON_GAGNANT ou GAGNE


@dataclass(frozen=True)
class Voiture:
    nom: str          # "V0", "V1", ...
    ligne: int        # ligne de la case la plus haute / la plus a gauche
    col: int          # colonne de cette meme case
    taille: int       # 2 ou 3 cases
    horizontale: bool

    def cases(self):
        dl, dc = (0, 1) if self.horizontale else (1, 0)
        return [(self.ligne + i * dl, self.col + i * dc) for i in range(self.taille)]

    def directions(self):
        """Une voiture horizontale va en G/D, une verticale en H/B."""
        return ("G", "D") if self.horizontale else ("H", "B")

    def deplacee(self, direction, longueur):
        dl, dc = DEPLACEMENTS[direction]
        return replace(self, ligne=self.ligne + dl * longueur,
                       col=self.col + dc * longueur)


@dataclass(frozen=True)
class Jeu:
    voitures: tuple          # (V0, V1, ..., VN) : l'indice i correspond a "Vi"
    gagne: bool = False

    def __post_init__(self):
        for i, v in enumerate(self.voitures):
            if v.nom != f"V{i}":
                raise ValueError(f"La voiture n°{i} doit s'appeler V{i}, pas {v.nom}")
            if v.taille not in (2, 3):
                raise ValueError(f"{v.nom} : la taille doit etre 2 ou 3")
        v0 = self.voitures[0]
        if not v0.horizontale:
            raise ValueError("V0 doit etre horizontale (le trou est a droite)")
        for v in self.voitures[1:]:
            if v.horizontale and v.ligne == v0.ligne:
                raise ValueError(f"{v.nom} est horizontale sur la ligne de V0 : "
                                 "elle pourrait bloquer V0 pour toujours")
        if not self.gagne:
            vues = set()
            for v in self.voitures:
                for case in v.cases():
                    l, c = case
                    if not (0 <= l < TAILLE and 0 <= c < TAILLE):
                        raise ValueError(f"{v.nom} sort de la grille")
                    if case in vues:
                        raise ValueError(f"{v.nom} chevauche une autre voiture")
                    vues.add(case)

    # ---------- calcul des coups ----------

    def _occupees(self, sauf):
        return {c for v in self.voitures if v.nom != sauf for c in v.cases()}

    def _libres(self, v, direction):
        """Combien de cases libres devant v dans cette direction ?
        Renvoie (nombre, bordure_atteinte) ; bordure_atteinte = True si rien
        ne bloque jusqu'au bord de la grille."""
        occupees = self._occupees(v.nom)
        dl, dc = DEPLACEMENTS[direction]
        # case "de tete" : le bout de la voiture dans le sens du deplacement
        l, c = max(v.cases(), key=lambda case: case[0] * dl + case[1] * dc)
        libres = 0
        while True:
            l, c = l + dl, c + dc
            if not (0 <= l < TAILLE and 0 <= c < TAILLE):
                return libres, True
            if (l, c) in occupees:
                return libres, False
            libres += 1

    def coups(self):
        """Tous les coups possibles : liste de Coup(voiture, direction, longueur, etat).
        Les directions impossibles (bordure ou voiture collee) n'apparaissent pas."""
        if self.gagne:
            return []
        resultat = []
        for v in self.voitures:
            for d in v.directions():
                libres, bordure = self._libres(v, d)
                # V0 vers la droite avec la voie libre jusqu'au bord : elle peut sortir.
                # Des qu'un morceau sort, c'est gagne -> longueur maximale = libres + 1.
                sortie = (v.nom == "V0" and d == "D" and bordure)
                maxi = libres + 1 if sortie else libres
                for n in range(1, maxi + 1):
                    etat = GAGNE if (sortie and n == libres + 1) else NON_GAGNANT
                    resultat.append(Coup(v.nom, d, n, etat))
        return resultat

    def jouer(self, voiture, direction, longueur):
        """Joue un coup et renvoie le NOUVEAU jeu (l'ancien n'est pas modifie)."""
        for coup in self.coups():
            if coup[:3] == (voiture, direction, longueur):
                break
        else:
            raise ValueError(f"Coup impossible : {voiture} {direction} {longueur}")
        i = int(voiture[1:])
        v = self.voitures[i].deplacee(direction, longueur)
        nouvelles = self.voitures[:i] + (v,) + self.voitures[i + 1:]
        return Jeu(nouvelles, gagne=(coup.etat == GAGNE))

    # ---------- affichage ----------

    def __str__(self):
        grille = [["  ."] * TAILLE for _ in range(TAILLE)]
        for v in self.voitures:
            for l, c in v.cases():
                if 0 <= l < TAILLE and 0 <= c < TAILLE:
                    grille[l][c] = f"{v.nom:>3}"
        sortie = self.voitures[0].ligne
        lignes = []
        for l in range(TAILLE):
            fin = "  >> SORTIE" if l == sortie else ""
            lignes.append("".join(grille[l]) + fin)
        return "\n".join(lignes)


def creer_jeu(description):
    """description : liste de (ligne, col, taille, orientation) avec orientation
    "H" ou "V". Le premier element est V0, le deuxieme V1, etc."""
    voitures = tuple(
        Voiture(f"V{i}", ligne, col, taille, orientation == "H")
        for i, (ligne, col, taille, orientation) in enumerate(description)
    )
    return Jeu(voitures)


def exemple():
    return creer_jeu([
        (2, 0, 2, "H"),   # V0 : voiture principale
        (0, 2, 3, "V"),   # V1
        (1, 4, 2, "V"),   # V2
        (0, 3, 2, "H"),   # V3
        (3, 5, 2, "V"),   # V4
        (5, 0, 3, "H"),   # V5
        (3, 0, 2, "V"),   # V6
    ])


def partie():
    jeu = exemple()
    nb_coups = 0
    while not jeu.gagne:
        print()
        print(jeu)
        saisie = input("\nCoup (ex : V1 B 2), 'liste' pour les coups possibles, 'q' pour quitter : ").split()
        if not saisie:
            continue
        if saisie[0].lower() == "q":
            return
        if saisie[0].lower() == "liste":
            for coup in jeu.coups():
                print(coup)
            continue
        try:
            nom, direction, longueur = saisie[0].upper(), saisie[1].upper(), int(saisie[2])
            jeu = jeu.jouer(nom, direction, longueur)
            nb_coups += 1
        except (IndexError, ValueError) as erreur:
            print("Coup refuse :", erreur)
    print()
    print(jeu)
    print(f"\nGAGNÉ en {nb_coups} coups !")


if __name__ == "__main__":
    partie()
