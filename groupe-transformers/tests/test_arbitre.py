from rushhour.arbitre import verifier
from tests.grilles import GRILLES

UN_BLOQUANT = GRILLES["un_bloquant"][0]


def test_solution_valide():
    v = verifier(UN_BLOQUANT, [("B", -1), ("A", 4)])
    assert v.valide and v.nb_coups == 2


def test_grille_deja_gagnee_sans_coup():
    assert verifier(GRILLES["deja_gagnee"][0], []).valide


def test_collision():
    v = verifier(UN_BLOQUANT, [("A", 4)])
    assert not v.valide and v.coup_fautif == 1 and "percute le véhicule B" in v.message


def test_sortie_de_grille():
    v = verifier(UN_BLOQUANT, [("B", -2)])
    assert not v.valide and "sort de la grille" in v.message


def test_vehicule_inconnu():
    v = verifier(UN_BLOQUANT, [("Z", 1)])
    assert not v.valide and "inexistant" in v.message


def test_deplacement_nul_ou_illisible():
    assert not verifier(UN_BLOQUANT, [("B", 0)]).valide
    assert not verifier(UN_BLOQUANT, [("B", 1.5)]).valide
    assert not verifier(UN_BLOQUANT, ["B"]).valide


def test_coups_legaux_mais_pas_gagnant():
    v = verifier(UN_BLOQUANT, [("B", -1)])
    assert not v.valide and "pas atteint la sortie" in v.message


def test_mur():
    v = verifier(GRILLES["mur"][0], [("B", 1), ("A", 4)])
    assert not v.valide and "mur" in v.message


def test_erreur_au_milieu_de_la_solution():
    v = verifier(UN_BLOQUANT, [("B", -1), ("B", 5), ("A", 4)])
    assert not v.valide and v.coup_fautif == 2


def test_arbitre_independant_du_moteur():
    """L'arbitre n'importe aucun module du projet : il ne partage aucun code
    avec le moteur qu'il contrôle."""
    import ast

    import rushhour.arbitre as arbitre

    arbre = ast.parse(open(arbitre.__file__, encoding="utf-8").read())
    modules = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.ImportFrom):
            modules.add("." * noeud.level + (noeud.module or ""))
        elif isinstance(noeud, ast.Import):
            modules |= {a.name for a in noeud.names}
    assert not any(m.startswith(".") or m.startswith("rushhour") for m in modules), modules
