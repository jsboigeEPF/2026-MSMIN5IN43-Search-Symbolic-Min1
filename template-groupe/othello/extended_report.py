"""Pages expérimentales calculées à partir des journaux, sans chiffres retranscrits."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from .analysis import load_games, paired, verify
from .arena import standings
from .experiments import SEEDS, STEPS
from .deep import Tree
from .diagnostics import positions
from .game import CORNERS, PASS, actions, legal, name, parse, play, squares
from .report import LABEL, board, num, page, table


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_series(folder):
    config=read(folder/"protocole.json")
    games=load_games(folder)
    for game in games:
        verify(game)
    expected={(i,a,b) for i in range(1,config["openings"]+1)
              for pair in config["duels"] for a,b in (pair,pair[::-1])}
    actual={(g["opening"],g["black"],g["white"]) for g in games}
    if expected!=actual or len(games)!=len(expected):
        raise ValueError(f"Série incomplète dans {folder}")
    for i in range(1,config["openings"]+1):
        if len({tuple(g["moves"][:6]) for g in games if g["opening"]==i})!=1:
            raise ValueError("Ouvertures non appariées")
    return games


def elo_samples(games, agents):
    groups={}
    for g in games:
        groups.setdefault(g["opening"],[]).append(g)
    blocks=list(groups.values())
    rng=np.random.default_rng(20261)
    samples=[]
    for _ in range(2000):
        batch=[g for j in rng.integers(len(blocks),size=len(blocks)) for g in blocks[j]]
        ratings={r["agent"]:r["elo"] for r in standings(batch,agents)}
        samples.append([ratings[a] for a in agents])
    return np.array(samples)


def chart(steps,ratings,ci):
    """Coordonnées réelles sur les deux axes. Les segments verticaux sont les IC."""
    low=100*np.floor(ci.min()/100)
    high=100*np.ceil(ci.max()/100)
    def x(v): return 62+v/steps[-1]*476
    def y(v): return 178-(v-low)/(high-low)*151
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="590" height="228" viewBox="0 0 590 228" '
         'role="img" aria-label="Elo selon le nombre de parties, avec intervalles à 95 %">',
         '<rect width="590" height="228" fill="white"/>']
    def text(xp,yp,t,anchor="middle",size=11):
        svg.append(f'<text x="{xp:g}" y="{yp:g}" font-family="DejaVu Sans, sans-serif" font-size="{size}" '
                   f'text-anchor="{anchor}" fill="#25483c">{t}</text>')
    def line(x1,y1,x2,y2,stroke,width):
        svg.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{stroke}" stroke-width="{width}"/>')
    text(18,13,"Elo relatif","start")
    for tick in np.arange(low,high+1,100):
        line(52,y(tick),551,y(tick),"#d9e3dd",1);text(45,y(tick)+3,str(int(tick)),"end")
    for i,(step,rating) in enumerate(zip(steps,ratings)):
        xp=x(step)
        if i: line(x(steps[i-1]),y(ratings[i-1]),xp,y(rating),"#13715b",2)
        yl,yh=y(ci[0,i]),y(ci[1,i])
        line(xp,yl,xp,yh,"#648b78",1.5)
        for yp in (yl,yh):line(xp-4,yp,xp+4,yp,"#648b78",1.5)
        svg.append(f'<circle cx="{xp:g}" cy="{y(rating):g}" r="4.3" fill="#125c48"/>')
        text(xp,198,str(step))
    text(306,220,"Parties d’entraînement")
    return "".join(svg)+"</svg>"


def versions(ext):
    games=read_series(ext/"versions")
    agents=tuple(f"v{s}" for s in STEPS)
    ranks={r["agent"]:r for r in standings(games,agents)}
    ratings=[ranks[a]["elo"] for a in agents]
    samples=elo_samples(games,agents)
    ci=np.percentile(samples,[2.5,97.5],axis=0)
    svg=chart(STEPS,ratings,ci)
    (ext/"courbe_elo.svg").write_text(svg,encoding="utf-8")
    rows=[]
    with (ext/"courbe_elo.csv").open("w",newline="",encoding="utf-8") as file:
        writer=csv.writer(file)
        writer.writerow(["parties_entrainement","parties_tournoi","points","elo","ic95_bas","ic95_haut"])
        for i,a in enumerate(agents):
            r=ranks[a]
            writer.writerow([STEPS[i],r["games"],r["points"],r["elo"],*np.round(ci[:,i],1)])
            rows.append([STEPS[i],f'{num(r["points"])} / {r["games"]}',num(r["elo"]),
                         f'{num(ci[0,i])} à {num(ci[1,i])}'])
    long=samples[:,-1]-samples[:,0]
    short=samples[:,-1]-samples[:,-2]
    def delta(i,j,dist):
        lo,hi=np.percentile(dist,[2.5,97.5])
        return f"{num(ratings[i]-ratings[j])} Elo (IC 95 % de {num(lo)} à {num(hi)})"
    duel=paired(games,agents[-1],agents[0])
    content=f"""<h2>Niveau selon le nombre de parties d’entraînement</h2><figure>{svg}</figure>
    {table(("Version","Points","Elo relatif","IC 95 %"),rows)}
    <p>Les cinq politiques proviennent de la graine 3107. La version 0 a huit poids nuls. Les autres reprennent
    les poids enregistrés après le lot correspondant. Chaque paire joue 16 ouvertures avec couleurs inversées,
    à 48 simulations PUCT par choix. Tous les autres réglages sont communs.</p>
    <p>Les intervalles proviennent de 2 000 rééchantillonnages des ouvertures complètes, en conservant
    ensemble toutes leurs couleurs et confrontations. L’Elo est recentré à 1 500 dans chaque tournoi simulé.</p>
    <p class="note">De 0 à 960 parties, le gain estimé est de {delta(-1,0,long)}. Le duel direct donne
    {num(duel['points'])} points sur {duel['n']} à la version finale. De 480 à 960, le gain est de
    {delta(-1,-2,short)}. {"Ce dernier intervalle contient zéro." if np.percentile(short,2.5)<=0<=np.percentile(short,97.5) else ""}</p>"""
    return page("Versions","La progression en auto-affrontement",
                f"{len(games)} parties opposent les cinq versions de la même politique. Chaque version rencontre les quatre autres.",content,5)


def seeds(ext,model):
    rows=[]; values=[]
    for seed in SEEDS:
        folder=ext/"graines"/str(seed)
        games=read_series(folder)
        path=model if seed==SEEDS[0] else ext/"modeles"/f"{seed}.json"
        if hashlib.sha256(path.read_bytes()).hexdigest()!=read(folder/"entrainement.json")["sha256"]:
            raise ValueError("Empreinte de politique incohérente")
        pts=[paired(games,"puct",r)["points"] for r in ("uniform","uct","alphabeta")]
        values.append(pts)
        rows.append([seed]+[num(p) for p in pts])
    data=np.array(values)
    rows.append(["Moyenne",*[num(v) for v in data.mean(axis=0)]])
    winners=(data>8).sum(axis=0)
    content=f"""<h2>Points du PUCT appris sur 16 par adversaire</h2>
    {table(("Graine","PUCT uniforme","UCT pur","Alpha-bêta P3"),rows)}
    <p>Chaque ligne représente un entraînement complet de 960 parties. Les poids sont figés pour l’évaluation.
    Les six politiques jouent les mêmes huit ouvertures dans les deux couleurs et utilisent les mêmes graines de
    recherche pour les parties correspondantes. Les adversaires et le budget de 48 simulations sont fixes.
    Alpha-bêta cherche trois poses.</p>
    <p class="note">PUCT appris dépasse la moitié des points pour {winners[0]} graines sur 6 contre le témoin uniforme,
    {winners[1]} sur 6 contre UCT pur et {winners[2]} sur 6 contre alpha-bêta. Les scores contre le témoin vont de
    {num(data[:,0].min())} à {num(data[:,0].max())} sur 16.</p>
    <h2>Deux sources de variabilité</h2><p>Le tableau fait varier l’apprentissage en maintenant les conditions
    de jeu communes. Chaque ligne compte seulement 16 parties par adversaire, et les ouvertures sont partagées entre
    les lignes. Les 288 parties ne constituent donc pas 288 observations indépendantes sur la robustesse d’entraînement.</p>
    <p>La courbe de la page précédente mesure l’évolution au sein de la première graine. Les cinq entraînements
    supplémentaires testent le niveau final. Les points intermédiaires de ces cinq autres courbes n’ont pas été évalués.</p>"""
    return page("Graines","Le résultat se répète-t-il ?","Cinq nouveaux entraînements s’ajoutent à la politique initiale. "
                "Chaque modèle final affronte trois références sur une série commune.",content,6)


def cpu(ext):
    games=read_series(ext/"cpu")
    agents=("iterative","puct","uct")
    labels={**LABEL,"iterative":"Alpha-bêta itératif"}
    ranks=standings(games,agents)
    rows=[];work={}
    for r in ranks:
        a=r["agent"]
        decisions=[t for g in games for t in g["timings"] if t["agent"]==a]
        ms=[t["ms"] for t in decisions]
        key="depth" if a=="iterative" else "simulations"
        work[a]=np.median([t[key] for t in decisions])
        rows.append([labels[a],f'{num(r["points"])} / {r["games"]}',num(r["elo"]),num(np.mean(ms),2),
                     num(np.median(ms),2),num(np.percentile(ms,95),2)])
    duels=[]
    for a,b in (("iterative","puct"),("iterative","uct"),("puct","uct")):
        d=paired(games,a,b)
        duels.append([labels[a],labels[b],f'{num(d["points"])} / {d["n"]}',f'{num(100*d["low"])} à {num(100*d["high"])} %'])
    content=f"""<h2>Classement et temps CPU observés</h2>
    {table(("Agent","Points","Elo","Moy. ms","Méd. ms","P95 ms"),rows)}
    <p class="small">P95 donne le temps sous lequel se situent 95 % des décisions. Les ouvertures imposées,
    les passes et les coups uniques sont exclus du chronométrage.</p>
    <h2>Confrontations à budget commun</h2>{table(("Agent évalué","Adversaire","Points","IC 95 % du score"),duels)}
    <p class="small">Les IC proviennent du bootstrap par ouverture. Dans un duel gagné intégralement, son intervalle se réduit à 100 % sur cet échantillon.</p>
    <p><b>Alpha-bêta.</b> La recherche termine successivement les profondeurs 1, 2, 3 et suivantes. Les positions
    transposées partagent les valeurs exactes ou les bornes à profondeur égale. Le meilleur coup mémorisé guide
    l’ordre des coups à l’itération suivante. À l’échéance, le joueur reprend la dernière profondeur complète.
    La profondeur médiane achevée est {num(work['iterative'],0)}.</p>
    <p><b>MCTS.</b> Chaque agent termine la simulation en cours avant de rendre son coup. La médiane est de
    {num(work['uct'],0)} simulations pour UCT et {num(work['puct'],0)} pour PUCT appris. Le calcul de la politique
    est inclus dans le temps facturé.</p>
    <p class="note">{labels[ranks[0]['agent']]} termine en tête. L’horloge mesure le temps CPU du processus.
    Une recherche peut finir légèrement après l’échéance. Une finale entièrement résolue permet à alpha-bêta
    de rendre son coup plus tôt. Les durées et les parties de cette série dépendent de la machine.</p>"""
    return page("Temps CPU","18 ms pour choisir un coup","Les trois familles jouent 72 parties sur douze ouvertures appariées. "
                "Chaque agent reçoit le même budget CPU par décision.",content,7)


def five_ply_line(state, token):
    """Variante du juge après un candidat imposé, avec toute passe obligatoire."""
    tree = Tree()
    state = play(state, parse(token))
    corners = [name(m) for m in squares(legal(*state) & CORNERS)]
    depth = 4
    value = -tree.solve(state, depth)
    line = [token]
    while depth and (moves := actions(state)):
        if moves == [PASS]:
            move = PASS
        else:
            tree.solve(state, depth)
            move = tree.entries[(state, depth)].move
            depth -= 1
        state = play(state, move)
        line.append(name(move))
    return value, " ".join(line), ", ".join(corners) or "aucun"


def mid(ext):
    data=read(ext/"desaccords.json")
    diffs=[r for r in data if "learned" in r]
    def gap(r):return r["learned"]["d5"]-r["reference"]["d5"]
    counts=[sum(np.sign(gap(r))==s for r in diffs) for s in (-1,1,0)]
    content=f"""<p>Dans les 32 duels PUCT appris contre alpha-bêta du tournoi initial, on retient le premier
    tour de PUCT après 22 et 32 demi-coups, avec au moins deux options à ce tour. On confronte son coup enregistré
    à une nouvelle décision alpha-bêta à profondeur 3 sur le même plateau. Sur {len(data)} positions admissibles,
    {len(diffs)} donnent deux coups distincts.</p>
    <p>Chaque candidat est ensuite imposé puis évalué sur quatre poses supplémentaires. À profondeur totale 5,
    le juge préfère alpha-bêta dans {counts[0]} cas, PUCT dans {counts[1]} cas et donne {counts[2]} égalité(s).
    Le juge utilise l’heuristique d’alpha-bêta. Son score indique une préférence de recherche, en unités
    heuristiques, et peut changer à une profondeur supérieure.</p>"""
    for d,title in [(min(diffs,key=gap),"Le juge préfère le coup d’alpha-bêta"),
                    (max(diffs,key=gap),"Le juge préfère le coup de PUCT")]:
        p,a=d["learned"],d["reference"]
        case=dict(state=d["state"],black=d["black"],move=parse(p["move"]),values=actions(tuple(d["state"])))
        st = tuple(d["state"])
        _, p_line, p_corners = five_ply_line(st, p["move"])
        _, a_line, a_corners = five_ply_line(st, a["move"])
        content+=f"""<h2>{title}</h2><article class="case"><div>{board(case)}<small>× coup de PUCT · autre coup légal</small></div>
        <div><p class="eyebrow">Partie {d['game']} · demi-coup {d['ply']}</p><h3>{p['move']} ou {a['move']} ?</h3>
        <p>PUCT joue <b>{p['move']}</b>, évalué à {num(p['d5'])}. Ce coup laisse {p['replies']} réponses
        (coin accessible : {p_corners}). Alpha-bêta propose <b>{a['move']}</b>, évalué à {num(a['d5'])},
        avec {a['replies']} réponses (coin accessible : {a_corners}).</p>
        <p class="small">Écart en faveur du coup préféré à profondeur 5 : {num(abs(gap(d)))} unités. Variantes du juge :</p><p><code>{p_line}<br>{a_line}</code></p></div></article>"""
    return page("Milieu de partie","Quand les agents divergent","Les deux plateaux montrent les plus grands écarts observés "
                "dans chaque sens, au sein d’un échantillon défini avant le classement des coups.",content,8)


def losses(ext):
    data=read(ext/"defaites.json")
    marked=[r for r in data if r["onset"] is not None]
    confirmed=[r for r in marked if r["before5"]["value"]>=0 and r["after5"]["value"]<0]
    sample=[r for r in confirmed if 15<=r["onset"]<=40]
    example=(sample or confirmed or marked)[0]
    def bucket(r):
        p=r["onset"]
        return 0 if p is None else 1 if p<=20 else 2 if p<=40 else 3
    rows=[]
    for a in ("alphabeta","uniform","uct"):
        group=[r for r in data if r["opponent"]==a]
        rows.append([LABEL[a],len(group),*[sum(bucket(r)==i for r in group) for i in range(4)]])
    rows.append(["Ensemble",len(data),*[sum(bucket(r)==i for r in data) for i in range(4)]])
    e=example; onset=e["onset"]
    content=f"""<h2>Moment de la bascule par adversaire</h2>
    {table(("Adversaire","Défaites","Dès l’ouv.","7 à 20","21 à 40","41 et +"),rows)}
    <p>À chaque demi-coup après l’ouverture, on réévalue le plateau du point de vue de PUCT à profondeur 3.
    À six cases vides ou moins, le solveur donne la marge exacte. On compare uniquement le signe des valeurs.
    La bascule est le premier demi-coup de la dernière suite d’évaluations strictement négatives jusqu’au terme.
    « Dès l’ouv. » signifie que toutes les positions observées étaient déjà négatives.</p>
    <p>Parmi les {len(marked)} défaites avec transition observable, le demi-coup médian est {num(np.median([r['onset'] for r in marked]),0)}.
    Une seconde lecture à profondeur 5, ou exacte en finale, retrouve le passage de non négatif à négatif
    aux deux positions adjacentes dans {len(confirmed)} cas sur {len(marked)}. Les autres bascules sont sensibles à l’horizon.</p>
    <h2>Une défaite à rejouer</h2>
    <p>Dans la partie {e['game']}, PUCT joue les {"noirs" if e["black"] else "blancs"} face à {LABEL[e['opponent']]}.
    Le passage durablement négatif intervient après <b>{e['move']}</b> au demi-coup {onset}, joué par
    {LABEL[e['mover']]}. La lecture approfondie passe de {num(e['before5']['value'])}
    ({e['before5']['method']}) à {num(e['after5']['value'])} ({e['after5']['method']}).</p>"""
    recorded = next(g for g in load_games(ext.parent) if g["id"] == e["game"])
    before = list(positions(recorded))[onset-1]
    if e["mover"] == "puct" and len(actions(before)) > 1:
        tree = Tree()
        best = tree.solve(before, 5)
        alternative = name(tree.entries[(before, 5)].move)
        played, _, _ = five_ply_line(before, e["move"])
        content += f"""<p>En comparant les options depuis le même plateau à cinq poses, le juge donne
        {num(played,2)} au coup joué et {num(best,2)} à <b>{alternative}</b>.</p>"""
    trace=[r for r in e["trace"] if onset-2<=r["ply"]<=onset+3]
    content+=table(("Demi-coup joué","Évaluation pour PUCT","Méthode"),
                   [(r["ply"],num(r["value"]),r["method"]) for r in trace])
    content+=f"""<p class="small">Relecture de la position juste avant la bascule :
    <code>python -m othello replay --game {e['game']} --ply {onset-1}</code>.</p>
    <p class="note">Cette définition localise une dégradation persistante le long de la partie réellement jouée.
    Avant la résolution exacte, elle dépend de l’heuristique. Elle ne démontre ni une défaite forcée ni
    que le dernier coup en est l’unique cause. Les traces complètes des {len(data)} défaites sont fournies.</p>"""
    return page("Défaites","À quel moment PUCT décroche-t-il ?","L’analyse suit toutes les défaites de la politique "
                "apprise dans le premier tournoi, contre chacun des trois adversaires.",content,9)


def extra_pages(ext,model):
    return [versions(ext),seeds(ext,model),cpu(ext),mid(ext),losses(ext)]
