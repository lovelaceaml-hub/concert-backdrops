"""Words embroidered on a curved, folded silk ribbon in the rose garden."""
import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import kit
from lettering import FONTS, TYPE


WIDTH, HEIGHT = 1312, 448
TEXT_LEFT, TEXT_WIDTH = 142, 1040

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
    float ends=smoothstep(.32,.50,abs(x));
    lift+=ends*(.027*sin(9.*x-time*.24)+.028*cos(11.*x));
    float bow=.17*x*x+.017*sin(4.*x+time*.13)+turn*.035*x
              +ends*.058*sin(16.*x+.5*sin(time*.32));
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
uniform float time, opening, changing, ending, mirror, colourSweep;
out vec4 o;
void main() {
    float x = uv.x, y = uv.y;
    float veil = sin(3.14159*x);
    float fold = sin(x*8.-time*.11) + .34*sin(x*17.+time*.13);
    float fringe = noise2(vec2(x*10. + time*.025, y*4.));
    float profile = pow(abs(2.*y-1.), 3.);
    float notch=.066*(1.-abs(2.*y-1.))+.007*sin(6.28*y);
    float endFold=smoothstep(.315,.485,abs(x-.5));
    float bank=smoothstep(notch,notch+.009,min(x,1.-x))*smoothstep(.0,.017,min(y,1.-y));
    float fade = smoothstep(-.1,.28,opening) * (1.-smoothstep(.48,1.,ending));
    float reveal = smoothstep(-.08,.05,opening*1.50-x*.8-y*.26);
    vec3 a = texture(page, uv).rgb;
    vec3 b = texture(example, uv).rgb;
    // Each word rises in the silk's own vertical direction, 0.13 seconds after the previous one.
    float wordIndex=max(0.,floor(texture(page,uv).a*255.+.5)-1.);
    float arrive=smoothstep(0.,.38,2.1*opening-.13*wordIndex);
    a.g=texture(page,uv+vec2(0.,(1.-arrive)*.021)).g*arrive;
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
    vec3 silk=mix(vec3(.023,.019,.044),dye*.13+vec3(.038,.015,.032),.53+.21*fold);
    vec3 fog=silk*(.77+.35*fringe);
    fog+=endFold*(.035+.028*sin(80.*x+3.*y))*vec3(.94,.66,.37);
    fog += dye*.021*light*(1.-y);
    // The dyed selvedge and shot-silk threads catch light outside the letter strokes.
    float hem = .884 + .028*fold + .045*(fringe-.5);
    float line = exp(-abs(y-hem)*160.) + .28*exp(-abs(y-hem-.024)*210.);
    float threads = .5+.5*sin(20.*y+3.*fold+1.2*fringe);
    float glint = exp(-pow((x-opening*1.55+.13)*15.,2.))*(1.-smoothstep(.78,1.,opening));
    vec3 foil = dye*.65 + vec3(.22,.12,.042);
    float topStitch=exp(-abs(y-.065-.022*sin(7.*x))*215.);
    float stalk=abs(x-.092-.023*sin(8.*y+1.2));
    float vine=exp(-stalk*190.)*smoothstep(.08,.20,y)*(1.-smoothstep(.76,.88,y));
    vec2 twig=vec2((x-.092-.023*sin(8.*y+1.2))*25.,fract(y*7.)-.5);
    float leaflet=exp(-10.*abs(length(vec2(twig.x+.25*sin(22.*y),twig.y*1.9))-.32))
                  *smoothstep(.1,.2,y)*(1.-smoothstep(.76,.84,y));
    vec3 rgb=fog+foil*((.18+.32*light)*line+.045*topStitch+.017*threads)
                 +vec3(.63,.34,.13)*(.65*vine+.26*leaflet);
    vec3 letters = (dye*1.24+vec3(.12,.09,.06))*name
                 + vec3(1.44,1.24,.95)*phrase + vec3(1.02,.98,.88)*body;
    float underInk = max(texture(page,uv-vec2(.001,.004)).g*(1.-smoothstep(.0,.42,changing)),
                         texture(example,uv-vec2(.001,.004)).b*smoothstep(.36,.88,changing));
    float outer=smoothstep(.15,.035,min(x,1.-x));
    float piping=exp(-200.*abs(y-.071))+.68*exp(-170.*abs(y-.922));
    fog+=foil*(.043*piping+.042*outer*(.6+.4*sin(70.*x)));
    float hazeAlpha = bank * fade * (.92+.055*y);
    rgb = rgb*hazeAlpha*(1.-ink) + letters*fade + dye*phrase*glint*.60*colourSweep;
    float alpha = hazeAlpha*(1.-ink) + ink*fade;
    if (mirror < 0.) { rgb *= .37; alpha *= .52; }
    o = vec4(rgb,alpha);
}
"""


def make_page(text, paragraph=False):
    """Separate name, salutation and explanatory ink so their arrivals can overlap."""
    density=2
    channels = [Image.new("L", (WIDTH*density, HEIGHT*density)) for _ in range(4)]

    def typeset(channel, value, top, size, font_name, *, leading=1.10, tracking=0):
        font = ImageFont.truetype(str(TYPE / (FONTS[font_name] + ".ttf")), size*density)
        draw = ImageDraw.Draw(channels[channel])
        if tracking:
            x = TEXT_LEFT
            for ch in value:
                draw.text((x*density, top*density), ch, font=font, fill=255, anchor="lt")
                x += font.getlength(ch)/density + tracking
            return top + size
        lines, line = [], ""
        for word in value.split():
            trial = (line + " " + word).strip()
            if line and font.getlength(trial) > TEXT_WIDTH*density:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        sequence=0
        for line in lines:
            if channel==1:
                placements=ImageDraw.Draw(channels[3])
                prefix=""
                for word in line.split():
                    x=TEXT_LEFT*density+font.getlength(prefix)
                    w=font.getlength(word)
                    placements.rectangle((int(x-1),int((top-4)*density),int(x+w+1),
                                          int((top+size*.99)*density)),fill=sequence+1)
                    prefix+=word+" "
                    sequence+=1
            draw.text((TEXT_LEFT*density, top*density), line, font=font, fill=255, anchor="lt")
            top += round(leading * size)
        if top > HEIGHT - 24:
            raise ValueError(f"{text['name']} copy exceeds the silk ribbon.")
        return top

    typeset(0, text["name"].upper(), 39, 53, "sans-medium", tracking=4)
    if paragraph:
        typeset(2, text["example"], 112, 42, "sans", leading=1.13)
    else:
        y = typeset(1, text["phrase"], 110, 72, "serif-bold-italic", leading=1.02)
        typeset(2, text["meaning"], y + 14, 43, "sans")
    return Image.merge("RGBA", channels)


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
                tex = stage.ctx.texture(page.size, 4, page.tobytes(), alignment=1)
                tex.build_mipmaps()
                tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
                tex.repeat_x = tex.repeat_y = False
                pages.append(tex)
            colour = tuple((c/255.)**2.2 for c in bytes.fromhex(cue["colour"][1:]))
            self.cues.append((cue, pages, colour))

    def draw(self, garden, lens, t, mirror):
        for cue, pages, dye in self.cues:
            if not cue["start"] <= t < cue["end"]:
                continue
            # The source rose sets the ribbon's depth and drift; the front fold stays clear of the petals.
            world = garden.place(cue["source"])
            contact = world-lens.pos
            dist = np.clip((contact @ lens.f) * .20, 1.45, 3.8)
            span = dist*lens.tan
            side = cue["side"]
            offset = np.clip(contact @ lens.r / max(dist,1.), -.4, .4)
            # Keep the hands and both faces clear during the gardener's approach.
            height=.514+.044*kit.smooth(49.,55.,t)*(1.-kit.smooth(58.,61.,t))
            center = lens.pos + lens.f*dist + lens.r*span*(.44*side+.08*offset) + lens.u*span*height
            pages[0].use(6)
            pages[1].use(7)
            kit.put(self.program, vp=lens.vp, center=tuple(center), across=tuple(lens.r),
                    vertical=tuple(lens.u), normal=tuple(lens.f), scale=span*2.30,
                    mirror=mirror, time=t, turn=side, page=6, example=7, dye=dye,
                    colourSweep=float(cue["name"]=="Inclusiveness"),
                    opening=min(1., (t-cue["start"])/2.1),
                    changing=max(0.,min(1., (t-cue["turn"])/1.65)),
                    ending=max(0., (t-cue["end"]+1.35)/1.35))
            self.surface.render()
