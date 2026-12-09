"""Rose handover anatomy derived from the project's CC0 MakeHuman hm08 mesh.

Asset and original source attribution are in assets/p3d/README.md. The film
uses its head and hand surfaces, transformed into the authored local poses.
"""
from pathlib import Path

import numpy as np


def extremities(offset):
    path=Path(__file__).resolve().parents[2]/'assets/p3d/body_v1.npz'
    figure='woman' if offset else 'man'
    parts=[]
    with np.load(path) as body:
        verts=body['verts_'+figure]
        faces=body['tris']
        heads,tails=body['head_'+figure],body['tail_'+figure]
        names=body['bone_names'].tolist()
        dominant=body['w_idx'][np.arange(len(verts)),body['w_val'].argmax(axis=1)]
    for joint in (2,6,9):
        if joint==2:
            axis=np.eye(3)
            centre=heads[names.index('head')].copy()
            min_y=centre[1]-.026
            select=verts[:,1]>min_y
            centre[1]=min_y
            local=(verts-centre)@axis
            length=local[select,1].max()
        else:
            side='.R' if joint==6 else '.L'
            start=heads[names.index('wrist'+side)]
            tip=tails[names.index('finger3-3'+side)]
            longitudinal=(tip-start)/np.linalg.norm(tip-start)
            width=heads[names.index('finger2-1'+side)]-heads[names.index('finger5-1'+side)]
            width=width-longitudinal*(width@longitudinal)
            width=width/np.linalg.norm(width)
            if side=='.R':width=-width
            front=np.cross(width,longitudinal)
            axis=np.column_stack((width,longitudinal,front))
            local=(verts-start)@axis
            length=np.linalg.norm(tip-start)
            usable=[i for i,n in enumerate(names) if n.endswith(side) and
                    (n.startswith('finger') or n.startswith('wrist') or n.startswith('lowerarm02'))]
            select=np.isin(dominant,usable)&(local[:,1]>=-.014)
        picked=faces[np.all(select[faces],axis=1)]
        use,indices=np.unique(picked,return_inverse=True)
        pos=local[use].copy()
        triangles=indices.reshape(-1,3)
        a,b,c=pos[triangles].transpose(1,0,2)
        cross=np.cross(b-a,c-a)
        normal=np.zeros_like(pos)
        for corners in triangles.T: np.add.at(normal,corners,cross)
        normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-9)
        u=np.arctan2(pos[:,0],pos[:,2])/(2*np.pi)+.5
        pos[:,1]/=length
        if joint!=2:
            # Curve the fingertips around the narrow rose stem.
            close=np.maximum(pos[:,1]-.36,0)
            pos[:,2]+=.056*close*close
            pos[:,1]-=.19*close*close
        data=np.column_stack((pos,normal,u,pos[:,1],np.full(len(pos),joint+offset)))
        parts.append((data.astype('f4'),triangles.astype('i4')))
    return parts
