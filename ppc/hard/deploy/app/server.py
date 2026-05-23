import socketserver
import random
import time
import os
import signal

from backgammon import Game
from bot import choose_move

FLAG = os.environ.get("FLAG", "goctf{test_flag}")
HOST = "0.0.0.0"
PORT = 31337
WINS_REQUIRED = 10
TIMEOUT = 300


class GameHandler(socketserver.StreamRequestHandler):
    def setup(self):
        super().setup()
        signal.alarm(TIMEOUT)
        self.rng = random.Random()
        seed = int(time.time())
        self.rng.seed(seed)

    def send(self, msg):
        self.wfile.write((msg + "\n").encode())
        self.wfile.flush()

    def recv(self):
        line = self.rfile.readline()
        if not line:
            raise ConnectionError("Client disconnected")
        return line.decode().strip()

    def roll_dice(self):
        return (self.rng.randint(1, 6), self.rng.randint(1, 6))

    def format_move(self, move):
        parts = []
        for src, dst in move:
            if src == "bar":
                s = "bar"
            else:
                s = str(src + 1)
            if dst == "off":
                d = "off"
            else:
                d = str(dst + 1)
            parts.append(f"{s}/{d}")
        return " ".join(parts)

    def parse_player_move(self, text, valid_moves):
        text = text.strip().lower()
        if text == "pass":
            for m in valid_moves:
                if len(m) == 0:
                    return m
            return None

        parts = text.split()
        parsed = []
        for part in parts:
            tokens = part.split("/")
            if len(tokens) != 2:
                return None
            s, d = tokens
            if s == "bar":
                src = "bar"
            else:
                try:
                    src = int(s) - 1
                except ValueError:
                    return None
            if d == "off":
                dst = "off"
            else:
                try:
                    dst = int(d) - 1
                except ValueError:
                    return None
            parsed.append((src, dst))

        parsed = tuple(parsed)
        if parsed in valid_moves:
            return parsed
        return None

    def play_game(self, game_num, wins):
        game = Game()

        while True:
            d = self.roll_dice()
            if d[0] != d[1]:
                player_first = d[0] > d[1]
                break

        self.send(
            f"\033[1;33m--- Game #{game_num} (Wins: {wins}/{WINS_REQUIRED}) ---\033[0m"
        )
        self.send(f"\033[1mFirst roll: Player={d[0]}, Bot={d[1]}\033[0m")
        if player_first:
            self.send("\033[1;32mPlayer goes first!\033[0m")
        else:
            self.send("\033[1;34mBot goes first!\033[0m")

        is_player_turn = player_first
        first_turn = True
        first_dice = d

        while True:
            if first_turn:
                dice = first_dice
                first_turn = False
            else:
                dice = self.roll_dice()

            board_display = game.render(
                dice=dice, is_player_turn=is_player_turn, game_num=game_num, wins=wins
            )
            self.send(board_display)

            if is_player_turn:
                valid_moves = game.get_valid_moves(dice, is_player=True)

                if len(valid_moves) == 1 and len(valid_moves[0]) == 0:
                    self.send("\033[1;31mNo valid moves. Turn skipped.\033[0m")
                    game.apply_move(valid_moves[0], is_player=True)
                else:
                    self.send(f"\033[1;33mDice: [{dice[0]}] [{dice[1]}]\033[0m")
                    self.send(f"\033[33mValid moves ({len(valid_moves)}):\033[0m")
                    for idx, m in enumerate(valid_moves):
                        self.send(f"\033[33m  {idx}: {self.format_move(m)}\033[0m")

                    while True:
                        self.send(
                            "\033[1;32mYour move (src/dst pairs or index): \033[0m"
                        )
                        inp = self.recv()

                        try:
                            idx = int(inp)
                            if 0 <= idx < len(valid_moves):
                                chosen = valid_moves[idx]
                                break
                        except ValueError:
                            pass

                        chosen = self.parse_player_move(inp, valid_moves)
                        if chosen is not None:
                            break
                        self.send("\033[1;31mInvalid move. Try again.\033[0m")

                    game.apply_move(chosen, is_player=True)
            else:
                valid_moves = game.get_valid_moves(dice, is_player=False)
                if len(valid_moves) == 1 and len(valid_moves[0]) == 0:
                    self.send("\033[1;34mBot has no valid moves. Turn skipped.\033[0m")
                else:
                    bot_move = choose_move(game, dice)
                    self.send(
                        f"\033[1;34mBot plays: {self.format_move(bot_move)}\033[0m"
                    )
                    game.apply_move(bot_move, is_player=False)

            winner = game.is_game_over()
            if winner:
                board_display = game.render(game_num=game_num, wins=wins)
                self.send(board_display)
                return winner

            is_player_turn = not is_player_turn

    def handle(self):
        try:
            self.send("\033[1;33m" + "=" * 50 + "\033[0m")
            self.send("\033[1;33m   BACKGAMMON CHALLENGE\033[0m")
            self.send("\033[1;33m" + "=" * 50 + "\033[0m")
            self.send(
                f"\033[37mWin {WINS_REQUIRED} games in a row to get the flag!\033[0m"
            )
            self.send(
                "\033[37mMoves format: src/dst (e.g., 8/4 6/3) or move index\033[0m"
            )
            self.send("\033[37mPoints are numbered 1-24. Use 'bar' and 'off'.\033[0m")
            self.send(
                "\033[37mPlayer (\033[31mO\033[37m) moves high-to-low (home = 1-6)\033[0m"
            )
            self.send(
                "\033[37mBot (\033[34mX\033[37m) moves low-to-high (home = 19-24)\033[0m"
            )
            self.send("")

            consecutive_wins = 0
            game_num = 0

            while consecutive_wins < WINS_REQUIRED:
                game_num += 1
                winner = self.play_game(game_num, consecutive_wins)

                if winner == "player":
                    consecutive_wins += 1
                    self.send(
                        f"\033[1;32m*** YOU WIN! ({consecutive_wins}/{WINS_REQUIRED}) ***\033[0m"
                    )
                else:
                    consecutive_wins = 0
                    self.send("\033[1;31m*** YOU LOSE! Counter reset to 0. ***\033[0m")

            self.send("")
            self.send(f"\033[1;32m{'=' * 50}\033[0m")
            self.send("\033[1;32m  CONGRATULATIONS! Here is your flag:\033[0m")
            self.send(f"\033[1;32m  {FLAG}\033[0m")
            self.send(f"\033[1;32m{'=' * 50}\033[0m")

        except (ConnectionError, BrokenPipeError, TimeoutError, OSError):
            pass


class ForkingServer(socketserver.ForkingTCPServer):
    allow_reuse_address = True
    max_children = 50


if __name__ == "__main__":
    with ForkingServer((HOST, PORT), GameHandler) as server:
        print(f"Backgammon server listening on {HOST}:{PORT}")
        server.serve_forever()
