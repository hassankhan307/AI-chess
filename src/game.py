import pygame

import chess
import chess.engine

from const import *
from board import Board
from dragger import Dragger
from config import Config
from square import Square
from move import Move   

class Game:

    def __init__(self):
        self.next_player = 'white'
        self.hovered_sqr = None
        self.board = Board()
        self.dragger = Dragger()
        self.config = Config()

        self.engine = chess.engine.SimpleEngine.popen_uci(
            r"engine\stockfish\stockfish.exe"
        )
        self.ai_thinking = False
        self.game_over_message = None

    def _chess_position_from_internal(self):
        board = chess.Board()
        board.clear()
        name_map = {
            "pawn": "p",
            "knight": "n",
            "bishop": "b",
            "rook": "r",
            "queen": "q",
            "king": "k",
        }
        for row in range(8):
            for col in range(8):
                piece = self.board.squares[row][col].piece
                if not piece:
                    continue
                symbol = name_map.get(piece.name)
                if symbol is None:
                    continue
                if piece.color == 'white':
                    symbol = symbol.upper()
                pc_rank = 7 - row
                sq = chess.square(col, pc_rank)
                board.set_piece_at(sq, chess.Piece.from_symbol(symbol))

        board.turn = (
            chess.WHITE if self.next_player == 'white' else chess.BLACK
        )
        board.ep_square = None
        board.halfmove_clock = 0
        board.castling_rights = board.clean_castling_rights()
        if board.is_valid():
            return board
        board.castling_rights = 0
        if board.is_valid():
            return board
        return None

    def refresh_end_state(self):
        self.game_over_message = None
        b = self._chess_position_from_internal()
        if b is not None and b.is_valid():
            if b.is_checkmate():
                winner = 'White' if b.turn == chess.BLACK else 'Black'
                self.game_over_message = f'Checkmate - {winner} wins'
                return
            if b.is_stalemate():
                self.game_over_message = 'Stalemate - draw'
                return
            if b.is_insufficient_material():
                self.game_over_message = 'Draw - insufficient material'
                return

        if not self.board.side_has_legal_moves(self.next_player):
            if self.board.is_king_in_check(self.next_player):
                winner = (
                    'White' if self.next_player == 'black' else 'Black'
                )
                self.game_over_message = f'Checkmate - {winner} wins'
            else:
                self.game_over_message = 'Stalemate - draw'

    def show_game_over(self, surface):
        if not self.game_over_message:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(210)
        overlay.fill((22, 22, 32))
        surface.blit(overlay, (0, 0))
        title_font = pygame.font.SysFont('monospace', 40, bold=True)
        body_font = pygame.font.SysFont('monospace', 22)
        if self.game_over_message.startswith('Checkmate'):
            title = title_font.render('Checkmate', True, (255, 220, 220))
        else:
            title = title_font.render('Game over', True, (220, 230, 255))
        body = body_font.render(self.game_over_message, True, (255, 255, 255))
        surface.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 36)))
        surface.blit(body, body.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 24)))

    def redraw_all(self, surface):
        self.show_bg(surface)
        self.show_last_move(surface)
        self.show_moves(surface)
        self.show_pieces(surface)
        self.show_hover(surface)

    # blit methods

    def show_bg(self, surface):
        theme = self.config.theme
        
        for row in range(ROWS):
            for col in range(COLS):
                # color
                color = theme.bg.light if (row + col) % 2 == 0 else theme.bg.dark
                # rect
                rect = (col * SQSIZE, row * SQSIZE, SQSIZE, SQSIZE)
                # blit
                pygame.draw.rect(surface, color, rect)

                # row coordinates
                if col == 0:
                    # color
                    color = theme.bg.dark if row % 2 == 0 else theme.bg.light
                    # label
                    lbl = self.config.font.render(str(ROWS-row), 1, color)
                    lbl_pos = (5, 5 + row * SQSIZE)
                    # blit
                    surface.blit(lbl, lbl_pos)

                # col coordinates
                if row == 7:
                    # color
                    color = theme.bg.dark if (row + col) % 2 == 0 else theme.bg.light
                    # label
                    lbl = self.config.font.render(Square.get_alphacol(col), 1, color)
                    lbl_pos = (col * SQSIZE + SQSIZE - 20, HEIGHT - 20)
                    # blit
                    surface.blit(lbl, lbl_pos)

    def show_pieces(self, surface):
        for row in range(ROWS):
            for col in range(COLS):
                # piece ?
                if self.board.squares[row][col].has_piece():
                    piece = self.board.squares[row][col].piece
                    
                    # all pieces except dragger piece
                    if piece is not self.dragger.piece:
                        piece.set_texture(size=80)
                        img = pygame.image.load(piece.texture)
                        img_center = col * SQSIZE + SQSIZE // 2, row * SQSIZE + SQSIZE // 2
                        piece.texture_rect = img.get_rect(center=img_center)
                        surface.blit(img, piece.texture_rect)

    def show_moves(self, surface):
        theme = self.config.theme

        if self.dragger.dragging:
            piece = self.dragger.piece

            # loop all valid moves
            for move in piece.moves:
                # color
                color = theme.moves.light if (move.final.row + move.final.col) % 2 == 0 else theme.moves.dark
                # rect
                rect = (move.final.col * SQSIZE, move.final.row * SQSIZE, SQSIZE, SQSIZE)
                # blit
                pygame.draw.rect(surface, color, rect)

    def show_last_move(self, surface):
        theme = self.config.theme

        if self.board.last_move:
            initial = self.board.last_move.initial
            final = self.board.last_move.final

            for pos in [initial, final]:
                # color
                color = theme.trace.light if (pos.row + pos.col) % 2 == 0 else theme.trace.dark
                # rect
                rect = (pos.col * SQSIZE, pos.row * SQSIZE, SQSIZE, SQSIZE)
                # blit
                pygame.draw.rect(surface, color, rect)

    def show_hover(self, surface):
        if self.hovered_sqr:
            # color
            color = (180, 180, 180)
            # rect
            rect = (self.hovered_sqr.col * SQSIZE, self.hovered_sqr.row * SQSIZE, SQSIZE, SQSIZE)
            # blit
            pygame.draw.rect(surface, color, rect, width=3)

    # other methods

    def next_turn(self):
        self.next_player = 'white' if self.next_player == 'black' else 'black'

    def set_hover(self, row, col):
        self.hovered_sqr = self.board.squares[row][col]

    def change_theme(self):
        self.config.change_theme()

    def play_sound(self, captured=False):
        if captured:
            self.config.capture_sound.play()
        else:
            self.config.move_sound.play()

    def reset(self):
        self.quit_engine()
        self.__init__()

    
    def ai_move(self):

        if self.engine is None:
            return

        if self.game_over_message:
            return

        if self.ai_thinking:
            return

        if self.next_player != 'black':
            return

        self.ai_thinking = True

        try:
            board = self._chess_position_from_internal()
            if board is None:
                return

            result = self.engine.play(board, chess.engine.Limit(time=0.3))
            move = result.move
            if move is None:
                return

            from_row = 7 - chess.square_rank(move.from_square)
            from_col = chess.square_file(move.from_square)
            to_row = 7 - chess.square_rank(move.to_square)
            to_col = chess.square_file(move.to_square)

            piece = self.board.squares[from_row][from_col].piece

            if piece is None:
                return

            captured = self.board.squares[to_row][to_col].has_piece()

            self.board.move(
                piece,
                Move(
                    Square(from_row, from_col),
                    Square(to_row, to_col)
                )
            )

            self.board.set_true_en_passant(piece)
            self.play_sound(captured)

            self.next_turn()
            self.refresh_end_state()

        except Exception as e:
            print("AI error:", e)

        finally:
            self.ai_thinking = False

    def quit_engine(self):
        if self.engine:
            try:
                self.engine.quit()
            except Exception:
                pass
            self.engine = None