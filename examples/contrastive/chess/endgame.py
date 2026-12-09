#!/usr/bin/env python3

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from operator import itemgetter
from pathlib import Path
from random import Random
from sys import stdout
from typing import ClassVar

from chess import Board, Move, STARTING_FEN
from chess.engine import Limit
from chess.syzygy import open_tablebase
from jsonlines import Writer
from pigames import (
    ChessEngine,
    ContrastiveEngine,
    matches,
    ReplyContrastiveEngine,
    WrapperEngine,
)

MULTI_PV = 256
WIN = 1000


@dataclass
class EndgameEngine(ChessEngine):
    FEN: ClassVar[str] = STARTING_FEN

    def reset(self):
        super().reset()

        self._board = Board(self.FEN)

    def result(self):
        result = super().result()

        return result if Board(self.FEN).turn else result[::-1]


@dataclass
class TablebaseEngine(EndgameEngine):
    tablebase_path: Path | None = None
    seed: int | None = None

    def connect(self):
        super().connect()

        self._tablebase = open_tablebase(self.tablebase_path)
        self._random = Random(self.seed)

    def disconnect(self):
        super().disconnect()
        self._tablebase.close()

    def value(self, action):
        board = self._board.copy()
        move = Move.from_uci(action)
        zeroing = board.is_zeroing(move)

        board.push(move)

        if board.is_checkmate():
            return WIN

        if board.is_game_over(claim_draw=True):
            return 0

        opponent_dtz = self._tablebase.probe_dtz(board)
        clock = board.halfmove_clock

        if -100 <= opponent_dtz < 0 and clock - opponent_dtz <= 98:
            return WIN - (1 if zeroing else 1 - opponent_dtz)

        if 0 < opponent_dtz <= 100 and clock + opponent_dtz <= 100:
            return -1

        return 0

    def actions(self):
        if self._board.is_game_over(claim_draw=True):
            return []

        if self.seed is None:
            actions = [action for action, _ in super().actions()]
        else:
            actions = [str(move) for move in self._board.legal_moves]

            self._random.shuffle(actions)

        actions = [(action, self.value(action)) for action in actions]

        actions.sort(key=itemgetter(1), reverse=True)

        return actions


@dataclass
class NegatedEngine(WrapperEngine):
    def actions(self):
        return [(action, -value) for action, value in super().actions()]


def parse_args():
    parser = ArgumentParser()

    parser.add_argument('engine_path', type=Path)
    parser.add_argument('tablebase_path', type=Path)
    parser.add_argument(
        'rule',
        choices=('random', 'search', 'value', 'sum', 'reply'),
    )
    parser.add_argument('expert_depth', type=int)
    parser.add_argument('amateur_depth', type=int)
    parser.add_argument('opponent_depth', type=int)
    parser.add_argument('positions_path', type=Path)
    parser.add_argument('seed', type=int)
    parser.add_argument('matches_count', type=int)

    return parser.parse_args()


def main():
    args = parse_args()

    def tablebase(seed=None):
        return TablebaseEngine(
            args.engine_path,
            MULTI_PV,
            Limit(depth=args.expert_depth),
            args.tablebase_path,
            seed,
        )

    def amateur(multi_pv=MULTI_PV):
        return EndgameEngine(
            args.engine_path,
            multi_pv,
            Limit(depth=args.amateur_depth),
        )

    match args.rule:
        case 'random':
            expert = tablebase(args.seed)
        case 'search':
            expert = tablebase()
        case 'value':
            expert = ContrastiveEngine(tablebase(), amateur(), 0)
        case 'sum':
            expert = ContrastiveEngine(
                tablebase(),
                NegatedEngine(amateur()),
                0,
            )
        case 'reply':
            expert = ReplyContrastiveEngine(
                tablebase(),
                amateur(multi_pv=1),
                tablebase(args.seed),
                0,
            )

    opponent = EndgameEngine(
        args.engine_path,
        1,
        Limit(depth=args.opponent_depth),
    )

    with open(args.positions_path) as file:
        positions = file.read().splitlines()

    Random(args.seed).shuffle(positions)

    expert.connect()
    opponent.connect()

    engines = expert, opponent
    writer = Writer(stdout, flush=True)

    for fen in positions[:args.matches_count]:
        EndgameEngine.FEN = fen

        for m in matches(engines, 1, progress=False, reconnect=True):
            writer.write({'fen': fen, **asdict(m)})

    expert.disconnect()
    opponent.disconnect()


if __name__ == '__main__':
    main()
