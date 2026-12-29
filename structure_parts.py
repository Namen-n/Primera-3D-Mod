# SPDX-License-Identifier: AGPL-3.0-only
"""Separate the back, lid, hardware and other physical parts of Primera's DMI elevations."""
from math import cos, sin, tau


def texel(m, x, y, fallback='body'):
    if 0 <= x < m.w and 0 <= y < m.h and m.image.getpixel((x,y))[3] > 8:
        return m.sample(x,y)
    return m.palette[fallback]


def wheel(m,x,y,z,r,width,rubber,hub):
    # Horizontal axle. The two hubs are exposed on the sides of the cart.
    for radius,thickness,mat in ((r,width,rubber),(.52*r,width+.32,hub)):
        a,b = x-thickness/2,x+thickness/2
        ring = [(y+radius*cos(tau*i/8),z+radius*sin(tau*i/8)) for i in range(8)]
        for i,p in enumerate(ring):
            q = ring[(i+1)%8]
            m.quad(((a,*p),(b,*p),(b,*q),(a,*q)),mat,.84)
        for i in (1,3,5):
            m.quad(tuple((b,*ring[j]) for j in (0,i,i+1,i+2)),mat,.95)
            m.quad(tuple((a,*ring[j]) for j in (0,i+2,i+1,i)),mat,.72)


def dispenser(m,state):
    # chemical_tanks.dmi. The left reservoir and right pump are distinct
    # silhouettes. The large and stationary assemblies use different pixels.
    high = state in ('fuel_high','fuel_stationary','water_high')
    fixed = state.endswith('_stationary')
    dy = int(state == 'fuel_stationary')
    def px(x,y):
        return texel(m,x,y+dy)
    box, drum = m.box,m.drum
    dark,metal,rim = px(7,26),px(9,25),px(2,15)
    left = -6.45
    right = 7
    r = 6.3 if high else 5.38
    z = 1.2 if fixed else 3.1
    top = z + (25 if high else 21)
    top_r = z+20
    color = px(8,10 if high else 13)
    band = px(9,12 if high else 14)
    cap = px(9,4 if high else 7)
    pump = px(19,18)
    pump_rim = px(19,6)
    stripe = px(21 if high else 20,7)
    valve = px(22,14)
    if not fixed:
        for x in (-12,12):
            for y in (-5,5):
                wheel(m,x,y,1.85,1.85,2.8,dark,rim)
    else:
        for x in (-12,12):
            box(x,0,0,3,12,z,'metal')
    box(0,0,z-.15,29,14,1.75,dark,front=px(6,27))
    box(0,0,z+1.6,28,13,1.2,metal,top=rim)
    box(0,6.65,z+1.8,26,.62,.38,rim)
    # Ribbed pressure vessel, bands, shoulder, recessed cap and top bail.
    drum(left,0,z+2.8,r*.87,1.35,dark,10,1.13)
    drum(left,0,z+4.15,r,top-z-6,color,10)
    for h in (z+5.3,z+8.7,z+12.3,top-4.4):
        drum(left,0,h,r+.32,.86,band,10)
        drum(left,0,h-.52,r+.13,.52,dark,10)
    drum(left,0,top-1.85,r,1.6,band,10,.78)
    drum(left,0,top-.25,r*.78,.66,dark,10)
    drum(left,0,top+.41,r*.62,.78,cap,10)
    for side in (-1,1):
        box(left+side*3.1,0,top+.42,.7,1.3,1.64,rim)
    box(left,0,top+2.06,6.9,1.3,.7,band)
    box(left,r+.1,top-5.2,5.1,.7,2.5,dark)
    box(left,r+.47,top-4.9,3.6,.4,1.65,rim)
    # A contrasting fluid stripe is on the drum itself, following its curvature.
    for i in (-1,0):
        p,q = (tau*k/10 for k in (i,i+1))
        def on(angle,height):
            return (left+(r+.18)*sin(angle), (r+.18)*cos(angle), z+height)
        m.quad((on(p,12),on(q,12),on(q,9.7),on(p,9.7)),
               m.region((7,18+dy,13,21+dy),'accent'))
    # Square pump housing, split top covers, collar, valve and warning diamond.
    box(right,0,z+2.8,10.2,10.4,12,pump,top=metal)
    for h in (z+3,z+11.7,z+14.3):
        box(right,0,h,10.7,10.8,.8,dark,top=rim)
    for side in (-1,1):
        x = right+side*2.58
        box(x,0,z+15,4.8,10,5,pump_rim,top=px(19,10))
        box(right+side*1.1,0,z+15,.85,10.38,5.18,stripe)
        box(right+side*4.3,5.2,z+4,.65,.7,7.5,pump_rim)
        box(right+side*2.5,5.36,z+12.4,2.3,1.3,1.2,metal)
    box(right,5.7,z+4.6,1.1,1.4,12.7,stripe)
    box(right,6.5,z+12,3.4,1.4,2.3,metal,front=valve)
    box(right,7.35,z+12.55,1.5,.4,1.15,rim)
    for k,length in enumerate((1,3,5,3,1)):
        box(right,6.7,z+5.2+k*.96,length,.6,.96,px(21,21) if k!=2 else px(21,20))
    box(right,7.1,z+6.9,1,.35,1.4,px(21,21))
    # Uprights, return tube and rear handle.
    for sign in (-1,1):
        box(sign*13.65,0,z+2.65,1.25,2,10,metal,front=rim)
        box(sign*12.65,0,z+12.3,3.2,2,1.5,rim)
        box(sign*11,-5.6,z+2.6,1.2,1.2,14.8,metal)
    box(0,-5.6,z+17.4,23.2,1.2,1.2,rim)
    box(0,0,top_r-2.4,6,2,1.8,metal)


def storage_locker(m,opened):
    # The common 32x48 locker artwork is 15px wide. Rows 12..18 are
    # the horizontal roof, not part of the door. The open layer is at x=0..9.
    box = m.box
    shell = texel(m,15,15)
    corner = texel(m,9,16)
    side = texel(m,8,29)
    sill = texel(m,15,18)
    dark = texel(m,13,46,'dark')
    box(0,0,0,15,14,1.45,side,front=dark,top=corner)
    box(0,-6.4,1.45,12.6,1.2,27.45,side,front=m.region((10,21,21,44),'frame'))
    box(0,0,28.9,15,14,1.1,shell,front=sill,top=m.region((9,13,22,19),'light'))
    for sign in (-1,1):
        box(sign*6.9,0,1.45,1.2,14,27.45,shell,front=corner)
        for y in (-6.4,6.4):
            box(sign*7.55,y,1.5,.23,.8,27.3,side)
        box(sign*7.52,0,4,.13,9.2,22,shell)
    if opened:
        box(0,0,21.4,12.6,11.7,.85,corner,front=sill)
        box(0,.1,2.2,12.6,12,.5,side)
        box(0,1,20,12.6,.7,.7,corner)
        # Hinge at the left jamb, swung out through 115 degrees.
        start = len(m.faces)
        box(6.85,0,1.12,13.7,1.05,27.9,texel(m,4,30),front=m.region((1,21,9,45),'frame'))
        box(12.4,-.78,12.5,1,.8,4,texel(m,2,34))
        m.rotate_parts(start,-6.7,7.2,-.42262,.90631)
        return
    # The real, composited door furnishes the colours of the recessed sheet,
    # raised trim, vent lips and lock. Never mirror the face on the sides.
    box(0,6.95,1.22,13.6,1,27.6,side,front=m.region((9,20,22,46),'body'))
    for x in (-6.35,6.35):
        box(x,7.48,1.45,.58,.25,27.1,corner)
    for z in (3.5,23):
        box(-6.8,7.36,z,.65,.75,2.4,side,front=corner)
    for y in (23,25,27,38,40,42):
        z = 1.22+(45-y)*27.6/26
        box(2.25,7.57,z,4.12,.44,.68,texel(m,17,y),front=m.region((16,y,20,y+1),'body'))
    box(5,7.67,11.36,3.5,.72,6.25,side,front=m.region((18,30,22,36),'frame'),top=corner)


def crate(m,opened):
    # Split the plan and elevation at the dark seam, nine rows above the feet.
    # Reconstruct the rolled edges, raised straps and catch at their drawn X.
    l,t,r,b = m.bounds
    width = r-l
    seam = b-8
    def px(dx,dy):
        return texel(m,l+dx,b+dy)
    shell = px(4,-4)
    lid = px(4,-10)
    trim = px(1,-5)
    gasket = px(3,-8)
    bright = px(3,-11)
    box = m.box
    box(0,0,0,width-1,20,.9,gasket)
    box(0,0,.9,width-2,19,1.15,shell,top=gasket)
    for sign in (-1,1):
        box(sign*(width/2-.85),0,.85,1.7,20,8.7,shell,front=trim)
        box(sign*(width/2-.78),0,1,.57,19.9,8,trim)
        box(sign*(width/2-.06),0,6,.45,8,1.8,gasket)
        box(sign*(width/2-.03),0,7.4,.68,9,1.2,trim)
    box(0,-9.2,1.9,width-3.4,1.6,7.65,shell)
    box(0,9.2,1.9,width-3.4,1.6,7.65,shell,front=m.region((l+2,seam+1,r-2,b-1),'frame'))
    box(0,10,9.1,width-.32,.45,.83,gasket)
    if opened:
        box(0,-9.3,9.45,width,1.55,19,px(3,-19),front=m.region((l+1,t+1,r-1,seam-12),'dark'))
        for sign in (-1,1):
            box(sign*(width/2-.6),-9.3,9.55,1.2,2.2,19,shell)
            box(sign*8,-8.6,9.15,5,2,1.55,trim)
        box(0,-9.3,28.4,width,2.2,1.3,shell,top=bright)
    else:
        box(0,0,9.55,width-.65,19.7,.65,gasket)
        box(0,0,10.2,width,20,3.45,lid,front=m.region((l+1,seam-2,r-1,seam),'body'))
        box(0,0,13.65,width-1,19,.35,bright,top=m.region((l+1,t+1,r-1,seam-3),'light'))
        # A strap has a continuous contrast stripe in both the lid and skirt.
        # Drawn emblems remain local to the lid, even on a small medical case.
        pixels = m.image.load()
        def distance(a,b):
            return sum(abs(a[i]-b[i]) for i in range(3))
        for sign in (-1,1):
            edge = l if sign<0 else r-1
            cols = [edge-sign*j for j in range(3,10)]
            stripes = [x for x in cols if distance(pixels[x,t+2],pixels[l+3,t+2])>65 and
                       distance(pixels[x,b-4],pixels[l+3,b-4])>48]
            if not stripes: continue
            x = (min(stripes)+max(stripes)+1-l-r)/2
            size = max(stripes)-min(stripes)+1
            ink = texel(m,stripes[0],t+2)
            box(x,0,13.98,size,19.8,.28,ink)
            for y in (-10.05,10.05):
                box(x,y,1,size,.33,8,texel(m,stripes[0],b-4))
                box(x,y,10.13,size,.32,3.85,texel(m,stripes[0],seam-1))
    lock = m.image.getpixel((l+14,seam-1)) != m.image.getpixel((l+4,seam-1))
    if lock and not opened:
        box(0,10.55,5.45,5.7,1.25,7.8,gasket,front=m.region((l+11,seam-2,l+18,seam+4),'edge'))
    else:
        box(0,10.35,6.25,5,.85,1.85,gasket)
        box(0,10.95,6.15,4.8,.65,.73,px(14,-6))


def books(m):
    # Books only occupy the coloured runs in the three recessed bays.
    box = m.box
    edge,wood,shadow = (texel(m,*p) for p in ((1,7),(4,3),(5,22)))
    box(0,-5,0,29,1,32,wood,front=shadow)
    for x in (-15,15):
        box(x,0,0,2,11,32,wood,front=edge)
    for z in (0,8,16,24,31):
        box(0,0,z,28,11,1 if z==31 else 1.5,wood,front=edge)
    for y in (12,20,28):
        for x in range(2,30):
            p = m.image.getpixel((x,y))
            if max(p[:3]) > 80 and max(p[:3])-min(p[:3]) > 22:
                box(x-15.5,1,29.5-y,1,7,4.5,texel(m,x,y))


def furniture(m,style,state,opened):
    l,t,r,b = m.bounds
    width,height = r-l,b-t
    if style == 'tank':
        if state in ('fuel','water','foam','fuel_high','water_high','tank_stationary',
                     'fuel_stationary','water_stationary') and m.w == m.h == 32:
            dispenser(m,state)
        elif state in ('barrel','keg','keg_gold','kvass','vat'):
            m.drum(0,0,0,width*.44,height*.84,'body',12)
            for z in (1,height*.25,height*.6,height*.8):
                m.drum(0,0,z,width*.47,1,'frame',12)
            m.drum(0,0,height*.84,width*.27,.62,'dark',12)
        else:
            m.relief(min(width*.5,10))
    elif style == 'locker' and (m.bounds == (8,12,23,47) or (opened and r==23 and b>=47)):
        storage_locker(m,opened)
    elif style == 'crate' and width==29 and 23<=height<=36 and b>=47:
        crate(m,opened)
    elif style == 'shelf' and state.startswith('book'):
        books(m)
    elif style == 'chest' and state in ('dresser','tallcabinet','employmentcabinet','filingcabinet','chestdrawer'):
        drawers = 2 if width>20 else 3 if width>=16 else 4
        m.box(0,0,0,width,14,height*.88,'frame')
        for k in range(drawers):
            h = height*.85/drawers
            m.box(0,7.3,1+k*h,width-1.5,1,h-.55,'body')
            m.box(0,8.25,1+k*h+h*.55,width*.32,1,.83,'edge')
    else:
        # Avoid imposing the standard locker/crate silhouette on graves,
        # coffins, bins, racks, cardboard boxes and nonstandard cabinets.
        m.relief(min(width*.6,18))
