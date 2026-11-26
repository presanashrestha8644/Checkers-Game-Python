import copy
import threading
from tkinter import *
from tkinter import messagebox
from abc import ABC, abstractmethod

ROWS, COLS = 8, 8
SQUARE_SIZE = 60
RED = "red"
BLACK = "black"
WHITE = "white"


class Game(ABC):

    @abstractmethod
    def reset_game(self):
        pass

    @abstractmethod
    def draw_board(self):
        pass

    @abstractmethod
    def check_winner(self):
        pass


class Player:

    def __init__(self, color):
        self.__color = color

    @property
    def color(self):
        return self.__color

    @abstractmethod
    def make_move(self, board, start, end, game):
        pass


class HumanPlayer(Player):
    def make_move(self, board, start, end, game):
        moves = game.get_valid_moves(board, start[0], start[1])
        if end in moves:
            return game.make_move(board, start, end, moves[end])
        return board

class AIPlayer(Player):
    def make_move(self, board, start, end, game):
        _, best_board = game.minimax(
            board,
            5,
            float('-inf'),
            float('inf'),
            True
        )
        return best_board if best_board else board

class CheckersGame(Game):
    def __init__(self, root):
        self.root = root
        self.root.title("Checkers vs AI (Minimax + Alpha-Beta)")
        self.human = HumanPlayer(RED)
        self.ai = AIPlayer(BLACK)
        self.canvas = Canvas(
            root,
            width=COLS * SQUARE_SIZE,
            height=ROWS * SQUARE_SIZE
        )
        self.canvas.pack()

        self.status_label = Label(
            root,
            text="Your Turn (Red)",
            font=("Arial", 14)
        )
        self.status_label.pack(pady=5)

        self.reset_game()
        self.canvas.bind("<Button-1>", self.on_click)

    def reset_game(self):
        self.board = [
            ['', 'B', '', 'B', '', 'B', '', 'B'],
            ['B', '', 'B', '', 'B', '', 'B', ''],
            ['', 'B', '', 'B', '', 'B', '', 'B'],
            ['', '', '', '', '', '', '', ''],
            ['', '', '', '', '', '', '', ''],
            ['R', '', 'R', '', 'R', '', 'R', ''],
            ['', 'R', '', 'R', '', 'R', '', 'R'],
            ['R', '', 'R', '', 'R', '', 'R', '']
        ]

        self.turn = RED
        self.selected_piece = None
        self.valid_moves = {}
        self.is_ai_thinking = False
        self.draw_board()

    def draw_board(self):
        self.canvas.delete("all")

        for r in range(ROWS):
            for c in range(COLS):
                x1, y1 = c * SQUARE_SIZE, r * SQUARE_SIZE
                x2, y2 = x1 + SQUARE_SIZE, y1 + SQUARE_SIZE

                color = "#DDB88C" if (r + c) % 2 == 0 else "#A66D4F"

                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=color
                )

                if self.selected_piece == (r, c):
                    self.canvas.create_rectangle(
                        x1, y1, x2, y2,
                        outline="yellow",
                        width=3
                    )

                elif (r, c) in self.valid_moves:
                    self.canvas.create_oval(
                        x1 + 20, y1 + 20,
                        x2 - 20, y2 - 20,
                        fill="yellow"
                    )

                piece = self.board[r][c]

                if piece:
                    p_color = RED if 'R' in piece else BLACK

                    self.canvas.create_oval(
                        x1 + 5, y1 + 5,
                        x2 - 5, y2 - 5,
                        fill=p_color,
                        outline="white"
                    )

                    if 'K' in piece:
                        self.canvas.create_text(
                            x1 + 30, y1 + 30,
                            text="★",
                            fill="gold",
                            font=("Arial", 20)
                        )

    def on_click(self, event):
        if self.turn != RED or self.is_ai_thinking:
            return

        r, c = event.y // SQUARE_SIZE, event.x // SQUARE_SIZE

        if (r, c) in self.valid_moves:
            self.board = self.human.make_move(
                self.board,
                self.selected_piece,
                (r, c),
                self
            )

            self.selected_piece = None
            self.valid_moves = {}
            self.draw_board()

            if self.check_winner():
                return

            self.turn = BLACK
            self.is_ai_thinking = True
            self.status_label.config(text="AI is thinking...")

            threading.Thread(
                target=self.run_ai_thread,
                daemon=True
            ).start()

        elif self.board[r][c] and 'R' in self.board[r][c]:
            self.selected_piece = (r, c)
            self.valid_moves = self.get_valid_moves(
                self.board, r, c
            )
            self.draw_board()

    def get_valid_moves(self, board, r, c):
        moves = {}
        piece = board[r][c]
        if not piece:
            return moves
        dirs = []

        if 'R' in piece or 'K' in piece:
            dirs.extend([(-1, -1), (-1, 1)])

        if 'B' in piece or 'K' in piece:
            dirs.extend([(1, -1), (1, 1)])

        for dr, dc in dirs:
            nr, nc = r + dr, c + dc

            if 0 <= nr < ROWS and 0 <= nc < COLS and board[nr][nc] == '':
                moves[(nr, nc)] = None

            elif 0 <= nr < ROWS and 0 <= nc < COLS:
                enemy = 'B' if 'R' in piece else 'R'

                if enemy in board[nr][nc]:
                    jr, jc = nr + dr, nc + dc

                    if (
                        0 <= jr < ROWS
                        and 0 <= jc < COLS
                        and board[jr][jc] == ''
                    ):
                        moves[(jr, jc)] = (nr, nc)
        return moves

    def make_move(self, board, start, end, captured):
        new_board = copy.deepcopy(board)
        sr, sc = start
        er, ec = end
        piece = new_board[sr][sc]

        new_board[er][ec] = piece
        new_board[sr][sc] = ''

        if captured:
            cr, cc = captured
            new_board[cr][cc] = ''

        if er == 0 and piece == 'R':
            new_board[er][ec] = 'RK'

        elif er == ROWS - 1 and piece == 'B':
            new_board[er][ec] = 'BK'

        return new_board

    def get_all_moves(self, board, player_color):
        all_moves = []
        target = 'B' if player_color == BLACK else 'R'

        for r in range(ROWS):
            for c in range(COLS):
                if target in board[r][c]:
                    valid = self.get_valid_moves(board, r, c)

                    for end, captured in valid.items():
                        new_b = self.make_move(
                            board,
                            (r, c),
                            end,
                            captured
                        )
                        all_moves.append(new_b)

        return all_moves

    def evaluate(self, board):
        score = 0

        for r in range(ROWS):
            for c in range(COLS):
                p = board[r][c]

                if p == 'B':
                    score += 10
                elif p == 'BK':
                    score += 15
                elif p == 'R':
                    score -= 10
                elif p == 'RK':
                    score -= 15

        return score

    def minimax(self, board, depth, alpha, beta, max_player):
        if depth == 0 or self.is_terminal(board):
            return self.evaluate(board), board

        if max_player:
            max_eval = float('-inf')
            best_move = None
            for move in self.get_all_moves(board, BLACK):
                evaluation, _ = self.minimax(
                    move, depth - 1, alpha, beta, False
                )
                if evaluation > max_eval:
                    max_eval = evaluation
                    best_move = move
                alpha = max(alpha, evaluation)
                if beta <= alpha:
                    break
            return max_eval, best_move

        else:
            min_eval = float('inf')
            best_move = None

            for move in self.get_all_moves(board, RED):
                evaluation, _ = self.minimax(
                    move, depth - 1, alpha, beta, True
                )

                if evaluation < min_eval:
                    min_eval = evaluation
                    best_move = move

                beta = min(beta, evaluation)

                if beta <= alpha:
                    break

            return min_eval, best_move

    def run_ai_thread(self):
        best_board = self.ai.make_move(
            self.board, None, None, self
        )

        self.root.after(
            0,
            lambda: self.finish_ai_turn(best_board)
        )

    def finish_ai_turn(self, best_board):
        if best_board:
            self.board = best_board

        self.turn = RED
        self.is_ai_thinking = False
        self.status_label.config(text="Your Turn (Red)")
        self.draw_board()
        self.check_winner()

    def is_terminal(self, board):
        red_moves = self.get_all_moves(board, RED)
        black_moves = self.get_all_moves(board, BLACK)

        return len(red_moves) == 0 or len(black_moves) == 0

    def check_winner(self):
        if self.is_terminal(self.board):
            winner = "AI (Black)" if self.turn == RED else "You (Red)"

            messagebox.showinfo(
                "Game Over",
                f"{winner} Wins!"
            )

            self.reset_game()
            return True

        return False


if __name__ == "__main__":
    root = Tk()
    game = CheckersGame(root)
    root.mainloop()