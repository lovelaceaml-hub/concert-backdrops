"""Laid-paper correspondence, hand-set in warm metal ink and lit by the desk lamp."""
import math
import numpy as np
from PIL import Image, ImageDraw
import moderngl as gl
from s03_folio_render import ink_file, inscriptions

import kit


VERT = """#version 330
in vec2 xy;
uniform vec3 center,across,up,normal;uniform mat4 vp;uniform float width,turn,time,ratio,backing;
out vec2 uv;out vec3 world;
void main(){
    uv=xy;
    float x=xy.x-.5,y=.5-xy.y;
    float curl=.13*x*x+.016*sin(4.*x+.32*time)+.031*abs(x-.33);
    float lean=.045*x +.009*sin(6.*x+time*.15);
    float tip=smoothstep(.67,1.,xy.x)*smoothstep(.57,1.,1.-xy.y);
    curl+=.072*tip*tip;
    float theta=turn*(.58+.78*xy.x)+.16*tip;
    vec3 edge=across*cos(theta)+normal*sin(theta);
    world=center+width*(edge*(x+.008*backing)+up*(y*ratio+lean-.012*backing)+normal*(curl-.009*backing));
    gl_Position=vp*vec4(world,1.);
}"""
FRAG = "#version 330\n"+kit.NOISE+"""
uniform sampler2D ink;uniform vec3 dye,lamp;uniform float time,reveal,opacity,level,ratio,backing;
in vec2 uv;in vec3 world;out vec4 pixel;
void main(){
    vec2 edge=min(uv,1.-uv);
    float d=min(edge.x,edge.y*ratio);
    float torn=.0017+.0034*noise2(uv*168.);
    float folded=(1.-uv.x)+uv.y*ratio;
    float turnLine=.050+.012*sin(uv.x*10.+time*.23);
    if(folded<turnLine*.48) discard;
    float alpha=smoothstep(torn,torn+max(fwidth(d),.001),d)*opacity;
    float fibre=noise2(uv*vec2(540.,290.))+.35*noise2(uv*vec2(170.,720.));
    float edgeFoil=1.-smoothstep(.0007,.002,abs(d-.0185));
    float bevel=1.-smoothstep(.002,.010,d);
    vec3 light=lamp-world;float localLight=1./(1.+10.*dot(light,light));
    float hinge=exp(-abs(uv.x-.039)*106.);
    float leafLayer=1.-smoothstep(.001,.003,abs(d-.009));
    float corner=1.-smoothstep(.0008,.0028,abs(length(edge*vec2(1.,.48)-vec2(.021,.022))-.041));
    vec3 paper=mix(vec3(.040,.021,.030),vec3(.094,.051,.047),.20+.39*uv.y+.21*fibre);
    paper+=vec3(.044,.019,.008)*localLight +vec3(.094,.042,.024)*(hinge+.28*leafLayer);
    paper+=.10*corner*vec3(.64,.38,.16);
    vec3 fibreNormal=normalize(cross(dFdx(world),dFdy(world)));
    float lambert=abs(dot(fibreNormal,normalize(lamp-world)));
    paper*=.69+.23*lambert+.15*level;
    float gild=edgeFoil*(.49+.38*sin(uv.x*4.+time*.17))+.46*bevel;
    paper+=gild*mix(dye,vec3(.91,.63,.28),.7)*.40;
    vec3 glyph=texture(ink,uv).rgb;
    float front=reveal*1.23-.06;
    float write=1.-smoothstep(front-.018,front+.025,uv.x);
    vec3 body=vec3(.98,.83,.61)*(.96+.04*localLight);
    float foldedTip=1.-smoothstep(turnLine-.001,turnLine+.002,folded);
    paper=mix(paper,vec3(.36,.202,.094)*(.80+.17*fibre),foldedTip);
    float shadow=exp(-abs(folded-turnLine)*92.);
    paper*=1.-.36*shadow;
    vec3 colour=paper+write*(glyph.r*(dye*.82+vec3(.35,.23,.13))
                 +glyph.g*vec3(1.13,.96,.72)+glyph.b*body);
    float lead=exp(-abs(front-uv.x)*60.)*(1.-smoothstep(.86,1.,reveal));
    colour+=dye*lead*max(glyph.g,glyph.r)*.56;
    if(backing>.5) colour=vec3(.30,.20,.115)*(.73+.21*fibre)+edgeFoil*.14;
    float inkShape=write*max(glyph.r,max(glyph.g,glyph.b));
    // Sized paper scatters the lamp in its fibres. The feathered margins
    // transmit a little of the room, while the ink bed blocks moving highlights.
    float stock=smoothstep(.004,.035,d);
    float material=mix(.58,.965,max(stock,inkShape));
    if(backing>.5) material=.64;
    pixel=vec4(colour*(alpha*material),alpha*material);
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
    def __init__(self,stage,cues,camera):
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        cols,rows=50,8
        pts=np.stack(np.meshgrid(np.linspace(0,1,cols),np.linspace(0,1,rows)),-1)
        ix=np.arange(cols*(rows-1)).reshape(rows-1,cols)[:,:-1].ravel()
        tris=ix[:,None]+[0,1,cols,1,cols+1,cols]
        self.leaf=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(pts.astype('f4').tobytes()),'2f','xy')],
                                         index_buffer=stage.ctx.buffer(tris.astype('i4').tobytes()))
        self.pages=[]
        for cue in cues:
            dye=[(v/255.)**2.2 for v in bytes.fromhex(cue['colour'][1:])]
            for kind,a,b,txt in inscriptions(cue):
                anchor=camera((a+b)*.5,stage.W/stage.H)
                tex,ratio=texture_page(stage,kind,txt)
                self.pages.append((a,b,kind,dye,tex,ratio,cue["side"],anchor))

    def draw(self,lens,t,lamp,level):
        for a,b,kind,dye,tx,ratio,side,anchor in self.pages:
            if not a<t<b: continue
            opening=kit.smooth(a,a+1.0,t); closing=kit.smooth(b-.72,b,t)
            depth=np.clip(lens.focus*.67,.25,.90);span=depth*lens.tan
            width=span*({"name":1.44,"quote":1.92,"meaning":1.83}[kind])
            # The floating letter is tethered to the desk: retain the reference angle
            # and a bounded part of its true parallax as the camera moves past it.
            delta=anchor.pos-lens.pos
            drift=np.clip([delta@lens.r,delta@lens.u],-.15*span,.15*span)
            across=kit.unit(.80*lens.r+.20*anchor.r-.045*side*lens.f)
            up=kit.unit(.85*lens.u+.15*anchor.u+.025*lens.f)
            centre=lens.pos+depth*lens.f+(.35*side*span+.60*drift[0])*lens.r
            # The desk takes the early correspondence and late flock pages. This
            # keeps both profiles and the centre of the assembling emblem visible.
            on_desk=(a<81 or a>=304)
            shelf=-.56 if on_desk else .57
            centre+=(shelf*span+.40*drift[1]+span*.07*(opening-1))*lens.u
            tx.use(6)
            kit.put(self.program,vp=lens.vp,center=tuple(centre),across=tuple(across),up=tuple(up),
                    normal=tuple(-lens.f),width=width,ratio=ratio,time=t,ink=6,
                    turn=.56*(1-opening)-.51*closing,opacity=opening*(1-closing),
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
