"""Strategy that the process of a run can import."""

from bb_bench import Answer


class Echo:
    def __init__(self):
        self.learned = 0

    def fit(self, examples, *, seed):
        self.learned = len(examples)

    def predict(self, data, *, seed):
        return Answer(self.learned)
