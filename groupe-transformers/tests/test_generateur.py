import random

from rushhour import generateur
from rushhour.generateur import par_composante, par_marche_aleatoire
from rushhour.jeu import Puzzle, distances_au_but
from rushhour.solveurs import resoudre


def test_difficulte_visee_exacte():
    for cible in (4, 9, 13):
        p, e, longueur = par_composante(random.Random(cible), 6, 11, cible=cible, limite=60_000)
        assert longueur == cible
        assert resoudre(p, e, "bfs").longueur == cible


def test_meme_graine_meme_grille():
    a = par_composante(random.Random(7), 6, 11, limite=60_000)
    b = par_composante(random.Random(7), 6, 11, limite=60_000)
    assert a[0].texte(a[1]) == b[0].texte(b[1])


def test_marche_aleatoire_toujours_resoluble_et_jamais_deja_gagnee():
    for graine in range(20):
        p, e = par_marche_aleatoire(random.Random(graine), 6, 10, nb_coups=40)
        assert e in distances_au_but(p, e)
        assert not p.est_but(e)


def test_pas_de_vehicule_horizontal_sur_la_ligne_de_sortie():
    for graine in range(20):
        p, _ = generateur.disposition_aleatoire(random.Random(graine), 6, 12)
        assert not any(v.horizontal and v.fixe == p.ligne_sortie for v in p.vehicules[1:])


def test_jeu_de_donnees_et_sauvegarde(tmp_path):
    jeu = generateur.generer_jeu_de_donnees(nb_par_niveau=1, tailles=(6,), graine=1,
                                            avec_marches=1, cibles={"facile": [3]},
                                            nb_composantes=1, iterations=10)
    assert len(jeu) == 2
    assert {i.methode for i in jeu} == {"recherche locale", "marche"}
    for inst in jeu:
        p, e = inst.charger()
        assert distances_au_but(p, e)[e] == inst.longueur_optimale
    chemin = tmp_path / "instances.json"
    generateur.sauver(jeu, chemin)
    assert generateur.charger(chemin) == jeu


def test_recherche_locale_ne_recule_jamais():
    p, dist, historique = generateur.par_recherche_locale(random.Random(4), 6, iterations=25)
    assert historique == sorted(historique)  # on ne garde que les améliorations
    assert max(dist.values()) == historique[-1]
    for etat, d in list(dist.items())[:200]:
        assert distances_au_but(p, etat)[etat] == d


def test_niveaux():
    assert generateur.niveau(3) == "facile"
    assert generateur.niveau(12) == "moyen"
    assert generateur.niveau(20) == "difficile"
    assert generateur.niveau(40) == "très difficile"


def test_grille_generee_relisible():
    p, e, _ = par_composante(random.Random(11), 6, 12, limite=60_000)
    q, f = Puzzle.depuis_texte(p.texte(e))
    assert q.texte(f) == p.texte(e)
