#!/usr/bin/env python3
"""Compute expected scores of optimal policies in Connect Four endgames.

Run `python examples/contrastive/horizon.py` with requirements.txt installed.
Use --empty 8 or 12 to run the other 3,000-position experiments.
Use --empty 14 or 16 with --positions 600 for the two longest endgames.
Use --unrestricted at ten empty cells to compare both best responses.
Use --joint to compare joint rollout with averaging two-reply scores.
Use --sampled --empty 20 for the sampled games against temperature 4.
Except in sampled mode, we average over all replies from each position.
Each row reports the standard score and paired gains in
points per 100 games, followed by their standard errors over positions.
"""
from argparse import ArgumentParser
from functools import cache, partial
from math import exp
from multiprocessing import Pool
from random import Random

from connect_four_ai import Position, Solver
import numpy as np

COLUMNS = 3, 2, 4, 1, 5, 0, 6
MODELS = 1, 4
THREE = 1, 4, 'horizon'
PAIRS = (1, 1), (1, 4), (4, 4), (4, 1), (2, 2), ('horizon', 'horizon')
RULES = (
    'standard', 'one', 'two', 'rollout', 'full', 'average', 'joint', 'three',
)
SOLVER = Solver()


def position(random, empty):
    """Draw random moves until only `empty` cells remain.

    Restart if the game ends early or the first player already has a
    forced win. In the latter case, all optimal policies win anyway.
    """
    while True:
        board = Position()
        moves = ''

        for _ in range(42 - empty):
            col = random.choice([i for i in COLUMNS if board.is_playable(i)])

            if board.is_winning_move(col):
                break

            board.play(col)
            moves += str(col + 1)
        else:
            if SOLVER.solve(board) <= 0:
                return moves


def evaluate(moves, unrestricted=False, sampled=False, joint=False):
    """Solve one endgame. All expectations are for the player to move
    at the root. Only evaluate that player's policy after full exchanges.
    """
    index = {}
    turns = (42 - len(moves)) // 2

    def add(moves):
        board = Position.from_moves(moves)
        # Keep the orientation, as the order of ties is asymmetric.
        key = board.position, board.mask
        index[key] = moves

        return key

    @cache
    def options(key):
        board = Position.from_moves(index[key])
        scores = SOLVER.get_all_move_scores(board)
        moves = [(i, scores[i]) for i in COLUMNS if scores[i] is not None]

        moves.sort(key=lambda p: -p[1])

        return moves

    def optimal(key):
        moves = options(key)
        best = moves[0][1]

        return [i for i, score in moves if np.sign(score) == np.sign(best)]

    def successor(key, col):
        return add(index[key] + str(col + 1))

    @cache
    def transition(key, col, temp):
        """Play col and take every reply in turn. A successor key of
        None denotes a terminal state with the indicated final score.
        """
        board = Position.from_moves(index[key])

        if board.is_winning_move(col):
            return [(1., None, 1.)]

        mid = successor(key, col)
        replies = options(mid)
        if temp == 'horizon':
            # Win immediately, otherwise avoid an immediate loss if
            # possible. Break ties uniformly.
            def value(reply):
                if board.is_winning_move(reply):
                    return 1

                after = Position.from_moves(index[mid])
                after.play(reply)

                return -int(after.can_win_next())

            board.play(col)
            values = [value(r) for r, _ in replies]
            weights = [int(v == max(values)) for v in values]
        else:
            board.play(col)
            weights = [exp((s - replies[0][1]) / temp) for _, s in replies]

        total = sum(weights)
        result = []

        for (reply, _), w in zip(replies, weights):
            if w == 0:
                continue
            if board.is_winning_move(reply):
                result.append((w / total, None, 0.))
            elif board.get_moves() == 41:
                result.append((w / total, None, .5))
            else:
                result.append((w / total, successor(mid, reply), None))

        return result

    def expected(key, col, temp, continuation):
        return sum(
            w * (end if child is None else continuation(child))
            for w, child, end in transition(key, col, temp)
        )

    @cache
    def search(key, depth, model):
        """Look ahead depth exchanges and evaluate by minimax at the
        leaves. The standard move wins from any won position.
        """
        first, best = options(key)[0]

        if best > 0 or depth == 0:
            return .5 + .5 * np.sign(best), first

        value = -1.

        for col in optimal(key):
            score = expected(
                key, col, model,
                lambda child: search(child, depth - 1, model)[0],
            )

            if score > value + 1e-12:
                value, choice = score, col

        return value, choice

    @cache
    def baseline(key, temp):
        col, best = options(key)[0]

        if best > 0:
            return 1.

        return expected(key, col, temp, lambda child: baseline(child, temp))

    @cache
    def rollout(key, models, joint):
        """Choose among optimal moves by the sum of the predicted gains.
        The joint rollout requires every gain to be nonnegative.
        """
        columns = optimal(key)
        choice = columns[0]
        value = 0.

        for col in columns[1:]:
            gains = []

            for temp in models:
                score = expected(
                    key, col, temp,
                    lambda child: baseline(child, temp),
                )
                gains.append(score - baseline(key, temp))

            if joint and min(gains) < 0:
                continue

            if sum(gains) > value + 1e-12:
                value, choice = sum(gains), col

        return choice

    @cache
    def average_two(key):
        # Average the two model-specific scores of each candidate.
        # On reaching the next decision, replan with both models.
        choice = optimal(key)[0]
        value = -1.
        for col in optimal(key):
            score = sum(expected(
                key, col, temp, lambda child: search(child, 1, temp)[0],
            ) for temp in MODELS) / len(MODELS)
            if score > value + 1e-12:
                choice, value = col, score
        return choice

    @cache
    def actual(key, rule, model, opponent):
        """Replan at every turn. Even with an inaccurate model, we
        score the move against the true distribution of replies.
        """
        if options(key)[0][1] > 0:
            return 1.

        if rule == 'standard':
            return baseline(key, opponent)
        elif len(optimal(key)) == 1:
            col = options(key)[0][0]
        elif rule == 'rollout':
            col = rollout(key, (model,), False)
        elif rule == 'average-two':
            col = average_two(key)
        elif rule == 'three':
            col = rollout(key, THREE, True)
        elif rule in ('average', 'joint'):
            col = rollout(key, MODELS, rule == 'joint')
        else:
            depth = {'one': 1, 'two': 2, 'full': turns}[rule]
            col = search(key, depth, model)[1]

        return expected(
            key, col, opponent,
            lambda child: actual(child, rule, model, opponent),
        )

    @cache
    def best_response(key, temp):
        if options(key)[0][1] > 0:
            return 1.

        return max(
            expected(key, col, temp, lambda child: best_response(child, temp))
            for col, _ in options(key)
        )

    root = add(moves)
    rows = []
    counts = []

    # Count distinct queries of a reply distribution needed for the
    # first decision. Softmax policies have full support. For each rule
    # the tree visited is thus the same for either model temperature.
    # Clear the caches between rules to exclude any sharing across them.
    def clear():
        for func in transition, search, baseline, rollout, actual, average_two:
            func.cache_clear()

    if sampled:
        # Randomness used to play the opponent is separate from planning.
        # Pair the games by using the same uniform draw on each reply.
        policy = Random('opponent:' + moves)
        draws = [policy.random() for _ in range(turns)]

        def reply(key, col, temp, z):
            for weight, child, result in transition(key, col, temp):
                z -= weight
                if z <= 0:
                    break
            return child, result

        def simulate(key, col, temp, rng):
            while True:
                key, result = reply(key, col, temp, rng.random())
                if key is None:
                    return result
                col, best = options(key)[0]
                if best > 0:
                    return 1.

        @cache
        def estimate(key, col, model, count):
            rng = Random(f'plan:{moves}:{key}:{col}')
            return sum(simulate(key, col, model, rng) for _ in range(count))

        def play(rule, temp):
            key = root
            for z in draws:
                if options(key)[0][1] > 0:
                    return 1.
                allowed = optimal(key)
                if rule == 'standard' or len(allowed) == 1:
                    col = allowed[0]
                elif rule == 'two':
                    col = search(key, 2, temp)[1]
                elif rule == 'joint':
                    pts = {a: [estimate(key, a, m, 512) for m in MODELS]
                           for a in allowed}
                    standard = pts[allowed[0]]
                    kept = [a for a in allowed
                            if all(x >= y for x, y in zip(pts[a], standard))]
                    col = max(kept, key=lambda a: sum(pts[a]))
                else:
                    col = max(allowed, key=lambda a: estimate(
                        key, a, temp, rule))
                key, result = reply(key, col, 4, z)
                if key is None:
                    return result
            raise AssertionError('Game should already be over')

        scores = [play('standard', 4)]
        for temp in (4, 1):
            rules = ('two', 8, 32, 128, 512)
            scores.extend(play(rule, temp) for rule in rules)
        scores.append(play('joint', None))
        clear()
        options.cache_clear()
        return scores, counts

    if joint:
        if len(optimal(root)) > 1:
            average_two(root)
        counts.append(transition.cache_info().misses)
        clear()
        rollout(root, MODELS, True)
        counts.append(transition.cache_info().misses)
        allowed = optimal(root)
        scores = [[expected(root, a, t, lambda k: baseline(k, t))
                   for t in MODELS] for a in allowed]
        kept = sum(all(x >= y for x, y in zip(row, scores[0]))
                   for row in scores)
        counts.extend((len(allowed), kept))
        for temp in (1, 4, 2, 8, 'horizon'):
            base = baseline(root, temp)
            short = actual(root, 'average-two', None, temp)
            long = actual(root, 'joint', None, temp)
            if temp in MODELS:
                assert long >= base - 1e-9
            rows.append([base, short, long])
        clear()
        options.cache_clear()
        return rows, counts

    if unrestricted:
        for temp in MODELS:
            base = baseline(root, temp)
            restricted = search(root, turns, temp)[0]
            free = best_response(root, temp)
            assert base <= restricted + 1e-9
            assert restricted <= free + 1e-9
            rows.append([base, restricted, free])

        clear()
        options.cache_clear()
        best_response.cache_clear()
        return rows, counts

    for depth in 1, 2, turns:
        if len(optimal(root)) > 1:
            search(root, depth, MODELS[0])
        counts.append(transition.cache_info().misses)
        clear()

    for models in (MODELS[:1], MODELS):
        rollout(root, models, len(models) > 1)
        counts.append(transition.cache_info().misses)
        clear()

    for opponent, model in PAIRS:
        scores = {
            rule: actual(root, rule, model, opponent) for rule in RULES
        }
        floor = .5 if options(root)[0][1] == 0 else 0.

        assert min(scores.values()) >= floor - 1e-9

        if opponent in THREE:
            assert scores['three'] >= scores['standard'] - 1e-9

        if opponent in MODELS:
            assert scores['joint'] >= scores['standard'] - 1e-9

        if model == opponent:
            assert scores['rollout'] >= scores['standard'] - 1e-9
            assert max(scores.values()) <= scores['full'] + 1e-9

        rows.append(list(scores.values()))

    clear()
    options.cache_clear()

    return rows, counts


def main():
    parser = ArgumentParser()
    parser.add_argument('--positions', type=int, default=3000)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument(
        '--empty', type=int, choices=(8, 10, 12, 14, 16, 20), default=10,
    )
    parser.add_argument('--workers', type=int, default=8)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--unrestricted', action='store_true')
    mode.add_argument('--sampled', action='store_true')
    mode.add_argument('--joint', action='store_true')
    args = parser.parse_args()
    if args.empty > 16 and not args.sampled:
        parser.error('Use --sampled for more than 16 empty cells.')
    random = Random(args.seed)
    starts = [position(random, args.empty) for _ in range(args.positions)]
    drawn = np.array([
        SOLVER.solve(Position.from_moves(m)) == 0 for m in starts
    ])
    draws = drawn.sum()

    print('Drawn starts:', draws, 'out of', len(starts))

    with Pool(args.workers) as pool:
        run = partial(evaluate, unrestricted=args.unrestricted,
                      sampled=args.sampled, joint=args.joint)
        rows, counts = zip(*pool.map(run, starts))

    scores = np.asarray(rows)
    if args.sampled:
        print('Standard, then two, 8, 32, 128, and 512 '
              'for each model (4 and 1), then joint at 512')
        gains = 100 * (scores - scores[:, :1])
        gains[:, 0] = 100 * scores[:, 0]
        print('Score and gains', gains.mean(axis=0))
        print('SE', gains.std(axis=0, ddof=1) / len(gains)**.5)
        for i in (1, 6):
            diff = gains[:, i+4] - gains[:, i]
            print('512 vs two', diff.mean(), diff.std(ddof=1) / len(diff)**.5)
            diff = gains[:, -1] - gains[:, i]
            print('Joint vs two', diff.mean(), diff.std(ddof=1)/len(diff)**.5)
        return

    if args.joint:
        print('Queries (two, joint), optimal moves, retained moves',
              np.mean(counts, axis=0))
        for label, part in [('all', scores), ('drawn', scores[drawn]),
                            ('lost', scores[~drawn])]:
            opponents = (1, 4, 2, 8, 'horizon')
            for row, t in zip(part.transpose(1, 0, 2), opponents):
                if not len(row):
                    continue
                gains = 100 * (row[:, 1:] - row[:, :1])
                loss = gains < -1e-7
                print(label, t, 'gains', gains.mean(axis=0),
                      'SE', gains.std(axis=0, ddof=1)/len(row)**.5,
                      'loss counts', loss.sum(axis=0),
                      'mean losses', -(gains*loss).sum(axis=0) /
                      np.maximum(1, loss.sum(axis=0)))
        return

    if args.unrestricted:
        for label, part in [('all', scores), ('drawn', scores[drawn]),
                            ('lost', scores[~drawn])]:
            for row, temp in zip(part.transpose(1, 0, 2), MODELS):
                if not len(row):
                    continue
                gains = 100 * (row[:, 1:] - row[:, :1])
                diff = gains[:, 1] - gains[:, 0]
                print(label, temp, len(row), 'restricted and unrestricted',
                      gains.mean(axis=0), 'difference', diff.mean(),
                      'SE', diff.std(ddof=1) / len(row)**.5,
                      'strict gains', (diff > 1e-7).sum())
        return

    print('Mean queries (one, two, full, rollout, joint):',
          np.mean(counts, axis=0))

    print('Columns:', *RULES)

    for group, subset in (
            ('all', scores),
            ('drawn', scores[drawn]),
            ('lost', scores[~drawn]),
    ):
        print(group, len(subset))

        if len(subset):
            report(subset)


def report(scores):
    for row, (opponent, model) in zip(scores.transpose(1, 0, 2), PAIRS):
        print('Opponent', opponent, 'model', model)

        gains = row - row[:, :1]
        data = 100 * gains
        data[:, 0] = 100 * row[:, 0]

        print('Standard score and gains:', data.mean(0))
        print('SE:', data.std(0, ddof=1) / len(data)**.5)
        change = data[:, RULES.index('rollout')] - data[:, RULES.index('two')]
        print('Rollout minus two:', change.mean(),
              'SE:', change.std(ddof=1) / len(change)**.5)
        print('Worse than standard:', (gains < -1e-9).sum(0))

        if opponent == model and data[:, RULES.index('full')].mean():
            print('Fraction of available gain:', data[:, 1:].mean(0)
                  / data[:, RULES.index('full')].mean())


if __name__ == '__main__':
    main()
