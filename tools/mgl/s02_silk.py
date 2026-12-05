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
    lift+=ends*(.085*sin(9.*x-time*.24)+.052*cos(11.*x)) + .045*x*turn;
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
uniform sampler2D page;
uniform vec3 dye;
uniform float time, opening, ending, mirror, colourSweep;
out vec4 o;
void main() {
    float x = uv.x, y = uv.y;
    float veil = sin(3.14159*x);
    float fold = sin(x*8.-time*.11) + .34*sin(x*17.+time*.13);
    float fringe = noise2(vec2(x*10. + time*.025, y*4.));
    float profile = pow(abs(2.*y-1.), 3.);
    float notch=.103*(1.-abs(2.*y-1.))+.015*sin(6.28*y);
    float endFold=smoothstep(.315,.485,abs(x-.5));
    float lip=.065+.020*sin(6.*x-time*.12);
    float hem=.765+.065*fold+.105*endFold;
    float bank=smoothstep(notch,notch+.017,min(x,1.-x))*smoothstep(lip,lip+.012,y)
              *(1.-smoothstep(hem,hem+.017,y));
    float fade = smoothstep(-.1,.28,opening) * (1.-smoothstep(.48,1.,ending));
    float reveal = smoothstep(-.08,.05,opening*1.50-x*.8-y*.26);
    vec3 a = texture(page, uv).rgb;
    // Individual words settle into the local warp before the passing rim light departs.
    float wordIndex=max(0.,floor(texture(page,uv).a*255.+.5)-1.);
    float arrive=smoothstep(0.,.34,2.1*opening-.13*wordIndex);
    float name = a.r * reveal * (1.-smoothstep(.27,.82,ending));
    float phrase = texture(page,uv+vec2(0.,(1.-arrive)*.018)).g * arrive *
                   reveal * (1.-smoothstep(.0,.50,ending));
    float body = a.b * reveal * (1.-smoothstep(.16,.75,ending));
    float ink = clamp(name+phrase+body,0.,1.);
    float light = exp(-pow((x-.56-.25*sin(time*.16))*2.8,2.));
    vec3 silk=mix(vec3(.023,.019,.044),dye*.13+vec3(.038,.015,.032),.53+.21*fold);
    vec3 fog=silk*(.77+.35*fringe);
    fog+=endFold*(.035+.028*sin(80.*x+3.*y))*vec3(.94,.66,.37);
    fog += dye*.021*light*(1.-y);
    // The dyed selvedge and shot-silk threads catch light outside the letter strokes.
    hem-=.012;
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
    float outer=smoothstep(.15,.035,min(x,1.-x));
    float piping=exp(-200.*abs(y-.071))+.68*exp(-170.*abs(y-.922));
    fog+=foil*(.043*piping+.042*outer*(.6+.4*sin(70.*x)));
    float roundness=.5+.5*cos(5.5*y+.7*fold);
    float hazeAlpha = bank*fade*(.39+.19*roundness+.11*endFold);
    rgb+=foil*.085*endFold*roundness;
    rgb = rgb*hazeAlpha*(1.-ink) + letters*fade + dye*phrase*glint*.60*colourSweep;
    float alpha = hazeAlpha*(1.-ink) + ink*fade;
    if (mirror < 0.) { rgb *= .37; alpha *= .52; }
    o = vec4(rgb,alpha);
}
"""


def make_page(text, value, label, meaning):
    """Weave one spoken or explanatory thought into the same fold as the rose."""
    density=2
    channels = [Image.new("L", (WIDTH*density, HEIGHT*density)) for _ in range(4)]

    def typeset(channel, value, top, size, font_name, *, leading=1.10, tracking=0):
        font = ImageFont.truetype(str(TYPE / (FONTS[font_name] + ".ttf")), size*density)
        draw = ImageDraw.Draw(channels[channel])
        if tracking:
            x = (WIDTH-font.getlength(value)/density-(len(value)-1)*tracking)/2
            for ch in value:
                draw.text((x*density, top*density), ch, font=font, fill=255, anchor="lt")
                x += font.getlength(ch)/density + tracking
            return top + size
        # Break the silk on a spoken breath; in particular, keep the two
        # halves of the meaning balanced when the garden moves behind them.
        breaks = {
            "A phrase of forgiveness that embraces faults.": ("A phrase of forgiveness", "that embraces faults."),
            "When opinions differ, listen carefully to others.": ("When opinions differ,", "listen carefully to others."),
            "Offer sincere support and encouragement.": ("Offer sincere support", "and encouragement."),
            "I'd love to hear more about your thoughts.": ("I'd love to hear more", "about your thoughts."),
        }
        lines = breaks.get(value, (value,))
        for line in lines:
            if font.getlength(line) > TEXT_WIDTH*density:
                raise ValueError(f"Silk line is too wide: {line}")
        sequence=0
        for line in lines:
            left = (WIDTH*density-font.getlength(line))*.5
            if channel==1:
                placements=ImageDraw.Draw(channels[3])
                prefix=""
                for word in line.split():
                    x=left+font.getlength(prefix)
                    w=font.getlength(word)
                    placements.rectangle((int(x-1),int((top-4)*density),int(x+w+1),
                                          int((top+size*.99)*density)),fill=sequence+1)
                    prefix+=word+" "
                    sequence+=1
            draw.text((left, top*density), line, font=font, fill=255, anchor="lt")
            top += round(leading * size)
        if top > HEIGHT - 24:
            raise ValueError(f"{text['name']} copy exceeds the silk ribbon.")
        return top

    if label:
        typeset(0, text["name"].upper(), 55, 40, "sans-medium", tracking=4)
    typeset(2 if meaning else 1, value, 124 if label else 136,
            68 if meaning else 84, "serif" if meaning else "serif-bold-italic", leading=1.06)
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
            start,turn,end=cue["start"],cue["turn"],cue["end"]
            # The folded end leaves the frame between readings. In the interval
            # the camera can stay with the offered hand and the rose it receives.
            if turn > end:
                beats=[(start,end,"Everything will go well.",False,False)]
            elif cue["name"]=="Encouragement":
                beats=[(start,start+7.0,"I'll pray (or root) for you.",True,False),
                       (start+7.8,turn+.7,"Everything will go well.",False,False),
                       (turn+4.,end,cue["meaning"],False,True)]
            else:
                beats=[(start,turn-1.45,cue["phrase"],True,False),
                       (turn+1.0,end,cue["meaning"],False,True)]
            colour = tuple((c/255.)**2.2 for c in bytes.fromhex(cue["colour"][1:]))
            for onset,release,value,label,meaning in beats:
                page = make_page(cue,value,label,meaning)
                tex = stage.ctx.texture(page.size, 4, page.tobytes(), alignment=1)
                tex.build_mipmaps()
                tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
                tex.repeat_x = tex.repeat_y = False
                self.cues.append((dict(cue,start=onset,end=release),tex,colour,meaning))

    def draw(self, garden, lens, t, mirror):
        for cue, page, dye, meaning in self.cues:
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
            height=(.68 if meaning else .45)+.044*kit.smooth(49.,55.,t)*(1.-kit.smooth(58.,61.,t))
            center = lens.pos + lens.f*dist + lens.r*span*(.44*side+.08*offset) + lens.u*span*height
            pivot=garden.lens((cue["start"]+cue["end"])*.5,lens.aspect,(0,0))
            # The stems take up slack as the lens travels past their attachment;
            # the free end turns toward the viewer later than the woven middle.
            anchor=pivot.pos+pivot.f*dist+pivot.r*span*(side*.44)+pivot.u*span*height
            center+=lens.r*span*.15*np.tanh((anchor-center)@lens.r/span)
            center+=lens.u*span*.08*np.tanh((anchor-center)@lens.u/span)
            across=kit.unit(lens.r*.78+pivot.r*.22+side*.13*lens.f+side*.025*lens.u)
            vertical=kit.unit(np.cross(-lens.f,across))
            page.use(6)
            kit.put(self.program, vp=lens.vp, center=tuple(center), across=tuple(across),
                    vertical=tuple(vertical), normal=tuple(lens.f), scale=span*2.30,
                    mirror=mirror, time=t, turn=side, page=6, dye=dye,
                    colourSweep=float(cue["name"]=="Inclusiveness"),
                    opening=min(1., (t-cue["start"])/1.26),
                    ending=max(0., (t-cue["end"]+.73)/.73))
            self.surface.render()
