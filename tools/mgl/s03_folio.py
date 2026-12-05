"""Laid-paper correspondence, hand-set in warm metal ink and lit by the desk lamp."""
import math
import numpy as np
from PIL import Image, ImageDraw
import moderngl as gl
from s03_folio_render import ink_file, inscriptions
from s03_flight import paper_pose, station

import kit


VERT = """#version 330
in vec2 xy;
uniform vec3 center,across,up,normal; uniform mat4 vp;
uniform float width,time,ratio,backing,turn; out vec2 uv;out vec3 world;
void main(){
  uv=xy;
  float x=xy.x-.5, y=.5-xy.y;
  // Printed field on a long uneven strip. Its left end winds backwards onto
  // itself and its right end turns up to show the coloured reverse.
  float tip=smoothstep(.32,.76,abs(x));
  float wing=sign(x)*tip;
  float curl=.013*sin(7.*x+.48*time)+.007*sin(16.*x+.28*time+3.*y)
            +.080*tip*tip*sin(9.5*abs(x)+.35*time);
  float drop=-.024*cos(4.7*x+.20*time)+wing*.061*sin(.6*time+9.*x);
  float flare=1.-.44*tip+.12*tip*sin(8.*x+.4*time);
  float folded=.065*exp(-pow((x+.53)/.067,2.));
  float lift=turn*(.07+.09*x)+.003*backing;
  world=center+width*(across*(x-.010*wing)+up*(y*ratio*flare+drop+lift-.0045*backing)
       +normal*(curl+folded+.012*y*y-.004*backing));
  gl_Position=vp*vec4(world,1.);
}"""
FRAG = "#version 330\n"+kit.NOISE+"""
uniform sampler2D ink;uniform vec3 dye,lamp;uniform float time,reveal,opacity,level,ratio,backing;
in vec2 uv;in vec3 world;out vec4 pixel;
void main(){
    float widthEdge=min(uv.x+.32,1.32-uv.x);
    float edge=min(widthEdge,min(uv.y,1.-uv.y)*ratio);
    float torn=.0032*noise2(vec2(uv.x*515.,uv.y*96.));
    float alpha=smoothstep(torn,torn+max(fwidth(edge),.0013),edge)*opacity;
    float grain=noise2(uv*vec2(980.,260.))+.32*noise2(uv*vec2(120.,880.))-.65;
    float laid=sin(uv.y*1150.+1.6*noise2(uv*31.));
    vec3 n=normalize(cross(dFdx(world),dFdy(world)));
    float lit=abs(dot(n,normalize(lamp-world)));
    float edgeLight=1.-smoothstep(.001,.007,edge);
    float fibres=.056*grain+.011*laid;
    float depth=.54+.38*lit+.05*level;
    vec3 paper=vec3(.89,.64,.38)*(depth+fibres);
    paper=mix(paper,vec3(.94,.84,.62),.21+.10*noise2(uv*6.));
    float innerShadow=exp(-pow((uv.x+.045)/.077,2.));
    paper*=1.-.20*innerShadow;
    float fence=1.-smoothstep(.00065,.0024,abs(edge-.013));
    vec3 alloy=mix(vec3(.29,.135,.037),dye,.27);
    vec3 leafColour=mix(paper,alloy,.46*fence);
    leafColour+=edgeLight*vec3(.15,.090,.021);
    if(backing>.5) leafColour=mix(vec3(.28,.12,.053),dye,.32)*(.62+.30*lit+.13*grain);
    else if(uv.x>=0. && uv.x<=1.){
      vec3 g=texture(ink,uv).rgb;
      float written=1.-smoothstep(reveal*1.24-.064,reveal*1.24-.028,uv.x);
      float glyph=max(g.r,max(g.g,g.b))*written;
      vec3 pigment=mix(vec3(.015,.019,.030),dye*.103+.012,g.r);
      leafColour=mix(leafColour,pigment,glyph);
    }
    pixel=vec4(leafColour*alpha,alpha);
}"""

def texture_page(stage, kind, text):
    """Hand-set one inscription. Each kind has its own physical paper proportion."""
    with Image.open(ink_file(kind,text)) as image:
        rgb=image.convert("RGB")
        tx=stage.ctx.texture(rgb.size,3,rgb.tobytes(),alignment=1)
        ratio=rgb.height/rgb.width
    tx.build_mipmaps(); tx.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
    tx.repeat_x=tx.repeat_y=False
    return tx,ratio


class Folio:
    def __init__(self,stage,cues):
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        cols,rows=91,13
        pts=np.stack(np.meshgrid(np.linspace(-.32,1.32,cols),np.linspace(0,1,rows)),-1)
        ix=np.arange(cols*(rows-1)).reshape(rows-1,cols)[:,:-1].ravel()
        tris=ix[:,None]+[0,1,cols,1,cols+1,cols]
        self.leaf=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(pts.astype('f4').tobytes()),'2f','xy')],
                                         index_buffer=stage.ctx.buffer(tris.astype('i4').tobytes()))
        self.pages=[]
        for cue in cues:
            dye=[(v/255.)**2.2 for v in bytes.fromhex(cue['colour'][1:])]
            for kind,a,b,txt in inscriptions(cue):
                key=station(cue["name"],a)
                tex,ratio=texture_page(stage,kind,txt)
                self.pages.append((a,b,kind,dye,tex,ratio,key))

    def draw(self,lens,t,lamp,level):
        for a,b,kind,dye,tx,ratio,key in self.pages:
            if not a<t<b: continue
            opening=kit.smooth(a,a+.49,t); closing=kit.smooth(b-.36,b,t)
            centre,width,across,up,normal=paper_pose(key,t)
            tx.use(6)
            kit.put(self.program,vp=lens.vp,center=tuple(centre),across=tuple(across),up=tuple(up),
                    normal=tuple(normal),width=width,ratio=ratio,time=t,ink=6,
                    turn=1.-opening-closing,opacity=opening*(1.-closing),
                    dye=dye,lamp=tuple(lamp),level=level,reveal=opening)
            self.program["backing"].value=1.
            self.leaf.render()
            self.program["backing"].value=0.
            self.leaf.render()

def endpaper():
    """Marbled indigo and a double brass rule, like a bound letter album."""
    y,x=np.mgrid[-1:1:540j,-1:1:960j]
    lamp=np.exp(-2.9*((x+.54)**2+.65*(y+.72)**2))
    fold=.5+.5*np.cos(9*x+4*y+1.9*np.sin(3*y-.7*x))
    colour=(np.array([17,26,49])+lamp[...,None]*[33,16,5]
            +fold[...,None]*[3,3,5])
    im=Image.fromarray(np.uint8(np.clip(colour,0,255))).convert('RGBA')
    draw=ImageDraw.Draw(im)
    for inset,col in [(18,(126,93,64,255)),(21,(80,61,56,255))]:
        draw.rounded_rectangle((inset,inset,959-inset,539-inset),radius=7,outline=col,width=1)
    # Gilt tooling pressed into the album corners, away from the lettering.
    im=im.resize((1920,1080),Image.Resampling.BICUBIC)
    draw=ImageDraw.Draw(im)
    for side in (-1,1):
        for vertical in (-1,1):
            x0=51 if side==1 else 1868;y0=51 if vertical==1 else 1028
            for j in range(3):
                pts=[]
                for u in np.linspace(0.,1.,90):
                    aa=u*math.pi*(1.60+.08*j)
                    radius=(22.+9.*j)*(1.-.66*u)
                    x=23.+j*15+radius*np.sin(aa);y=28.+j*6-radius*np.cos(aa)
                    pts.append((x0+side*x,y0+vertical*y))
                draw.line(pts,fill=(130+j*8,91+j*5,57+j*4,255),width=2)
            for j in range(7):
                x=x0+side*(14.+j*10);y=y0+vertical*(10.+j*1.6)
                draw.ellipse((x-1.5,y-1.5,x+1.5,y+1.5),fill=(168,123,75,255))
    return np.asarray(im)

RELIEF_VERT="""#version 330
in vec2 xy;uniform mat4 vp;uniform sampler2D artwork;
uniform vec3 center;uniform float width,height;out vec2 uv;
void main(){
    uv=xy;vec4 ink=textureLod(artwork,xy,0.);
    float z=.009*ink.a +.010*(1.-abs(xy.x*2.-1.))+.003*cos(xy.y*13.);
    gl_Position=vp*vec4(center+vec3((xy.x-.5)*width,(.5-xy.y)*height,z),1.);
}"""
RELIEF_FRAG="""#version 330
in vec2 uv;uniform sampler2D artwork;uniform float reveal,fade;out vec4 pixel;
void main(){
 vec4 ink=texture(artwork,uv);
 float emboss=clamp(ink.a-texture(artwork,uv-vec2(.002,.003)).a,0.,1.);
 float write=smoothstep(-.08,.09,reveal-uv.x*.64-uv.y*.28);
 float a=ink.a*write*fade;
 vec3 paper=pow(ink.rgb,vec3(2.2))*(.92+.1*cos(uv.y*8.))+vec3(.35,.17,.04)*emboss;
 pixel=vec4(paper*a,a);
}"""

class PressedEmblem:
    def __init__(self,stage,rgba):
        self.program=stage.ctx.program(vertex_shader=RELIEF_VERT,fragment_shader=RELIEF_FRAG)
        self.ratio=rgba.shape[1]/rgba.shape[0]
        self.tx=stage.ctx.texture((rgba.shape[1],rgba.shape[0]),4,rgba.tobytes())
        self.tx.build_mipmaps()
        self.tx.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
        self.tx.repeat_x=self.tx.repeat_y=False
        c,r=26,21
        xy=np.stack(np.meshgrid(np.linspace(0,1,c),np.linspace(0,1,r)),-1)
        ix=np.arange(c*(r-1)).reshape(r-1,c)[:,:-1].ravel()
        faces=ix[:,None]+[0,1,c,1,c+1,c]
        self.shape=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(xy.astype("f4").tobytes()),"2f","xy")],
                                         index_buffer=stage.ctx.buffer(faces.astype("i4").tobytes()))
    def draw(self,lens,t,form):
        if not 330.<t<340.2:return
        self.tx.use(6)
        h=form['emblem_height']
        origin=np.array(form['centre'])-[0,0,.021]
        kit.put(self.program,vp=lens.vp,artwork=6,center=tuple(origin),height=h,width=h*self.ratio,
                fade=1.-kit.smooth(338.3,340.2,t),reveal=kit.smooth(330.,337.2,t)*1.12)
        self.shape.render()


class Frontispiece:
    """A sprung indigo endleaf with two successive gold-blocked title impressions."""
    def __init__(self,stage,assets):
        vs="""#version 330
        in vec2 xy;out vec2 uv;out vec3 world;
        uniform mat4 vp;uniform float t;
        void main(){
          uv=xy;
          vec2 p=xy-.5;
          vec3 across=normalize(vec3(1.,.025,.24)),up=normalize(vec3(.041,.97,-.245));
          vec3 n=normalize(cross(across,up));
          float fold=.035*p.x*p.x+.007*sin(4.*p.x+t*.12)+.0015*sin(p.y*11.+p.x*2.);
          world=vec3(-.285,.169,.248)+across*p.x*.434-up*p.y*.258+n*fold;
          gl_Position=vp*vec4(world,1.);
        }"""
        fs="#version 330\n"+kit.NOISE+"""
        in vec2 uv;in vec3 world;out vec4 colour;
        uniform sampler2D textA,textB;uniform float t,alpha;uniform vec3 light;
        void main(){
          vec2 edge=min(uv,1.-uv);
          float d=min(edge.x*.434,edge.y*.258);
          if(d<.00072*noise2(uv*610.))discard;
          vec3 n=normalize(cross(dFdx(world),dFdy(world)));
          float lil=abs(dot(n,normalize(light-world)));
          float yarn=noise2(uv*vec2(330.,650.))-.5;
          vec3 paper=mix(vec3(.014,.025,.034),vec3(.046,.102,.114),
                    .2+.28*lil+.08*yarn+.18*sin(uv.x*3.7));
          float tooling=1.-smoothstep(.00018,.00062,min(abs(d-.0045),abs(d-.0061)));
          vec3 col=paper+vec3(.37,.19,.065)*tooling;
          vec2 a=(uv-.5)/vec2(.76,.78)+.5, b=(uv-.5)/vec2(.87,.53)+.5;
          vec4 logo=texture(textA,clamp(a,0.,1.)),title=texture(textB,clamp(b,0.,1.));
          float first=smoothstep(.4,1.7,t)*(1.-smoothstep(6.95,8.0,t));
          float second=smoothstep(7.2,9.1,t)*(1.-smoothstep(19.15,20.85,t));
          if(all(lessThan(abs(a-.5),vec2(.5))))col=mix(col,pow(logo.rgb,vec3(1.65)),logo.a*first);
          if(all(lessThan(abs(b-.5),vec2(.5))))col=mix(col,pow(title.rgb,vec3(1.72)),title.a*second);
          colour=vec4(col*alpha,alpha);
        }"""
        self.program=stage.ctx.program(vertex_shader=vs,fragment_shader=fs)
        c,r=38,17
        xy=np.stack(np.meshgrid(np.linspace(0,1,c),np.linspace(0,1,r)),-1)
        ix=np.arange(c*(r-1)).reshape(r-1,c)[:,:-1].ravel()
        faces=ix[:,None]+[0,1,c,1,c+1,c]
        self.card=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(xy.astype('f4').tobytes()),'2f','xy')],
                                          index_buffer=stage.ctx.buffer(faces.astype('i4').tobytes()))
        self.titles=[]
        for key in ('concert','title'):
            with Image.open(assets/f'title-{key}.png') as raw:
                rgba=raw.convert('RGBA')
                tex=stage.ctx.texture(rgba.size,4,rgba.tobytes())
            tex.build_mipmaps();tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
            tex.repeat_x=tex.repeat_y=False
            self.titles.append(tex)
    def draw(self,lens,t,lamp):
        if t>=22.: return
        self.titles[0].use(5);self.titles[1].use(6)
        kit.put(self.program,vp=lens.vp,t=t,alpha=1.-kit.smooth(19.6,22.,t),
                light=tuple(lamp),textA=5,textB=6)
        self.card.render()
