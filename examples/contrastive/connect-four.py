#!/usr/bin/env python3

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from itertools import product
from math import exp, inf
from operator import itemgetter
from random import Random
from sys import stdout

from jsonlines import Writer
from pigames import (
    ConnectFourEngine,
    ContrastiveEngine,
    matches,
    ReplyContrastiveEngine,
    WrapperEngine,
)

COLUMNS = 3, 2, 4, 1, 5, 0, 6


def sign(value):
    return (value > 0) - (value < 0)


def plies(count, score):
    stone = 22 - abs(score)
    first_wins = (score > 0) == (count % 2 == 0)

    if first_wins:
        return 2 * stone - 1 - count

    return 2 * stone - count


@dataclass
class ScoreEngine(ConnectFourEngine):
    seed: int | None = None

    def __post_init__(self):
        self._random = Random(self.seed)

    def scores(self):
        if self.result() is not None:
            return []

        scores = self.SOLVER.get_all_move_scores(self._position)

        return [(i, scores[i]) for i in COLUMNS if scores[i] is not None]

    def value(self, score):
        return score

    def actions(self):
        actions = [(str(i), self.value(score)) for i, score in self.scores()]

        if self.seed is not None:
            self._random.shuffle(actions)

        actions.sort(key=itemgetter(1), reverse=True)

        return actions


@dataclass
class OutcomeEngine(ScoreEngine):
    def actions(self):
        return [(action, sign(score)) for action, score in super().actions()]


@dataclass
class HorizonEngine(ScoreEngine):
    horizon: float = 0

    def value(self, score):
        if plies(self._position.get_moves(), score) > self.horizon:
            return 0

        return sign(score)


@dataclass
class SoftmaxEngine(ScoreEngine):
    temperature: float = 1

    def actions(self):
        scores = self.scores()

        if not scores:
            return []

        max_score = max(score for _, score in scores)
        columns = []
        weights = []

        for i, score in scores:
            columns.append(i)
            weights.append(exp((score - max_score) / self.temperature))

        column = self._random.choices(columns, weights)[0]

        return [(str(column), 0)]


@dataclass
class SafeEngine(OutcomeEngine):
    def actions(self):
        actions = super().actions()
        shares = []

        for action, value in actions:
            if value < actions[0][1]:
                break

            self.play(action)

            replies = super().actions()

            self.undo()

            safe = sum(v == replies[0][1] for _, v in replies)

            shares.append((action, safe / len(replies) if replies else 1))

        shares.sort(key=itemgetter(1))

        return shares


@dataclass
class NegatedEngine(WrapperEngine):
    def actions(self):
        return [(action, -value) for action, value in super().actions()]


def parse_args():
    parser = ArgumentParser()

    parser.add_argument(
        'rule',
        choices=(
            'first',
            'random',
            'distance',
            'safe',
            'value',
            'sum',
            'reply',
        ),
    )
    parser.add_argument('amateur_horizon', type=int)
    parser.add_argument('opponent', choices=('centre', 'random', 'softmax'))
    parser.add_argument('opponent_level', type=float)
    parser.add_argument('openings_count', type=int)
    parser.add_argument('seed', type=int)
    parser.add_argument('matches_count', type=int)

    return parser.parse_args()


def main():
    args = parse_args()

    match args.rule:
        case 'first':
            expert = ConnectFourEngine()
        case 'random':
            expert = HorizonEngine(seed=args.seed, horizon=inf)
        case 'distance':
            expert = ScoreEngine()
        case 'safe':
            expert = SafeEngine()
        case 'value':
            expert = ContrastiveEngine(
                OutcomeEngine(),
                HorizonEngine(horizon=args.amateur_horizon),
                0,
            )
        case 'sum':
            expert = ContrastiveEngine(
                OutcomeEngine(),
                NegatedEngine(HorizonEngine(horizon=args.amateur_horizon)),
                0,
            )
        case 'reply':
            expert = ReplyContrastiveEngine(
                OutcomeEngine(),
                HorizonEngine(horizon=args.amateur_horizon),
                OutcomeEngine(),
                0,
            )

    match args.opponent:
        case 'centre':
            opponent = HorizonEngine(horizon=int(args.opponent_level))
        case 'random':
            opponent = HorizonEngine(
                seed=args.seed,
                horizon=int(args.opponent_level),
            )
        case 'softmax':
            opponent = SoftmaxEngine(
                seed=args.seed,
                temperature=args.opponent_level,
            )

    openings = list(product(map(str, COLUMNS), repeat=args.openings_count))

    Random(args.seed).shuffle(openings)

    engines = expert, opponent
    writer = Writer(stdout, flush=True)

    for m in matches(engines, args.matches_count, openings, progress=False):
        writer.write(asdict(m))


if __name__ == '__main__':
    main()
