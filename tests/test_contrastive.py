from math import inf
from pathlib import Path
from unittest import TestCase, main

from chess.engine import Limit
from pigames import (
    ChessEngine,
    ContrastiveEngine,
    matches,
    ReplyContrastiveEngine,
    TicTacToeEngine,
    WorstEngine,
)
import numpy as np


class ContrastiveEngineTestCase(TestCase):
    ENGINE_PATH = (
        Path(__file__).parent.parent
        / 'engines'
        / 'chess'
        / 'stockfish'
    )
    MULTI_PV = 3
    EXPERT_NODES = 10000
    AMATEUR_DEPTH = 1
    DELTA = 0.1
    MATCHES_COUNT = 1

    def test_perfect_play(self):
        expert = ChessEngine(
            self.ENGINE_PATH,
            self.MULTI_PV,
            Limit(nodes=self.EXPERT_NODES),
        )
        contrastive = ContrastiveEngine(
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(nodes=self.EXPERT_NODES),
            ),
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(depth=self.AMATEUR_DEPTH),
            ),
            self.DELTA,
        )

        expert.connect()
        self.addCleanup(expert.disconnect)
        contrastive.connect()
        self.addCleanup(contrastive.disconnect)

        engines = expert, contrastive
        assertions = self.assertGreaterEqual, self.assertLessEqual

        for m in matches(engines, self.MATCHES_COUNT, progress=False):
            assertions[0](*m.result)

            assertions = assertions[::-1]

    def test_imperfect_play(self):
        contrastive = ContrastiveEngine(
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(nodes=self.EXPERT_NODES),
            ),
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(depth=self.AMATEUR_DEPTH),
            ),
            self.DELTA,
        )
        amateur = ChessEngine(
            self.ENGINE_PATH,
            self.MULTI_PV,
            Limit(depth=self.AMATEUR_DEPTH),
        )

        contrastive.connect()
        self.addCleanup(contrastive.disconnect)
        amateur.connect()
        self.addCleanup(amateur.disconnect)

        engines = contrastive, amateur
        result = 1, 0

        for m in matches(engines, self.MATCHES_COUNT, progress=False):
            np.testing.assert_allclose(m.result, result)

    ACTIONS = '0', '4', '8'

    def test_undo(self):
        engine = ContrastiveEngine(
            TicTacToeEngine(),
            WorstEngine(TicTacToeEngine()),
            self.DELTA,
        )

        engine.reset()

        observations = []

        for action in self.ACTIONS:
            observations.append(engine.observe())
            engine.play(action)

        for observation in reversed(observations):
            engine.undo()

            self.assertEqual(engine.observe(), observation)


class ReplyContrastiveEngineTestCase(TestCase):
    ENGINE_PATH = (
        Path(__file__).parent.parent
        / 'engines'
        / 'chess'
        / 'stockfish'
    )
    MULTI_PV = 3
    EXPERT_NODES = 10000
    AMATEUR_DEPTH = 1
    DELTA = 10
    MATE = ChessEngine.MATE_SCORE / 2
    MATCHES_COUNT = 1

    def test_actions(self):
        engine = ReplyContrastiveEngine(
            TicTacToeEngine(),
            WorstEngine(TicTacToeEngine()),
            TicTacToeEngine(),
            0,
        )

        def actions(*opening):
            engine.reset()

            for action in opening:
                engine.play(action)

            observation = engine.observe()
            actions = engine.actions()

            self.assertEqual(engine.observe(), observation)

            return actions

        self.assertEqual(
            actions('7'),
            [('4', 1), ('6', 1), ('8', 1), ('1', 0.5)],
        )
        self.assertEqual(
            actions('0', '1', '6'),
            [('3', 1), ('4', 1), ('7', 1), ('8', 0.5), ('5', 0), ('2', -inf)],
        )
        self.assertEqual(
            actions('0', '1', '6', '2'),
            [('3', 1), ('4', 1), ('5', 1), ('7', 1), ('8', 1)],
        )

        engine.mate = 0.75

        self.assertEqual(actions('0', '1', '6', '2'), [('3', 1)])

    def test_perfect_play(self):
        expert = ChessEngine(
            self.ENGINE_PATH,
            self.MULTI_PV,
            Limit(nodes=self.EXPERT_NODES),
        )
        contrastive = ReplyContrastiveEngine(
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(nodes=self.EXPERT_NODES),
            ),
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(depth=self.AMATEUR_DEPTH),
            ),
            ChessEngine(
                self.ENGINE_PATH,
                limit=Limit(nodes=self.EXPERT_NODES),
            ),
            self.DELTA,
            self.MATE,
        )

        expert.connect()
        self.addCleanup(expert.disconnect)
        contrastive.connect()
        self.addCleanup(contrastive.disconnect)

        engines = expert, contrastive
        assertions = self.assertGreaterEqual, self.assertLessEqual

        for m in matches(engines, self.MATCHES_COUNT, progress=False):
            assertions[0](*m.result)

            assertions = assertions[::-1]

    def test_imperfect_play(self):
        contrastive = ReplyContrastiveEngine(
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(nodes=self.EXPERT_NODES),
            ),
            ChessEngine(
                self.ENGINE_PATH,
                self.MULTI_PV,
                Limit(depth=self.AMATEUR_DEPTH),
            ),
            ChessEngine(
                self.ENGINE_PATH,
                limit=Limit(nodes=self.EXPERT_NODES),
            ),
            self.DELTA,
            self.MATE,
        )
        amateur = ChessEngine(
            self.ENGINE_PATH,
            self.MULTI_PV,
            Limit(depth=self.AMATEUR_DEPTH),
        )

        contrastive.connect()
        self.addCleanup(contrastive.disconnect)
        amateur.connect()
        self.addCleanup(amateur.disconnect)

        engines = contrastive, amateur
        result = 1, 0

        for m in matches(engines, self.MATCHES_COUNT, progress=False):
            np.testing.assert_allclose(m.result, result)

    ACTIONS = '0', '4', '8'

    def test_undo(self):
        engine = ReplyContrastiveEngine(
            TicTacToeEngine(),
            WorstEngine(TicTacToeEngine()),
            TicTacToeEngine(),
            self.DELTA,
        )

        engine.reset()

        observations = []

        for action in self.ACTIONS:
            observations.append(engine.observe())
            engine.play(action)

        for observation in reversed(observations):
            engine.undo()

            self.assertEqual(engine.observe(), observation)


if __name__ == '__main__':
    main()
