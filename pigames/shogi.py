from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, KW_ONLY
from hashlib import sha256
from itertools import starmap
from operator import itemgetter
from pathlib import Path
from subprocess import PIPE, Popen
from typing import Any, ClassVar

from cshogi import Board

from pigames.engines import Engine


@dataclass
class ShogiEngine(Engine):
    MATE_SCORE: ClassVar[int] = 100000
    MAX_MOVES: ClassVar[int] = 256
    REPETITION_COUNT: ClassVar[int] = 4
    engine_path: Path
    multi_pv: int = 1
    limit: dict[str, int] = field(default_factory=dict)
    _: KW_ONLY
    options: dict[str, Any] = field(default_factory=dict)
    hash: Callable[[str], str] = lambda key: sha256(key.encode()).hexdigest()
    _engine: Any = field(init=False)
    _board: Board = field(init=False, default_factory=Board)
    _position: str = field(init=False, default='startpos')
    _first: int = field(init=False, default=0)
    _moves: list[str] = field(init=False, default_factory=list)
    _history: list[tuple[str, bool]] = field(init=False, default_factory=list)

    @classmethod
    def openings(cls, file):
        for line in file:
            yield line.strip(), None

    def connect(self):
        self._engine = Popen(
            [str(self.engine_path)],
            stdin=PIPE,
            stdout=PIPE,
            text=True,
        )

        self._usi('usi', 'usiok')

        for name, value in (self.options | {'MultiPV': self.multi_pv}).items():
            self._usi(f'setoption name {name} value {value}')

    def disconnect(self):
        self._engine.kill()
        self._engine.communicate()

    def _usi(self, command, end=None):
        self._engine.stdin.write(command + '\n')
        self._engine.stdin.flush()
        lines = []

        while end is not None and not (lines and lines[-1].startswith(end)):
            line = self._engine.stdout.readline()

            if not line:
                raise EOFError('engine exited')

            lines.append(line)

        return lines

    def _start(self, position):
        self._board = Board()

        if position.startswith('sfen '):
            self._board.set_sfen(position.removeprefix('sfen '))

        self._position = position
        self._first = self._board.turn
        self._moves = []
        self._history = [self._state()]

    def _state(self):
        position = self._board.sfen().rsplit(' ', 1)[0]

        return position, self._board.is_check()

    def reset(self):
        self._usi('isready', 'readyok')
        self._usi('usinewgame')
        self._start('startpos')

    def observe(self):
        position, _ = self._history[-1]
        history = Counter(p for p, _ in self._history[:-1])
        history = ':'.join(starmap('{}:{}'.format, sorted(history.items())))
        observation = f'{position}:{self._board.move_number}:{history}'

        return self.hash(observation)

    def _value(self, kind, raw):
        if kind == 'cp':
            return int(raw)

        distance = int(raw.strip('+-') or self.MAX_MOVES)
        sign = -1 if raw.startswith('-') else 1

        return sign * (self.MATE_SCORE - distance)

    def actions(self):
        if self.result() is not None:
            return []

        moves = ' '.join(self._moves)
        limit = ' '.join(starmap('{} {}'.format, self.limit.items()))

        self._usi(f'position {self._position} moves {moves}')

        infos = {}

        for line in self._usi(f'go {limit}', 'bestmove'):
            tokens = line.split()

            if tokens[:1] == ['info'] and 'score' in tokens and 'pv' in tokens:
                multi_pv = (
                    tokens[tokens.index('multipv') + 1]
                    if 'multipv' in tokens
                    else '1'
                )
                infos[multi_pv] = tokens

        actions = []

        for tokens in infos.values():
            action = tokens[tokens.index('pv') + 1]
            i = tokens.index('score')
            value = self._value(*tokens[i + 1:i + 3])

            actions.append((action, value))

        actions.sort(key=itemgetter(1), reverse=True)

        return actions

    def play(self, action):
        if action is None:
            return
        elif action.startswith('sfen '):
            self._start(action)

            return

        move = self._board.move_from_usi(action)

        if not self._board.is_legal(move):
            raise ValueError('illegal move')

        self._board.push(move)
        self._moves.append(action)
        self._history.append(self._state())

    def undo(self):
        self._moves.pop()
        self._board.pop()
        self._history.pop()

    def result(self):
        position, _ = self._history[-1]
        positions = [p for p, _ in self._history]
        turn = self._board.turn

        if self._board.is_game_over():
            loser = turn
        elif positions.count(position) >= self.REPETITION_COUNT:
            first = positions.index(position)
            checks = [check for _, check in self._history[first + 1:]]

            if all(checks[::2]):
                loser = turn
            elif all(checks[1::2]):
                loser = 1 - turn
            else:
                loser = None
        elif self._board.move_number > self.MAX_MOVES:
            loser = None
        else:
            return None

        if loser is None:
            scores = 0.5, 0.5
        else:
            scores = tuple(float(color != loser) for color in range(2))

        return scores[self._first], scores[1 - self._first]
