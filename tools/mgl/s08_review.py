"""Render only the revised ranges of the silent preview for Song 8."""
from bisect import bisect_right
from itertools import accumulate

import kit
from s08 import Scene as Song


class Scene(Song):
    def __init__(self, stage, cfg):
        super().__init__(stage, cfg)
        spans = cfg["review"]["spans"]
        self.fps = stage.fps
        self.offsets = [0, *accumulate(last-first for first, last in spans)]
        self.shifts = [first - dest for (first, _), dest in zip(spans, self.offsets)]

    def original_time(self, t):
        i = max(0, bisect_right(self.offsets[:-1], t * self.fps + .5) - 1)
        return t + self.shifts[i] / self.fps

    def lens(self, t, aspect, jitter):
        return super().lens(self.original_time(t), aspect, jitter)

    def draw(self, stage, lens, t, mirror):
        super().draw(stage, lens, self.original_time(t), mirror)

    def air(self, stage, lens, t):
        super().air(stage, lens, self.original_time(t))

    def over(self, stage, t):
        super().over(stage, self.original_time(t))

    def grade(self, t):
        return super().grade(self.original_time(t))


if __name__ == "__main__":
    kit.render("s08_review", Scene)
