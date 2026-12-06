"""Translucent flower bracts carry individual utterances at fixed garden stations."""
from pathlib import Path
import math
import numpy as np
import moderngl as gl
from PIL import Image, ImageDraw, ImageFont
import kit
from s05_flight_score import TRAVELING

VERT="""#version 330
in vec2 xy; uniform vec3 center,across,up,away; uniform mat4 vp;
uniform float span,mirror,breath;out vec2 uv;out float cameraDepth; uniform vec3 eye,forward;
void main(){uv=xy;vec2 p=xy*2.-1.;
 vec3 w=center+span*(p.x*across+p.y*.24*up+away*(.065*p.x*p.x+.045*p.x*p.y+.012*breath*sin(3.*p.x)));
 w.y*=mirror;cameraDepth=dot(w-eye,forward);gl_Position=vp*vec4(w,1.);}
"""
FRAG="""#version 330
in vec2 uv;in float cameraDepth;out vec4 frag;uniform bool depthOnly;uniform sampler2D ink;uniform vec3 dye;
uniform float cover,opening,mirror;
void main(){
 vec2 p=2.*uv-1.; vec2 q=vec2(p.x,p.y+.20*p.x*p.x-.18*p.x);
 float rim=pow(abs(q.x),2.6)+pow(abs(q.y)*(1.+.16*p.x),1.8);
 float membrane=(1.-smoothstep(.91,1.,rim));
 float edge=exp(-abs(rim-.92)*52.);
 float ridge=exp(-abs(q.y+.65-.12*cos(q.x*3.9))*52.);
 float vein=pow(.5+.5*cos(q.x*41.+abs(q.y+.65)*12.),21.);
 vec2 st=vec2(uv.x,1.-uv.y);
 float pen=texture(ink,st).b;
 float show=smoothstep(pen*.43,pen*.43+.49,opening);
 vec3 mask=texture(ink, st+vec2(0.,(1.-show)*.038)).rgb;
 float glyph=max(mask.r,mask.g)*show;
 if(depthOnly){
   if(cover*glyph<.1)discard;
   frag=vec4(0.,0.,0.,max(.05,cameraDepth));
   return;
 }
 vec3 fibre=mix(vec3(.015,.018,.042),dye*.075,.45*vein+.4*ridge);
 vec3 face=vec3(1.28,1.10,.82)*mask.r+(dye*.52+vec3(.9,.74,.57))*mask.g;
 float alpha=membrane*(.51+.38*(1.-abs(p.y)))+edge*.08;
 vec3 rgb=fibre*alpha+dye*(.085*edge+.25*ridge+.035*vein)*membrane;
 frag=vec4((rgb*(1.-glyph)+face*show)*cover, (alpha*(1.-glyph)+glyph)*cover);
 if(frag.a<.004)discard;
}"""

def mask_for(name,lines,meaning):
    width,height=1800,500
    mask=Image.new('RGB',(width,height));draw=ImageDraw.Draw(mask)
    fonts=Path(__file__).with_name('type')
    def font(size,filename):
        return ImageFont.truetype(str(fonts/(filename+'.ttf')),size)
    if name:
        label=font(49,'jost-latin-500-normal')
        spaced='  '.join(name.upper())
        draw.text((width/2,98),spaced,font=label,fill=(0,240,0),anchor='mm',stroke_width=0)
    family='cormorant-garamond-latin-600-'+('normal' if meaning else 'italic')
    size=140 if meaning else 175
    while max(font(size,family).getlength(x) for x in lines)>width*.80:
        size-=2
    face=font(size,family)
    words=sum(len(row.split()) for row in lines);k=0
    for j,row in enumerate(lines):
        y=(301 if name else 245)+(j-(len(lines)-1)/2)*size*1.02
        x=(width-face.getlength(row))/2
        for word in row.split():
            draw.text((x,y),word,font=face,fill=(255,0,int(k*245/max(1,words-1))),anchor='lm')
            x+=face.getlength(word+' ');k+=1
    return mask

class Bracts:
    release = None

    def __init__(self,stage,scene,cues):
        ctx=stage.ctx
        self.prog=ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        a,b=np.meshgrid(np.linspace(0,1,34),np.linspace(0,1,9))
        v=np.stack([a,b],-1).astype('f4'); ids=np.arange(a.size).reshape(a.shape)
        p,q,r,s=ids[:-1,:-1],ids[:-1,1:],ids[1:,:-1],ids[1:,1:]
        self.mesh=ctx.vertex_array(self.prog,[(ctx.buffer(v.tobytes()),'2f','xy')],ctx.buffer(np.stack([p,q,r,r,q,s],-1).astype('i4').tobytes()))
        self.thread=ctx.program(vertex_shader="""#version 330
        uniform vec3 bulb,lip,side;uniform mat4 vp;uniform float span,mirror;out float along;
        void main(){float u=float(gl_VertexID/2)/60.;along=u;float border=float(gl_VertexID%2)-.5;
        vec3 a=mix(bulb,lip,u);a.y-=sin(u*3.14159)*span*.54;
        a+=side*(sin(u*4.2)*span*.2+border*span*(.002+.006*u));
        a.y*=mirror;gl_Position=vp*vec4(a,1.);}""",fragment_shader="""#version 330
        in float along;uniform vec3 dye;uniform float cover,opening;out vec4 colour;
        void main(){float pulse=exp(-abs(along-opening)*12.);
        colour=vec4((vec3(.23,.16,.07)+dye*.28)*(.6+pulse)*cover,cover*.52);}""")
        self.stalk=ctx.vertex_array(self.thread,[])
        self.pages=[]
        for index,(begin,end,label,lines,meaning,side,tint) in enumerate(cues):
            lens=scene.lens((begin+end)/2,16/9,(0,0)); depth=2.7 if meaning else 2.0
            unit=depth*lens.tan
            center=lens.pos+depth*lens.f+unit*(side*.50*lens.r+(.40 if meaning else .47)*lens.u)
            paper=mask_for(label,lines,meaning)
            tex=ctx.texture(paper.size,3,paper.tobytes(),alignment=1)
            tex.build_mipmaps();tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
            dye=tuple(c/255. for c in bytes.fromhex(tint))
            specimen=min(scene.heroes,key=lambda h:abs(h[0]-begin))
            bulb=tuple(specimen[2:5]); self.pages.append((begin,end,tex,bulb,side,index in TRAVELING,dict(center=tuple(center),across=tuple(lens.r+.09*side*lens.f),up=tuple(lens.u),
                              away=tuple(lens.f),span=unit*1.08,dye=dye)))

    def draw(self,stage,lens,t,mirror):
        if self.release == "clear":
            return
        for start,end,tex,bulb,side,travel,station in self.pages:
            if not start<t<end:continue
            values = station
            if travel:
                # During an excursion, a bract peels away from its stationary blossom.
                # The stem stays planted. Its leaf travels beside the lens and still
                # drifts against the mountain, clearing the center of the flight.
                delta = np.asarray(station["center"]) - lens.pos
                z = 1.12
                unit = z*lens.tan
                across = side*.30 + .14*math.tanh(float(delta@lens.r)/2.0)
                lift = .54 + .08*math.tanh(float(delta@lens.u)/2.0)
                values = dict(station, center=lens.pos+z*lens.f+unit*(across*lens.r+lift*lens.u),
                              across=lens.r+.075*side*lens.f, up=lens.u, away=lens.f, span=unit*1.29)
            ctx=stage.ctx;target=stage.ms if mirror>0 else stage.mirror
            target.use();target.depth_mask=False;ctx.enable(gl.BLEND|gl.DEPTH_TEST)
            ctx.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
            fade=1. if self.release == "hold" else 1.-kit.smooth(end-.29,end,t)
            growth=kit.smooth(start,start+.67,t)*fade
            lip=np.array(values["center"])-np.array(values["across"])*values["span"]*.89
            kit.put(self.thread,bulb=bulb,lip=tuple(lip),side=values["across"],vp=lens.vp,
                    span=values["span"],mirror=mirror,dye=values["dye"],cover=growth,opening=min(1.,(t-start)/.78))
            self.stalk.render(gl.TRIANGLE_STRIP,vertices=122)
            tex.use(3)
            kit.put(self.prog,**values,ink=3,vp=lens.vp,eye=tuple(lens.pos),forward=tuple(lens.f),depthOnly=False,mirror=mirror,breath=math.sin(t*.62),
                    cover=kit.smooth(start,start+.44,t)*fade,
                    opening=min(1.,(t-start)/.66))
            self.mesh.render()
            ctx.disable(gl.BLEND)
            # The shot kit stores linear camera distance in HDR alpha for its lens
            # pass. Solid strokes must carry the distance to the actual leaf.
            target.color_mask=(False,False,False,True)
            target.use()
            try:
                kit.put(self.prog,depthOnly=True)
                self.mesh.render()
            finally:
                target.color_mask=(True,True,True,True)
                target.depth_mask=True
                target.use()
