"""Three brief starlight inlays composited over the unaltered First Light performance."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE, require_success

import subprocess as sp
import numpy as np
from PIL import Image, ImageFont, ImageDraw
import moderngl as gl

folder = Path(__file__).resolve().parents[2]
out = folder / "outputs"
base = out / "First-Light-1080p60.mp4"
tmp = Path("/private/tmp/s10-inlays")
fontdir = ENGINE / "tools/mgl/type"
scenes = [
    (
        "korea",
        46,
        54,
        46.07,
        53.02,
        "REPUBLIC OF KOREA    /    2015",
        "Presidential Group Citation",
        "World Mission Society Church of God",
    ),
    (
        "us",
        102,
        108,
        103.42,
        107.76,
        "UNITED STATES",
        "President’s Volunteer Service Award",
        "World Mission Society Church of God",
    ),
    (
        "uk",
        166,
        174,
        166.49,
        172.86,
        "UNITED KINGDOM    /    2016",
        "The Queen’s Award for Voluntary Service",
        "UK Zion  ·  World Mission Society Church of God",
    ),
]
W, H = 980, 270


def ease(x):
    return min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))


def font(file, size):
    return ImageFont.truetype(str(fontdir / file), size)


def line(txt, face, pt, color, tracking=0, maxwidth=730):
    f = font(face, pt)
    while f.getlength(txt) + tracking * (len(txt) - 1) > maxwidth:
        pt -= 1
        f = font(face, pt)
    h = f.getbbox(txt)
    im = Image.new(
        "RGBA", (int(f.getlength(txt) + tracking * (len(txt) - 1)) + 12, h[3] - h[1] + 12)
    )
    d = ImageDraw.Draw(im)
    if tracking:
        x = 5
        for ch in txt:
            d.text((x, 5 - h[1]), ch, font=f, fill=color)
            x += f.getlength(ch) + tracking
    else:
        d.text((5, 5 - h[1]), txt, font=f, fill=color)
    return im


def run(cmd):
    sp.run(cmd, check=True)


C = gl.create_standalone_context(require=330)
overlay = C.framebuffer([C.texture((W, H), 4)])
final = C.framebuffer([C.texture((W, H), 4)])
quad = C.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
vs = """#version 330
in vec2 p;uniform vec4 box;out vec2 uv;void main(){uv=vec2(.5+.5*p.x,.5-.5*p.y);gl_Position=vec4((box.xy+uv*box.zw)/vec2(980.,270.)*vec2(2.,-2.)+vec2(-1.,1.),0.,1.);}"""
fs = """#version 330
uniform sampler2D layer;uniform float alpha,shadow,sweep;in vec2 uv;out vec4 c;
void main(){vec4 ink=texture(layer,uv);float a=ink.a*alpha*smoothstep(-.17,.05,sweep*1.3-uv.x*.99);c=vec4(mix(ink.rgb,vec3(.035,.025,.069),shadow),a);}"""
letters = C.program(vertex_shader=vs, fragment_shader=fs)
lq = C.vertex_array(letters, [(quad, "2f", "p")])


def texture(im):
    tx = C.texture(im.size, 4, im.tobytes())
    tx.filter = (gl.LINEAR, gl.LINEAR)
    tx.repeat_x = tx.repeat_y = False
    return tx


starvs = """#version 330
in vec2 target;in vec4 seed;uniform float scatter,t,dx,dy,intensity;out float highlight,angle,op;out vec3 tint;
void main(){float a=6.283185*seed.x;vec2 drift=vec2(cos(a)*(52.+115.*seed.y),sin(a)*(18.+45.*seed.z));
 vec2 xy=target+scatter*scatter*drift+vec2(dx,dy);
 gl_Position=vec4(xy*vec2(2./980.,-2./270.)+vec2(-1.,1.),0.,1.);
 highlight=pow(seed.w,17.);angle=.22+.15*seed.y;gl_PointSize=2.0+3.4*seed.y+15.*highlight;
 tint=mix(vec3(.62,.82,1.),vec3(1.,.78,.42),.45+.55*seed.z);
 op=intensity*(.60+.35*sin(seed.z*49.+t*(1.3+seed.x)));}"""
starfs = """#version 330
in float highlight,angle,op;in vec3 tint;out vec4 c;void main(){
 vec2 q=gl_PointCoord*2.-1.;q=mat2(cos(angle),-sin(angle),sin(angle),cos(angle))*q;
 float core=exp(-dot(q,q)*14.);float ray=exp(-abs(q.x)*39.-abs(q.y)*3.3)+exp(-abs(q.y)*41.-abs(q.x)*3.1);
 float a=clamp(op*(core+ray*highlight)*(1.-smoothstep(.72,1.,length(q))),0.,1.);
 c=vec4(mix(tint,vec3(1.,.98,.89),core*.66),a);}"""
spg = C.program(vertex_shader=starvs, fragment_shader=starfs)
un = C.program(
    vertex_shader="""#version 330
in vec2 p;out vec2 uv;void main(){gl_Position=vec4(p,0,1);uv=p*.5+.5;}""",
    fragment_shader="""#version 330
uniform sampler2D src;in vec2 uv;out vec4 c;void main(){vec4 p=texture(src,vec2(uv.x,1.-uv.y));c=vec4(p.rgb/max(.0039,p.a),p.a);}""",
)
uq = C.vertex_array(un, [(quad, "2f", "p")])


def particles(xy, rng):
    ar = np.c_[xy, rng.random((len(xy), 4))].astype("f4")
    return C.vertex_array(spg, [(C.buffer(ar.tobytes()), "2f 4f", "target", "seed")])


def art(s):
    rng = np.random.default_rng(532)
    tx = []
    typegrains = []
    for txt, ft, sz, ink, k, x, y in [
        (s[5], "jost-latin-500-normal.ttf", 22, (255, 218, 161), 2.5, 169, 73),
        (s[6], "cormorant-garamond-latin-600-normal.ttf", 55, (255, 248, 229), 0, 167, 109),
        (s[7], "jost-latin-500-normal.ttf", 23, (247, 229, 204), 0.3, 169, 174),
    ]:
        im = line(txt, ft, sz, ink, k)
        ys, xs = np.where(np.asarray(im)[..., 3] > 145)
        pick = rng.choice(len(xs), min(len(xs), int(len(xs) * 0.09)), replace=False)
        typegrains.extend(np.c_[x + xs[pick], y + ys[pick]])
        tx.append((texture(im), im.width, im.height, x, y))
    # Leaves and stems made from small star particles rather than a separate medallion.
    pts = []
    for side in (-1, 1):

        def stem(q):
            return np.array(
                [98.0 + side * (42.0 * np.sin(1.9 * q)), 162.0 - 63.0 * q + 6.0 * np.sin(q * 3.0)]
            )

        for q in np.linspace(0.0, 1.0, 101):
            pts.append(stem(q) + rng.normal(0, 0.38, 2))
        for j in range(7):
            q = 0.14 + 0.12 * j
            start = stem(q)
            end = start + np.array([side * (11.0 - 4.0 * q), -9.0 + 2.0 * q])
            for b in (-1, 1):
                for h in np.linspace(0, 1, 11):
                    pts.append(
                        start
                        + (end - start) * h
                        + np.array([side * 2.0, 2.0]) * np.sin(np.pi * h) * b
                    )
    for _ in range(14):
        pts.append(np.array([98, 113]) + rng.normal(0, 4, 2))
    return tx, particles(pts, rng), particles(typegrains, rng)


def frames(s):
    tx, laurel, sparks = art(s)
    _, begin, end, come, leave, *_ = s
    for n in range(begin * 60, end * 60):
        t = n / 60
        dur = leave - come
        u = np.clip((t - come) / dur, 0, 1)
        intro = ease((t - come) / 0.78)
        outro = ease((t - leave + 0.69) / 0.69)
        op = ease((t - come) / 0.22) * (1.0 - ease((t - leave + 0.32) / 0.32))
        overlay.use()
        overlay.clear(0, 0, 0, 0)
        if op > 0:
            C.enable(gl.PROGRAM_POINT_SIZE | gl.BLEND)
            C.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
            dx = 8.0 * u
            dy = -9.0 * u
            scatter = max(1 - intro, outro)
            for im, w, h, x, y in tx:
                im.use(0)
                letters["layer"] = 0
                letters["sweep"] = max(0.0, intro - outro * 0.70)
                for shadow, off, opacity in [(1.0, 2.0, 0.79), (0.0, 0.0, 1.0)]:
                    letters["alpha"] = op * opacity * (1 - outro * 0.81)
                    letters["shadow"] = shadow
                    letters["box"] = (x + dx + off, y + dy + off, w, h)
                    lq.render(gl.TRIANGLE_STRIP)
            for k, v in dict(
                t=t, dx=dx, dy=dy, scatter=scatter, intensity=op * (0.82 + 0.10 * np.sin(t * 1.8))
            ).items():
                spg[k] = v
            laurel.render(gl.POINTS)
            spg["intensity"] = op * (0.12 + 0.85 * np.sin(np.pi * scatter))
            sparks.render(gl.POINTS)
        final.use()
        C.disable(gl.BLEND)
        overlay.color_attachments[0].use(0)
        un["src"] = 0
        uq.render(gl.TRIANGLE_STRIP)
        yield final.read(components=4, alignment=1)


def encode(s):
    name, begin, end, *_ = s
    dest = tmp / (name + ".mp4")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-ss",
        str(begin),
        "-t",
        str(end - begin),
        "-i",
        str(base),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-video_size",
        f"{W}x{H}",
        "-framerate",
        "60",
        "-i",
        "-",
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        "[0:v][1:v]overlay=x=98:y=692:format=yuv420:shortest=1",
        "-an",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "high",
        "-b:v",
        "25M",
        "-g",
        "120",
        "-bf",
        "0",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-video_track_timescale",
        "15360",
        str(dest),
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as writer:
        for frame in frames(s):
            writer.stdin.write(frame)
        writer.stdin.close()
        require_success(writer.wait(), "ffmpeg encoder")
    print(name, "complete", flush=True)


if __name__ == "__main__":
    for s in scenes:
        encode(s)
