"""A single thought written in the suspended twilight, with the lake's own reflection."""
import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import kit
from lettering import FONTS, TYPE


WIDTH, HEIGHT = 1616, 298
DENSITY = 2
REVEAL, RELEASE = 1.05, .70

VERT = """#version 330
in vec2 xy;
uniform mat4 vp;
uniform vec3 center, across, vertical, normal;
uniform float scale, mirror, time, opening;
out vec2 uv;
void main() {
    uv = xy;
    float x = xy.x-.5;
    float lift=.005*sin(4.*x+.09*time)+.010*x*x;
    float bow=.045*x*x+.007*sin(4.*x+.11*time);
    vec3 p=center+scale*(across*x+vertical*((.5-xy.y)*298./1616.+lift)
                          +normal*bow);
    p.y*=mirror;
    gl_Position=vp*vec4(p,1.);
}
"""

FRAG = """#version 330
in vec2 uv;
uniform sampler2D ink;
uniform vec3 dye;
uniform float time, opening, ending, mirror, named;
out vec4 o;
void main() {
    float u=clamp(opening,0.,1.);
    float settle=u*u*(3.-2.*u);
    vec2 p=uv+vec2(0.,-.017*(1.-settle));
    vec2 mask=texture(ink,p).rg;
    float reveal=smoothstep(-.22,.03,1.26*settle-p.x-.05);
    float words=mask.g*reveal*(1.-smoothstep(0.,.88,ending));
    float name=mask.r*smoothstep(0.,.56,u)*(1.-smoothstep(.18,1.,ending));
    // A small atmospheric aureole around the name; full sky and stars show through.
    vec2 beam=(p-vec2(.5,.23))*vec2(4.2,1.);
    float r=length(beam);
    float halo=(.082*exp(-r*r*24.)+.027*exp(-pow((r-.172)*25.,2.)))
                *named*smoothstep(0.,.59,u)*(1.-smoothstep(.2,1.,ending));
    vec3 printColour=vec3(1.58,1.32,.97);
    vec3 nameColour=mix(vec3(1.18,1.01,.77),dye*1.13+vec3(.43,.34,.27),.31);
    vec2 castInk=texture(ink,p-vec2(.0011,.0035)).rg;
    float shadow=.40*max(castInk.r*name,castInk.g*reveal)*settle*(1.-ending);
    float alpha=clamp(max(words,name)+shadow+halo,0.,1.);
    vec3 c=printColour*words+nameColour*name+halo*(vec3(.61,.43,.24)+dye*.28);
    if(mirror<0.){ c*=.30; alpha*=.41; }
    o=vec4(c,alpha);
}
"""


def plate(text, heading):
    """Keep the whole voiced thought on one line, including its exact punctuation."""
    base = (WIDTH*DENSITY, HEIGHT*DENSITY)
    name_mask, saying_mask = Image.new("L",base), Image.new("L",base)
    def font(style, size):
        return ImageFont.truetype(str(TYPE/(FONTS[style]+".ttf")), int(size*DENSITY))
    if heading:
        name_font=font("sans-medium",34)
        letters=heading.upper()
        gap=5.5*DENSITY
        width=sum(name_font.getlength(ch) for ch in letters)+gap*(len(letters)-1)
        x=(base[0]-width)/2
        for ch in letters:
            ImageDraw.Draw(name_mask).text((x,HEIGHT*.23*DENSITY),ch,font=name_font,anchor="lm",fill=255)
            x+=name_font.getlength(ch)+gap
    size=102 if heading else 80
    line="“"+text+"”" if heading else text
    style="serif-italic"
    face=font(style,size)
    max_width=(WIDTH-70)*DENSITY
    if face.getlength(line)>max_width:
        face=font(style,size*max_width/face.getlength(line))
    anchor_y=HEIGHT*(.67 if heading else .56)*DENSITY
    ImageDraw.Draw(saying_mask).text((base[0]/2,anchor_y),line,font=face,anchor="mm",fill=255)
    return Image.merge("LA",(name_mask,saying_mask))


class Inscriptions:
    def __init__(self,stage,cues):
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        columns,rows=42,6
        xy=np.stack(np.meshgrid(np.linspace(0,1,columns),np.linspace(0,1,rows)),-1)
        base=np.arange(columns*(rows-1)).reshape(rows-1,columns)[:,:-1].ravel()
        tris=base[:,None]+[0,1,columns,1,columns+1,columns]
        self.surface=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(xy.astype("f4").tobytes()),"2f","xy")],
                                             index_buffer=stage.ctx.buffer(tris.astype("i4").tobytes()))
        self.beats=[]
        for cue in cues:
            dye=tuple((v/255.)**2.2 for v in bytes.fromhex(cue["colour"][1:]))
            meanings=[]
            for start,end,key in cue["beats"]:
                saying=key=="phrase"
                text=cue[key] if key in ("meaning","phrase") else key
                if not saying: meanings.append(text)
                page=plate(text,cue["name"] if saying else None)
                tex=stage.ctx.texture(page.size,2,page.tobytes(),alignment=1)
                tex.build_mipmaps(); tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
                tex.repeat_x=tex.repeat_y=False
                if end-start-REVEAL-RELEASE<4.: raise ValueError(f"Reading time is short for {text}")
                self.beats.append((start,end,cue,tex,dye,float(saying)))
            if " ".join(meanings)!=cue["meaning"]: raise ValueError(f"Meaning changed for {cue['name']}")

    def draw(self,lake,lens,t,mirror):
        for start,end,cue,tex,dye,named in self.beats:
            if not start<=t<end: continue
            hero=lake.place(cue["source"],t)
            source=np.array([hero[0],.72,hero[1]])-lens.pos
            depth=np.clip(source@lens.f,6.,36.)
            span=depth*lens.tan
            drift=np.clip(source@lens.r/depth,-.6,.6)*.085
            center=lens.pos+lens.f*depth+lens.r*span*drift+lens.u*span*.55
            tex.use(6)
            kit.put(self.program,vp=lens.vp,center=tuple(center),across=tuple(lens.r),vertical=tuple(lens.u),
                    normal=tuple(lens.f),scale=span*2.82,mirror=mirror,time=t,ink=6,dye=dye,named=named,
                    opening=np.clip((t-start)/REVEAL,0,1),ending=np.clip((t-end+RELEASE)/RELEASE,0,1))
            self.surface.render()
