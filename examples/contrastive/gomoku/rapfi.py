#!/usr/bin/env python3

from argparse import ArgumentParser
from dataclasses import asdict
from glob import glob
from pathlib import Path
from random import seed, shuffle
from sys import stdout

from jsonlines import Writer
from pigames import ContrastiveEngine, GomokuEngine, matches, RapfiEngine


def parse_args():
    parser = ArgumentParser()

    parser.add_argument('engine_path', type=Path)
    parser.add_argument('count', type=int)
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
        RapfiEngine(args.engine_path, args.count, args.expert_depth),
        RapfiEngine(args.engine_path, args.count, args.amateur_depth),
        args.delta,
    )
    opponent = RapfiEngine(args.engine_path, args.count, args.opponent_depth)
    openings = []

    for pathname in sorted(glob(str(args.openings_path))):
        with open(pathname) as file:
            openings.extend(GomokuEngine.openings(file))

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
