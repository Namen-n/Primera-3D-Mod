# SPDX-License-Identifier: AGPL-3.0-only
"""Airlock elevations and plan-view sliding doors from Primera's DMI phases."""
from PIL import Image
from structure_meshes import Mesh, OPEN
from machinery_meshes import MACHINE

DOOR, WINDOOR, FIRELOCK = 32,64,128
DOORS = {'airlock','firelock','windoor','shutter','edge_firelock'}


def door_style(icon,state):
    if not state: return None
    if icon.endswith(('windoors.dmi','windoor.dmi')) or state=='windoor': return 'windoor'
    if 'edge_doorfire' in icon.lower(): return 'edge_firelock'
    if 'doorfire' in icon.lower() or 'firedoor' in icon.lower(): return 'firelock'
    if 'shutter' in icon or 'blastdoor' in icon: return 'shutter'
    if state in ('closed','open','door_closed','door_open'): return 'airlock'
    return None


def phases(style,base,states):
    if style=='windoor':
        names = [base+s for s in ('','open','opening','closing','deny','_open','_opening','_closing')]
    else:
        prefix = 'door_' if base.startswith('door_') else ''
        names = [prefix+s for s in ('closed','open','opening','closing','deny','locked')]
    return [s for s in names if s in states]


def rectangles(rows):
    # Merge neighbouring scanlines of the same cross section.
    active = {}
    for y,row in enumerate([*rows,[]]):
        runs = {}
        x = 0
        while x<len(row):
            a = x
            while x<len(row) and row[x]==row[a]: x+=1
            if row[a]:
                key = (a,x,row[a])
                runs[key] = active.pop(key,y)
        for (a,c,value),b in active.items():
            yield a,b,c,y,value
        active = runs


def sliding(m,opened,fire):
    # A windoor sprite is a plan, already rotated to the correct tile edge.
    # Thick end posts, 5px moving leaf and 2-3px guide are separate parts.
    l,t,r,b = m.bounds
    horizontal = r-l >= b-t
    pixels = m.image.load()
    spans = []
    for x in range(32):
        solid = [y for y in range(32) if pixels[(x,y) if horizontal else (y,x)][3]>8]
        spans.append((min(solid),max(solid)+1) if solid else None)
    for a,_,c,_,span in rectangles([spans]):
        lo,hi = span
        w = hi-lo
        x = (a+c)/2-16
        y = (lo+hi)/2-16
        u,v = (a+c)//2,(lo+hi)//2
        mat = m.sample(u,v) if horizontal else m.sample(v,u)
        guide = w<5 or (opened and w<=5)
        if fire:
            guide = opened and w<=4
        def block(z,height,thickness,material):
            if horizontal: m.box(x,y,z,c-a,thickness,height,material)
            else: m.box(y,x,z,thickness,c-a,height,material)
        block(0,.6,w,mat)
        if guide: continue
        if w==5 and not fire:
            block(45,3,3,'frame')
            block(.6,3,3,'body')
            if horizontal: m.panel(x,y,3.6,c-a,41.4,mat,.15)
            else:
                m.quad(((y,a-16,45),(y,c-16,45),(y,c-16,3.6),(y,a-16,3.6)),mat,1,.15)
        else:
            block(.6,47.4,min(w,5),mat)
            block(19,5,min(w,5)+.6,'frame')


def elevation(m,body,style,opened):
    # Each distinct cross-section gets a front, a back and exposed edges.
    # The optional filling is recessed within the frame. Never extrude a
    # transparent opening or a hole between the two moving door leaves.
    w,h = body.size
    top = max(0,h-32)
    front = m.image.load()
    shell = body.load()
    def depth(x,y):
        if front[x,y][3]<=8: return 0
        if shell[x,y][3]<=8: return .8
        if x<2 or x>=w-2: return 3
        if style=='shutter': return 2 if y%4 else 2.35
        if style=='airlock' and 12<=y-top<19 and w//2+5<=x<w//2+12: return 2.5
        return 1.8
    heights = [[depth(x,y) for x in range(w)] for y in range(top,h)]
    def pos(x):
        if style=='firelock' and opened:
            return x*.25-16 if x<8 else 16-(32-x)*.25 if x>=24 else (x-16)*1.75
        return x-w/2
    def z(y): return (32-y)*1.5
    for x,y,r,b,d in rectangles(heights):
        uv = x/w,(top+y)/h,r/w,(top+b)/h
        for sign in (-1,1):
            left,right = (pos(x),pos(r)) if sign>0 else (pos(r),pos(x))
            m.quad(((left,d*sign,z(y)),(right,d*sign,z(y)),
                    (right,d*sign,z(b)),(left,d*sign,z(b))),uv)
    for swap in (False,True):
        grid = list(zip(*heights)) if swap else heights
        for line in range(len(grid)+1):
            edge = []
            for i in range(len(grid[0])):
                a = grid[line-1][i] if line else 0
                b = grid[line][i] if line<len(grid) else 0
                edge.append((a,b) if a!=b else None)
            for start,_,end,_,(a,b) in rectangles([edge]):
                at = line-1 if a>b else line
                x,y = (at,start) if swap else (start,at)
                mat = m.sample(x,y+top)
                def point(u,v):
                    return (pos(line),v,z(u)) if swap else (pos(u),v,z(line))
                lo,hi = sorted((a,b))
                spans = [(-hi,hi)] if not lo else [(-hi,-lo),(lo,hi)]
                for low,high in spans:
                    m.quad((point(start,low),point(end,low),point(end,high),point(start,high)),
                           mat,.73 if swap else .9)


def door_mesh(body,style,state,fill=None):
    display = Image.alpha_composite(body,fill) if fill else body
    m = Mesh(display)
    opened = state.endswith('open')
    flags = MACHINE | DOOR | (OPEN if opened else 0)
    if style in ('windoor','edge_firelock'):
        sliding(m,opened,style=='edge_firelock')
        flags |= WINDOOR
    else:
        elevation(m,body,style,opened)
        if style=='firelock': flags |= FIRELOCK
    return m,flags
