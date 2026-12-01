from dataclasses import dataclass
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

    def result(self):
        result = self.expert.result()

        assert result == self.amateur.result()

        return result
