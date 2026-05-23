def evaluate(game):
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


def choose_move(game, dice):
    valid_moves = game.get_valid_moves(dice, is_player=False)

    if len(valid_moves) == 1:
        return valid_moves[0]

    best_score = float("-inf")
    best_move = valid_moves[0]

    for move_seq in valid_moves:
        g = game.copy()
        g.apply_move(move_seq, is_player=False)
        s = evaluate(g)
        if s > best_score:
            best_score = s
            best_move = move_seq

    return best_move
