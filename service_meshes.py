# SPDX-License-Identifier: AGPL-3.0-only
"""Trade, mining and service machinery. Local front is south (+Y)."""
from math import cos, sin, tau

from machinery_meshes import cut
from structure_parts import texel

SHEETS = {
    'mining_machines': {'mining':'mining_vendor','console':'ore_console','smelter':'rock_smelter'},
    'bitrunning': {'vendor':'bit_vendor','byteforge':'byteforge'},
    'trade_terminal': {'terminal':'trade_terminal'},
    'economy': {'mat_market':'materials_market'},
    'suit_storage': {'industrial':'loader_storage','open':'normandy'},
    'stationary_camera': {'camera':'studio_camera'},
    'phone': {'cte':'exchange'},
    'lathes': {'flatpacker':'flatpacker'},
    'music': {'disco':'disco'},
    'concert': {'concertmaster':'concert_player'},
    'abductor': {'chem_dispenser':'alien_dispenser'},
    'other': {'teg':'thermoelectric'},
}
STYLES = {style for sheet in SHEETS.values() for style in sheet.values()}
FIXED = {'rock_smelter','thermoelectric','byteforge','bit_vendor','studio_camera','trade_terminal',
         'normandy','disco','ore_console'}
STATES = {
    'mining': ('mining-deny','mining-off','mining-open'),
    'smelter': ('smelter-off',),
    'vendor': ('vendor_off',),
    'byteforge': ('byteforge_panel',),
    'mat_market': ('mat_market_off','mat_market_open'),
    'flatpacker': ('flatpacker_o',),
    'disco': ('disco-active','disco-broken'),
    'teg': ('teg-broken',),
    'open': ('closed_stale','closed_active','Up','Down'),
}


def trade(m,style,state):
    b,d=m.box,m.drum
    if style=='trade_terminal':
        # The centre and two wings sample the three screens of the live composite.
        for x in (-9,9):
            for y in (-6,6):
                b(x,y,0,5,5,3,'frame',top='metal')
                b(x,y,3,3.5,3.5,15,'body')
        b(0,0,3,17,13,3,'dark')
        b(0,1,6,14,12,10,'frame')
        b(0,7,7,10,4,8,'dark',front=cut(m,11,32,21,40))
        b(0,10,5,10,4,2,'metal',top=cut(m,12,40,20,43))
        d(0,0,16,10,3,'body',8,1.25)
        d(0,0,19,12.5,15,'frame',8)
        for angle,u,v in ((0,10,22),(tau/8,4,10),(-tau/8,22,28)):
            start=len(m.faces)
            b(0,11.7,18.5,10.4,2.4,16,'metal')
            b(0,13,19,9.5,.5,15,'dark',front=cut(m,u,8 if angle else 10,v,25))
            m.rotate_parts(start,0,0,cos(angle),sin(angle))
        d(0,0,34,13,3,'body',8,.8)
        d(0,0,37,10.4,.8,'metal',8)
        for i in range(4):
            start=len(m.faces)
            b(0,6,37.8,.7,7,.3,'frame')
            m.rotate_parts(start,0,0,cos(i*tau/4),sin(i*tau/4))
        d(0,0,37.8,2.8,.7,'body',8)
    elif style=='materials_market':
        b(0,0,0,29,18,2,'frame')
        b(0,0,2,31,19,6,'body',front=cut(m,2,26,30,31))
        b(0,0,8,31,20,2,'light',top=cut(m,3,24,29,26))
        b(9,-2,10,12,15,14,'body',front=cut(m,19,7,31,23))
        b(9,6,11,11,2,9,'dark',front=cut(m,20,12,30,22))
        b(-6,0,10,16,11,.8,'frame',top=cut(m,2,14,17,22))
        if state=='mat_market':
            b(-6,-1,10.8,17,.65,18,texel(m,3,1),front=cut(m,1,0,18,18),alpha=.84)
            for z in (11,28.6): b(-6,-1,z,17,1,.5,texel(m,4,0))
        elif state.endswith('_open'):
            b(-6,-5,10.8,15,1,7,'body',front=cut(m,3,7,16,15))
    elif style=='mining_vendor':
        b(0,0,0,26,19,2,'dark')
        b(0,-2,2,26,15,24,'frame')
        b(0,0,26,28,20,3,'body',top=cut(m,4,1,28,6))
        for x in (-12,12): b(x,7,2,3,6,24,'body',front='frame')
        b(0,7,20,21,5,6,'light',front=cut(m,5,7,27,13))
        b(0,6,9,21,2,11,'dark',front=cut(m,6,13,26,23))
        for z in (9,14.5): b(0,8,z,21,4,.7,'frame',top='light')
        b(0,7,2,21,5,7,'body',front=cut(m,6,23,27,30))
        b(-3,10,2,12,3,.8,'frame',top='metal')
    else:  # Ore processing screen, keyboard and card reader on a central stand.
        frame=texel(m,4,5,'frame')
        b(0,0,0,17,13,2,frame,top='light')
        b(0,-3,2,6,5,11,'metal')
        b(0,-4,11,24,6,15,frame,front=cut(m,4,2,28,18))
        b(0,-1,12,21,1,11,'dark',front=cut(m,6,5,26,16))
        b(0,3,9,24,12,2,'body')
        b(-9,4,11,5,6,1.3,'body',top=cut(m,5,19,10,24))
        b(4,5,11,14,6,.8,frame,top=cut(m,13,19,27,23))


def bit_vendor(m,direction):
    b=m.box
    # The side frames contain only a narrow strip. Put the circuit traces
    # on that side and leave a solid recess behind the front glass.
    front=direction in (0,1)
    b(0,0,0,27,14,2,'dark')
    b(0,-1,2,28,12,26,'frame')
    b(-6,0,26,16,15,5,'body',front=cut(m,2,1,18,7) if front else 'metal')
    b(8,1,2,11,14,27,'dark',front=cut(m,19,3,29,29) if front else 'frame')
    b(8,8,16,8,1,6,'body',front=cut(m,20,10,28,15) if front else 'accent')
    b(-6,4,3,15,4,22,'dark')
    for x in (-13,1): b(x,7,2,1.6,3,24,'body')
    b(-6,6,2,13,6,2,'metal')
    for x in (-10,-7,-4,-1): b(x,6.5,4,1.4,1,17,'body')
    m.panel(-6,8.15,4,12,19,cut(m,3,9,16,26) if front else 'light',.8 if front else .4)
    for z in (9,12,23): b(14,1,z,2,3,1.4,'accent')
    b(14.5,1,9,1,1,15,'accent')
    if direction>1:
        start=len(m.faces)
        side=direction in (3,4)
        angle={2:tau/2,3:-tau/4,4:tau/4}[direction]
        m.panel(0,15.2 if side else 7.1,2,13 if side else 27,26,
                cut(m,9,3,23,29) if side else cut(m,2,3,30,29))
        m.rotate_parts(start,0,0,cos(angle),sin(angle))


def fabrication(m,style,direction):
    b,d=m.box,m.drum
    if style=='byteforge':
        b(0,0,0,23,25,4,'dark',front=cut(m,5,25,27,30))
        b(0,0,4,24,24,1,'body')
        d(0,0,5,9,.7,'frame',12)
        b(0,0,5.7,12,12,.3,'dark',top=cut(m,10,13,22,21))
        for x in (-13,13):
            b(x,0,1,4,19,6,'frame',top='light')
            for y in (-9,9):
                b(x,y,0,4,5,11,'body',front='frame')
                b(x,y,11,4,5,1,'metal')
                b(x*.85,y,6,1.4,4,5,'dark')
    elif style=='flatpacker':
        b(0,0,0,28,22,3,'dark',front=cut(m,3,25,29,29))
        b(0,-3,3,26,14,13,'frame')
        b(0,0,16,28,21,2,'body',top=cut(m,3,3,29,13))
        b(1,0,18,14,12,.5,'dark',top=cut(m,11,4,24,12))
        for x,w,u,v in ((-10,7,3,10),(11,5,25,29)):
            b(x,7,3,w,7,13,'body',front=cut(m,u,14,v,25))
        b(1,5,6,14,3,9,'dark',front=cut(m,11,15,24,24))
        b(1,9,4,14,9,2,'frame',top='metal')
        for x in (-5,7): b(x,10,6,1,7,1.5,'body')
    elif style=='rock_smelter':
        side=direction in (3,4)
        b(0,0,0,23,22,3,'dark')
        b(0,-2,3,23,17,20,'frame')
        for x in (-10,10): b(x,9,3,3,6,20,'body',top='light')
        for z in (3,11,22): b(0,9,z,18,6,2,'metal')
        for z,h,y in ((5,6,20),(13,9,6)):
            b(0,7,z,17,2,h,'dark',front=cut(m,6 if side else 9,y,26 if side else 27,y+h))
            for x in (-5,0,5): b(x,9,z,1,5,1,'frame')
        b(0,0,23,24,23,2,'body')
        b(0,0,25,20,17,2,'dark',top=cut(m,9,1,25,4) if not side else 'dark')
        for x in (-10,10): b(x,0,25,1.5,17,3,'metal')
    elif style=='thermoelectric':
        # All four TEG views are plans. Keep the meter on the same side
        # of the local geometry as the DMI turns with the pipe connections.
        b(0,0,0,31,24,2,'dark')
        b(0,0,2,30,23,11,'body')
        for x in (-13,13):
            for y in range(-9,10,3): b(x,y,3,5,1,9,'frame',top='metal')
        b(0,0,13,32,25,2,'light')
        corners=[(-15,-12,15.1),(15,-12,15.1),(15,12,15.1),(-15,12,15.1)]
        start={0:0,1:0,2:2,3:1,4:3}[direction]
        m.quad(corners[start:]+corners[:start],cut(m,4,1,28,31) if direction>=3 else cut(m,1,4,31,28))
        for x in (-7,7):
            m.disk(x,11,7.5,4,2,'frame')
            m.disk(x,13,7.5,3,1,'metal')
            m.disk(x,14,7.5,2,.6,'dark')
    else:  # Abductor chemical synthesizer
        b(6,-2,0,16,15,3,'dark')
        b(6,-3,3,15,13,21,'frame',front=cut(m,16,5,29,29))
        b(7,4,14,12,3,8,'dark',front=cut(m,18,8,28,14))
        b(7,5,6,12,6,6,'body',front=cut(m,18,16,28,23))
        d(-6,1,0,7,5,'frame')
        d(-6,1,5,5,14,'body')
        for i in range(4):
            h=6+4*i
            d(-6,1,h,5.7,1,'metal')
            m.disk(-6,5,h+2.3,2,2,texel(m,8,22-i*4),8)
            m.disk(-2,5,h+2.3,1.7,2,texel(m,15,18-i*4),8)
        d(-6,1,19,5,4,'metal',10,.5)


def suit_storage(m,style,state):
    b=m.box
    if style=='loader_storage':
        b(0,0,0,28,18,2,'dark')
        b(0,-3,2,24,12,26,'frame')
        for sign in (-1,1):
            x=sign*11.5
            u=2 if sign<0 else 26
            b(x,1,2,5,18,27,texel(m,u+1,6),front=cut(m,u,2,u+4,31))
            for z in (5,17): b(sign*14,1,z,3,9,6,'frame',top='metal')
            b(x,5,27,5.2,10.3,4,'frame',front='accent')
        b(0,0,27,18,18,4,'body',front=cut(m,7,1,25,5),top='light')
        b(0,5,2,18,6,25,'dark',front=cut(m,7,6,25,31))
        for z in (6,10,14,18,22,26): b(0,8.25,z,17.9,.6,.55,'frame')
        return

    # Normandy's 64px artwork places the entrance left of centre, with the
    # terminal alongside it. Retain an empty volume for the occupant.
    b(0,0,0,50,24,2,'frame')
    b(-11,-9,2,27,6,33,'dark')
    for x in (-23,1):
        b(x,1,1,4,22,34,'frame',front='body')
        b(x,10,2,1.5,5,31,'dark')
    b(-11,0,34,28,24,5,'body')
    for i,w in enumerate((26,23,19,13)):
        b(-11,0,39+i*1.25,w,24,1.25,'light',front='body')
    b(14,-1,2,22,21,37,'body',front=cut(m,36,14,62,62))
    b(14,10,17,20,3,12,'frame',front=cut(m,38,28,60,43))
    b(14,11,14,20,7,3,'frame',top=cut(m,39,42,59,47))
    if state!='open':
        # Dark interior appears at the bottom as the shutter rolls up.
        # Scan the centre line, away from side guides and the status lights.
        bottom=next((y+1 for y in range(62,20,-1)
                     if max(m.image.getpixel((17,y))[:3])>30),20)
        for y in range(20,bottom,3):
            end=min(y+3,bottom)
            z=34-(end-20)*.74
            b(-11,10,z,20,3,(end-y)*.74-.08,'frame',front=cut(m,5,y,30,end))


def studio_camera(m,direction):
    b=m.box
    for i in range(3):
        start=len(m.faces)
        for x,y in ((-.8,-.8),(.8,-.8),(.8,.8),(-.8,.8)):
            # One side of the square tube, splayed out from the head.
            m.quad(((x,1+y,11),(-y,1+x,11),(-y,7+x,1),(x,7+y,1)),texel(m,14,27,'accent'),.88)
        b(0,7,0,2,2,1.3,'frame')
        angle=tau*(i/3+.12)
        m.rotate_parts(start,0,0,cos(angle),sin(angle))
    m.drum(0,0,10,3.2,2,'dark',8)
    m.drum(0,0,12,1.5,3,'metal',8)
    b(0,-1,15,8,11,6,'body',top='metal')
    b(0,-2,21,3,7,1,'frame')
    b(0,-7,17,5,3,4,'dark')
    m.disk(0,4,18,3.5,3,'body')
    m.disk(0,7,18,3,1,'metal')
    m.disk(0,8,18,2.4,.5,texel(m,16,18,'dark'))
    m.disk(-.6,8.5,18.7,.65,.1,'light',6)
    u,v=[(17,8),(17,8),(17,8),(20,11),(10,11)][direction]
    b(2.5,1,21,1.5,1.5,1,texel(m,u,v,'light'))


def exchange(m):
    b=m.box
    b(0,0,0,27,15,2,'dark')
    b(0,-1,2,27,14,20,'body',front=cut(m,3,6,29,29))
    b(0,-1,22,28,15,1.5,'frame',top=cut(m,3,5,29,14))
    b(0,6,8,25,2,6,'frame',front=cut(m,4,17,28,23))
    m.disk(-8,6,18,3.2,1,'frame')
    m.disk(-8,7,18,2,1,'dark')
    # Patch leads loop below the row of sockets, in front of the cabinet.
    for i in range(4):
        x=-6+4*i
        z=3-i%2
        b(x,8,z,.7,1,10-z,'dark')
        b(x+1,8,z,2.6,1,.7,'frame')
        b(x+2,8,z,.7,1,7-z,'dark')
        b(x,8,10,1.2,2,1.4,texel(m,11+4*i,19,'accent'))


def concert_player(m):
    b=m.box
    b(0,0,0,16,13,1,'dark')
    b(0,-1,1,17,11,15,'frame')
    for x in (-8,8): b(x,4,1,2,5,15,'body',front='frame')
    m.disk(0,4.5,7,6,1,'dark',12)
    m.disk(0,5.5,7,3.5,.5,'body',12)
    m.panel(0,6.2,1,13,12,cut(m,10,18,22,29),.75)
    b(0,5,13,14,3,3,'frame',front=cut(m,9,14,23,17))
    b(0,0,16,18,13,5,'metal',front=cut(m,8,9,24,14),top='light')
    for x in (-5,-3,-1): m.disk(x,6.5,18.5,.75,.9,'frame',8)
    b(3,6.6,18,5,.6,2,'frame',front=cut(m,17,10,21,12))


def disco(m,state):
    b=m.box
    b(0,0,0,18,12,2,'frame',front=cut(m,8,27,26,30))
    b(0,0,2,8,10,2,'dark')
    m.drum(0,0,4,2.6,7,'frame')
    m.disk(0,2,6,1.5,1,'accent')
    b(4,0,2,1.3,2,7,'dark')
    b(4,0,8,1.8,2,1.5,texel(m,22,23,'accent'))
    # Each facet reads its own tile of the active / unlit DMI frame.
    # Stop short of the poles to keep the end quads non-degenerate.
    def point(i,j):
        a,lat=tau*i/16,(j-4)*.36
        r=9*cos(lat)
        return r*sin(a),r*cos(a),19+9*sin(lat)
    for j in range(8):
        for i in range(16):
            if state=='disco-broken' and j>=5 and i>=12: continue
            x=round(16+7*sin(tau*(i+.5)/16)*cos((j-3.5)*.36))
            y=round(10-7*sin((j-3.5)*.36))
            m.quad((point(i,j+1),point(i+1,j+1),point(i+1,j),point(i,j)),
                   m.region((x-1,y-1,x+1,y+1),'metal'),.84+.14*cos(tau*i/16))
    m.drum(0,0,27.9,1.2,.15,'light',8)


def build(m,style,state,direction):
    if style in ('trade_terminal','materials_market','mining_vendor','ore_console'): trade(m,style,state)
    elif style=='bit_vendor': bit_vendor(m,direction)
    elif style in ('byteforge','flatpacker','rock_smelter','thermoelectric','alien_dispenser'):
        fabrication(m,style,direction)
    elif style in ('loader_storage','normandy'): suit_storage(m,style,state)
    elif style=='studio_camera': studio_camera(m,direction)
    elif style=='exchange': exchange(m)
    elif style=='concert_player': concert_player(m)
    elif style=='disco': disco(m,state)
