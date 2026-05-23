INITIAL_BOARD = [0] * 24
INITIAL_BOARD[0] = 2  # Player: 2 on pt1 (index 0)
INITIAL_BOARD[11] = 5  # Player: 5 on pt12 (index 11)
INITIAL_BOARD[16] = 3  # Player: 3 on pt17 (index 16)
INITIAL_BOARD[18] = 5  # Player: 5 on pt19 (index 18)
INITIAL_BOARD[23] = -2  # Bot: 2 on pt24 (index 23)
INITIAL_BOARD[12] = -5  # Bot: 5 on pt13 (index 12)
INITIAL_BOARD[7] = -3  # Bot: 3 on pt8 (index 7)
INITIAL_BOARD[5] = -5  # Bot: 5 on pt6 (index 5)


class Game:
    def __init__(self):
        self.board = list(INITIAL_BOARD)
        self.bar = [0, 0]  # [player, bot]
        self.off = [0, 0]  # [player, bot]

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
                dst = 24 - die  # entering from bar, high-to-low
            else:
                dst = die - 1  # entering from bar, low-to-high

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
                elif can_bear_off:
                    if i < 6:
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
                elif can_bear_off:
                    if i >= 18:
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
            if is_player:
                return src - (-1) >= die and src < 6
            else:
                return (24 - src) <= die and src >= 18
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

    def render(self, dice=None, is_player_turn=None, game_num=None, wins=None):
        R = "\033[31m"
        B = "\033[34m"
        W = "\033[37m"
        BLD = "\033[1m"
        RST = "\033[0m"
        BG = "\033[43m"
        BGD = "\033[42m"
        YEL = "\033[33m"

        lines = []
        lines.append(f"{BLD}{YEL}╔══════════════════════════════════════════════╗{RST}")

        if game_num is not None and wins is not None:
            lines.append(
                f"{BLD}{YEL}║  Game #{game_num:<5}  Consecutive wins: {wins:<3}         ║{RST}"
            )

        lines.append(f"{BLD}{YEL}║  13 14 15 16 17 18 │BAR│ 19 20 21 22 23 24 ║{RST}")
        lines.append(f"{BLD}{YEL}╠══════════════════════════════════════════════╣{RST}")

        for row in range(6):
            parts = []
            for i in range(12, 18):
                v = self.board[i]
                if abs(v) > row:
                    if v > 0:
                        parts.append(f"{R} O{RST}")
                    else:
                        parts.append(f"{B} X{RST}")
                else:
                    parts.append(f"{BG}  {RST}")

            bar_str = "   "
            if row == 0 and self.bar[1] > 0:
                bar_str = f"{B}{self.bar[1]:^3}{RST}"
            elif row == 5 and self.bar[0] > 0:
                bar_str = f"{R}{self.bar[0]:^3}{RST}"

            parts2 = []
            for i in range(18, 24):
                v = self.board[i]
                if abs(v) > row:
                    if v > 0:
                        parts2.append(f"{R} O{RST}")
                    else:
                        parts2.append(f"{B} X{RST}")
                else:
                    parts2.append(f"{BG}  {RST}")

            line = f"{BLD}{YEL}║{RST} {''.join(parts)} │{bar_str}│ {''.join(parts2)} {BLD}{YEL}║{RST}"
            lines.append(line)

        lines.append(f"{BLD}{YEL}║                    │   │                    ║{RST}")

        for row in range(5, -1, -1):
            parts = []
            for i in range(11, 5, -1):
                v = self.board[i]
                if abs(v) > row:
                    if v > 0:
                        parts.append(f"{R} O{RST}")
                    else:
                        parts.append(f"{B} X{RST}")
                else:
                    parts.append(f"{BG}  {RST}")

            bar_str = "   "
            if row == 0 and self.bar[0] > 0:
                bar_str = f"{R}{self.bar[0]:^3}{RST}"
            elif row == 5 and self.bar[1] > 0:
                bar_str = f"{B}{self.bar[1]:^3}{RST}"

            parts2 = []
            for i in range(5, -1, -1):
                v = self.board[i]
                if abs(v) > row:
                    if v > 0:
                        parts2.append(f"{R} O{RST}")
                    else:
                        parts2.append(f"{B} X{RST}")
                else:
                    parts2.append(f"{BG}  {RST}")

            line = f"{BLD}{YEL}║{RST} {''.join(parts)} │{bar_str}│ {''.join(parts2)} {BLD}{YEL}║{RST}"
            lines.append(line)

        lines.append(f"{BLD}{YEL}╠══════════════════════════════════════════════╣{RST}")
        lines.append(f"{BLD}{YEL}║  12 11 10  9  8  7 │BAR│  6  5  4  3  2  1 ║{RST}")
        lines.append(f"{BLD}{YEL}╠══════════════════════════════════════════════╣{RST}")

        off_line = f"{BLD}{YEL}║{RST}  {R}Player off: {self.off[0]:>2}{RST}          {B}Bot off: {self.off[1]:>2}{RST}       {BLD}{YEL}║{RST}"
        lines.append(off_line)

        if dice is not None:
            who = "Player" if is_player_turn else "Bot"
            color = R if is_player_turn else B
            lines.append(
                f"{BLD}{YEL}║{RST}  {color}{who} rolled: [{dice[0]}] [{dice[1]}]{RST}                   {BLD}{YEL}║{RST}"
            )

        lines.append(f"{BLD}{YEL}╚══════════════════════════════════════════════╝{RST}")

        return "\n".join(lines)
