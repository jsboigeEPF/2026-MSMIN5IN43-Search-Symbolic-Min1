"""Deux bitboards dans l'ordre (joueur au trait, adversaire). A1 est le bit 0."""
from collections.abc import Iterator

State = tuple[int, int]
FULL = (1 << 64) - 1
INNER = 0x7E7E7E7E7E7E7E7E
PASS = -1
CORNERS = (1 << 0) | (1 << 7) | (1 << 56) | (1 << 63)
START = ((1 << 28) | (1 << 35), (1 << 27) | (1 << 36))


def squares(mask: int) -> Iterator[int]:
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def name(move: int) -> str:
    if move == PASS:
        return "--"
    if not 0 <= move < 64:
        raise ValueError("Case hors plateau")
    return "abcdefgh"[move % 8] + str(1 + move // 8)


def parse(token: str) -> int:
    token = token.strip().lower()
    if token == "--":
        return PASS
    if len(token) != 2 or token[0] not in "abcdefgh" or token[1] not in "12345678":
        raise ValueError(f"Case inconnue : {token!r}")
    return ord(token[0]) - ord("a") + 8 * (int(token[1]) - 1)


def legal(p: int, o: int) -> int:
    """Propagation parallèle dans les huit directions, sans repli de bord."""
    targets = 0
    inner = o & INNER
    for step, opponents in ((1, inner), (7, inner), (8, o), (9, inner)):
        left = opponents & (p << step)
        right = opponents & (p >> step)
        left |= opponents & (left << step)
        right |= opponents & (right >> step)
        pair_l = opponents & (opponents << step)
        pair_r = opponents & (opponents >> step)
        double = 2 * step
        left |= pair_l & (left << double)
        right |= pair_r & (right >> double)
        left |= pair_l & (left << double)
        right |= pair_r & (right >> double)
        targets |= (left << step) | (right >> step)
    return targets & (FULL ^ (p | o))


def _rays(square: int):
    for dx, dy in ((1,0), (-1,0), (0,1), (0,-1), (1,1), (-1,-1), (1,-1), (-1,1)):
        x, y = square % 8 + dx, square // 8 + dy
        ray = []
        while 0 <= x < 8 and 0 <= y < 8:
            ray.append(1 << (x + 8*y))
            x, y = x + dx, y + dy
        if len(ray) >= 2:
            yield tuple(ray)


RAYS = tuple(tuple(_rays(i)) for i in range(64))


def flips(p: int, o: int, move: int) -> int:
    captured = 0
    for ray in RAYS[move]:
        if not ray[0] & o:
            continue
        run = ray[0]
        for bit in ray[1:]:
            if bit & o:
                run |= bit
            else:
                if bit & p:
                    captured |= run
                break
    return captured


def place(p: int, o: int, move: int) -> State:
    """Chemin interne rapide pour une pose déjà validée."""
    turned = flips(p, o, move)
    return o ^ turned, p | turned | (1 << move)


def actions(state: State) -> list[int]:
    p, o = state
    moves = legal(p, o)
    if moves:
        return list(squares(moves))
    return [PASS] if legal(o, p) else []


def play(state: State, move: int) -> State:
    """Point d'entrée contrôlé, y compris pour la relecture des journaux."""
    p, o = state
    if move == PASS:
        if legal(p, o) or not legal(o, p):
            raise ValueError("Passe interdite")
        return o, p
    if not 0 <= move < 64 or not (legal(p, o) & (1 << move)):
        raise ValueError(f"Coup illégal : {move}")
    return place(p, o, move)


def margin(state: State) -> int:
    return state[0].bit_count() - state[1].bit_count()


def sign(value: int) -> int:
    return (value > 0) - (value < 0)
