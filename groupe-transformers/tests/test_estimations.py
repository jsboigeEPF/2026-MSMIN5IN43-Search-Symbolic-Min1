import math
import random

import pytest

from rushhour.estimations import (ESTIMATIONS, controler_admissibilite, fabrique_base_de_motifs,
                                  fabriquer)
from rushhour.generateur import par_composante
from rushhour.jeu import Puzzle, distances_au_but
from tests.grilles import GRILLES


def charger(nom):
    return Puzzle.depuis_texte(GRILLES[nom][0])


@pytest.mark.parametrize("nom", ESTIMATIONS)
def test_zero_sur_une_position_gagnante(nom):
    p, e = charger("deja_gagnee")
    h, _ = fabriquer(nom, p, e)
    assert h(e) == 0


def test_valeurs_sur_grilles_connues():
    p, e = charger("un_bloquant")
    assert fabriquer("h1", p, e)[0](e) == 2
    p, e = charger("bloquant_coince")
    assert fabriquer("h1", p, e)[0](e) == 2
    assert fabriquer("h2", p, e)[0](e) == 3  # exact : B est coincé par C


def test_piege_du_gene_commun():
    """B et D sont coincés par le même véhicule C : h2 doit dire 4, pas 5."""
    p, e = charger("piege_gene_commun")
    assert distances_au_but(p, e)[e] == 4
    assert fabriquer("h2", p, e)[0](e) == 4


@pytest.mark.parametrize("nom", ["h1", "h2"])
def test_impasse_detectee(nom):
    p, e = charger("insoluble")
    assert fabriquer(nom, p, e)[0](e) == math.inf


def grilles_aleatoires(n=6):
    for graine in range(n):
        r = par_composante(random.Random(graine), 6, 9 + graine % 4, cible=None, limite=60_000)
        if r:
            yield r[0], r[1]


@pytest.mark.parametrize("graine", range(6))
def test_admissibilite_sur_toutes_les_positions(graine):
    """Règle d'or : h <= vraie distance, sur TOUTES les positions atteignables."""
    r = par_composante(random.Random(graine), 6, 9 + graine % 4, cible=None, limite=60_000)
    assert r is not None
    p, e, _ = r
    bilans, dist = controler_admissibilite(p, e, ("h1", "h2", "pdb"))
    for b in bilans:
        assert b.admissible, f"{b.estimation} surestime en {b.exemple_violation}"
        assert b.nb_positions == len(dist) > 0


def test_h2_au_moins_aussi_precise_que_h1():
    for p, e in grilles_aleatoires(4):
        h1, _ = fabriquer("h1", p, e)
        h2, _ = fabriquer("h2", p, e)
        for s in distances_au_but(p, e):
            assert h2(s) >= h1(s)


def test_base_de_motifs_complete_est_exacte():
    """Avec TOUS les véhicules dans le motif, la table est la vraie distance."""
    p, e, _ = next((p, e, 0) for p, e in grilles_aleatoires(1))
    h = fabrique_base_de_motifs(p, e, taille_motif=len(p.vehicules))
    for s, d in distances_au_but(p, e).items():
        assert h(s) == d
    assert h.infos.nb_positions > 0
