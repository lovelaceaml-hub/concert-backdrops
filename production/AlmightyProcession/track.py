"""Map the original podium performer through the source rig into the polished shot coordinates."""

from source import song, work, np
from tools.s11_renewed import cinematography
from pathlib import Path
import subprocess as sp
from PIL import Image, ImageDraw

cinematography.install(song)
p = song.S_STAGE.COND_P
bounds = (
    np.array([[x, y, z] for x in [-0.95, 0.95] for y in [-0.22, 2.43] for z in [-0.9, 0.85]]) + p
)


# The primary note names each source time; screen motion in the handoff lags the score by six frames.
def rect(t):
    q = t - 0.1
    if q < 2.1 or q >= 254.07 or song.globe_view(q):
        return (0, 0, 0, 0)
    cam = song.CAMERA.state(q)
    xy, z = cam.project(bounds)
    if np.min(z) < 0.2:
        return (0, 0, 0, 0)
    xy[:, 1] = 1 - xy[:, 1]
    a, b = xy.min(0), xy.max(0)
    if np.any(a > 1.02) or np.any(b < -0.02):
        return (0, 0, 0, 0)
    return (*a, *b)


if __name__ == "__main__":
    import sys

    if "--proof" in sys.argv:
        src = next((Path.home() / "Downloads").glob("Almighty God*Handoff Review.mp4"))
        moments = [
            16,
            24,
            28,
            34,
            40,
            60,
            79,
            84,
            97,
            107,
            112,
            160.95,
            164,
            185,
            209,
            219,
            241,
            246,
            250,
            253,
        ]
        out = Image.new("RGB", (1200, 5 * 191))
        for i, t in enumerate(moments):
            raw = sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-ss",
                    str(t),
                    "-threads",
                    "2",
                    "-i",
                    str(src),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=600:338",
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
            im = Image.frombytes("RGB", (600, 338), raw)
            a, b, c, d = rect(t)
            draw = ImageDraw.Draw(im)
            if c > a:
                draw.rectangle(
                    (a * 600 - 1, b * 338 - 1, c * 600 + 1, d * 338 + 1), outline="#22FF33", width=2
                )
            ix, iy = i % 4 * 300, i // 4 * 191
            out.paste(im.resize((300, 169)), (ix, iy))
            ImageDraw.Draw(out).text((ix + 4, iy + 170), str(t) + " s", fill="white")
        out.save(work / "projected.jpg", quality=94)
    else:
        a = np.array([rect(i / 60) for i in range(16500)], "f4")
        a.tofile(work / "screen.f32")
