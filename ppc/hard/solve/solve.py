#!/usr/bin/env python3
import socket
import random
import re
import sys
import time

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def strip_ansi(s):
    return ANSI_RE.sub("", s)


# ─── Game engine (identical to server's backgammon.py) ───

INITIAL_BOARD = [0] * 24
INITIAL_BOARD[0] = 2
INITIAL_BOARD[11] = 5
INITIAL_BOARD[16] = 3
INITIAL_BOARD[18] = 5
INITIAL_BOARD[23] = -2
INITIAL_BOARD[12] = -5
INITIAL_BOARD[7] = -3
INITIAL_BOARD[5] = -5


class Game:
    def __init__(self):
        self.board = list(INITIAL_BOARD)
        self.bar = [0, 0]
        self.off = [0, 0]

    def copy(self):
        g = Game.__new__(Game)
        g.board = list(self.board)
        g.bar = list(self.bar)
        g.off = list(self.off)
        return g

    def _all_in_home(self, is_player):
        if is_player:
            total = sum(max(0, self.board[i]) for i in range(6)) + self.off[0]
            return total == 15 and self.bar[0] == 0
        else:
            total = sum(max(0, -self.board[i]) for i in range(18, 24)) + self.off[1]
            return total == 15 and self.bar[1] == 0

    def _single_moves(self, die, is_player):
        moves = []
        side = 0 if is_player else 1
        if self.bar[side] > 0:
            if is_player:
                dst = 24 - die
            else:
                dst = die - 1
            if is_player:
                if self.board[dst] >= -1:
                    moves.append(("bar", dst))
            else:
                if self.board[dst] <= 1:
                    moves.append(("bar", dst))
            return moves

        can_bear_off = self._all_in_home(is_player)
        if is_player:
            for i in range(24):
                if self.board[i] <= 0:
                    continue
                dst = i - die
                if dst >= 0:
                    if self.board[dst] >= -1:
                        moves.append((i, dst))
                elif can_bear_off and i < 6:
                    if dst == -1:
                        moves.append((i, "off"))
                    elif dst < -1:
                        highest = -1
                        for j in range(5, -1, -1):
                            if self.board[j] > 0:
                                highest = j
                                break
                        if i == highest:
                            moves.append((i, "off"))
        else:
            for i in range(24):
                if self.board[i] >= 0:
                    continue
                dst = i + die
                if dst <= 23:
                    if self.board[dst] <= 1:
                        moves.append((i, dst))
                elif can_bear_off and i >= 18:
                    if dst == 24:
                        moves.append((i, "off"))
                    elif dst > 24:
                        lowest = 24
                        for j in range(18, 24):
                            if self.board[j] < 0:
                                lowest = j
                                break
                        if i == lowest:
                            moves.append((i, "off"))
        return moves

    def apply_single_move(self, move, is_player):
        src, dst = move
        side = 0 if is_player else 1
        opp = 1 - side
        if src == "bar":
            self.bar[side] -= 1
        else:
            if is_player:
                self.board[src] -= 1
            else:
                self.board[src] += 1
        if dst == "off":
            self.off[side] += 1
        else:
            if is_player:
                if self.board[dst] == -1:
                    self.board[dst] = 0
                    self.bar[opp] += 1
                self.board[dst] += 1
            else:
                if self.board[dst] == 1:
                    self.board[dst] = 0
                    self.bar[opp] += 1
                self.board[dst] -= 1

    def get_valid_moves(self, dice, is_player):
        if dice[0] == dice[1]:
            use_dice = [dice[0]] * 4
        else:
            use_dice = list(dice)
        results = []
        self._generate_moves(use_dice, is_player, [], results)
        if not results:
            return [()]
        max_len = max(len(seq) for seq in results)
        results = [seq for seq in results if len(seq) == max_len]
        if max_len == 1 and dice[0] != dice[1]:
            has_larger = any(
                self._move_uses_die(seq[0], max(dice), is_player) for seq in results
            )
            if has_larger:
                larger = max(dice)
                results = [
                    seq
                    for seq in results
                    if self._move_uses_die(seq[0], larger, is_player)
                ]
        seen = set()
        unique = []
        for seq in results:
            key = tuple(seq)
            if key not in seen:
                seen.add(key)
                unique.append(seq)
        return [tuple(s) for s in unique]

    def _move_uses_die(self, move, die, is_player):
        src, dst = move
        if src == "bar":
            if is_player:
                return (24 - dst) == die
            else:
                return (dst + 1) == die
        if dst == "off":
            return True
        if is_player:
            return (src - dst) == die
        else:
            return (dst - src) == die

    def _generate_moves(self, remaining_dice, is_player, current_seq, results):
        if not remaining_dice:
            if current_seq:
                results.append(list(current_seq))
            return
        found_any = False
        tried = set()
        for i, die in enumerate(remaining_dice):
            if die in tried:
                continue
            tried.add(die)
            single_moves = self._single_moves(die, is_player)
            for move in single_moves:
                found_any = True
                saved = self.copy()
                self.apply_single_move(move, is_player)
                new_remaining = remaining_dice[:i] + remaining_dice[i + 1 :]
                current_seq.append(move)
                self._generate_moves(new_remaining, is_player, current_seq, results)
                current_seq.pop()
                self.board = saved.board
                self.bar = saved.bar
                self.off = saved.off
        if not found_any and current_seq:
            results.append(list(current_seq))

    def apply_move(self, move_list, is_player):
        for move in move_list:
            self.apply_single_move(move, is_player)

    def is_game_over(self):
        if self.off[0] == 15:
            return "player"
        if self.off[1] == 15:
            return "bot"
        return None


# ─── Bot AI (identical to server's bot.py) ───


def bot_evaluate(game):
    score = 0.0
    bot_pip = 0
    player_pip = 0
    bot_blots = 0
    player_blots = 0
    bot_home_points = 0
    player_home_points = 0
    for i in range(24):
        v = game.board[i]
        if v < 0:
            count = -v
            dist = 24 - i
            bot_pip += count * dist
            if count == 1:
                bot_blots += 1
            if i >= 18 and count >= 2:
                bot_home_points += 1
        elif v > 0:
            count = v
            dist = i + 1
            player_pip += count * dist
            if count == 1:
                player_blots += 1
            if i < 6 and count >= 2:
                player_home_points += 1
    bot_pip += game.bar[1] * 25
    player_pip += game.bar[0] * 25
    score += (player_pip - bot_pip) * 1.0
    score += (player_blots - bot_blots) * 3.0
    score += (bot_home_points - player_home_points) * 2.5
    score += (game.off[1] - game.off[0]) * 8.0
    score -= game.bar[1] * 10.0
    score += game.bar[0] * 10.0
    return score


def bot_choose_move(game, dice):
    valid_moves = game.get_valid_moves(dice, is_player=False)
    if len(valid_moves) == 1:
        return valid_moves[0]
    best_score = float("-inf")
    best_move = valid_moves[0]
    for move_seq in valid_moves:
        g = game.copy()
        g.apply_move(move_seq, is_player=False)
        s = bot_evaluate(g)
        if s > best_score:
            best_score = s
            best_move = move_seq
    return best_move


# ─── Player AI with forward simulation ───


def player_evaluate(game):
    score = 0.0
    bot_pip = 0
    player_pip = 0
    for i in range(24):
        v = game.board[i]
        if v < 0:
            count = -v
            bot_pip += count * (24 - i)
            if count == 1:
                score += 3.0
            if i >= 18 and count >= 2:
                score -= 2.5
        elif v > 0:
            count = v
            player_pip += count * (i + 1)
            if count == 1:
                score -= 3.0
            if i < 6 and count >= 2:
                score += 2.5
    bot_pip += game.bar[1] * 25
    player_pip += game.bar[0] * 25
    score += (bot_pip - player_pip) * 1.0
    score += (game.off[0] - game.off[1]) * 8.0
    score -= game.bar[0] * 10.0
    score += game.bar[1] * 10.0
    return score


def simulate_rest_of_game(game, rng_state, is_player_next):
    """Simulate the rest of the game with greedy play. Returns 'player' or 'bot'."""
    sim_rng = random.Random()
    sim_rng.setstate(rng_state)
    g = game.copy()
    is_player = is_player_next

    for _ in range(500):
        dice = (sim_rng.randint(1, 6), sim_rng.randint(1, 6))

        if is_player:
            valid = g.get_valid_moves(dice, is_player=True)
            if not (len(valid) == 1 and len(valid[0]) == 0):
                best_score = float("-inf")
                best_move = valid[0]
                for m in valid:
                    g2 = g.copy()
                    g2.apply_move(m, is_player=True)
                    s = player_evaluate(g2)
                    if s > best_score:
                        best_score = s
                        best_move = m
                g.apply_move(best_move, is_player=True)
        else:
            valid = g.get_valid_moves(dice, is_player=False)
            if not (len(valid) == 1 and len(valid[0]) == 0):
                best_score = float("-inf")
                best_move = valid[0]
                for m in valid:
                    g2 = g.copy()
                    g2.apply_move(m, is_player=False)
                    s = bot_evaluate(g2)
                    if s > best_score:
                        best_score = s
                        best_move = m
                g.apply_move(best_move, is_player=False)

        winner = g.is_game_over()
        if winner:
            return winner

        is_player = not is_player

    return None


def choose_best_move(game, dice, rng_state):
    """Choose player move using full forward simulation with predicted dice."""
    valid_moves = game.get_valid_moves(dice, is_player=True)
    if len(valid_moves) == 1:
        return valid_moves[0]

    winning_moves = []
    best_eval = float("-inf")
    best_move = valid_moves[0]

    for move_seq in valid_moves:
        g = game.copy()
        g.apply_move(move_seq, is_player=True)

        if g.is_game_over() == "player":
            return move_seq

        result = simulate_rest_of_game(g, rng_state, is_player_next=False)
        if result == "player":
            winning_moves.append(move_seq)

        s = player_evaluate(g)
        if s > best_eval:
            best_eval = s
            best_move = move_seq

    if winning_moves:
        return winning_moves[0]
    return best_move


# ─── Network ───


class Connection:
    def __init__(self, host, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((host, port))
        self.sock.settimeout(60)
        self.buf = b""

    def recvline(self):
        while b"\n" not in self.buf:
            data = self.sock.recv(4096)
            if not data:
                raise ConnectionError("Connection closed")
            self.buf += data
        line, self.buf = self.buf.split(b"\n", 1)
        return line.decode(errors="replace")

    def sendline(self, s):
        self.sock.sendall((s + "\n").encode())

    def recv_until(self, pattern, timeout=30):
        lines = []
        self.sock.settimeout(timeout)
        while True:
            line = self.recvline()
            lines.append(line)
            clean = strip_ansi(line)
            if pattern in clean:
                return lines

    def recv_lines_until_prompt(self, timeout=60):
        lines = []
        self.sock.settimeout(timeout)
        while True:
            try:
                line = self.recvline()
                lines.append(line)
                clean = strip_ansi(line)
                if "Your move" in clean:
                    return lines, "move"
                if "No valid moves" in clean and "Bot" not in clean:
                    return lines, "skip"
                if "Bot plays" in clean or "Bot has no valid moves" in clean:
                    return lines, "bot"
                if "YOU WIN" in clean:
                    return lines, "win"
                if "YOU LOSE" in clean:
                    return lines, "lose"
                if "goctf{" in clean:
                    return lines, "flag"
            except socket.timeout:
                return lines, "timeout"

    def close(self):
        self.sock.close()


# ─── Helpers ───


def format_move(move):
    parts = []
    for src, dst in move:
        s = "bar" if src == "bar" else str(src + 1)
        d = "off" if dst == "off" else str(dst + 1)
        parts.append(f"{s}/{d}")
    return " ".join(parts)


def extract_dice_from_lines(lines):
    for line in lines:
        clean = strip_ansi(line)
        m = re.search(r"rolled:\s*\[(\d)\]\s*\[(\d)\]", clean)
        if m:
            return (int(m.group(1)), int(m.group(2)))
        m = re.search(r"First roll:\s*Player=(\d),\s*Bot=(\d)", clean)
        if m:
            return (int(m.group(1)), int(m.group(2)))
    return None


# ─── Phase 1: Observation ───


def play_observation_game(conn, observed_rolls):
    lines, event = conn.recv_lines_until_prompt(timeout=30)

    while True:
        if event in ("win", "lose"):
            return event
        if event in ("flag", "timeout"):
            return event

        dice = extract_dice_from_lines(lines)
        if dice:
            observed_rolls.append(dice[0])
            observed_rolls.append(dice[1])

        if event == "move":
            conn.sendline("0")

        lines, event = conn.recv_lines_until_prompt(timeout=30)


# ─── Phase 2: Brute-force seed ───


def brute_force_seed(observed_rolls, t_before, t_after):
    for seed in range(t_before - 5, t_after + 6):
        rng = random.Random(seed)
        while True:
            d1 = rng.randint(1, 6)
            d2 = rng.randint(1, 6)
            if d1 != d2:
                break
        if d1 != observed_rolls[0] or d2 != observed_rolls[1]:
            continue
        match = True
        for i in range(2, len(observed_rolls)):
            if rng.randint(1, 6) != observed_rolls[i]:
                match = False
                break
        if match:
            return seed, rng
    return None, None


# ─── Phase 3: Predicted play ───


def play_predicted_game(conn, rng):
    while True:
        d1 = rng.randint(1, 6)
        d2 = rng.randint(1, 6)
        if d1 != d2:
            player_first = d1 > d2
            first_dice = (d1, d2)
            break

    game = Game()
    is_player_turn = player_first
    dice = first_dice

    lines, event = conn.recv_lines_until_prompt(timeout=60)

    while True:
        if event == "win":
            return "win"
        if event == "lose":
            return "lose"
        if event == "flag":
            for line in lines:
                clean = strip_ansi(line)
                if "goctf{" in clean:
                    print(f"[+] FLAG: {clean.strip()}")
            return "flag"

        if is_player_turn:
            if event == "move":
                rng_state = rng.getstate()
                move = choose_best_move(game, dice, rng_state)
                game.apply_move(move, is_player=True)
                conn.sendline(format_move(move))
        else:
            valid = game.get_valid_moves(dice, is_player=False)
            if not (len(valid) == 1 and len(valid[0]) == 0):
                bot_move = bot_choose_move(game, dice)
                game.apply_move(bot_move, is_player=False)

        is_player_turn = not is_player_turn
        lines, event = conn.recv_lines_until_prompt()

        if event not in ("win", "lose", "flag", "timeout"):
            dice = (rng.randint(1, 6), rng.randint(1, 6))


# ─── Main ───


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else "localhost"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 31337

    print(f"[*] Connecting to {host}:{port}")
    t_before = int(time.time())
    conn = Connection(host, port)
    t_after = int(time.time())

    conn.recv_until("home = 19-24", timeout=15)
    conn.recvline()
    conn.recv_until("Game #", timeout=15)

    print("[*] Phase 1: Playing observation game...")
    observed_rolls = []
    result = play_observation_game(conn, observed_rolls)
    print(f"[*] Game 1 result: {result}, {len(observed_rolls)} roll values observed")

    if result == "flag":
        conn.close()
        return

    if len(observed_rolls) < 4:
        print("[-] Not enough observed rolls")
        conn.close()
        sys.exit(1)

    print(f"[*] Phase 2: Brute-forcing seed ({t_before - 5} to {t_after + 5})...")
    seed, rng = brute_force_seed(observed_rolls, t_before, t_after)
    if seed is None:
        print("[-] Failed to find seed!")
        conn.close()
        sys.exit(1)
    print(f"[+] Found seed: {seed}")

    print("[*] Phase 3: Playing with prediction + forward simulation...")
    wins = 1 if result == "win" else 0
    game_num = 1

    while wins < 10:
        game_num += 1
        print(f"[*] Game #{game_num}, wins: {wins}/20")
        result = play_predicted_game(conn, rng)
        if result == "flag":
            conn.close()
            return
        if result == "win":
            wins += 1
        else:
            print(f"[!] Lost game #{game_num}")
            wins = 0

    print("[*] 10 consecutive wins! Reading flag...")
    try:
        for _ in range(30):
            line = conn.recvline()
            clean = strip_ansi(line)
            if clean.strip():
                print(clean.strip())
            if "goctf{" in clean:
                break
    except (ConnectionError, socket.timeout):
        pass

    conn.close()
    print("[*] Done!")


if __name__ == "__main__":
    main()
