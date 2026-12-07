# Reversi (Othello) AI

A Reversi game where you play against an AI agent. The AI looks ahead with **depth-limited Minimax** and **Alpha-Beta Pruning**, and evaluates positions using **piece positions, mobility and corner control**. Built with Python and Pygame as the AI course Final Lab Project.

![Reversi AI screenshot](screenshot.png)

## Features

- Interactive 8×8 board with legal-move hints
- Legal move validation and automatic piece flipping (including passes and game end)
- Human (black) vs AI (white)
- Minimax and Alpha-Beta Pruning, switchable at any time
- Heuristic evaluation: positional weights, mobility, corner control
- Selectable difficulty and search depth
- Visible AI move: short "thinking" delay, red ring on the last move, yellow rings on flipped pieces, and a move log
- Final score and live performance statistics (nodes expanded, branches pruned, time per move)

## Requirements

- Python 3.8+
- Pygame

```bash
pip install pygame
```

## Run

```bash
python reversi.py
```

## Controls

| Input | Action |
|---|---|
| Mouse click | Play a move (green dots show legal squares) |
| `1` / `2` / `3` | Easy / Medium / Hard (depth 1 / 3 / 5) |
| `UP` / `DOWN` | Change search depth (1 to 6) |
| `A` | Toggle Alpha-Beta Pruning / plain Minimax |
| `R` | Restart the game |

## How the AI works

1. **Search:** `search()` explores the game tree to the chosen depth. The AI maximizes the score and the human minimizes it.
2. **Pruning:** with Alpha-Beta on, branches that cannot change the result are skipped. It returns the same move as plain Minimax while expanding far fewer nodes (for example, 502 vs 1,712 nodes at depth 5 from the opening position).
3. **Heuristic:** `evaluate()` scores a position as `positional weights + 5 × mobility + 25 × corner control`, from the AI's point of view.
4. **Difficulty:** higher difficulty simply means a deeper search.

## Project structure

```
reversi.py      # game logic, AI and Pygame interface (single file)
screenshot.png  # screenshot used in this README
README.md
```

Inside `reversi.py`:

- **Game logic:** `new_board`, `get_flips`, `get_moves`, `play`, `count`
- **AI:** `evaluate`, `search`, `best_move`
- **GUI:** `draw_disc`, `draw`, `main`

## Algorithms and tools

Minimax, Alpha-Beta Pruning, heuristic evaluation. Python, Pygame.
