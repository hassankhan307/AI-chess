import chess.engine

engine = chess.engine.SimpleEngine.popen_uci(r"engine\stockfish\stockfish.exe")

board = chess.Board()
result = engine.play(board, chess.engine.Limit(time=0.1))

print(result.move)

engine.quit()