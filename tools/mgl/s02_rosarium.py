"""The winter rosarium. A crescent of stone arches and two shallow bridges round the pool."""
import math

import numpy as np

import kit


STONE, GILT, GLASS, IVY = 5, 6, 7, 8


def bay(width):
    pieces = []
    r = width / 2
    spring, depth = 2.53, .42
    # Each voussoir has a real intrados, extrados and two joint faces.
    for i in range(15):
        a, b = np.pi * (i + .028) / 15, np.pi * (i + .972) / 15
        radii = [r, r + (.46 if i == 7 else .30)]
        ends = [[(rr * math.cos(t), spring + rr * math.sin(t)) for rr in radii]
                for t in (a,b)]
        ab = [ends[0][0],ends[1][0],ends[1][1],ends[0][1]]
        near = [(x,y,depth) for x,y in ab]
        far = [(x,y,-depth) for x,y in ab]
        pieces.extend([kit.quad(*near,mat=STONE),kit.quad(*reversed(far),mat=STONE)])
        for j in range(4):
            k=(j+1)%4
            pieces.append(kit.quad(near[j],far[j],far[k],near[k],mat=STONE))
    # Climbing foliage crosses only the upper quarter of the opening. Every
    # leaf is a folded sheet, with darker doubles behind the front vine.
    for layer in range(2):
        phase=.73+.92*layer
        t=np.linspace(.07,3.05,61)
        rr=r+.09+.105*np.sin(4*t+phase)
        branch=np.column_stack((rr*np.cos(t),spring+rr*np.sin(t),.47+.12*np.sin(5*t+phase)))
        pieces.append(kit.tube(branch,.031-.008*layer,7,IVY))
        for j,t0 in enumerate(np.linspace(.19,2.98,27)):
            if (j+layer)%5==0: continue
            rad=r+.09+.105*np.sin(4*t0+phase)
            stalk=np.array((rad*np.cos(t0),spring+rad*np.sin(t0),.47+.12*np.sin(5*t0+phase)))
            hand=1 if (j+layer)%2 else -1
            axis=np.array((.18*hand*np.cos(t0)-.16*np.sin(t0),-.18+.15*hand*np.sin(t0),.074))
            wide=np.array((-.055*axis[1]/.2,.055*axis[0]/.2,.015))
            v=np.linspace(0,1,7)[:,None,None];u=np.array([-1.,0.,1.])[None,:,None]
            leaf=stalk+v*axis+u*wide*np.sin(np.pi*v)
            leaf[:,:,2]+=(1-u[0,:,0]**2)[None,:]*.025*np.sin(np.pi*v[:,0,0])[:,None]
            pieces.append(kit.sheet(leaf,IVY))
    for side in (-1,1):
        x=side*(r+.14)
        profile=[(.34,0),(.35,.12),(.28,.17),(.30,.22),(.24,.31),
                 (.188,.46),(.184,2.15),(.22,2.23),(.24,2.28),(.21,2.33),(.31,2.43),(.33,spring)]
        shaft=kit.lathe([profile],around=32,mat=STONE,
                     bump=lambda a,h,r:r*(1-.052*np.maximum(0,np.cos(12*a))**4))
        pieces.append(kit.move(shaft,(x,0,0)))
        pieces.append(kit.move(kit.lathe([[ (.205,2.18),(.228,2.20),(.209,2.22)]],32,GILT),(x,0,0)))
    # A thin bronze rosette is suspended in the arch. The centre remains open to the sky.
    theta=np.linspace(0,2*np.pi,65)
    circ=lambda scale,y,z: np.column_stack((scale*np.cos(theta),y+scale*np.sin(theta),z+theta*0))
    pieces.append(kit.tube(circ(.34,spring+r-.49,.45),.034,7,GILT))
    for angle in np.arange(5)*2*np.pi/5:
        petal=.085+.063*np.cos(theta)
        x=petal*np.cos(theta)+.12
        y=.064*np.sin(theta)
        curve=np.column_stack((x*np.cos(angle)-y*np.sin(angle),
                               spring+r-.49+x*np.sin(angle)+y*np.cos(angle),theta*0+.45))
        pieces.append(kit.tube(curve,.014,6,GILT))
    return kit.join(pieces)


def lamp():
    base=kit.lathe([[ (.25,0),(.25,.085),(.17,.13),(.115,.20),(.102,.65),
                      (.16,.73),(.20,.75),(.17,.80)]],24,STONE)
    crown=kit.lathe([[ (.20,1.17),(.22,1.20),(.18,1.24),(.07,1.34),(.018,1.40)]],20,GILT)
    glass=kit.lathe([[ (.11,.80),(.163,.94),(.147,1.13),(.126,1.18)]],20,GLASS)
    cage=[]
    for a in np.arange(6)*np.pi/3:
        profile=[(.135,.79),(.175,.94),(.166,1.12),(.153,1.18)]
        cage.append(kit.tube([(r*np.cos(a),y,r*np.sin(a)) for r,y in profile],.013,6,GILT))
    return kit.join([base,crown,glass,*cage])


def structure():
    pieces=[]
    arc=bay(4.30)
    lantern=lamp()
    # Off-axis and open on the front, so the title, the gift and the final emblem stay in open air.
    for theta in np.radians([-96,-76,-56,-36,-16,4,24,44,64,84]):
        x,z=19.8*math.sin(theta),-18.2*math.cos(theta)
        pieces.append(kit.move(arc,(x,1.27,z),turn=-math.degrees(theta)))
        pieces.append(kit.move(lantern,(x*.86,1.10,z*.86),scale=1.24))
    for side in (-1,1):
        # A stone bridge crosses a side channel, its shallow steps and reflected rails lead the eye in.
        cx,cz=side*8.4,-3.4
        a=np.linspace(-1,1,31)
        x=cx+4.0*a
        y=.50+.94*(1-a*a)
        for z in (cz-.63,cz+.63):
            for lift,r,material in [(0,.13,STONE),(.69,.059,GILT)]:
                pieces.append(kit.tube(np.column_stack((x,y+lift,z+0*a)),r,10,material))
            for t in np.linspace(-.94,.94,13):
                h=.50+.94*(1-t*t)
                x0=cx+4*t
                pieces.append(kit.tube([(x0,h,z),(x0,h+.68,z)],.035,8,GILT))
        for t in np.linspace(-1,1,22):
            pieces.append(kit.box((cx+4*t,.42+.94*(1-t*t),cz),(.366,.20,1.39),STONE))
        for x0 in (cx-4.08,cx+4.08):
            pieces.append(kit.move(lantern,(x0,.41,cz+.75),scale=.90))
    return kit.join(pieces)
