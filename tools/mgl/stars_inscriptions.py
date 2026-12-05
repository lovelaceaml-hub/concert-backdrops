"""Project starlight lettering across a gently curved plane above the cloud deck."""
import numpy as np
import moderngl as gl

import kit


VERTEX = """#version 330
in vec2 coord;
uniform mat4 vp;
uniform vec3 station, rightAxis, upAxis, normalAxis;
uniform vec2 extent;
out vec2 uv;
out float fold; out vec3 surfacePoint;
void main(){
    uv=coord*.5+.5;
    fold=.38*coord.x*coord.x+.17*coord.y+.11*sin(coord.x*3.1+coord.y*.54);
    vec3 pos=station+rightAxis*coord.x*extent.x+upAxis*coord.y*extent.y
             +normalAxis*fold;
    surfacePoint=pos;
    gl_Position=vp*vec4(pos,1.);
}
"""

FRAGMENT = """#version 330
in vec2 uv; in float fold; in vec3 surfacePoint;
uniform sampler2D ink; uniform vec2 stepUV; uniform vec3 source,sourceColour;
out vec4 colour;
void main(){
    vec4 face=texture(ink,uv);
    // The lantern lighting the expression is fixed in the set. As the lens
    // arcs around the fold the gilt turns onto a different side of each glyph.
    vec3 L=normalize(source-surfacePoint);
    vec3 dx=dFdx(surfacePoint), dy=dFdy(surfacePoint);
    vec2 grazing=vec2(dot(L,normalize(dx)),dot(L,normalize(dy)));
    vec2 bevel=grazing*stepUV*2.2;
    float litEdge=clamp(face.a-texture(ink,uv+bevel).a,0.,1.);
    float shadow=clamp(face.a-texture(ink,uv-bevel).a,0.,1.);
    float gild=litEdge*(.52+.48*length(grazing));
    vec3 c=face.rgb*(1.-.18*shadow)+mix(sourceColour,vec3(1.,.82,.54),.57)*gild*.76;
    colour=vec4(c*(1.-.065*fold),face.a);
}
"""

CARD = """#version 330
in vec2 uv; uniform float reveal; out vec4 colour;
void main(){
    vec2 p=uv-vec2(.5,.64);
    float glow=exp(-dot(p*vec2(1.8,2.5),p*vec2(1.8,2.5))*3.);
    vec3 c=mix(vec3(.009,.014,.047),vec3(.036,.064,.15),glow);
    c+=vec3(.022,.008,.012)*exp(-length(uv-vec2(.84,.33))*4.);
    colour=vec4(c*reveal,reveal);
}
"""


MIST = """#version 330
in vec2 uv; uniform float readLight, time; out vec4 colour;
void main(){
    // The shadowed side of a cloud bank fills the near, lower field. Its
    // irregular top catches a little blue from the sky as the camera advances.
    float ridge=.40+.045*sin(uv.x*4.5+time*.032)+.018*sin(uv.x*14.-time*.044);
    ridge+=.012*sin(uv.x*39.+time*.032)*sin(uv.x*8.+time*.011);
    float depth=1.-smoothstep(ridge-.17,ridge+.15,uv.y);
    float cover=readLight*depth*.85;
    float scatter=.5+.5*sin(uv.x*4.+uv.y*8.-time*.057);
    vec3 c=mix(vec3(.006,.012,.026),vec3(.025,.031,.069),scatter);
    c+=vec3(.011,.008,.022)*exp(-abs(uv.y-ridge)*17.)*(.45+.55*scatter);
    colour=vec4(c*cover,cover);
}
"""


class CloudWriting:
    def __init__(self, stage):
        ctx = stage.ctx
        self.ink = ctx.texture((stage.W,stage.H),4,dtype='f2')
        self.ink.filter = (gl.LINEAR, gl.LINEAR)
        self.ink.repeat_x = self.ink.repeat_y = False
        self.fbo = ctx.framebuffer([self.ink])
        self.prog = ctx.program(vertex_shader=VERTEX,fragment_shader=FRAGMENT)
        x,y = np.meshgrid(np.linspace(-1,1,26),np.linspace(-1,1,9))
        uv = np.stack([x,y],-1).astype('f4')
        ids = np.arange(x.size,dtype='i4').reshape(x.shape)
        a,b,c,d = ids[:-1,:-1],ids[:-1,1:],ids[1:,:-1],ids[1:,1:]
        faces = np.stack([a,b,c,c,b,d],-1)
        self.sheet = ctx.vertex_array(self.prog, [(ctx.buffer(uv.tobytes()),'2f','coord')],ctx.buffer(faces.tobytes()))
        self.card = stage.screen(CARD)
        self.mist = stage.screen(MIST)

    def draw(self,scene,stage,lens,t,blocks):
        ctx=stage.ctx
        ctx.disable(gl.DEPTH_TEST)
        self.fbo.use()
        self.fbo.clear(0,0,0,0)
        ctx.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
        for block in blocks:
            block.draw(t,scene.blocks)
        ctx.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        stage.ms.use()
        shade=scene.reading(t)
        if shade>.01:
            stage.run(self.mist,stage.ms,readLight=shade,time=t)
        ctx.enable(gl.DEPTH_TEST)
        # The paper star throws light onto a fixed cloud fold for this thought.
        # The camera is free to pass it and both use the world-space star key.
        from stars_flight_score import HOLDS
        start,end=min(HOLDS,key=lambda ab: abs(t-(ab[0]+ab[1])*.5))
        beam=scene.lens((start+end)*.5,lens.aspect,(0,0))
        depth=6.8
        station=beam.pos+depth*beam.f
        # Assign each inscription to the star that carries its campaign colour.
        if t < 53:
            name,shade="second",(1.,.17,.19)
        elif t < 110:
            name,shade="comp",(.21,.39,1.)
        else:
            name,shade="enc",(.67,.37,1.)
        self.ink.use(0)
        kit.put(self.prog,ink=0,vp=lens.vp,station=tuple(station),rightAxis=tuple(beam.r),
                upAxis=tuple(beam.u),normalAxis=tuple(beam.f),
                extent=(depth*beam.tan*beam.aspect,depth*beam.tan),
                stepUV=(1./stage.W,1./stage.H),source=tuple(scene.place(name)),sourceColour=shade)
        self.sheet.render(gl.TRIANGLES)
