import chess
import chess.engine
import pygame
import sys
import os
import time

# Inicialização do Pygame
pygame.init()

# Constantes
BOARD_SIZE = 600
SQUARE_SIZE = BOARD_SIZE // 8
PIECE_SCALE = 0.8
PIECE_SIZE = int(SQUARE_SIZE * PIECE_SCALE)
PIECE_OFFSET = (SQUARE_SIZE - PIECE_SIZE) // 2
FPS = 60

# Cores
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DARK_SQUARE = (118, 150, 86)
LIGHT_SQUARE = (238, 238, 210)
HIGHLIGHT = (186, 202, 68)
MOVE_HIGHLIGHT = (124, 174, 221)
CHECK_HIGHLIGHT = (255, 0, 0, 128)
TEXT_COLOR = (240, 240, 240)
PANEL_COLOR = (50, 50, 50)
BUTTON_COLOR = (70, 130, 180)
BUTTON_ACTIVE = (100, 150, 100)

# Configuração da janela
screen = pygame.display.set_mode((BOARD_SIZE + 300, BOARD_SIZE))
pygame.display.set_caption("Xadrez")
clock = pygame.time.Clock()

# Carregar imagens das peças (GERADAS AUTOMATICAMENTE)
def load_pieces():
    pieces = {}
    # Mapeamento de peças para nomes de arquivo específicos
    piece_files = {
        'wp': 'wp.png', 'wn': 'wn.png', 'wb': 'wb.png', 'wr': 'w_rook_2x_ns.png', 'wq': 'w_queen_2x_ns.png', 'wk': 'wk.png',
        'bp': 'bp.png', 'bn': 'bn.png', 'bb': 'bb.png', 'br': 'br.png', 'bq': 'bq.png', 'bk': 'bk.png'
    }

    for piece, filename in piece_files.items():
        path = os.path.join("assets", "pieces", filename)
        try:
            img = pygame.image.load(path).convert_alpha()
            img = pygame.transform.smoothscale(img, (PIECE_SIZE, PIECE_SIZE))
            pieces[piece] = img
        except pygame.error as e:
            print(f"Erro ao carregar a peça {piece} de {path}: {e}")
            # Você pode querer sair ou usar uma imagem padrão aqui
            sys.exit()

    return pieces

# Classe principal do jogo com Stockfish
class ChessGame:
    def __init__(self):
        self.board = chess.Board()
        self.pieces = load_pieces()
        self.selected_square = None
        self.valid_moves = []
        self.game_mode = "player_vs_ai"
        self.ai_thinking = False
        self.font = pygame.font.SysFont('Arial', 20)
        self.big_font = pygame.font.SysFont('Arial', 32, bold=True)
        self.message = ""
        self.message_timer = 0
        self.difficulty_level = "Médio"
        self.engine = None
        
        # Tentar carregar Stockfish
        self.init_stockfish()
    
    def init_stockfish(self):
        """Inicializa o motor Stockfish"""
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci("stockfish.exe")
            print("Stockfish carregado com sucesso!")
            self.set_difficulty(self.difficulty_level)  # Configurar dificuldade inicial
        except Exception as e:
            print(f"Erro ao carregar Stockfish: {e}")
            print("Jogando sem IA...")
            self.engine = None
    
    def set_difficulty(self, level):
        """Configura a dificuldade do Stockfish"""
        self.difficulty_level = level
        if self.engine:
            if level == "Fácil":
                # Configurações para nível fácil
                self.engine.configure({"Skill Level": 5, "Hash": 64})
            elif level == "Médio":
                self.engine.configure({"Skill Level": 15, "Hash": 128})
            elif level == "Difícil":
                self.engine.configure({"Skill Level": 20, "Hash": 256})
            else:  # Expert
                # Configurações máximas
                self.engine.configure({
                    "Skill Level": 20,
                    "UCI_LimitStrength": False,
                    "Hash": 1024,
                    "Threads": 2
                })
        
        self.show_message(f"Dificuldade: {level}", 2000)
    
    def show_message(self, message, duration=3000):
        self.message = message
        self.message_timer = pygame.time.get_ticks() + duration
    
    def get_square_from_pos(self, pos):
        """Converte coordenadas de tela para casa do xadrez"""
        x, y = pos
        col = x // SQUARE_SIZE
        row = 7 - (y // SQUARE_SIZE)  # Inverter coordenadas
        return chess.square(col, row)
    
    def get_pos_from_square(self, square):
        """Converte casa do xadrez para coordenadas de tela"""
        col = chess.square_file(square)
        row = 7 - chess.square_rank(square)
        return (row, col)
    
    def draw_board(self):
        """Desenha o tabuleiro e as peças"""
        for row in range(8):
            for col in range(8):
                # Quadrados do tabuleiro
                color = LIGHT_SQUARE if (row + col) % 2 == 0 else DARK_SQUARE
                pygame.draw.rect(screen, color, (col * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))
        
        # Destacar último movimento
        if self.board.move_stack:
            last_move = self.board.peek()
            start_pos = self.get_pos_from_square(last_move.from_square)
            end_pos = self.get_pos_from_square(last_move.to_square)
            
            s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            s.fill(MOVE_HIGHLIGHT + (100,))
            screen.blit(s, (start_pos[1] * SQUARE_SIZE, start_pos[0] * SQUARE_SIZE))
            screen.blit(s, (end_pos[1] * SQUARE_SIZE, end_pos[0] * SQUARE_SIZE))
        
        # Destacar seleção
        if self.selected_square is not None:
            pos = self.get_pos_from_square(self.selected_square)
            s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            s.fill(HIGHLIGHT + (150,))
            screen.blit(s, (pos[1] * SQUARE_SIZE, pos[0] * SQUARE_SIZE))
        
        # Destacar movimentos válidos
        for move in self.valid_moves:
            pos = self.get_pos_from_square(move.to_square)
            s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            s.fill(HIGHLIGHT + (100,))
            pygame.draw.circle(s, HIGHLIGHT, (SQUARE_SIZE // 2, SQUARE_SIZE // 2), SQUARE_SIZE // 6)
            screen.blit(s, (pos[1] * SQUARE_SIZE, pos[0] * SQUARE_SIZE))
        
        # Destacar xeque
        if self.board.is_check():
            king_square = self.board.king(self.board.turn)
            if king_square is not None:
                pos = self.get_pos_from_square(king_square)
                s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                s.fill(CHECK_HIGHLIGHT)
                screen.blit(s, (pos[1] * SQUARE_SIZE, pos[0] * SQUARE_SIZE))
        
        # Desenhar peças
        for row in range(8):
            for col in range(8):
                square = chess.square(col, 7 - row)
                piece = self.board.piece_at(square)
                if piece:
                    color_char = 'w' if piece.color == chess.WHITE else 'b'
                    piece_char = piece.symbol().lower()
                    piece_key = color_char + piece_char
                    if piece_key in self.pieces:
                        screen.blit(self.pieces[piece_key], (col * SQUARE_SIZE + PIECE_OFFSET, row * SQUARE_SIZE + PIECE_OFFSET))
    
    def draw_sidebar(self):
        """Desenha o painel lateral de controle"""
        sidebar_rect = pygame.Rect(BOARD_SIZE, 0, 300, BOARD_SIZE)
        pygame.draw.rect(screen, PANEL_COLOR, sidebar_rect)
        
        # Título
        title = self.big_font.render("XADREZ", True, TEXT_COLOR)
        screen.blit(title, (BOARD_SIZE + 20, 20))
        
        # Informações do jogo
        turn_text = "Vez das: " + ("BRANCAS" if self.board.turn else "PRETAS")
        turn_surface = self.font.render(turn_text, True, TEXT_COLOR)
        screen.blit(turn_surface, (BOARD_SIZE + 20, 80))
        
        # Status do jogo
        status_text = ""
        if self.board.is_checkmate():
            winner = "PRETAS" if self.board.turn == chess.WHITE else "BRANCAS"
            status_text = f"XEQUE-MATE! {winner} VENCERAM!"
        elif self.board.is_stalemate():
            status_text = "EMPATE!"
        elif self.board.is_check():
            status_text = "XEQUE!"
        
        if status_text:
            status_surface = self.font.render(status_text, True, TEXT_COLOR)
            screen.blit(status_surface, (BOARD_SIZE + 20, 110))
        
        # Modo de jogo
        mode_text = f"Modo: {self.game_mode.replace('_', ' ').upper()}"
        mode_surface = self.font.render(mode_text, True, TEXT_COLOR)
        screen.blit(mode_surface, (BOARD_SIZE + 20, 150))
        
        # Dificuldade
        difficulty_text = f"Dificuldade: {self.difficulty_level}"
        difficulty_surface = self.font.render(difficulty_text, True, TEXT_COLOR)
        screen.blit(difficulty_surface, (BOARD_SIZE + 20, 180))
        
        # Status do Stockfish
        engine_status = "Stockfish: " + ("ATIVO" if self.engine else "NÃO ENCONTRADO")
        engine_surface = self.font.render(engine_status, True, TEXT_COLOR)
        screen.blit(engine_surface, (BOARD_SIZE + 20, 210))
        
        # Botões
        button_y = 250
        button_height = 40
        button_width = 260
        
        # Botão Reiniciar
        restart_button = pygame.Rect(BOARD_SIZE + 20, button_y, button_width, button_height)
        pygame.draw.rect(screen, BUTTON_COLOR, restart_button, border_radius=5)
        restart_text = self.font.render("Reiniciar Jogo", True, TEXT_COLOR)
        screen.blit(restart_text, (restart_button.x + 20, restart_button.y + 10))
        
        # Botão Alternar Modo
        mode_button = pygame.Rect(BOARD_SIZE + 20, button_y + 50, button_width, button_height)
        pygame.draw.rect(screen, BUTTON_COLOR, mode_button, border_radius=5)
        mode_button_text = self.font.render("Alternar Modo", True, TEXT_COLOR)
        screen.blit(mode_button_text, (mode_button.x + 20, mode_button.y + 10))
        
        # Botões de Dificuldade
        difficulty_buttons = []
        difficulties = ["Fácil", "Médio", "Difícil", "Expert"]
        
        for i, diff in enumerate(difficulties):
            button = pygame.Rect(BOARD_SIZE + 20, button_y + 110 + i*45, button_width, 40)
            color = BUTTON_ACTIVE if self.difficulty_level == diff else BUTTON_COLOR
            pygame.draw.rect(screen, color, button, border_radius=5)
            text = self.font.render(f"Dificuldade: {diff}", True, TEXT_COLOR)
            screen.blit(text, (button.x + 20, button.y + 10))
            difficulty_buttons.append((button, diff))
        
        # Status da IA
        if self.ai_thinking:
            ai_text = self.font.render("Stockfish pensando...", True, TEXT_COLOR)
            screen.blit(ai_text, (BOARD_SIZE + 20, BOARD_SIZE - 60))
        
        # Mensagens
        if self.message and pygame.time.get_ticks() < self.message_timer:
            msg_surface = self.font.render(self.message, True, TEXT_COLOR)
            screen.blit(msg_surface, (BOARD_SIZE + 20, BOARD_SIZE - 30))
        
        return restart_button, mode_button, difficulty_buttons
    
    def handle_click(self, pos):
        """Processa cliques no tabuleiro"""
        square = self.get_square_from_pos(pos)
        if square is None:
            return False
        
        piece = self.board.piece_at(square)
        
        if self.selected_square is None:
            # Selecionar peça
            if piece and piece.color == self.board.turn:
                self.selected_square = square
                # Mostrar movimentos válidos
                self.valid_moves = [move for move in self.board.legal_moves if move.from_square == square]
                return True
        else:
            # Tentar mover
            move = None
            
            # Verificar se é promoção
            if (self.board.piece_at(self.selected_square) and 
                self.board.piece_at(self.selected_square).piece_type == chess.PAWN and 
                chess.square_rank(square) in [0, 7]):
                move = chess.Move(self.selected_square, square, promotion=chess.QUEEN)
            else:
                move = chess.Move(self.selected_square, square)
            
            if move in self.board.legal_moves:
                self.board.push(move)
                print(f"Jogador: {move}")
                self.selected_square = None
                self.valid_moves = []
                
                # Ativar IA se for o modo correto
                if (self.game_mode == "player_vs_ai" and 
                    not self.board.is_game_over() and 
                    self.board.turn == chess.BLACK and 
                    self.engine):
                    self.ai_thinking = True
                
                return True
            else:
                # Selecionar nova peça
                if piece and piece.color == self.board.turn:
                    self.selected_square = square
                    self.valid_moves = [move for move in self.board.legal_moves if move.from_square == square]
                else:
                    self.selected_square = None
                    self.valid_moves = []
        
        return False
    
    def get_ai_move(self):
        """Obtém movimento da IA Stockfish"""
        if not self.engine:
            return None
        
        try:
            # Configurar tempo baseado na dificuldade
            time_limit = 1.0
            if self.difficulty_level == "Difícil":
                time_limit = 2.0
            elif self.difficulty_level == "Expert":
                time_limit = 3.0
            
            result = self.engine.play(
                self.board, 
                chess.engine.Limit(time=time_limit)
            )
            return result.move
        except Exception as e:
            print(f"Erro no Stockfish: {e}")
            return None
    
    def toggle_game_mode(self):
        # Só dois modos agora: player_vs_player e player_vs_ai
        modes = ["player_vs_player", "player_vs_ai"]
        current_index = modes.index(self.game_mode)
        self.game_mode = modes[(current_index + 1) % len(modes)]
        self.show_message(f"Modo: {self.game_mode.replace('_', ' ')}", 2000)
        
        # Se mudou para player_vs_ai e é a vez das pretas, ativar IA
        if (self.game_mode == "player_vs_ai" and 
            self.board.turn == chess.BLACK and 
            not self.board.is_game_over() and 
            self.engine):
            self.ai_thinking = True
    
    def reset_game(self):
        self.board = chess.Board()
        self.selected_square = None
        self.valid_moves = []
        self.ai_thinking = False
        self.show_message("Jogo reiniciado!", 2000)
    
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    
                    if pos[0] < BOARD_SIZE:
                        # Clique no tabuleiro
                        if not self.board.is_game_over():
                            if (self.game_mode == "player_vs_player" or 
                                (self.game_mode == "player_vs_ai" and self.board.turn == chess.WHITE)):
                                self.handle_click(pos)
                    else:
                        # Clique no painel
                        restart_button, mode_button, difficulty_buttons = self.draw_sidebar()
                        
                        if restart_button.collidepoint(pos):
                            self.reset_game()
                        elif mode_button.collidepoint(pos):
                            self.toggle_game_mode()
                        
                        for button, diff in difficulty_buttons:
                            if button.collidepoint(pos):
                                self.set_difficulty(diff)
            
            # Lógica da IA
            if self.ai_thinking and not self.board.is_game_over():
                if self.game_mode == "player_vs_ai" and self.board.turn == chess.BLACK:
                    ai_move = self.get_ai_move()
                    if ai_move:
                        self.board.push(ai_move)
                        print(f"Stockfish: {ai_move}")
                    self.ai_thinking = False
            
            # Desenhar
            screen.fill(BLACK)
            self.draw_board()
            self.draw_sidebar()
            
            pygame.display.flip()
            clock.tick(FPS)
        
        # Fechar engine ao sair
        if self.engine:
            self.engine.quit()
        pygame.quit()
        sys.exit()

# Executar o jogo
if __name__ == "__main__":
    game = ChessGame()
    game.run()