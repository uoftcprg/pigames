#!/usr/bin/env python3

from argparse import ArgumentParser
from pathlib import Path
from sys import stdin, stdout

from chess.engine import Limit
from jsonlines import Reader, Writer
from pigames import ChessEngine, ContrastiveEngine


def parse_args():
    parser = ArgumentParser()

    parser.add_argument('engine_path', type=Path)
    parser.add_argument('multi_pv', type=int)
    parser.add_argument('expert_depth', type=int)
    parser.add_argument('amateur_depth', type=int)
    parser.add_argument('delta', type=float)

    return parser.parse_args()


def main():
    args = parse_args()
    contrastive = ContrastiveEngine(
        ChessEngine(
            args.engine_path,
            args.multi_pv,
            Limit(depth=args.expert_depth),
        ),
        ChessEngine(
            args.engine_path,
            args.multi_pv,
            Limit(depth=args.amateur_depth),
        ),
        args.delta,
    )

    contrastive.connect()

    writer = Writer(stdout, flush=True)

    for data in Reader(stdin):
        contrastive.reset()

        for action in data['moves']:
            contrastive.play(action)

        actions = [action for action, _ in contrastive.actions()]

        writer.write(
            {'glyph': data['glyph'], 'move': data['move'], 'actions': actions},
        )

    contrastive.disconnect()


if __name__ == '__main__':
    main()
