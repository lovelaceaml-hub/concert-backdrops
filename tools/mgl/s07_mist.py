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
uniform float scale, mirror, time, opening, silk;
out vec2 uv;
void main() {
    uv = xy;
    float x = xy.x-.5;
    float lift=.005*sin(4.*x+.09*time)+.010*x*x;
    float bow=.045*x*x+.007*sin(4.*x+.11*time);
    bow+=silk*.011*sin(13.*x+.31*time+xy.y*2.7);
    lift+=silk*.006*sin(11.*x-.21*time);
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
uniform float time, opening, ending, mirror, named, silk;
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
    // Shot silk on the helping lamp carries its colour along a moving warp.
    float hem=.836+.026*sin(9.*p.x+time*.17);
    float edge=exp(-190.*abs(p.y-hem))+.33*exp(-220.*abs(p.y-hem-.022));
    float fringe=smoothstep(.01,.22,p.x)*smoothstep(.99,.78,p.x);
    float satin=exp(-pow((p.y-.6)*3.7,2.))*(.47+.53*cos(13.*p.x+p.y*2.7+time*.31));
    float textile=silk*fringe*settle*(1.-ending)*(.105*edge+.057*satin);
    c+=textile*mix(vec3(.5,.31,.17),dye,.38);
    alpha=min(1.,alpha+textile*.85);
    if(mirror<0.){ c*=.34; alpha*=.45; }
    o=vec4(c,alpha);
}
"""


TETHER_VERT="""#version 330
in vec2 uv;
uniform mat4 vp; uniform vec3 lamp, hem, across;
uniform float time,mirror,scale;
out vec2 cloth;
void main(){
 float u=uv.x;
 float wind=sin(8.*u-time*.55)*sin(3.14159*u);
 vec3 p=mix(lamp,hem,u)+across*scale*(.075*sin(3.14159*u)+.018*wind);
 p.y-=scale*.085*sin(3.14159*u);
 float width=.010+.095*pow(u,.65)+.028*wind;
 p+=across*uv.y*width;
 p.y+=uv.y*width*(.32+.52*sin(7.*u-time*.37));
 p.y*=mirror; cloth=uv; gl_Position=vp*vec4(p,1.);
}
"""
TETHER_FRAG="""#version 330
in vec2 cloth; uniform vec3 dye; uniform float show,mirror; out vec4 o;
void main(){
 float edge=pow(abs(cloth.y),5.);
 float a=show*(.10+.31*edge)*(.84+.16*cos(cloth.x*53.+cloth.y*2.));
 if(mirror<0.)a*=.47;
 vec3 silk=mix(dye*.64+vec3(.29,.12,.045),vec3(1.04,.77,.45),edge*.60);
 o=vec4(silk*a,a);
}
"""


def plate(text, heading, first=True, last=True):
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
    line=(("“" if first else "")+text+("”" if last else "")) if heading else text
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
        self.tether_program=stage.ctx.program(vertex_shader=TETHER_VERT,fragment_shader=TETHER_FRAG)
        strips=np.stack(np.meshgrid(np.linspace(0,1,70),[-1,1],indexing="ij"),-1).astype("f4")
        self.tether=stage.ctx.vertex_array(self.tether_program,[(stage.ctx.buffer(strips.tobytes()),"2f","uv")])
        self.beats=[]
        self.bindings={}
        for cue in cues:
            dye=tuple((v/255.)**2.2 for v in bytes.fromhex(cue["colour"][1:]))
            meanings=[]
            fragments=cue.get("fragments",[cue["phrase"]])
            if " ".join(fragments)!=cue["phrase"]:
                raise ValueError(f"Spoken phrase changed for {cue['name']}")
            for start,end,key in cue["beats"]:
                saying=key=="phrase" or key.startswith("phrase.")
                index=int(key.split(".")[1]) if "." in key and saying else 0
                text=fragments[index] if saying else cue["meaning"] if key=="meaning" else key
                if not saying: meanings.append(text)
                page=plate(text,cue["name"] if saying else None,index==0,index==len(fragments)-1)
                tex=stage.ctx.texture(page.size,2,page.tobytes(),alignment=1)
                tex.build_mipmaps(); tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
                tex.repeat_x=tex.repeat_y=False
                if end-start-REVEAL-RELEASE<4.: raise ValueError(f"Reading time is short for {text}")
                self.beats.append((start,end,cue,tex,dye,float(saying)))
            if " ".join(meanings)!=cue["meaning"]: raise ValueError(f"Meaning changed for {cue['name']}")

    def draw(self,lake,lens,t,mirror):
        for start,end,cue,tex,dye,named in self.beats:
            if not start<=t<end: continue
            if start not in self.bindings:
                # Bind the ink once to the lamp, in metres. Both eye passes and every
                # subsequent frame use those same river-space axes, including the mirror.
                mid=(start+end)*.5
                ref=lake.lens(mid,lens.aspect,(0,0))
                home=lake.place(cue["source"],mid)
                depth=np.clip((np.array([home[0],.88,home[1]])-ref.pos)@ref.f,6.,35.)
                span=depth*ref.tan
                tilt=.075*ref.f
                across=kit.unit(ref.r+tilt)
                center=ref.pos+ref.f*depth+ref.u*span*.55
                self.bindings[start]=(center,across,ref.u,ref.f,span,home)
            anchor,across,up,normal,span,home=self.bindings[start]
            drift=lake.place(cue["source"],t)-home
            center=anchor+np.array([drift[0],.032*np.sin(t*.42)-.032*np.sin((start+end)*.21),drift[1]])*.76
            if cue["name"]=="Consideration":
                x,z=lake.place(cue["source"],t)
                hem=center-.34*span*2.77*across-.168*span*up
                alpha=kit.smooth(start,start+.75,t)*(1.-kit.smooth(end-.70,end,t))
                kit.put(self.tether_program,vp=lens.vp,lamp=(x,1.30,z),hem=tuple(hem),
                        across=tuple(across),scale=span*2.77,show=alpha,time=t,mirror=mirror,dye=dye)
                self.tether.render(gl.TRIANGLE_STRIP)
            tex.use(6)
            kit.put(self.program,vp=lens.vp,center=tuple(center),across=tuple(across),vertical=tuple(up),
                    normal=tuple(normal),scale=span*2.77,mirror=mirror,time=t,ink=6,dye=dye,named=named,
                    silk=float(cue["name"]=="Consideration"),
                    opening=np.clip((t-start)/REVEAL,0,1),ending=np.clip((t-end+RELEASE)/RELEASE,0,1))
            self.surface.render()
