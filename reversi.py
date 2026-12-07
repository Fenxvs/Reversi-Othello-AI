import sys
import time
import pygame

N, CELL, PANEL, M = 8, 70, 310, 30
AI_DELAY = 1000                         # ms the AI "thinks" before moving
HUMAN, AI = 1, -1                      # human = black, AI = white
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
LEVELS = {1: ("Easy", 1), 2: ("Medium", 3), 3: ("Hard", 5)}

# Positional weights: corners are great, squares next to corners are risky
W = [[100, -20, 10, 5, 5, 10, -20, 100],
     [-20, -50, -2, -2, -2, -2, -50, -20],
     [10, -2, -1, -1, -1, -1, -2, 10],
     [5, -2, -1, -1, -1, -1, -2, 5],
     [5, -2, -1, -1, -1, -1, -2, 5],
     [10, -2, -1, -1, -1, -1, -2, 10],
     [-20, -50, -2, -2, -2, -2, -50, -20],
     [100, -20, 10, 5, 5, 10, -20, 100]]
CORNERS = [(0, 0), (0, 7), (7, 0), (7, 7)]


# ---------------- Game logic ----------------
def new_board():
    b = [[0] * N for _ in range(N)]
    b[3][3], b[4][4] = -1, -1
    b[3][4], b[4][3] = 1, 1
    return b


def get_flips(b, r, c, p):
    """Pieces that would be flipped if player p plays at (r, c)."""
    if b[r][c] != 0:
        return []
    result = []
    for dr, dc in DIRS:
        line, x, y = [], r + dr, c + dc
        while 0 <= x < N and 0 <= y < N and b[x][y] == -p:
            line.append((x, y))
            x, y = x + dr, y + dc
        if line and 0 <= x < N and 0 <= y < N and b[x][y] == p:
            result += line
    return result


def get_moves(b, p):
    return [(r, c) for r in range(N) for c in range(N) if get_flips(b, r, c, p)]


def play(b, r, c, p):
    nb = [row[:] for row in b]
    for x, y in get_flips(b, r, c, p) + [(r, c)]:
        nb[x][y] = p
    return nb


def count(b, p):
    return sum(row.count(p) for row in b)


# ---------------- AI ----------------
def evaluate(b):
    """Heuristic from the AI's point of view: position + mobility + corners."""
    pos = sum(W[r][c] * b[r][c] * AI for r in range(N) for c in range(N))
    mob = len(get_moves(b, AI)) - len(get_moves(b, HUMAN))
    cor = sum(b[r][c] * AI for r, c in CORNERS)
    return pos + 5 * mob + 25 * cor


def search(b, depth, player, alpha, beta, use_ab, stats):
    """Depth-limited Minimax; Alpha-Beta pruning if use_ab is True."""
    stats["nodes"] += 1
    if depth == 0:
        return evaluate(b)
    moves = get_moves(b, player)
    if not moves:
        if not get_moves(b, -player):               # game over
            return 1000 * (count(b, AI) - count(b, HUMAN))
        return search(b, depth, -player, alpha, beta, use_ab, stats)  # pass
    maximizing = player == AI
    best = -float("inf") if maximizing else float("inf")
    for r, c in moves:
        v = search(play(b, r, c, player), depth - 1, -player, alpha, beta, use_ab, stats)
        if maximizing:
            best = max(best, v)
            alpha = max(alpha, best)
        else:
            best = min(best, v)
            beta = min(beta, best)
        if use_ab and beta <= alpha:
            stats["pruned"] += 1
            break
    return best


def best_move(b, depth, use_ab, stats):
    best_v, best_m = -float("inf"), None
    for r, c in get_moves(b, AI):
        v = search(play(b, r, c, AI), depth - 1, HUMAN, best_v, float("inf"), use_ab, stats)
        if v > best_v:
            best_v, best_m = v, (r, c)
    return best_m


# ---------------- GUI ----------------
BG, CARD, TEXT, DIM = (24, 28, 36), (36, 42, 54), (235, 238, 245), (150, 158, 175)
ACCENT, RED, YELLOW = (80, 200, 120), (235, 80, 80), (250, 210, 70)


def name(r, c):
    return "ABCDEFGH"[c] + str(r + 1)


def draw_disc(screen, cx, cy, color):
    pygame.draw.circle(screen, (0, 40, 20), (cx + 2, cy + 3), CELL // 2 - 7)       # shadow
    pygame.draw.circle(screen, color, (cx, cy), CELL // 2 - 7)
    shine = (90, 90, 90) if color == (25, 25, 25) else (215, 215, 215)
    pygame.draw.circle(screen, shine, (cx - 8, cy - 8), 6)                        # gloss


def draw(screen, fonts, b, turn, over, info):
    big, mid, small = fonts
    screen.fill(BG)

    # ---- board ----
    pygame.draw.rect(screen, (10, 60, 35), (M - 6, M - 6, N * CELL + 12, N * CELL + 12), border_radius=8)
    for i in range(N):
        screen.blit(small.render("ABCDEFGH"[i], True, DIM), (M + i * CELL + CELL // 2 - 4, 8))
        screen.blit(small.render(str(i + 1), True, DIM), (10, M + i * CELL + CELL // 2 - 6))
    for r in range(N):
        for c in range(N):
            x, y = M + c * CELL, M + r * CELL
            pygame.draw.rect(screen, (0, 140, 70) if (r + c) % 2 else (0, 128, 62), (x, y, CELL, CELL))
            pygame.draw.rect(screen, (0, 85, 40), (x, y, CELL, CELL), 1)
    for r in range(N):
        for c in range(N):
            if b[r][c]:
                cx, cy = M + c * CELL + CELL // 2, M + r * CELL + CELL // 2
                draw_disc(screen, cx, cy, (25, 25, 25) if b[r][c] == HUMAN else (245, 245, 245))
                if (r, c) in info["flips"]:
                    pygame.draw.circle(screen, YELLOW, (cx, cy), CELL // 2 - 14, 3)
    if info["last"]:                                       # last move marker
        r, c = info["last"]
        cx, cy = M + c * CELL + CELL // 2, M + r * CELL + CELL // 2
        pygame.draw.circle(screen, RED, (cx, cy), CELL // 2 - 4, 4)
    if turn == HUMAN and not over:                         # legal move hints
        for r, c in get_moves(b, HUMAN):
            pygame.draw.circle(screen, (150, 230, 170), (M + c * CELL + CELL // 2, M + r * CELL + CELL // 2), 7)

    if over:                                               # game over overlay
        h, a = count(b, HUMAN), count(b, AI)
        ov = pygame.Surface((N * CELL, N * CELL), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        screen.blit(ov, (M, M))
        res = "You win!" if h > a else "AI wins!" if a > h else "Draw!"
        for i, (t, f, col) in enumerate([("GAME OVER", big, TEXT), (res, big, ACCENT), (f"{h} - {a}", mid, TEXT),
                                         ("Press R to play again", small, DIM)]):
            s = f.render(t, True, col)
            screen.blit(s, (M + N * CELL // 2 - s.get_width() // 2, M + N * CELL // 2 - 70 + i * 42))

    # ---- side panel ----
    px, pw, y = 2 * M + N * CELL, PANEL - M, 14
    screen.blit(big.render("REVERSI AI", True, TEXT), (px, y))
    y += 40
    if over:
        status, col = "Game over", RED
    elif turn == HUMAN:
        status, col = "Your turn (Black)", ACCENT
    else:
        status, col = "AI is thinking" + "." * (1 + pygame.time.get_ticks() // 300 % 3), YELLOW
    screen.blit(mid.render(status, True, col), (px, y))
    y += 34

    for i, (label, p, color) in enumerate([("You", HUMAN, (25, 25, 25)), ("AI", AI, (245, 245, 245))]):
        x = px + i * (pw // 2 + 4)
        w = pw // 2 - 4
        pygame.draw.rect(screen, CARD, (x, y, w, 56), border_radius=10)
        if turn == p and not over:
            pygame.draw.rect(screen, ACCENT, (x, y, w, 56), 2, border_radius=10)
        pygame.draw.circle(screen, color, (x + 24, y + 28), 14)
        pygame.draw.circle(screen, DIM, (x + 24, y + 28), 14, 1)
        screen.blit(small.render(label, True, DIM), (x + 46, y + 8))
        screen.blit(big.render(str(count(b, p)), True, TEXT), (x + 46, y + 24))
    y += 68

    def card(title, rows, y):
        h = 30 + 22 * len(rows)
        pygame.draw.rect(screen, CARD, (px, y, pw, h), border_radius=10)
        screen.blit(small.render(title.upper(), True, ACCENT), (px + 12, y + 8))
        for i, (k, v) in enumerate(rows):
            screen.blit(small.render(k, True, DIM), (px + 12, y + 30 + i * 22))
            s = small.render(str(v), True, TEXT)
            screen.blit(s, (px + pw - 12 - s.get_width(), y + 30 + i * 22))
        return y + h + 8

    s = info["stats"]
    y = card("Settings", [("Difficulty", info["level"]), ("Search depth", info["depth"]),
                          ("Algorithm", "Alpha-Beta" if info["ab"] else "Minimax")], y)
    y = card("AI statistics (last move)", [("Nodes expanded", s["nodes"]), ("Branches pruned", s["pruned"]),
                                           ("Time", f"{s['time']:.3f}s"), ("Total nodes", info["total_nodes"]),
                                           ("Avg time / move", f"{info['total_time'] / max(1, info['ai_moves']):.3f}s")], y)
    y = card("Move log", [("", "")] * 0 + [(t, "") for t in info["log"][-5:]] or [("No moves yet", "")], y)
    for t in ["Keys: 1/2/3 level  UP/DOWN depth", "A algorithm  R restart", "Red ring = last move, yellow = flipped"]:
        screen.blit(small.render(t, True, DIM), (px, y))
        y += 18
    pygame.display.flip()


def main():
    pygame.init()
    screen = pygame.display.set_mode((2 * M + N * CELL + PANEL, 2 * M + N * CELL))
    pygame.display.set_caption("Reversi AI")
    fonts = (pygame.font.SysFont("arial", 30, bold=True), pygame.font.SysFont("arial", 22, bold=True),
             pygame.font.SysFont("arial", 16))
    clock = pygame.time.Clock()

    def fresh():
        return {"stats": {"nodes": 0, "pruned": 0, "time": 0.0}, "total_nodes": 0, "total_time": 0.0,
                "ai_moves": 0, "log": [], "last": None, "flips": []}

    board, turn, over, info = new_board(), HUMAN, False, fresh()
    level, depth, use_ab, ai_timer = 2, LEVELS[2][1], True, None

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    level = e.key - pygame.K_0
                    depth = LEVELS[level][1]
                elif e.key == pygame.K_UP:
                    depth = min(6, depth + 1)
                elif e.key == pygame.K_DOWN:
                    depth = max(1, depth - 1)
                elif e.key == pygame.K_a:
                    use_ab = not use_ab
                elif e.key == pygame.K_r:
                    board, turn, over, info, ai_timer = new_board(), HUMAN, False, fresh(), None
            if e.type == pygame.MOUSEBUTTONDOWN and turn == HUMAN and not over:
                c, r = (e.pos[0] - M) // CELL, (e.pos[1] - M) // CELL
                if 0 <= r < N and 0 <= c < N and get_flips(board, r, c, HUMAN):
                    fl = get_flips(board, r, c, HUMAN)
                    board, turn = play(board, r, c, HUMAN), AI
                    info["last"], info["flips"] = (r, c), fl
                    info["log"].append(f"You: {name(r, c)}  (flipped {len(fl)})")

        if not over and not get_moves(board, turn):        # pass or game end
            if not get_moves(board, -turn):
                over = True
            else:
                info["log"].append(("You" if turn == HUMAN else "AI") + ": no moves, pass")
                turn, ai_timer = -turn, None

        info.update(level=LEVELS[level][0], depth=depth, ab=use_ab)
        draw(screen, fonts, board, turn, over, info)

        if turn == AI and not over:                        # AI moves after a short delay
            if ai_timer is None:
                ai_timer = pygame.time.get_ticks()
            elif pygame.time.get_ticks() - ai_timer >= AI_DELAY:
                stats = {"nodes": 0, "pruned": 0}
                t0 = time.time()
                r, c = best_move(board, depth, use_ab, stats)
                stats["time"] = time.time() - t0
                fl = get_flips(board, r, c, AI)
                board, turn, ai_timer = play(board, r, c, AI), HUMAN, None
                info["stats"], info["last"], info["flips"] = stats, (r, c), fl
                info["total_nodes"] += stats["nodes"]
                info["total_time"] += stats["time"]
                info["ai_moves"] += 1
                info["log"].append(f"AI: {name(r, c)}  (flipped {len(fl)})")
        clock.tick(30)


if __name__ == "__main__":
    main()
