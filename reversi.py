import sys
import time
import pygame


N = 8
HUMAN, AI = 1, -1
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def new_board():
    b = [[0] * N for _ in range(N)]
    b[3][3], b[4][4] = -1, -1
    b[3][4], b[4][3] = 1, 1
    return b


def get_flips(b, r, c, p):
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


def is_terminal(b):
    return not get_moves(b, HUMAN) and not get_moves(b, AI)


def move_name(r, c):
    return "ABCDEFGH"[c] + str(r + 1)


def resolve_turn(board, turn):
    if not get_moves(board, turn):
        if not get_moves(board, -turn):
            return turn, True, False
        return -turn, False, True
    return turn, False, False


LEVELS = {1: ("Easy", 1), 2: ("Medium", 3), 3: ("Hard", 5)}
MAX_DEPTH, MIN_DEPTH = 6, 1


def terminal_score(b):
    return 1000 * (count(b, AI) - count(b, HUMAN))


def minimax(b, depth, player, stats):
    stats["nodes"] += 1
    if depth == 0:
        return evaluate(b)
    moves = get_moves(b, player)
    if not moves:
        if is_terminal(b):
            return terminal_score(b)
        return minimax(b, depth, -player, stats)
    maximizing = player == AI
    best = -float("inf") if maximizing else float("inf")
    for r, c in moves:
        v = minimax(play(b, r, c, player), depth - 1, -player, stats)
        best = max(best, v) if maximizing else min(best, v)
    return best


def best_move(b, depth, use_ab, stats):
    best_v, best_m = -float("inf"), None
    for r, c in get_moves(b, AI):
        child = play(b, r, c, AI)
        if use_ab:
            v = alphabeta(child, depth - 1, HUMAN, best_v, float("inf"), stats)
        else:
            v = minimax(child, depth - 1, HUMAN, stats)
        if v > best_v:
            best_v, best_m = v, (r, c)
    return best_m


def alphabeta(b, depth, player, alpha, beta, stats):
    stats["nodes"] += 1
    if depth == 0:
        return evaluate(b)
    moves = get_moves(b, player)
    if not moves:
        if is_terminal(b):
            return terminal_score(b)
        return alphabeta(b, depth, -player, alpha, beta, stats)
    maximizing = player == AI
    best = -float("inf") if maximizing else float("inf")
    for r, c in moves:
        v = alphabeta(play(b, r, c, player), depth - 1, -player, alpha, beta, stats)
        if maximizing:
            best = max(best, v)
            alpha = max(alpha, best)
        else:
            best = min(best, v)
            beta = min(beta, best)
        if beta <= alpha:
            stats["pruned"] += 1
            break
    return best


def move_name(r, c):
    return "ABCDEFGH"[c] + str(r + 1)


W = [[100, -20, 10, 5, 5, 10, -20, 100],
     [-20, -50, -2, -2, -2, -2, -50, -20],
     [10, -2, -1, -1, -1, -1, -2, 10],
     [5, -2, -1, -1, -1, -1, -2, 5],
     [5, -2, -1, -1, -1, -1, -2, 5],
     [10, -2, -1, -1, -1, -1, -2, 10],
     [-20, -50, -2, -2, -2, -2, -50, -20],
     [100, -20, 10, 5, 5, 10, -20, 100]]
CORNERS = [(0, 0), (0, 7), (7, 0), (7, 7)]


def evaluate(b):
    pos = sum(W[r][c] * b[r][c] * AI for r in range(N) for c in range(N))
    mob = len(get_moves(b, AI)) - len(get_moves(b, HUMAN))
    cor = sum(b[r][c] * AI for r, c in CORNERS)
    return pos + 5 * mob + 25 * cor


def new_stats():
    return {"nodes": 0, "pruned": 0, "time": 0.0}


def new_totals():
    return {"total_nodes": 0, "total_time": 0.0, "ai_moves": 0}


def timed_best_move(board, depth, use_ab):
    stats = new_stats()
    t0 = time.time()
    move = best_move(board, depth, use_ab, stats)
    stats["time"] = time.time() - t0
    return move, stats


def record_stats(totals, stats):
    totals["total_nodes"] += stats["nodes"]
    totals["total_time"] += stats["time"]
    totals["ai_moves"] += 1
