"""Laid-paper correspondence, hand-set in warm metal ink and lit by the desk lamp."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import moderngl as gl

import kit
from lettering import TYPE, FONTS

SIZE = (1240, 590)
MARGIN = 86

VERT = """#version 330
in vec2 xy;
uniform vec3 center,across,up,normal;uniform mat4 vp;uniform float width,turn,time;
out vec2 uv;out vec3 world;
void main(){
    uv=xy;
    float x=xy.x-.5,y=.5-xy.y;
    float curl=.095*x*x+.014*sin(4.*x+.45*time);
    float lean=.045*x +.009*sin(6.*x+time*.15);
    float theta=turn*(.58+.78*xy.x);
    vec3 edge=across*cos(theta)+normal*sin(theta);
    world=center+width*(edge*x+up*(y*590./1240.+lean)+normal*curl);
    gl_Position=vp*vec4(world,1.);
}"""
FRAG = "#version 330\n"+kit.NOISE+"""
uniform sampler2D ink;uniform vec3 dye,lamp;uniform float time,reveal,opacity,level;
in vec2 uv;in vec3 world;out vec4 pixel;
void main(){
    vec2 edge=min(uv,1.-uv);
    float d=min(edge.x,edge.y*590./1240.);
    float torn=.0014+.0015*noise2(uv*168.);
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
    float gild=edgeFoil*(.49+.38*sin(uv.x*4.+time*.17))+.46*bevel;
    paper+=gild*mix(dye,vec3(.91,.63,.28),.7)*.40;
    vec3 glyph=texture(ink,uv).rgb;
    float front=reveal*1.23-.06;
    float write=1.-smoothstep(front-.018,front+.025,uv.x);
    vec3 body=vec3(.98,.83,.61)*(.96+.04*localLight);
    vec3 colour=paper+write*(glyph.r*(dye*.82+vec3(.35,.23,.13))
                 +glyph.g*vec3(1.13,.96,.72)+glyph.b*body);
    float lead=exp(-abs(front-uv.x)*60.)*(1.-smoothstep(.86,1.,reveal));
    colour+=dye*lead*max(glyph.g,glyph.r)*.56;
    pixel=vec4(colour*alpha,alpha);
}"""

def texture_page(stage, name, content, main, remotion=None):
    if remotion:
        with Image.open(remotion) as src:
            rgba = src.convert("RGBA")
            mask = Image.new("RGB", rgba.size)
            mask.paste(rgba, mask=rgba.getchannel("A"))
            texture = stage.ctx.texture(mask.size, 3, mask.tobytes(), alignment=1)
        texture.build_mipmaps()
        texture.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        texture.repeat_x = texture.repeat_y = False
        return texture
    scale=2 if stage.W>1920 else 1
    tex_size=tuple(v*scale for v in SIZE)
    masks=[Image.new("L",tex_size) for _ in range(3)]
    def face(name,size):
        return ImageFont.truetype(str(TYPE/(FONTS[name]+".ttf")),int(size*scale))
    title=face('sans-medium',59)
    draw=ImageDraw.Draw(masks[0])
    cursor=MARGIN*scale
    for char in name.upper():
        draw.text((cursor,62*scale),char,font=title,fill=255,anchor='lt')
        cursor+=title.getlength(char)+5*scale
    draw.line(tuple(a*scale for a in (MARGIN,144,MARGIN+200,144)),fill=235,width=3*scale)
    # The binder's blind-stamped olive sprig finishes the short rule.
    for j in range(4):
        x=(MARGIN+214+j*14)*scale; y=(145-j*2)*scale
        draw.arc((x,y-8*scale,x+20*scale,y+2*scale),180,340,fill=190,width=2*scale)
        draw.arc((x+5*scale,y,x+23*scale,y+9*scale),12,164,fill=178,width=2*scale)
    def block(value,y,font,size,ch):
        font=face(font,size)
        lines=['']
        for word in value.split():
            joined=(lines[-1]+' '+word).strip()
            if lines[-1] and font.getlength(joined)>(SIZE[0]-2*MARGIN)*scale:
                lines.append(word)
            else: lines[-1]=joined
        for line in lines:
            ImageDraw.Draw(masks[ch]).text((MARGIN*scale,y*scale),line,font=font,fill=255,anchor='lt')
            y+=round(size*1.13)
        return y
    if main:
        y=block(content[0],178,'serif-bold-italic',72,1)
        y=block(content[1],y+22,'sans',47,2)
    else:
        y=block(content,179,'serif',61,2)
    if y>SIZE[1]-16:
        raise ValueError(f"{name} copy ends at {y} on {SIZE[1]}-pixel folio")
    image=Image.merge('RGB',masks)
    tx=stage.ctx.texture(tex_size,3,image.tobytes(),alignment=1)
    tx.build_mipmaps();tx.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
    tx.repeat_x=tx.repeat_y=False
    return tx

class Folio:
    def __init__(self,stage,cues,remotion=None):
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        cols,rows=50,6
        pts=np.stack(np.meshgrid(np.linspace(0,1,cols),np.linspace(0,1,rows)),-1)
        ix=np.arange(cols*(rows-1)).reshape(rows-1,cols)[:,:-1].ravel()
        tris=ix[:,None]+[0,1,cols,1,cols+1,cols]
        self.leaf=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(pts.astype('f4').tobytes()),'2f','xy')],
                                         index_buffer=stage.ctx.buffer(tris.astype('i4').tobytes()))
        self.pages=[]
        rendered=iter(remotion or ())
        for cue in cues:
            for i,(a,b,content) in enumerate(cue['pages']):
                dye=[(v/255.)**2.2 for v in bytes.fromhex(cue['colour'][1:])]
                self.pages.append((a,b,dye,texture_page(stage,cue['name'],content,i==0,next(rendered,None)),cue['side'],content.get('kind','example') if isinstance(content,dict) else 'legacy'))
    def draw(self,lens,t,lamp,level):
        for a,b,dye,tx,side,kind in self.pages:
            if not a<t<b: continue
            opening=kit.smooth(a,a+(1.1 if kind=="legacy" else .55),t)
            closing=kit.smooth(b-(.8 if kind=="legacy" else .40),b,t)
            depth=np.clip(lens.focus*.68,.26,.90)
            span=depth*lens.tan
            # A lifted leaf follows the reader at arm's length, with a slight
            # world-space lag toward the lamp; geometry bows back at its edges.
            center=(lens.pos+depth*lens.f+span*((.64*side+.04*math.sin(t*.1))*lens.r
                          +(.43-.09*(1.-opening))*lens.u))
            width=span*(1.91 if kind in ("phrase","legacy") else 1.79)
            tx.use(6)
            kit.put(self.program,vp=lens.vp,center=tuple(center),across=tuple(lens.r),
                    up=tuple(lens.u),normal=tuple(-lens.f),width=width,time=t,ink=6,
                    turn=.36*(1-opening)-.42*closing,opacity=opening*(1-closing),
                    dye=dye,lamp=tuple(lamp),level=level,reveal=opening)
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
