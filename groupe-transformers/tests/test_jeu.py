import pytest

from rushhour.jeu import Puzzle, distances_au_but
from tests.grilles import GRILLES


def charger(nom):
    return Puzzle.depuis_texte(GRILLES[nom][0])


def test_lecture_vehicules():
    p, e = charger("bloquant_coince")
    assert p.taille == 6
    assert [v.lettre for v in p.vehicules] == ["A", "B", "C"]
    a, b, c = p.vehicules
    assert a.horizontal and a.longueur == 2 and a.fixe == 2
    assert not b.horizontal and b.longueur == 3 and b.fixe == 4
    assert c.horizontal and c.fixe == 5
    assert e == (0, 0, 3)


def test_aller_retour_texte():
    texte = "".join(GRILLES["piege_gene_commun"][0].split())
    p, e = Puzzle.depuis_texte(texte)
    assert p.texte(e) == texte


def test_format_une_ligne_et_lettre_o():
    p, e = Puzzle.depuis_texte("oooooo/oooooo/AAoooo/oooooo/oooooo/oooooo")
    assert e == (0,) and p.taille == 6


def test_murs():
    p, e = charger("mur")
    assert (2, 5) in p.murs
    assert p.texte(e)[2 * 6 + 5] == "x"


@pytest.mark.parametrize("texte, message", [
    ("......" * 5 + ".....", "carrée"),
    ("......" * 6, "voiture rouge"),
    ("A....." "A....." + "......" * 4, "horizontale"),
    ("AA...." "B....." "BB...." + "......" * 3, "alignées"),
    ("AA.A.." + "......" * 5, "contiguës"),
    ("AA..?." + "......" * 5, "inconnu"),
    ("AA..B." + "......" * 5, "au moins 2"),
])
def test_grilles_invalides(texte, message):
    with pytest.raises(ValueError, match=message):
        Puzzle.depuis_texte(texte)


def test_coups_possibles():
    p, e = charger("un_bloquant")
    # A peut avancer d'une case ; B peut monter de 1 ou descendre de 1 à 3.
    assert set(p.coups(e)) == {(0, 1), (1, -1), (1, 1), (1, 2), (1, 3)}


def test_un_coup_glisse_de_plusieurs_cases():
    p, e = charger("voie_libre")
    assert (0, 4) in p.coups(e)
    assert p.est_but(p.jouer(e, (0, 4)))


def test_coup_illegal_refuse():
    p, e = charger("un_bloquant")
    with pytest.raises(ValueError, match="illégal"):
        p.jouer(e, (0, 4))  # A traverserait B
    with pytest.raises(ValueError, match="inexistant"):
        p.jouer(e, (9, 1))


def test_jouer_ne_modifie_pas_la_position():
    p, e = charger("un_bloquant")
    avant = e
    p.jouer(e, (1, -1))
    assert e == avant


def test_victoire():
    p, e = charger("deja_gagnee")
    assert p.est_but(e)
    p, e = charger("voie_libre")
    assert not p.est_but(e)


def test_validation_detecte_chevauchement():
    p, e = charger("un_bloquant")
    with pytest.raises(ValueError, match="chevauche"):
        p.valider((2, 1))  # A posé sur B


def test_distances_au_but():
    p, e = charger("bloquant_coince")
    dist = distances_au_but(p, e)
    assert dist[e] == 3
    assert all(d == 0 for s, d in dist.items() if p.est_but(s))
    p, e = charger("insoluble")
    assert distances_au_but(p, e) == {}


def test_restreindre_garde_la_rouge():
    p, e = charger("piege_gene_commun")
    q = p.restreindre([0, 2])
    assert [v.lettre for v in q.vehicules] == ["A", "C"]
    with pytest.raises(ValueError):
        p.restreindre([1, 2])
