"""Walnut and bronze joinery in the writing room, with a stone loggia across the lake."""
import math

import numpy as np

import kit


BRONZE, WALNUT, STONE, GLOW, TREE = range(20, 25)


def profile_ring(x, y, z, radius, cross, material, axis='z'):
    a = np.linspace(0, 2 * np.pi, 49)
    if axis == 'z':
        path = np.column_stack((x+radius*np.cos(a), y+radius*np.sin(a), np.full_like(a,z)))
    else:
        path = np.column_stack((x+radius*np.cos(a), np.full_like(a,y), z+radius*np.sin(a)))
    return kit.tube(path,cross,7,material)


def marquetry_window(z, lower, upper, half):
    """Layer beading and carved scrolls in front of the recessed original timberwork."""
    meshes=[]
    centre=(upper+lower)/2
    height=upper-lower
    for step,(edge,lip,breadth) in enumerate([(0.061,.102,.034),(.076,.086,.019),(.094,.067,.028)]):
        for side in (-1,1):
            meshes.append(kit.box((side*(half+edge),centre,z+lip),(breadth,height+.23,.035),WALNUT))
        meshes.append(kit.box((0,upper+edge,z+lip),(2*half+2*edge,breadth,.035),WALNUT))
        meshes.append(kit.box((0,lower-edge,z+lip),(2*half+2*edge,breadth,.038),WALNUT))
    for side in (-1,1):
        x=side*(half+.002)
        meshes.append(kit.tube([(x,lower,z+.075),(x,upper,z+.075)],.006,8,BRONZE))
        # Swept opposing whiplash stems, unfurling into two narrow metal leaves.
        # They touch the architectural stile and frame the flight above the sill.
        for sign,root in ((1,lower+.035),(-1,upper-.03)):
            for length,depth in ((.32,.00),(.195,.008)):
                path=[]
                for u in np.linspace(0,1,32):
                    path.append((side*(half-.025-length*u*u),root+sign*(.19*(1-u)**2+.039*np.sin(np.pi*2*u)),z+.066+depth))
                meshes.append(kit.tube(path,np.linspace(.006,.0025,len(path)),8,BRONZE))
                for u in (.27,.60):
                    origin=np.array(path[int(u*(len(path)-1))]); a=np.linspace(0,2*math.pi,25)
                    xx=origin[0]-side*(.022*(1-np.cos(a))+.011*np.sin(a))
                    yy=origin[1]+sign*(.025*(1-np.cos(a))-.012*np.sin(a))
                    meshes.append(kit.tube(np.column_stack((xx,yy,origin[2]+.003*np.sin(a))),.0023,6,BRONZE))
    # An ebony dentil apron beneath a moulded bullnose sill.
    for y,dep,thick,mat in [(lower-.022,.155,.016,BRONZE),(lower-.038,.145,.026,WALNUT),(lower-.093,.104,.035,WALNUT)]:
        meshes.append(kit.box((0,y,z+dep),(2*half+.21,thick,.057),mat))
    for x in np.linspace(-half,half,39):
        meshes.append(kit.box((x,lower-.069,z+.109),(.021,.043,.040),WALNUT))
    return kit.join(meshes)


def casement_detail(half, lower, upper, z):
    meshes=[]
    height=upper-lower
    for x in (.025,half/2,half-.026):
        for of in (-.012,.012):
            meshes.append(kit.tube([(x+of,lower+.032,z+.021),(x+of,upper-.02,z+.021)],.0034,7,BRONZE))
    for k in range(1,4):
        y=lower+height*k/4
        meshes.append(kit.tube([(.030,y+.010,z+.019),(half-.032,y+.010,z+.019)],.0028,7,BRONZE))
    for y in (lower+.17,upper-.16):
        meshes.append(kit.box((half-.04,y,z+.023),(.054,.085,.011),BRONZE))
        for dx in (-.014,.014):
            for dy in (-.025,.025):
                meshes.append(profile_ring(half-.04+dx,y+dy,z+.029,.003,.0015,BRONZE))
    return kit.join(meshes)


def lakeside():
    # Each arch has actual air beneath it and individually jointed voussoirs.
    parts=[]
    z=-12.9
    for span in range(6):
        x=-6.1+span*1.28
        h=.51
        r=.59
        for i in range(15):
            arc=np.linspace(i*math.pi/15+.004,(i+1)*math.pi/15-.004,4)
            for zz in (z,z-.45):
                U,A=np.meshgrid((r,r+.105),arc,indexing='ij')
                parts.append(kit.sheet(np.stack((x+U*np.cos(A),-.51+U*np.sin(A)*h/r,np.full_like(A,zz)),-1),STONE,facing=(0,1,4)))
        for side in (-1,1):
            parts.append(kit.box((x+side*(r+.035),-.36,z-.2),(.14,.39,.46),STONE))
        # Solid spandrel above the arch, alternating edges in the limestone.
        a=np.linspace(0,math.pi,19)
        low=np.column_stack((x+(r+.105)*np.cos(a),-.51+(r+.105)*np.sin(a)*h/r,np.full_like(a,z-.006)))
        top=low.copy();top[:,1]=.221
        parts.append(kit.sheet(np.stack((low,top)),STONE,facing=(0,1,4)))
        parts.append(kit.box((x,.22,z-.17),(1.29,.074,.54),STONE))
        for dx in (-.5,-.25,0,.25,.5):
            parts.append(kit.box((x+dx,.328,z+.028),(.036,.17,.041),STONE))
        parts.append(kit.box((x,.414,z+.025),(1.29,.032,.068),STONE))
        if span%2==0:
            parts.append(kit.tube([(x,.24,z+.035),(x,.75,z+.035)],.014,8,BRONZE))
            parts.append(kit.move(kit.lathe([[(.017,0),(.054,.014),(.041,.132),(.006,.157)]],6,GLOW),(x,.72,z+.035)))
    # A grove behind the bridge gives the rails and arch profile a contrasting silhouette.
    rng=np.random.default_rng(327)
    for i in range(34):
        x=rng.uniform(-10,8); depth=rng.uniform(-24,-16.5); h=rng.uniform(.5,1.75); w=rng.uniform(.13,.40)
        crown=[(.02,0),(.68*w,h*.12),(w,h*.34),(.72*w,h*.64),(.28*w,h*.89),(.006,h)]
        parts.append(kit.move(kit.lathe([crown],18,TREE,bump=lambda a,y,r:r*(1+.10*np.cos(5*a+7*y))),(x,-.17,depth)))
    return kit.join(parts)
