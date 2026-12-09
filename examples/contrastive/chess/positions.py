#!/usr/bin/env python3

from argparse import ArgumentParser
from random import Random

from chess import Board, Piece, SQUARES

MATERIALS = (
    'KRPvKR',
    'KQPvKQ',
    'KBPvKB',
    'KNPvKN',
    'KBPvKN',
    'KNPvKB',
    'KPPvKP',
    'KRPvKB',
    'KRPvKN',
    'KBPvKR',
    'KNPvKR',
    'KRBvKR',
    'KRNvKR',
    'KRPvKQ',
    'KQvKR',
    'KRvKP',
    'KQvKP',
    'KPvKP',
)


def sample(material, random):
    sides = material.split('v')

    random.shuffle(sides)

    symbols = sides[0] + sides[1].lower()

    while True:
        board = Board(None)

        for symbol, square in zip(symbols, random.sample(SQUARES, 64)):
            board.set_piece_at(square, Piece.from_symbol(symbol))

        if (
                board.is_valid()
                and not board.is_check()
                and not board.is_game_over()
                and not any(map(board.is_capture, board.legal_moves))
        ):
            return board.fen()


def parse_args():
    parser = ArgumentParser()

    parser.add_argument('count', type=int)
    parser.add_argument('seed', type=int)

    return parser.parse_args()


def main():
    args = parse_args()
    random = Random(args.seed)

    for material in MATERIALS:
        for _ in range(args.count):
            print(sample(material, random))


if __name__ == '__main__':
    main()
