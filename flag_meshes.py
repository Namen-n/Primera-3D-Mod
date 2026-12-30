# SPDX-License-Identifier: AGPL-3.0-only
"""Draped wall flags, free-standing standards and folded cloth."""
from math import sin, tau
from structure_parts import texel


def flag_items():
    # Only world sprites. Hand sprites, map markers, posters and stickers
    # have different roles, even where they share a file with the flag.
    flags='modular_bandastation/objects/icons/obj/structures/flags.dmi'
    banners='modular_bandastation/objects/icons/obj/items/banner.dmi'
    trade='modular_bandastation/overmap/icons/trade_insignia.dmi'
    ctf='icons/obj/banner.dmi'
    items={}
    for path,key in [('', 'coder'),('/nanotrasen','nt'),('/syndicate','syndi'),
                     *[('/'+s,s) for s in ('ssc','tizira','mothic','mars','terragov','ussp')]]:
        items['/obj/item/sign/flag'+path]=(flags,'folded_'+key,'')
    for color in ('red','blue','yellow','green'):
        items['/obj/item/ctf_flag/'+color]=(ctf,'banner-'+color,'')
        if color in ('red','blue'):
            items['/obj/item/banner/'+color]=(ctf,'banner-'+color,'')
    def standard(path,icon,state):
        for suffix in ('','/mundane'):
            items['/obj/item/banner/'+path+suffix]=(icon,state,'')
    standard('command',banners,'banner')
    for name in ('medical','engineering','cargo','science','security','atmos','clown','mime',
                 'ian','cult','ninja','syndicate','solgov','ussp','wizard'):
        standard(name,banners,'banner_'+name)
    for name in ('vox','diona','grey','greys','human','vulpkanin','drask','nian','tajaran',
                 'unathi','skrell','slime','kidan','machine'):
        standard('species/'+name,banners,'banner_'+name)
    for name in ('tsf','kssp','elysium','free_sectors','withervit','interdyne','donk_co',
                 'skrell_imperium','zuviyen_caravan'):
        standard('trade_hub/'+name,trade,'standard_'+name)
        items['/obj/item/sign/flag/trade_hub/'+name]=(trade,'folded_'+name,'')
    return items


def cloth(m,rect,z,width,height,wall=False):
    # Every strip shares its edge with its neighbour. Split vertically as
    # well so the creases deepen below the fastenings. The DMI alpha mask
    # retains individual emblems, cut-outs and pointed hems on both faces.
    l,t,r,b=rect
    cols,rows=14,4
    def vertex(i,j):
        u,v=i/cols,j/rows
        fold=sin(tau*3*u+.48*v)
        sag=sin(tau*.5*u)
        x=width*(u-.5)
        y=(1.2 if wall else 2.7)+.58*sag+(.44+.54*v)*fold
        return x,y,z-height*v-(1.22 if wall else .38)*sag
    def uv(i,j):
        return (l+(r-l)*i/cols)/m.w,(t+(b-t)*j/rows)/m.h
    for i in range(cols):
        for j in range(rows):
            p,q=vertex(i,j),vertex(i+1,j)
            shade=.88+.11*(p[1]-q[1])/(width/cols)
            m.quad((p,q,vertex(i+1,j+1),vertex(i,j+1)),(*uv(i,j),*uv(i+1,j+1)),shade)


def wall_flag(m):
    l,t,r,b=m.bounds
    w=r-l
    cloth(m,m.bounds,-.55,w,b-t,True)
    # Two small wall buttons; no box behind the transparent corners.
    for side in (-1,1):
        x=side*(w*.5-1.3)
        m.disk(x,.05,-1.7,.85,2.35,'frame',8)
        m.disk(x,2.4,-1.7,.69,.4,'metal',8)


def banner(m,state):
    l,t,r,b=m.bounds
    trade=state.startswith('standard_')
    ctf=state.startswith('banner-')
    rolled=state.endswith('_rolled')
    # On the modular sheet the pole and pedestal can be visible through
    # the bottom corners. Stop at the first narrow row below the cloth.
    top=4 if trade else 3 if ctf else 5
    end=10 if rolled else 26 if ctf else 25 if trade else b
    if state=='banner':
        end=25  # Below the square NT hem the DMI shows the foot of the pole.
    elif not (trade or ctf or rolled):
        for y in range(19,b):
            row=m.image.crop((0,y,m.w,y+1)).getbbox()
            if not row or row[2]-row[0]<=14:
                end=y
                break
    metal=texel(m,8,2,'metal')
    base=texel(m,16,b-2,'frame')
    m.drum(0,0,0,7.3,1.35,'dark',12)
    m.drum(0,0,1.35,7.3,1.65,base,12,.67)
    m.drum(0,0,3,2.65,2,metal,10,.67)
    m.drum(0,0,5,1.16,29,metal,8)
    m.drum(0,0,32,1.75,3,'frame',8)
    m.box(0,1,31.5,26,2,1.8,metal,front=m.region((l+2,t+1,r-2,top),'metal'),top='light')
    for x in (-12.5,12.5):
        m.box(x,1,31,1.6,2.6,2.8,'frame',front=metal)
    for x in (-8,0,8):
        m.box(x,2.3,29.5,1.05,2.5,4.2,metal,front='light')
    left,right=(5,27) if trade else (6,26) if ctf else (5,26)
    cloth(m,(left,top,right,end),31,21,5.6 if rolled else 24)
    if state=='banner':
        for x in (-7,7): m.box(x,2.85,4,1,1,3.4,texel(m,8,25,'light'))


def folded(m):
    # A short stack tapering towards the back. Texture the top in plan,
    # following the stepped outline instead of projecting the rag onto a wall.
    l,t,r,b=m.bounds
    edges=[]
    for y in range(t,b):
        row=m.image.crop((l,y,r,y+1)).getbbox()
        if row: edges.append((row[0]+l,row[2]+l))
    def at(x,y,z): return x-(l+r)/2,y-(t+b)/2,z
    for i,(left,right) in enumerate(edges):
        y=t+i
        a,c=edges[min(i+1,len(edges)-1)]
        h=2.6-.65*i/len(edges)
        k=2.6-.65*(i+1)/len(edges)
        m.quad((at(left,y,h),at(right,y,h),at(c,y+1,k),at(a,y+1,k)),
               (left/m.w,y/m.h,right/m.w,(y+1)/m.h))
        m.quad((at(left,y,0),at(a,y+1,0),at(c,y+1,0),at(right,y,0)),'frame',.58)
        for x,u in ((left,a),(right,c)):
            m.quad((at(x,y,h),at(u,y+1,k),at(u,y+1,0),at(x,y,0)),'frame',.83)
    for y,(left,right),height in ((t,edges[0],2.6),(b,edges[-1],1.95)):
        m.quad((at(left,y,height),at(right,y,height),at(right,y,0),at(left,y,0)),'dark')
