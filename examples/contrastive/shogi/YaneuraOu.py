#!/usr/bin/env python3

from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path
from random import seed, shuffle
from sys import stdout

from jsonlines import Writer
from pigames import ContrastiveEngine, matches, ShogiEngine

OPTIONS = {
    'Threads': 1,
    'FV_SCALE': 24,
    'BookFile': 'no_book',
    'EnteringKingRule': 'NoEnteringKing',
    'MaxMovesToDraw': ShogiEngine.MAX_MOVES,
}


def parse_args():
    parser = ArgumentParser()

    parser.add_argument('engine_path', type=Path)
    parser.add_argument('multi_pv', type=int)
    parser.add_argument('expert_depth', type=int)
    parser.add_argument('amateur_depth', type=int)
    parser.add_argument('opponent_depth', type=int)
    parser.add_argument('delta', type=float)
    parser.add_argument('openings_path', type=Path)
    parser.add_argument('seed', type=int)
    parser.add_argument('matches_count', type=int)

    return parser.parse_args()


def main():
    args = parse_args()
    contrastive = ContrastiveEngine(
        ShogiEngine(
            args.engine_path,
            args.multi_pv,
            {'depth': args.expert_depth},
            options=OPTIONS,
        ),
        ShogiEngine(
            args.engine_path,
            args.multi_pv,
            {'depth': args.amateur_depth},
            options=OPTIONS,
        ),
        args.delta,
    )
    opponent = ShogiEngine(
        args.engine_path,
        args.multi_pv,
        {'depth': args.opponent_depth},
        options=OPTIONS,
    )

    with open(args.openings_path) as file:
        openings = list(ShogiEngine.openings(file))

    seed(args.seed)
    shuffle(openings)

    contrastive.connect()
    opponent.connect()

    engines = contrastive, opponent
    writer = Writer(stdout, flush=True)

    for m in matches(engines, args.matches_count, openings, reconnect=True):
        writer.write(asdict(m))

    contrastive.disconnect()
    opponent.disconnect()


if __name__ == '__main__':
    main()
