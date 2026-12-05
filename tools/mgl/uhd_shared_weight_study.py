"""An eight-second terrace study. Follow the vessel, then reveal who receives it."""
import kit
from s08 import Scene


class SharedWeight(Scene):
    def __init__(self, stage, cfg):
        super().__init__(stage, cfg)
        self.study_camera = kit.Track([
            dict(t=33.76, pos=[-3.97, -1.68, 1.92], look=[-3.49, -1.67, .62],
                 focus=1.35, fov=38, blur=.51),
            dict(t=35.18, pos=[-3.84, -1.51, 2.16], look=[-3.38, -1.61, .61],
                 focus=1.6, fov=37, blur=.47),
            dict(t=37.39, pos=[-3.41, -1.31, 2.50], look=[-3.26, -1.58, .54],
                 focus=1.98, fov=43, blur=.39),
            dict(t=40.04, pos=[-2.96, -1.19, 2.91], look=[-3.16, -1.61, .51],
                 focus=2.44, fov=45, blur=.36),
            dict(t=41.76, pos=[-2.82, -1.16, 3.07], look=[-3.12, -1.63, .46],
                 focus=2.66, fov=46, blur=.36),
        ])

    def lens(self, t, aspect, jitter):
        return kit.lens_at(self.study_camera, t, aspect, jitter)


if __name__ == "__main__":
    kit.render("s08", SharedWeight)
