"""Rapport autonome, imprimable, recalculé à partir du journal de parties."""
import hashlib
import itertools
import json
from html import escape
from pathlib import Path
from .analysis import investigate, load_games, paired, variation
from .arena import AGENTS, standings
from .game import name
from .policy import load_weights

LABEL = {"alphabeta":"Alpha-bêta", "uct":"UCT pur", "uniform":"PUCT uniforme", "puct":"PUCT appris"}


def num(value, digits=1):
    return f"{value:.{digits}f}".replace(".", ",")


def table(headers, rows):
    head = "".join(f"<th scope='col'>{h}</th>" for h in headers)
    body = "".join("<tr>"+"".join(f"<td>{v}</td>" for v in row)+"</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def page(section, title, lead, content, i):
    return f"""<section class="page"><header><span>COURS IA &nbsp;/&nbsp; PROJET A3</span>
    <span>OTHELLO &nbsp;·&nbsp; {section.upper()}</span></header>
    <h1>{title}</h1><p class="lead">{lead}</p>{content}
    <footer><span>Auto-affrontement et recherche arborescente</span><b>{i} / TOTAL_PAGES</b></footer></section>"""


def board(case):
    p, o = case["state"]
    black, white = (p, o) if case["black"] else (o, p)
    cells = ['<i></i>'] + [f"<i>{c}</i>" for c in "abcdefgh"]
    for row in range(8):
        cells.append(f"<i>{row+1}</i>")
        for col in range(8):
            m = 8*row+col
            piece = 'black' if black & (1<<m) else 'white' if white & (1<<m) else ''
            marker = '<b>×</b>' if m == case["move"] else ('<b>·</b>' if m in case["values"] else '')
            cells.append(f'<span><em class="{piece}"></em>{marker}</span>')
    return '<div class="board" aria-label="Plateau avant le coup">' + "".join(cells) + "</div>"


def position(case, kind):
    if not case:
        return "<p>Aucune position correspondant à ce critère dans cette série.</p>"
    move = case["move"]
    alt = case["greedy"] if kind == "surprise" else case["best"]
    colour = "Blancs" if not case["black"] else "Noirs"
    val, counts = case["values"], case["flips"]
    if kind == "surprise":
        title = f"{name(move)} ne prend que {counts[move]} disque" + ("s" if counts[move] > 1 else "")
        interpretation = (f"Le coup joué garantit une marge de {val[move]:+d}. "
                          f"La prise maximale en {name(alt)} retourne {counts[alt]} disques et conduit à {val[alt]:+d} "
                          "si les deux camps poursuivent au mieux.")
    else:
        title = f"{name(move)} laisse échapper la meilleure suite"
        interpretation = (f"Le joueur pouvait garantir {val[alt]:+d} en {name(alt)}. "
                          f"Après {name(move)}, sa marge garantie tombe à {val[move]:+d}.")
    moves = " &nbsp;·&nbsp; ".join(f"{name(a)} <b>{v:+d}</b>" for a,v in sorted(val.items()))
    return f"""<article class="case"><div>{board(case)}<small>× coup joué &nbsp; · autre coup légal</small></div>
    <div><p class="eyebrow">Partie {case['game']} &nbsp;/&nbsp; demi-coup {case['ply']}</p><h3>{title}</h3>
    <p>{LABEL[case['agent']]} joue les {colour.lower()}. {interpretation}</p>
    <p class="options">{moves}</p><p class="small">Suite optimale après le coup joué<br>
    <code>{variation(case['state'], move)}</code><br>Suite optimale après l’alternative<br>
    <code>{variation(case['state'], alt)}</code></p></div></article>"""


def write_report(folder: Path, model: Path, output: Path):
    config = json.loads((folder/"tournoi.json").read_text(encoding="utf-8"))
    if hashlib.sha256(model.read_bytes()).hexdigest() != config["model_sha256"]:
        raise ValueError("Le tournoi a utilisé un autre fichier de politique")
    weights = load_weights(model)
    meta = json.loads(model.read_text(encoding="utf-8"))
    games = load_games(folder)
    ranks = standings(games)
    stats, surprise, errors = investigate(games)
    learned = paired(games, "puct", "uct")
    control = paired(games, "puct", "uniform")
    top = ranks[0]
    scores = table(("Agent","V","N","D","Points","Elo","ms / choix"), [
        (LABEL[r["agent"]],r["wins"],r["draws"],r["losses"],num(r["points"]),
         num(r["elo"]),num(r["ms"],2)) for r in ranks])
    duel_rows = []
    for a,b in itertools.combinations(("alphabeta","puct","uct","uniform"),2):
        result = paired(games,a,b)
        rate = result["points"]/result["n"]
        duel_rows.append((LABEL[a], LABEL[b], f'{num(result["points"])} / {result["n"]}',
                          f"{num(100*rate)} %", f'{num(result["low"]*100)} à {num(result["high"]*100)} %'))
    duels = table(("Agent évalué","Adversaire","Points","Score","IC 95 % apparié"),duel_rows)
    content = f"""<div class="metrics"><div><strong>{len(games)}</strong><span>parties du tournoi</span></div>
    <div><strong>{meta['games']}</strong><span>parties d’apprentissage</span></div>
    <div><strong>{config['simulations']}</strong><span>simulations MCTS par choix</span></div></div>
    <h2>Classement des quatre agents</h2>{scores}
    <p class="small">V / N / D = victoires, nulles et défaites. Un gain rapporte un point, une nulle un demi-point.
    Le temps CPU moyen porte sur les décisions qui offrent au moins deux coups.</p>
    <h2>Duels directs</h2>{duels}
    <p class="note">Le guidage appris obtient {num(learned['points'])} points sur {learned['n']} contre UCT pur.
    Face au témoin PUCT uniforme, il marque {num(control['points'])} sur {control['n']}. Ce second duel isole
    l’effet des poids appris, les deux agents utilisant la même règle de sélection.</p>"""
    pages = [page("Tournoi","Apprendre à jouer à Othello",f"Sur {config['pairs']} ouvertures jouées dans les deux couleurs, "
                  f"{LABEL[top['agent']]} mène le tournoi avec {num(top['points'])} points en {top['games']} parties.",content,1)]
    bars = []
    max_w = max(1, max(abs(weights)))
    for feature,w in zip(meta["features"],weights):
        width = 46*abs(w)/max_w
        left = 50-width if w < 0 else 50
        bars.append(f'<div class="weight"><span>{escape(feature)}</span><div class="axis"><i style="left:{left:.2f}%;'
                    f'width:{width:.2f}%;background:{"#9c6336" if w < 0 else "#237664"}"></i></div><b>{num(w,2)}</b></div>')
    content = f"""<h2>De la partie au gradient</h2>
    <p>Les deux couleurs échantillonnent une action parmi les coups légaux avec
    <b>π(a | s) = softmax(w · x(s,a))</b>. Les huit poids démarrent à zéro. À la fin de la partie, chaque
    décision reçoit le résultat de son propre camp (+1, 0 ou −1). REINFORCE accumule le résultat multiplié
    par <b>x du coup joué − moyenne des x sous π</b>. Adam actualise les poids par lots de 12 parties,
    avec un pas de 0,065. Aucun coup humain ni score alpha-bêta ne sert de cible.</p>
    <h2>Poids à la fin de l’entraînement</h2><div class="weights">{''.join(bars)}</div>
    <p>Le coefficient du coin vaut {num(weights[0],2)} et celui d’un coup qui offre un coin à l’adversaire vaut {num(weights[5],2)}.</p>
    <p class="small">Un poids positif augmente la probabilité relative du coup, toutes les autres variables étant égales.
    La mobilité adverse est divisée par 12, les prises par 8. Le terme de prises est réparti entre début et fin
    selon la fraction des 60 cases initialement vides déjà remplies. Les coefficients portent donc sur des échelles différentes.</p>
    <h2>Comment les agents choisissent</h2>
    <p><b>Alpha-bêta.</b> Negamax explore {config['depth']} poses, en donnant la priorité aux coins.
    L’évaluation combine les écarts de coins (×40), de mobilité (×4), de voisins d’un coin vide (×−8) et de
    disques (×0,25 puis ×3 à partir de douze cases vides). Une passe conserve la profondeur.</p>
    <p><b>UCT pur.</b> Chaque action est essayée une fois, puis la sélection maximise
    Q + √(2 ln N / n). Q est le résultat moyen pour le joueur qui choisit, N le nombre de visites du parent et n celui du coup.</p>
    <p><b>PUCT.</b> Le score devient Q + 1,5 P √N / (1 + n). P est uniforme pour le témoin et provient de π pour
    l’agent appris. Les trois MCTS développent un enfant à la fois, simulent la suite par coups uniformes jusqu’à la fin,
    inversent le signe à chaque changement de joueur et jouent le coup le plus visité.</p>"""
    pages.append(page("Méthodes","Ce que la politique apprend","Une politique linéaire de huit poids guide l’exploration de l’arbre. "
                      "Elle apprend d’abord en jouant les deux couleurs contre elle-même.",content,2))
    case_error = errors.get("alphabeta") or next(iter(errors.values()),None)
    content = ("<h2>Une petite prise qui rapporte davantage</h2>"+position(surprise,"surprise")+
               "<h2>Une erreur à l’horizon de recherche</h2>"+position(case_error,"error")+
               """<p class="note">Lecture des variantes. Une valeur de +4 signifie que le joueur au trait
               peut finir avec quatre disques d’avance face à la meilleure défense. Les coordonnées suivent le plateau
               avant le coup. Deux tirets indiquent une passe forcée.</p>""")
    pages.append(page("Études de cas","Deux fins de partie à rejouer","À cinq cases vides ou moins, une recherche exhaustive "
                      "permet de comparer le coup joué à toutes ses alternatives jusqu’au score final.",content,3))
    audit = table(("Agent","Décisions","Marge réduite","Issue dégradée","Perte moyenne¹"),[
        (LABEL[r["agent"]],s["decisions"],s["suboptimal"],s["worsened"],num(s["regret"]/s["decisions"],2) if s["decisions"] else "—")
        for r in ranks for s in [stats[r["agent"]]]])
    ab = errors.get("alphabeta")
    extra = ""
    if ab:
        cells = 64-(ab["state"][0]|ab["state"][1]).bit_count()
        extra = (f" Dans la partie {ab['game']}, alpha-bêta doit choisir avec {cells} cases encore vides "
                 f"pour une profondeur de {config['depth']} poses.")
    content = f"""<h2>Vérification exhaustive des fins de partie</h2>{audit}
    <p class="small">¹ Écart entre la meilleure marge garantie et celle du coup joué, en disques par décision examinée.
    « Issue dégradée » compte les passages de gain à nulle ou défaite, ou de nulle à défaite.</p>
    <p>Le MCTS reçoit le même gain pour toute victoire. Il peut ainsi conserver une victoire en laissant échapper
    plusieurs disques. Chaque agent rencontre des positions différentes, ce qui limite les comparaisons entre ces compteurs.{extra}</p>
    <h2>Ce que mesure le tournoi</h2>
    <p>Chaque duel reprend les mêmes {config['pairs']} ouvertures aléatoires de six demi-coups, distinctes à
    symétrie près. Les couleurs sont inversées à la seconde partie. Les poids sont figés avant le tournoi.
    La graine d’apprentissage est {meta['seed']}, celle du tournoi {config['seed']}.</p>
    <p>L’Elo ajuste les résultats de toutes les parties simultanément selon le modèle logistique de Bradley–Terry
    (échelle 400, centre 1 500, a priori gaussien d’écart-type 300). Il exprime un niveau relatif à ce groupe.
    Les intervalles de la première page sont les percentiles d’un bootstrap à 10 000 tirages de paires
    par ouverture. Ils décrivent la variabilité de cet échantillon, pour une seule politique entraînée.</p>
    <p>Le même nombre de simulations permet de comparer les MCTS. Alpha-bêta utilise un budget en profondeur.
    Les temps CPU mesurés dans ce premier tournoi dépendent donc des deux budgets choisis.</p>
    <h2>Relire et contrôler</h2><p>Le journal contient les deux agents, la couleur, la graine, les coups et les scores.
    Le rapport rejoue chaque partie et vérifie son score final. Les tests comparent les captures à un moteur sur grille
    indépendant et contrôlent les passes, les bords, le signe des valeurs et les ouvertures appariées.</p>
    <h2>Repères de cours et lectures</h2><p class="small">Search-06-AdversarialSearch pour negamax et les coupures.
    Search-07-MCTS-And-Beyond pour UCT et les simulations. App-14b-ConnectFour pour la séparation moteur, recherche et évaluation.</p>
    <p class="sources"><a href="https://worldothello.org/about/about-othello/othello-rules/official-rules/english">World Othello Federation · Règles officielles</a><br>
    <a href="https://doi.org/10.1109/TCIAIG.2012.2186810">Browne et al. (2012) · A Survey of Monte Carlo Tree Search Methods</a><br>
    <a href="https://doi.org/10.1038/nature24270">Silver et al. (2017) · Mastering the game of Go without human knowledge</a></p>"""
    pages.append(page("Évaluation","Portée des résultats","La marge finale et le résultat victoire, nulle ou défaite "
                      "donnent deux mesures distinctes de la qualité d’un coup.",content,4))
    if (folder/"extension").exists():
        from .extended_report import extra_pages
        pages.extend(extra_pages(folder/"extension",model))
        pages[0] = pages[0].replace("<footer>", '<p class="small"><b>Études complémentaires.</b> Progression Elo p. 5, six graines p. 6, budget CPU commun p. 7, désaccords et défaites p. 8–9.</p><footer>')
    pages = [s.replace("TOTAL_PAGES",str(len(pages))) for s in pages]
    css = Path(__file__).with_name("report.css").read_text(encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" '
                      'content="width=device-width, initial-scale=1"><title>Apprendre à jouer à Othello · Projet A3</title>'
                      '<style>'+css+'</style><main>'+''.join(pages)+'</main></html>', encoding="utf-8")
