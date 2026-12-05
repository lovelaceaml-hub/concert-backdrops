"""Cloud-only sampling reel for the Song 8 editorial review."""
import math

import kit
from s08 import Scene as Song


class Scene(Song):
    def __init__(self, stage, cfg):
        super().__init__(stage, cfg)
        self.starts = cfg["review"]["starts"]
        self.duration = cfg["review"]["duration"]
        self.half_frame = .5 / stage.fps

    def original_time(self, t):
        clip = min(len(self.starts) - 1, max(0, math.floor((t + self.half_frame) / self.duration)))
        return self.starts[clip] + t - clip * self.duration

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
