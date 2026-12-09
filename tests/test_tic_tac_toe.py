from unittest import TestCase, main

from pigames import elo, matches, TicTacToeEngine, WorstEngine
import numpy as np


class TicTacToeTestCase(TestCase):
    OPENINGS_LENGTH = 4

    def test_openings(self):
        book = TicTacToeEngine().openings(self.OPENINGS_LENGTH)

        self.assertEqual(next(book), ('0', '4', '1', '2'))
        self.assertEqual(next(book), ('0', '4', '2', '1'))
        self.assertEqual(len(list(book)), 286)

    MATCHES_COUNT = 5

    def test_perfect_play(self):
        engine1 = TicTacToeEngine()
        engine2 = TicTacToeEngine()

        engine1.connect()
        self.addCleanup(engine1.disconnect)
        engine2.connect()
        self.addCleanup(engine2.disconnect)

        engines = engine1, engine2
        result = 0.5, 0.5

        for m in matches(engines, self.MATCHES_COUNT, progress=False):
            np.testing.assert_allclose(m.result, result)

            result = result[::-1]

        result = 1, 0

        for m in matches(
                engines,
                self.MATCHES_COUNT,
                [['0', '4', '8', '2'], ['0', '2']],
                progress=False,
        ):
            np.testing.assert_allclose(m.result, result)

            result = result[::-1]

    def test_imperfect_play(self):
        strong = TicTacToeEngine()
        weak = WorstEngine(TicTacToeEngine())

        strong.connect()
        self.addCleanup(strong.disconnect)
        weak.connect()
        self.addCleanup(weak.disconnect)

        engines = strong, weak

        self.assertEqual(
            str(elo(matches(engines, self.MATCHES_COUNT, progress=False))),
            'Elo difference: inf +/- nan, LOS: 99.9 %, DrawRatio: 0.0 %',
        )

    ACTIONS = '0', '4', '8'

    def test_undo(self):
        engine = TicTacToeEngine()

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
