"""Lantern light projected onto a curling bank of lake mist, including its mirror image."""
import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import kit
from lettering import FONTS, TYPE


WIDTH, HEIGHT = 1312, 448
TEXT_LEFT, TEXT_WIDTH = 142, 1040
TYPE_SCALE = 2

VERT = """#version 330
in vec2 xy;
uniform mat4 vp;
uniform vec3 center, across, vertical, normal;
uniform float scale, mirror, time, turn;
out vec2 uv;
void main() {
    uv = xy;
    float x = xy.x - 0.5;
    float swell = sin(4.1*x + time*0.12);
    float lift = 0.008*swell + 0.021*x*x + 0.003*sin(10.*x-time*.17);
    float bow = 0.08*x*x + 0.015*sin(5.*x+time*.13) + turn*.035*x;
    vec3 p = center + scale * (across*x + vertical*((0.5-xy.y)*448./1312. + lift)
                                + normal*bow);
    p.y *= mirror;
    gl_Position = vp*vec4(p,1.);
}
"""

FRAG = "#version 330\n" + kit.NOISE + """
in vec2 uv;
uniform sampler2D page, example;
uniform vec3 dye;
uniform float time, opening, changing, ending, mirror;
out vec4 o;
void main() {
    float x = uv.x, y = uv.y;
    float veil = sin(3.14159*x);
    float fold = sin(x*8.-time*.11) + .34*sin(x*17.+time*.13);
    float fringe = noise2(vec2(x*10. + time*.025, y*4.));
    float profile = pow(abs(2.*y-1.), 3.);
    float bank = smoothstep(.04, .44, veil - profile*.44 + (fringe-.5)*.12)
               * (1.-smoothstep(.65,1.0,profile));
    float fade = smoothstep(-.1,.28,opening) * (1.-smoothstep(.48,1.,ending));
    float reveal = smoothstep(-.08,.05,opening*1.50-x*.8-y*.26);
    vec3 a = texture(page, uv).rgb;
    vec3 b = texture(example, uv).rgb;
    // First the phrase lifts away; its smaller meaning lingers before the example comes through.
    a.g *= 1.-smoothstep(.0,.42,changing);
    a.b *= 1.-smoothstep(.16,.62,changing);
    b.b *= smoothstep(.36,.88,changing-.06*x-.04*y);
    float name = a.r * smoothstep(-.12,.2,opening-x*.18);
    float phrase = a.g * reveal * (1.-smoothstep(.0,.48,ending));
    float body = (a.b * smoothstep(.0,.30,opening-.46-.15*x) + b.b) *
                 (1.-smoothstep(.22,.76,ending));
    float ink = clamp(name+phrase+body,0.,1.);
    float light = exp(-pow((x-.56-.25*sin(time*.16))*2.8,2.));
    vec3 fog = mix(vec3(.005,.012,.031),vec3(.019,.026,.057),clamp(.39+.20*fold+.23*fringe,0.,1.));
    fog += dye*.021*light*(1.-y);
    // Long light fibres and the warm seam concentrate at the hem, outside the ink.
    float hem = .884 + .028*fold + .045*(fringe-.5);
    float line = exp(-abs(y-hem)*160.) + .28*exp(-abs(y-hem-.024)*210.);
    float threads = .5+.5*sin(20.*y+3.*fold+1.2*fringe);
    float glint = exp(-pow((x-opening*1.55+.13)*15.,2.))*(1.-smoothstep(.78,1.,opening));
    vec3 foil = dye*.65 + vec3(.22,.12,.042);
    vec3 rgb = fog + foil*((.028+.17*light)*line + .009*threads);
    vec3 letters = (dye*1.48+vec3(.34,.24,.19))*name
                 + vec3(1.44,1.24,.95)*phrase + vec3(1.18,1.13,1.02)*body;
    vec3 shadowMask = texture(page,uv-vec2(.0018,.004)).rgb;
    float underInk = max(shadowMask.r, max(shadowMask.g*(1.-smoothstep(.0,.42,changing)),
                         max(shadowMask.b*(1.-smoothstep(.16,.62,changing)),
                         texture(example,uv-vec2(.0018,.004)).b*smoothstep(.36,.88,changing))));
    float hazeAlpha = bank * fade * (.46+.16*y+.09*fringe);
    hazeAlpha = max(hazeAlpha,underInk*fade*(.74-.26*ending));
    rgb = rgb*hazeAlpha*(1.-ink) + letters*fade + dye*ink*glint*.52;
    float alpha = hazeAlpha*(1.-ink) + ink*fade;
    if (mirror < 0.) { rgb *= .37; alpha *= .52; }
    o = vec4(rgb,alpha);
}
"""


def make_page(text, paragraph=False):
    """Separate name, salutation and explanatory ink so their arrivals can overlap."""
    channels = [Image.new("L", (WIDTH*TYPE_SCALE, HEIGHT*TYPE_SCALE)) for _ in range(3)]

    def typeset(channel, value, top, size, font_name, *, leading=1.10, tracking=0):
        font = ImageFont.truetype(str(TYPE / (FONTS[font_name] + ".ttf")), size*TYPE_SCALE)
        draw = ImageDraw.Draw(channels[channel])
        if tracking:
            x = TEXT_LEFT*TYPE_SCALE
            for ch in value:
                draw.text((x, top*TYPE_SCALE), ch, font=font, fill=255, anchor="lt")
                x += font.getlength(ch) + tracking*TYPE_SCALE
            return top + size
        lines, line = [], ""
        for word in value.split():
            trial = (line + " " + word).strip()
            if line and font.getlength(trial) > TEXT_WIDTH*TYPE_SCALE:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        for line in lines:
            draw.text((TEXT_LEFT*TYPE_SCALE, top*TYPE_SCALE), line, font=font, fill=255, anchor="lt")
            top += round(leading * size)
        if top > HEIGHT - 24:
            raise ValueError(f"{text['name']} copy exceeds the mist surface.")
        return top

    typeset(0, text["name"].upper(), 39, 53, "sans-medium", tracking=4)
    if paragraph:
        typeset(2, text["example"], 116, 43, "sans", leading=1.13)
    else:
        y = typeset(1, text["phrase"], 113, 89, "serif-bold-italic", leading=1.02)
        typeset(2, text["meaning"], y + 17, 47, "sans")
    return Image.merge("RGB", channels)


class Inscriptions:
    def __init__(self, stage, cues):
        self.program = stage.ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        columns, rows = 54, 7
        points = np.stack(np.meshgrid(np.linspace(0,1,columns), np.linspace(0,1,rows)), -1)
        base = np.arange(columns*(rows-1)).reshape(rows-1,columns)[:,:-1].ravel()
        tris = base[:,None] + [0,1,columns,1,columns+1,columns]
        self.surface = stage.ctx.vertex_array(self.program, [
            (stage.ctx.buffer(points.astype("f4").tobytes()), "2f", "xy")],
            index_buffer=stage.ctx.buffer(tris.astype("i4").tobytes()))
        self.cues = []
        for cue in cues:
            pages = []
            for paragraph in (False, True):
                page = make_page(cue, paragraph)
                tex = stage.ctx.texture(page.size, 3, page.tobytes(), alignment=1)
                tex.build_mipmaps()
                tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
                tex.repeat_x = tex.repeat_y = False
                pages.append(tex)
            colour = tuple((c/255.)**2.2 for c in bytes.fromhex(cue["colour"][1:]))
            self.cues.append((cue, pages, colour))

    def draw(self, lake, lens, t, mirror):
        for cue, pages, dye in self.cues:
            if not cue["start"] <= t < cue["end"]:
                continue
            # The contact point on the lake supplies depth, lateral drift and the light's hue.
            hero = lake.place(cue["source"], t)
            world = np.array([hero[0], .65, hero[1]])
            contact = world-lens.pos
            dist = np.clip(contact @ lens.f, 7., 31.)
            span = dist*lens.tan
            side = cue["side"]
            offset = np.clip(contact @ lens.r / max(dist,1.), -.4, .4)
            center = lens.pos + lens.f*dist + lens.r*span*(.44*side+.08*offset) + lens.u*span*.52
            pages[0].use(6)
            pages[1].use(7)
            kit.put(self.program, vp=lens.vp, center=tuple(center), across=tuple(lens.r),
                    vertical=tuple(lens.u), normal=tuple(lens.f), scale=span*2.49,
                    mirror=mirror, time=t, turn=side, page=6, example=7, dye=dye,
                    opening=min(1., (t-cue["start"])/2.1),
                    changing=max(0.,min(1., (t-cue["turn"])/1.65)),
                    ending=max(0., (t-cue["end"]+1.35)/1.35))
            self.surface.render()
