import sys
import time
import pygame


# =====================================================================
# ##################  PERSON 1: BOARD & RULES ENGINE  #################
# STORY    : "These are the rules of Reversi, and nothing else."
# EXPLAIN  : new_board, get_flips (the core rule), get_moves, play, count,
#            is_terminal (game over), move_name, resolve_turn (pass / game end)
# CALLS    : nobody - it is the foundation
# CALLED BY: everyone else
# =====================================================================

N = 8                                   # board size (8x8)
HUMAN, AI = 1, -1                       # piece values: human = black = +1, AI = white = -1
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
# the 8 directions (row delta, col delta) a line of flips can run


def new_board():
    b = [[0] * N for _ in range(N)]     # 8 rows, each a fresh list (avoids the shared-row bug)
    b[3][3], b[4][4] = -1, -1           # AI's two starting discs (one diagonal)
    b[3][4], b[4][3] = 1, 1             # human's two starting discs (other diagonal)
    return b


def get_flips(b, r, c, p):
    """Pieces that would be flipped if player p plays at (r, c)."""
    if b[r][c] != 0:                    # cannot play on an occupied square
        return []
    result = []                         # all flips, across all directions
    for dr, dc in DIRS:                 # try each of the 8 directions
        line, x, y = [], r + dr, c + dc # `line` collects candidates; start one step away
        while 0 <= x < N and 0 <= y < N and b[x][y] == -p:
            line.append((x, y))         # opponent disc: remember it as a possible flip
            x, y = x + dr, y + dc       # step further in the same direction
        if line and 0 <= x < N and 0 <= y < N and b[x][y] == p:
            result += line              # run ended on our own disc: sandwiched, so it flips
    return result                       # empty list = illegal move


def get_moves(b, p):
    # test all 64 squares; keep those where get_flips is non-empty (truthy)
    return [(r, c) for r in range(N) for c in range(N) if get_flips(b, r, c, p)]


def play(b, r, c, p):
    nb = [row[:] for row in b]          # copy each row: original board untouched (copy-make)
    for x, y in get_flips(b, r, c, p) + [(r, c)]:
        nb[x][y] = p                    # set flipped discs AND the new square to player p
    return nb                           # new board returned; no undo needed


def count(b, p):
    return sum(row.count(p) for row in b)   # number of discs of colour p


def is_terminal(b):
    """Game over: neither player has a legal move. (Called by minimax and alphabeta.)"""
    return not get_moves(b, HUMAN) and not get_moves(b, AI)


def move_name(r, c):
    return "ABCDEFGH"[c] + str(r + 1)   # (row, col) -> chess-style label such as "D3" for the move log


def resolve_turn(board, turn):
    """Pass / game-end detection (was inline in main()).
    Returns (turn, over, passed): `passed` is True when `turn` had no move but the opponent does."""
    if not get_moves(board, turn):              # current player has no legal move
        if not get_moves(board, -turn):         # and neither does the opponent
            return turn, True, False            # -> game over
        return -turn, False, True               # pass: give the turn to the opponent
    return turn, False, False                   # normal case: nothing changes


# =====================================================================
# ################  PERSON 2: MINIMAX SEARCH & ROOT  ##################
# STORY    : "The AI looks ahead by trying every move, assuming the human
#             replies as well as possible. That is Minimax."
# EXPLAIN  : minimax, terminal_score, best_move (root), LEVELS, depth limits
# CALLS    : Person 1 (get_moves, play, is_terminal, count), Person 3 (evaluate, alphabeta)
# CALLED BY: Person 4 (timed_best_move)
# =====================================================================

LEVELS = {1: ("Easy", 1), 2: ("Medium", 3), 3: ("Hard", 5)}   # level -> (label, depth in plies)
MAX_DEPTH, MIN_DEPTH = 6, 1                                   # depth limits for the UP/DOWN keys


def terminal_score(b):
    """Exact score when neither side can move (shared by minimax and alphabeta)."""
    return 1000 * (count(b, AI) - count(b, HUMAN))   # scaled to dominate heuristic scores


def minimax(b, depth, player, stats):
    """Plain depth-limited Minimax: AI maximizes, human minimizes, nothing is pruned."""
    stats["nodes"] += 1                 # (PERSON 4 reads this counter for benchmarking)
    if depth == 0:
        return evaluate(b)              # depth limit: heuristic score (PERSON 3's evaluate)
    moves = get_moves(b, player)        # PERSON 1: legal moves for the side to move
    if not moves:                       # side to move has none
        if is_terminal(b):              # PERSON 1's game-over rule
            return terminal_score(b)
        return minimax(b, depth, -player, stats)   # pass: same board, other player, depth NOT reduced
    maximizing = player == AI
    best = -float("inf") if maximizing else float("inf")
    for r, c in moves:
        v = minimax(play(b, r, c, player), depth - 1, -player, stats)   # one ply deeper
        best = max(best, v) if maximizing else min(best, v)             # keep best child value
    return best                         # value of this node


def best_move(b, depth, use_ab, stats):
    """Root loop: try each AI move, score it with the chosen algorithm, keep the best."""
    best_v, best_m = -float("inf"), None             # best value and move so far
    for r, c in get_moves(b, AI):                    # AI's legal moves at the root
        child = play(b, r, c, AI)
        if use_ab:
            # PERSON 3's alphabeta; best_v is passed as alpha so later root moves
            # are pruned against the best score found so far
            v = alphabeta(child, depth - 1, HUMAN, best_v, float("inf"), stats)
        else:
            v = minimax(child, depth - 1, HUMAN, stats)
        if v > best_v:                               # strictly better: replace (ties keep earlier move)
            best_v, best_m = v, (r, c)
    return best_m                                    # the chosen move


# =====================================================================
# ##########  PERSON 3: ALPHA-BETA PRUNING & EVALUATION  ##############
# STORY    : "Same search as Minimax, but it stops exploring branches that
#             cannot change the answer (alphabeta). evaluate() is how we
#             score a position when we stop looking ahead."
# EXPLAIN  : alphabeta (= minimax + 3 pruning ideas, marked NEW), W, CORNERS, evaluate
# CALLS    : Person 1 (get_moves, play, is_terminal), Person 2 (terminal_score)
# CALLED BY: Person 2 (best_move, minimax)
# =====================================================================

def alphabeta(b, depth, player, alpha, beta, stats):
    """Same result as minimax(), but skips branches that cannot change the answer."""
    stats["nodes"] += 1                 # (PERSON 4 reads this counter for benchmarking)
    if depth == 0:
        return evaluate(b)              # depth limit: heuristic score
    moves = get_moves(b, player)
    if not moves:                       # side to move has none
        if is_terminal(b):              # PERSON 1's game-over rule
            return terminal_score(b)    # PERSON 2's exact end-of-game score
        return alphabeta(b, depth, -player, alpha, beta, stats)    # pass: depth NOT reduced
    maximizing = player == AI
    best = -float("inf") if maximizing else float("inf")
    for r, c in moves:
        v = alphabeta(play(b, r, c, player), depth - 1, -player, alpha, beta, stats)
        if maximizing:
            best = max(best, v)         # keep the highest child value
            alpha = max(alpha, best)    # NEW 1: alpha = best score the maximizer can already guarantee
        else:
            best = min(best, v)         # keep the lowest child value
            beta = min(beta, best)      # NEW 2: beta = best score the minimizer can already guarantee
        if beta <= alpha:               # NEW 3: the other side would never allow this branch
            stats["pruned"] += 1        # (PERSON 4 reads this counter for benchmarking)
            break                       # skip remaining sibling moves
    return best

def move_name(r, c):
    return "ABCDEFGH"[c] + str(r + 1)
# Positional weights: corners are great, squares next to corners are risky
#   corners +100 (can never be flipped)
#   C-squares -20 (edge squares next to a corner, often give the corner away)
#   X-squares -50 (diagonal to a corner, the most dangerous)
#   edges +10/+5 (mildly good), centre -1/-2 (slightly discouraged)
W = [[100, -20, 10, 5, 5, 10, -20, 100],
     [-20, -50, -2, -2, -2, -2, -50, -20],
     [10, -2, -1, -1, -1, -1, -2, 10],
     [5, -2, -1, -1, -1, -1, -2, 5],
     [5, -2, -1, -1, -1, -1, -2, 5],
     [10, -2, -1, -1, -1, -1, -2, 10],
     [-20, -50, -2, -2, -2, -2, -50, -20],
     [100, -20, 10, 5, 5, 10, -20, 100]]
CORNERS = [(0, 0), (0, 7), (7, 0), (7, 7)]      # the four corners, used for the corner-count term


def evaluate(b):
    """Heuristic from the AI's point of view: position + mobility + corners."""
    # positional: weight x piece (+1/-1/0) x AI(-1) -> AI discs positive, human discs negative
    pos = sum(W[r][c] * b[r][c] * AI for r in range(N) for c in range(N))
    # mobility: AI's move count minus the human's (more options is better)
    mob = len(get_moves(b, AI)) - len(get_moves(b, HUMAN))
    # corner ownership: +1 per AI corner, -1 per human corner
    cor = sum(b[r][c] * AI for r, c in CORNERS)
    # weighted sum: positional + 5 per mobility point + 25 per corner
    return pos + 5 * mob + 25 * cor


# =====================================================================
# #######  PERSON 4: BENCHMARKING & INSTRUMENTATION (no GUI)  #########
# STORY    : "How do we prove Alpha-Beta is faster? We count and time it."
# EXPLAIN  : new_stats, new_totals, timed_best_move, record_stats
# CALLS    : Person 2 (best_move)
# CALLED BY: GUI
# =====================================================================

def new_stats():
    return {"nodes": 0, "pruned": 0, "time": 0.0}    # per-move counters filled by search()


def new_totals():
    return {"total_nodes": 0, "total_time": 0.0, "ai_moves": 0}   # cumulative counters across the game


def timed_best_move(board, depth, use_ab):
    """Run PERSON 2's best_move() and measure it. Returns (move, stats)."""
    stats = new_stats()
    t0 = time.time()                                 # start timing
    move = best_move(board, depth, use_ab, stats)    # search fills stats["nodes"] and stats["pruned"]
    stats["time"] = time.time() - t0                 # elapsed seconds
    return move, stats


def record_stats(totals, stats):
    totals["total_nodes"] += stats["nodes"]          # cumulative nodes
    totals["total_time"] += stats["time"]            # cumulative time
    totals["ai_moves"] += 1                          # number of AI moves made

