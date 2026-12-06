import random

import pytest

from rushhour.arbitre import verifier
from rushhour.benchmark import CONFIGURATIONS
from rushhour.generateur import par_composante
from rushhour.jeu import Puzzle
from rushhour.solveurs import astar, lds, resoudre
from rushhour.estimations import fabrique_bloquants, fabrique_bloquants_plus
from tests.grilles import GRILLES


def verdict(p, e, r):
    return verifier(p.texte(e), [p.coup_en_lettres(c) for c in r.solution])


@pytest.mark.parametrize("algo, est", CONFIGURATIONS)
@pytest.mark.parametrize("nom", [n for n, (_, opt) in GRILLES.items() if opt is not None])
def test_grilles_connues(nom, algo, est):
    texte, optimal = GRILLES[nom]
    p, e = Puzzle.depuis_texte(texte)
    r = resoudre(p, e, algo, est, limite_temps=10)
    assert r.trouve
    assert verdict(p, e, r).valide
    if r.optimal_garanti:
        assert r.longueur == optimal
    else:
        assert r.longueur >= optimal


@pytest.mark.parametrize("algo, est", CONFIGURATIONS)
@pytest.mark.parametrize("nom", ["insoluble", "mur"])
def test_grille_insoluble(nom, algo, est):
    p, e = Puzzle.depuis_texte(GRILLES[nom][0])
    r = resoudre(p, e, algo, est, limite_temps=10)
    assert not r.trouve and not r.interrompu and r.solution == []
    # seul un algorithme complet peut affirmer « insoluble » ; LDS dit « abandon »
    assert r.statut == ("abandon" if algo == "lds" else "insoluble")


@pytest.mark.parametrize("graine", range(5))
def test_optimaux_egaux_au_bfs_sur_grilles_generees(graine):
    p, e, longueur = par_composante(random.Random(100 + graine), 6, 10, cible=8 + 2 * graine,
                                    limite=60_000)
    reference = resoudre(p, e, "bfs")
    assert reference.longueur == longueur
    for algo, est in CONFIGURATIONS:
        r = resoudre(p, e, algo, est, limite_temps=30)
        assert r.trouve, r.nom
        assert verdict(p, e, r).valide, r.nom
        if r.optimal_garanti:
            assert r.longueur == longueur, r.nom


def test_lds_qui_echoue_abandonne_sans_conclure_insoluble():
    p, e, longueur = par_composante(random.Random(3), 6, 10, cible=10, limite=60_000)
    r = lds(p, e, fabrique_bloquants_plus(p, e), profondeur_max=2)
    assert longueur > 2
    assert not r.trouve and not r.interrompu and r.abandon
    assert r.statut == "abandon"


def test_budget_interrompt_proprement():
    p, e, _ = par_composante(random.Random(3), 6, 10, cible=None, limite=60_000)
    for algo, est in CONFIGURATIONS:
        r = resoudre(p, e, algo, est, limite_noeuds=3)
        assert r.interrompu and not r.trouve, r.nom
        assert r.statut == "temps dépassé", r.nom


def test_journal_et_f_croissant_avec_estimation_consistante():
    """Avec h1 (consistante), A* développe les positions par f croissant."""
    p, e, _ = par_composante(random.Random(5), 6, 10, cible=None, limite=60_000)
    r = astar(p, e, fabrique_bloquants(p, e), journal=True, nom_estimation="h1")
    assert r.journal and r.journal[0].etat == e
    fs = [ev.f for ev in r.journal]
    assert fs == sorted(fs)


def test_estimation_inconnue():
    p, e = Puzzle.depuis_texte(GRILLES["voie_libre"][0])
    with pytest.raises(ValueError):
        resoudre(p, e, "astar", "h9")
    with pytest.raises(ValueError):
        resoudre(p, e, "dijkstra", "h1")
