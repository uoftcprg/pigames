from dataclasses import dataclass
from math import inf
from operator import itemgetter

from pigames.engines import Engine


@dataclass
class ContrastiveEngine(Engine):
    expert: Engine
    amateur: Engine
    delta: float

    def connect(self):
        self.expert.connect()
        self.amateur.connect()

    def disconnect(self):
        self.expert.disconnect()
        self.amateur.disconnect()

    def reset(self):
        self.expert.reset()
        self.amateur.reset()

    def observe(self):
        observation = self.expert.observe()

        assert observation == self.amateur.observe()

        return observation

    def actions(self):
        expert_values = dict(self.expert.actions())

        if not expert_values:
            return []

        amateur_values = dict(self.amateur.actions())
        min_amateur_value = min(amateur_values.values())
        threshold = max(expert_values.values()) - self.delta
        actions = []

        for action, value in expert_values.items():
            if value < threshold:
                continue

            value -= amateur_values.get(action, min_amateur_value)

            actions.append((action, value))

        assert actions

        actions.sort(key=itemgetter(1), reverse=True)

        return actions

    def play(self, action):
        self.expert.play(action)
        self.amateur.play(action)

    def undo(self):
        self.expert.undo()
        self.amateur.undo()

    def result(self):
        result = self.expert.result()

        assert result == self.amateur.result()

        return result


@dataclass
class ReplyContrastiveEngine(Engine):
    expert: Engine
    amateur: Engine
    judge: Engine
    delta: float
    mate: float = inf

    def connect(self):
        self.expert.connect()
        self.amateur.connect()
        self.judge.connect()

    def disconnect(self):
        self.expert.disconnect()
        self.amateur.disconnect()
        self.judge.disconnect()

    def reset(self):
        self.expert.reset()
        self.amateur.reset()
        self.judge.reset()

    def observe(self):
        observation = self.expert.observe()

        assert observation == self.amateur.observe() == self.judge.observe()

        return observation

    def _value(self, action, value):
        self.amateur.play(action)

        replies = self.amateur.actions()

        self.amateur.undo()

        if not replies:
            return value

        self.judge.play(action)
        self.judge.play(replies[0][0])

        answers = self.judge.actions()

        if answers:
            value = answers[0][1]
        else:
            first, second = self.judge.result()
            value = 0 if first == second else -inf

        self.judge.undo()
        self.judge.undo()

        return value

    def actions(self):
        actions = self.expert.actions()

        if not actions:
            return []

        max_value = actions[0][1]
        threshold = max_value - self.delta
        actions = [(a, v) for a, v in actions if v >= threshold]

        if abs(max_value) > self.mate or len(actions) == 1:
            return actions[:1]

        actions = [(a, self._value(a, v)) for a, v in actions]

        actions.sort(key=itemgetter(1), reverse=True)

        return actions

    def play(self, action):
        self.expert.play(action)
        self.amateur.play(action)
        self.judge.play(action)

    def undo(self):
        self.expert.undo()
        self.amateur.undo()
        self.judge.undo()

    def result(self):
        result = self.expert.result()

        assert result == self.amateur.result() == self.judge.result()

        return result
