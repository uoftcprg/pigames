from pathlib import Path
from unittest import TestCase, main

from chess.engine import Limit
from pigames import ChessEngine, ContrastiveEngine, matches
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


if __name__ == '__main__':
    main()
