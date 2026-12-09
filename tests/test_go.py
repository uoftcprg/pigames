from pathlib import Path
from unittest import TestCase, main

from pigames import GoEngine, GNUGoEngine, KataGoEngine, matches
import numpy as np


class GoEngineTestCase(TestCase):
    OPENINGS_PATH = (
        Path(__file__).parent.parent
        / 'lib'
        / 'fuego-code'
        / 'book'
        / 'book.dat'
    )
    OPENINGS_LENGTH = 8

    def test_openings(self):
        with open(self.OPENINGS_PATH) as file:
            openings = GoEngine.openings(file, self.OPENINGS_LENGTH)

            self.assertEqual(
                next(openings),
                ('Q4', 'Q16', 'C4', 'D16', 'C14', 'F17', 'D10', 'F3'),
            )
            self.assertEqual(
                next(openings),
                ('Q4', 'Q16', 'C4', 'D16', 'C14', 'F17', 'J3', 'C15'),
            )
            self.assertEqual(len(list(openings)), 271)


class KataGoEngineTestCase(TestCase):
    ENGINE_PATH = Path(__file__).parent.parent / 'engines' / 'go' / 'katago'
    MODEL_PATH = (
        Path(__file__).parent.parent
        / 'engines'
        / 'go'
        / 'kata1.bin.gz'
    )
    CONFIG_PATH = (
        Path(__file__).parent.parent
        / 'engines'
        / 'go'
        / 'default_gtp.cfg'
    )
    MAX_VISITS = 16
    MIN_MAX_VISITS = 1
    NUM_SEARCH_THREADS = 1
    SEED = '42'
    MATCHES_COUNT = 1

    def test_perfect_play(self):
        engine1 = KataGoEngine(
            self.ENGINE_PATH,
            self.MODEL_PATH,
            self.CONFIG_PATH,
            max_visits=self.MAX_VISITS,
            num_search_threads=self.NUM_SEARCH_THREADS,
            seed=self.SEED,
        )
        engine2 = KataGoEngine(
            self.ENGINE_PATH,
            self.MODEL_PATH,
            self.CONFIG_PATH,
            max_visits=self.MAX_VISITS,
            num_search_threads=self.NUM_SEARCH_THREADS,
            seed=self.SEED,
        )

        engine1.connect()
        self.addCleanup(engine1.disconnect)
        engine2.connect()
        self.addCleanup(engine2.disconnect)

        engines = engine1, engine2

        for _ in matches(engines, self.MATCHES_COUNT, progress=False):
            pass

    def test_imperfect_play(self):
        strong = KataGoEngine(
            self.ENGINE_PATH,
            self.MODEL_PATH,
            self.CONFIG_PATH,
            max_visits=self.MAX_VISITS,
            num_search_threads=self.NUM_SEARCH_THREADS,
            seed=self.SEED,
        )
        weak = KataGoEngine(
            self.ENGINE_PATH,
            self.MODEL_PATH,
            self.CONFIG_PATH,
            max_visits=self.MIN_MAX_VISITS,
            num_search_threads=self.NUM_SEARCH_THREADS,
            seed=self.SEED,
        )

        strong.connect()
        self.addCleanup(strong.disconnect)
        weak.connect()
        self.addCleanup(weak.disconnect)

        engines = strong, weak
        result = 1, 0

        for m in matches(engines, self.MATCHES_COUNT, progress=False):
            np.testing.assert_allclose(
                (np.array(m.result) + 0.5).clip(0, 1),
                result,
            )

    ACTIONS = 'A2', 'A1', 'B1', 'pass', 'Q16'

    def test_undo(self):
        engine = KataGoEngine(
            self.ENGINE_PATH,
            self.MODEL_PATH,
            self.CONFIG_PATH,
            max_visits=self.MAX_VISITS,
            num_search_threads=self.NUM_SEARCH_THREADS,
            seed=self.SEED,
        )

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


class GNUGoEngineTestCase(TestCase):
    ENGINE_PATH = Path(__file__).parent.parent / 'engines' / 'go' / 'gnugo'
    LEVEL = 1
    SEED = 42
    MATCHES_COUNT = 1

    def test_perfect_play(self):
        engine1 = GNUGoEngine(
            self.ENGINE_PATH,
            level=self.LEVEL,
            seed=self.SEED,
        )
        engine2 = GNUGoEngine(
            self.ENGINE_PATH,
            level=self.LEVEL,
            seed=self.SEED,
        )

        engine1.connect()
        self.addCleanup(engine1.disconnect)
        engine2.connect()
        self.addCleanup(engine2.disconnect)

        engines = engine1, engine2

        for _ in matches(engines, self.MATCHES_COUNT, progress=False):
            pass

    ACTIONS = 'A2', 'A1', 'B1', 'pass', 'Q16'

    def test_undo(self):
        engine = GNUGoEngine(
            self.ENGINE_PATH,
            level=self.LEVEL,
            seed=self.SEED,
        )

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
