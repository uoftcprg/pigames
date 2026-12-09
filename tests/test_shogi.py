from pathlib import Path
from unittest import TestCase, main

from pigames import matches, ShogiEngine
import numpy as np


class ShogiEngineTestCase(TestCase):
    OPENINGS_PATH = (
        Path(__file__).parent.parent
        / 'engines'
        / 'shogi'
        / 'start_sfens_ply24.txt'
    )

    def test_openings(self):
        with open(self.OPENINGS_PATH) as file:
            openings = ShogiEngine.openings(file)

            self.assertEqual(
                next(openings),
                (
                    (
                        'sfen +'
                        'Bn1g2s1l/'
                        '2skg2r1/'
                        'ppppp1n1p/'
                        '5bpp1/'
                        '5p1P1/'
                        '2P6/'
                        'PP1PP1P1P/'
                        '1SK2S1R1/'
                        'LN1G1G1NL '
                        'w Lp 24'
                    ),
                    None,
                ),
            )
            self.assertEqual(len(list(openings)), 30052)

    ENGINE_PATH = (
        Path(__file__).parent.parent
        / 'engines'
        / 'shogi'
        / 'YaneuraOu'
    )
    OPTIONS = {
        'Threads': 1,
        'FV_SCALE': 24,
        'BookFile': 'no_book',
        'EnteringKingRule': 'NoEnteringKing',
        'MaxMovesToDraw': ShogiEngine.MAX_MOVES,
    }
    DEPTH = 8
    MIN_DEPTH = 1
    MATCHES_COUNT = 1

    def test_rules(self):
        engine = ShogiEngine(self.ENGINE_PATH, options=self.OPTIONS)

        def result(*actions):
            engine.reset()

            for action in actions:
                engine.play(action)

            return engine.result()

        engine.connect()
        self.addCleanup(engine.disconnect)

        cycle = '5i5h', '5a5b', '5h5i', '5b5a'

        self.assertIsNone(result(*cycle * 2))
        self.assertEqual(result(*cycle * 3), (0.5, 0.5))

        rook = 'sfen 8k/9/6R2/9/9/9/9/9/K8 b - 1'
        checks = '3c3a', *('1a1b', '3a3b', '1b1a', '3b3a') * 3

        self.assertIsNone(result(rook, *checks[:-1]))
        self.assertEqual(result(rook, *checks), (0, 1))

        self.assertEqual(result('sfen 8k/8G/8P/9/9/9/9/9/K8 w - 1'), (0, 1))

        board = 'lnsgkgsnl/1r5b1/ppppppppp/9/9/9/PPPPPPPPP/1B5R1/LNSGKGSNL'

        self.assertIsNone(result(f'sfen {board} b - 256'))
        self.assertEqual(result(f'sfen {board} b - 256', '7g7f'), (0.5, 0.5))
        self.assertRaises(ValueError, result, '5a5b')

    def test_perfect_play(self):
        engine1 = ShogiEngine(
            self.ENGINE_PATH,
            limit={'depth': self.DEPTH},
            options=self.OPTIONS,
        )
        engine2 = ShogiEngine(
            self.ENGINE_PATH,
            limit={'depth': self.DEPTH},
            options=self.OPTIONS,
        )

        engine1.connect()
        self.addCleanup(engine1.disconnect)
        engine2.connect()
        self.addCleanup(engine2.disconnect)

        engines = engine1, engine2
        ms = list(matches(engines, self.MATCHES_COUNT, progress=False))

        for m1, m2 in zip(ms[::2], ms[1::2]):
            self.assertEqual(m1.result, m2.result[::-1])

    def test_imperfect_play(self):
        strong = ShogiEngine(
            self.ENGINE_PATH,
            limit={'depth': self.DEPTH},
            options=self.OPTIONS,
        )
        weak = ShogiEngine(
            self.ENGINE_PATH,
            limit={'depth': self.MIN_DEPTH},
            options=self.OPTIONS,
        )

        strong.connect()
        self.addCleanup(strong.disconnect)
        weak.connect()
        self.addCleanup(weak.disconnect)

        engines = strong, weak
        result = 1, 0

        for m in matches(engines, self.MATCHES_COUNT, progress=False):
            np.testing.assert_allclose(m.result, result)

    ACTIONS = '7g7f', '3c3d', '8h2b+', '3a2b'

    def test_undo(self):
        engine = ShogiEngine(self.ENGINE_PATH, options=self.OPTIONS)

        engine.connect()
        self.addCleanup(engine.disconnect)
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
