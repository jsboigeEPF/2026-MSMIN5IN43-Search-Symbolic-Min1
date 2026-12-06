"""Interface en français. Depuis la racine du projet : python -m othello --help."""
import argparse
from pathlib import Path

from .analysis import load_games, verify
from .arena import tournament
from .game import START, parse, play
from .policy import train


def positive(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("un entier positif est requis")
    return value


def main():
    parser = argparse.ArgumentParser(description="Othello · recherche et apprentissage")
    sub = parser.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train", help="entraîner la politique par auto-affrontement")
    t.add_argument("--games", type=positive, default=960)
    t.add_argument("--seed", type=int, default=3107)
    t.add_argument("--output", default="resultats/politique.json")
    t = sub.add_parser("tournament", help="jouer le tournoi toutes rondes")
    t.add_argument("--model", default="resultats/politique.json")
    t.add_argument("--out", default="resultats")
    t.add_argument("--pairs", type=positive, default=16, help="ouvertures par duel, couleurs inversées")
    t.add_argument("--sims", type=positive, default=48)
    t.add_argument("--depth", type=positive, default=3)
    t.add_argument("--seed", type=int, default=44021)
    t.add_argument("--workers", type=positive, default=1)
    t = sub.add_parser("report", help="vérifier les parties et produire le rapport HTML")
    t.add_argument("--dir", default="resultats")
    t.add_argument("--model", default="resultats/politique.json")
    t.add_argument("--out", default="rapport.html")
    t = sub.add_parser("replay", help="afficher une partie à un demi-coup donné")
    t.add_argument("--dir", default="resultats")
    t.add_argument("--game", type=positive, required=True)
    t.add_argument("--ply", type=int, default=None, help="nombre de demi-coups déjà joués")
    args = parser.parse_args()
    if args.cmd == "train":
        train(args.games, args.seed, args.output)
        print(f"Politique entraînée sur {args.games} parties et enregistrée dans {args.output}")
    elif args.cmd == "tournament":
        table = tournament(args.model, args.out, args.pairs, args.sims, args.depth, args.seed, args.workers)
        for row in table:
            print(f"{row['agent']:12} {row['points']:5.1f} pts   {row['elo']:6.1f} Elo")
    elif args.cmd == "report":
        from .report import write_report
        write_report(Path(args.dir), Path(args.model), Path(args.out))
        print(f"Rapport enregistré dans {args.out}")
    else:
        game = next((g for g in load_games(args.dir) if g["id"] == args.game), None)
        if game is None:
            parser.error("Numéro de partie inconnu")
        verify(game)
        line = game["moves"]
        n = len(line) if args.ply is None else args.ply
        if not 0 <= n <= len(line):
            parser.error(f"--ply doit être compris entre 0 et {len(line)}")
        state = START
        for token in line[:n]:
            state = play(state, parse(token))
        black, white = state if n%2 == 0 else state[::-1]
        print(f"N {game['black']} · B {game['white']} · demi-coup {n}")
        print("  a b c d e f g h")
        for y in range(8):
            cells = []
            for x in range(8):
                bit = 1 << (x+8*y)
                cells.append("N" if black & bit else "B" if white & bit else ".")
            print(y+1, " ".join(cells))
        print(f"Noirs {black.bit_count()} · Blancs {white.bit_count()}")
        print("Coup suivant : " + line[n] if n < len(line) else "Partie terminée")


if __name__ == "__main__":
    main()
