# SPDX-License-Identifier: AGPL-3.0-only
"""Tile-scale machinery. Rectangles below refer to half-open DMI pixel bounds."""
from math import cos, sin, tau

from structure_meshes import Mesh, TALL, WALL
from structure_parts import texel

MACHINE = 16
FLOOR_MACHINE, COUNTER_MACHINE = 55, 56
WALL_STYLES = {'monitor','apc','airalarm','firealarm','switch','wallmed','wall_healer'}


def console(m):
    # Side frames of computer.dmi show a deep CRT, recessed screen, sloping
    # keyboard and a plinth narrower than the control deck.
    # Never borrow the colour of the moving screen/key LEDs for the shell.
    m.palette.update(frame=texel(m,3,9),body=texel(m,3,3),dark=texel(m,5,24),light=texel(m,12,2))
    b = m.box
    b(0,0,0,25,19,2,'frame',front=cut(m,3,26,29,29))
    b(0,-2,2,23,14,9,'dark',front='body')
    b(0,1,11,28,20,2,'frame',front='light')
    b(0,-6,13,26,10,17,'frame',top=cut(m,4,1,28,4))
    b(0,-11.3,15,19,3,12,'dark')
    for z in (18,20,22,24):
        b(0,-12.95,z,14,.5,.6,'frame')
    b(0,-.55,27.8,27,1.8,2.5,'body',front=cut(m,3,3,29,6))
    b(0,-.55,14,27,1.8,1.7,'body',front=cut(m,3,16,29,18))
    for x in (-12.5,12.5):
        b(x,-.5,15.7,2,2,12.1,'frame',front='body')
    m.panel(0,-.87,15.7,23,12.1,cut(m,5,6,27,16))
    # The screen and keyboard sample BYOND's composited texture every frame.
    m.quad(((-12,.2,15.4),(12,.2,15.4),(12,10.9,13.08),(-12,10.9,13.08)),cut(m,4,18,28,24))
    for x in (-13,13):
        b(x,5.5,13,2,11,1.7,'body',top='light')
    b(0,11,11.5,27,1,1.6,'frame',front=cut(m,3,24,29,26))


def arcade(m):
    b = m.box
    b(0,-2,0,21,16,3,'dark')
    b(0,-2,3,19,15,11,'frame',front=cut(m,7,25,25,31))
    b(0,0,14,21,22,2,'body',front=cut(m,5,23,27,25),top=cut(m,7,20,25,23))
    b(0,-6,16,19,8,21,'dark')
    for side in (-1,1):
        b(side*9.6,-1,15,2.5,17,22,'accent',front=cut(m,5 if side<0 else 25,8,7 if side<0 else 27,20))
    m.quad(((-8.6,-1,32),(8.6,-1,32),(8.6,5,16),(-8.6,5,16)),cut(m,8,10,24,20))
    b(0,-1,32,22,19,7,'frame',front=cut(m,6,0,26,10),top='accent')
    m.drum(-5,8,16,.65,2,'dark',6)
    m.drum(-5,8,18,1.1,1,'light',8)
    for x in (1,4,7):
        m.drum(x,8,16,1,.55,'edge' if x==4 else 'accent',6)


def cut(m,x,y,u,v):
    return x/m.w,y/m.h,u/m.w,v/m.h


def vending(m, state):
    l,t,r,h = m.bounds
    w = r-l
    # Vertical deliveries in these families occupy different columns.
    if state in ('boozeomat','donkvendor') or w >= 30:
        div, slot, end = l+int(.56*w), l+int(.56*w), r-2
    elif w >= 26:
        div, slot, end = l+int(.63*w), l+int(.63*w), r-2
    elif state in ('cigs','generic','centdrobe','lawdrobe','robodrobe') or 'drobe' in state:
        div, slot, end = r-7, l+3, r-3
    else:
        div, slot, end = r-7, l+4, r-9
    b = m.box
    paint = texel(m,l+3,t+3)
    trim = texel(m,l+1,t+4)
    ht = 39
    b(0,-1,0,w-2,18,2,'dark')
    b(0,-2,2,w,17,ht-3,paint,top=trim)
    b(0,-1.5,ht-1,w-1,18,1,trim,top=m.region((l+2,t+1,r-2,t+6),paint))
    # Independent front sections keep each sign, keypad and slot at its
    # exact pixel position, including on machines with asymmetric cases.
    def section(a,y,c,d,depth,mat):
        z = 2+(h-1-d)*36/(h-t-1)
        b((a+c-l-r)/2,6.45+depth/2,z,c-a,depth,(d-y)*36/(h-t-1),mat,front=cut(m,a,y,c,d))
    section(l,t,r,t+8,3.8,paint)
    section(l,t+8,l+2,h-1,3.35,trim)
    section(r-2,t+8,r,h-1,3.35,trim)
    section(l+2,t+8,div,h-8,1.35,'dark')
    section(div,t+8,r-2,h-8,3.15,'frame')
    section(l+2,h-8,r-2,h-1,3,paint)
    if end > slot:
        b((slot+end-l-r)/2,9.7,4,end-slot,.7,4.9,'dark',front=cut(m,slot,h-7,end,h-3))
        b((slot+end-l-r)/2,10.35,3.6,end-slot,2,.65,'frame',top='metal')
    for side in (-1,1):
        b(side*(w/2-.2),-9,2,.8,1.5,36,trim)
        for z in (5,6.6,8.2):
            b(side*w/2,-3,z,.48,7,.62,'dark')


def lathe(m, style):
    b = m.box
    b(0,-1,0,26,18,2,'dark')
    b(0,0,2,28,20,4,'frame',front=cut(m,2,25,30,30))
    if style=='imprinter':
        b(1,-2,6,24,15,12,'body',front=cut(m,5,10,29,19))
        b(1,7,6,24,6,6,'frame',front=cut(m,5,19,29,25))
        b(-12,0,8,3,14,6,'body',front=cut(m,2,14,5,21))
        b(-4,7,12,14,4,6,'light',front=cut(m,6,10,20,19))
        return
    proto = style=='protolathe'
    # Independent towers, pressure gauge, operator terminal and feed bed.
    columns = [(2,10),(10,18),(18,30)] if proto else [(2,10),(10,22)]
    for i,(a,c) in enumerate(columns):
        x = (a+c)/2-16
        b(x,-2,6,c-a,16,19,'body',top='light')
        b(x,7,6,c-a-.2,3,10,'frame',front=cut(m,a,15,c,25))
        b(x,7,16,c-a-.2,4,9,'light',front=cut(m,a,2,c,15))
        b(x,9,15.7,c-a,1.4,1,'body')
        if i==len(columns)-1:
            b(x,10,6,c-a-2,4,1.8,'frame',top=cut(m,a+1,22,c-1,25))
    if not proto:
        b(10,0,6,8,19,4,'frame',front=cut(m,22,23,30,25),top=cut(m,22,11,30,23))
        for x in (7,9,11,13):
            b(x,0,10,.9,17,.8,'metal')
        b(10,-9,10,8,2,6,'frame',front=cut(m,22,11,30,14))


def microwave(m, opened):
    b = m.box
    b(0,0,0,23,15,1,'dark')
    b(0,-6,1,24,4,13,'body',front='dark')
    b(0,1,1,24,14,1,'frame',top='metal')
    b(0,0,13,24,16,1.5,'body',top=cut(m,5,7,28,13))
    b(-11,-.2,2,2,15,11,'body')
    b(9,1,2,6,14,11,'frame',front=cut(m,22,15,28,27))
    for x in (-10,-8,-6):
        b(x,-5,14.5,.8,4,.15,'frame')
    if opened:
        b(-11,12,1,1.6,11,12,'frame',front='dark')
        b(-10,12,3,.5,8,8,'dark')
        b(-12,16,3,.8,1,8,'metal')
    else:
        b(-3,8,1,18,1.5,12,'dark',front=cut(m,4,14,22,27))
        b(4.8,9,2.5,.9,1,9,'frame')
        b(-3,7.1,3,14,.5,8,'dark')


def chemical(m, style):
    b = m.box
    if style=='dispenser':
        narrow = m.bounds[2]-m.bounds[0] < 20
        x = -3 if narrow else -6
        left = 7 if narrow else 4
        right = 24 if narrow else 27
        w = right-left-11
        b(x,-1,0,11,16,27,'frame',front=cut(m,left,2,left+11,31))
        b(x,7,0,10,5,7,'frame',front=cut(m,left+1,24,left+10,31))
        b(x,7.5,17,10,5,9,'body',front=cut(m,left+1,3,left+10,13))
        m.drum(x,9,15,1.5,2,'dark',8)
        m.drum(x,-1,27,3.8,2.7,texel(m,left+4,3),8,.65)
        b(x+5.5+w/2,-1,0,w,15,25,'body',front=cut(m,left+11,4,right,31))
        b(x+5.5+w/2,7,7,w,2,9,'frame',front=cut(m,left+11,14,right,24))
    elif style=='chemmaster':
        b(0,0,0,24,18,7,'frame',front=cut(m,4,24,29,31))
        b(-4,-3,7,15,12,17,'body')
        b(-4,5,10,16,8,9,'frame',front=cut(m,2,10,18,19))
        b(0,-2,19,23,15,6,'body',front=cut(m,4,2,27,10))
        b(9,-1,7,9,18,6,'frame',front=cut(m,19,14,30,21))
        b(9,7,0,6,4,6,'accent')
        for x in (-6,2):
            m.drum(x,8,0,1.2,10,'frame',8)
    elif style=='mixer':
        b(0,-2,0,15,12,19,'body',front='dark')
        b(0,4,0,15,6,2,'light')
        b(0,4,15,15,6,6,'frame',front=cut(m,8,2,24,11))
        b(0,5,2,14,2,13,'body',front=cut(m,9,11,23,27))
        m.drum(0,0,21,5,1.4,'frame',8)
    else:
        b(0,-3,0,25,12,18,'dark',front=cut(m,4,7,28,29))
        b(0,4,0,25,10,4,'body',front=cut(m,4,23,28,28))
        b(0,3,14,25,12,5,'frame',front=cut(m,4,7,28,13))
        for x in (-9,-5,0,5,9):
            m.drum(x,7,11,1,3,'metal',6)


def lab(m,style):
    b = m.box
    if style=='smes':
        # Two distinct housings, joined by the orange current bus.
        b(0,-2,6,31,9,19,texel(m,6,17))
        b(-6,-1,0,16,20,3,'dark')
        b(-6,0,3,16,20,23,'frame',front=cut(m,2,9,19,30))
        b(-6,10.4,4,13,1.5,17,'body',front=cut(m,4,12,17,28))
        b(-6,0,26,15,18,4,'body',front=cut(m,3,1,18,9),top=cut(m,5,2,16,8))
        b(9,-1,1,11,15,25,texel(m,25,22),front=cut(m,20,3,31,30))
        b(9,-1,14,11.2,15.5,12,texel(m,6,17),front=cut(m,20,3,31,17))
        b(9,7,2,11,2,12,'frame',front=cut(m,20,17,31,29))
        for side in (-1,1):
            b(9+side*4.5,-.5,15,1.2,17,12,'frame')
    elif style=='rtg':
        m.drum(0,0,0,10,3,texel(m,13,27),12)
        m.drum(0,0,3,9,3,texel(m,20,25),12,.72)
        b(0,8,2,11,2,3,'metal',front=cut(m,11,24,21,28))
        m.drum(0,0,6,4,23,'dark',10)
        m.drum(0,0,29,4,1,'frame',10,.75)
        for i in range(8):
            k = len(m.faces)
            for z in (10,18):
                b(0,5.4,z,1.2,6.5,6.5,'frame',front='body')
            m.rotate_parts(k,0,0,cos(tau*i/8),sin(tau*i/8))
    elif style=='fabricator':
        t = m.bounds[1]
        m.palette.update(body=texel(m,8,19),light=texel(m,4,12),frame=texel(m,26,9))
        b(0,0,0,27,20,6,'frame',front=cut(m,3,25,29,32))
        b(0,-6,6,22,8,20,'body')
        for x,a,c in [(-10,2,10),(12,26,30)]:
            b(x,0,6,c-a,20,20,'body',front=cut(m,a,t,c,25))
        b(2,0,6,16,19,8,'frame',front=cut(m,10,18,26,25))
        b(2,-1,14,16,16,13,texel(m,13,10),front=cut(m,10,t,26,18))
        b(2,8,14,15,.9,2,'dark')
    elif style=='server':
        b(0,0,0,26,18,3,'dark')
        b(0,0,3,27,18,16,'frame',front=cut(m,3,14,29,29))
        b(0,0,19,28,20,2,'body',top=cut(m,3,5,29,13))
        b(0,9,7,28,3,9,'dark',front=cut(m,2,14,30,24))
        for z in (6,9,12,15):
            b(0,-9,z,22,.8,1,'dark')
    elif style=='photocopier':
        b(0,0,0,21,19,16,'frame',front=cut(m,5,17,27,28))
        b(0,8,6,19,6,1,'dark')
        b(0,0,16,22,21,2,'body',top=cut(m,6,6,26,12))
        b(0,9,16,22,5,2.5,'frame',top=cut(m,5,12,27,17))
        b(0,-10,18,18,2,1,'frame')
    elif style=='charger':
        b(0,0,0,10,11,3,'frame',front=cut(m,11,19,21,23))
        b(0,-4,3,10,3,6,'body',front='dark')
        for x in (-3,3):
            b(x,1,3,4,8,6,'body',front=cut(m,11 if x<0 else 17,9,15 if x<0 else 21,18))
        b(0,0,3,2,6,.4,'dark')
    elif style=='dock':
        m.drum(0,0,0,14,2,'frame',12)
        m.drum(0,0,2,11,1,'metal',12)
        m.drum(0,0,3,8,.6,'dark',12)
        b(0,-9,2,17,5,30,'body',front=cut(m,8,3,24,24))
        b(0,-6,27,19,5,7,'frame',front=cut(m,7,0,25,10))
        for x in (-10,10):
            b(x,-6,3,4,9,26,'frame',front='body')
            b(x,-3,17,5,12,4,'body',front='metal')
        b(0,12,1,9,3,4,'dark',front=cut(m,11,26,21,32))
    elif style=='fridge':
        b(0,-2,0,30,17,37,'frame',top='metal')
        b(0,0,0,31,20,2,'dark')
        b(-5,7,2,20,3,34,'frame',front=cut(m,1,1,21,30))
        for z in (3,9,15,21,27,35):
            b(-5,8,z,20,3,.65,'metal' if z==35 else 'frame')
        b(10,8,2,10,5,34,texel(m,25,4),front=cut(m,21,1,31,30))
        b(10,11,17,8,1,10,'frame',front=cut(m,22,9,30,17))
        b(10,11,3,8,2,1,'frame')
    elif style=='planter':
        b(0,0,0,27,19,3,'dark')
        b(0,0,3,29,21,6,'frame',front=cut(m,2,25,30,31),top=cut(m,4,20,28,24))
        for x in (-14,14): b(x,0,9,2,23,2,'metal')
        for y in (-10.5,10.5): b(0,y,9,29,2,2,'body')
    elif style=='tray':
        for x in (-14,14):
            for y in (-10,10): b(x,y,0,1.5,1.5,10,'frame')
        b(0,0,4,28,21,6,'body',front=cut(m,2,22,30,30))
        for x,u in ((-7,2),(7,16)):
            b(x,0,10,14,22,1,'dark',top=cut(m,u,15,u+14,22))
        for x in (-14,0,14): b(x,0,10,1.5,24,2,'metal')
        for y in (-11,11): b(0,y,10,29,1.5,2,'metal')


def pod(m,style,state,direction):
    b = m.box
    if style=='suit':
        m.drum(-2,0,0,10,2,'dark',12,1.08)
        m.drum(-2,0,2,10.8,2,'accent',12,.9)
        m.drum(-2,0,4,9,29,'frame',12)
        m.drum(-2,0,33,9,3,'accent',12,1.08)
        m.drum(-2,0,36,9.8,2,'accent',12,.85)
        b(-2,8,4,13,3,29,'frame',front=cut(m,9,9,22,27))
        for x in (-9,5):
            b(x,6,4,1.6,4,29,'body')
        b(9,0,11,6,9,12,'accent',front=cut(m,24,13,30,23))
        b(9,0,23,2,2,8,'frame')
        b(7,0,31,6,2,2,'accent')
    elif style=='scanner':
        m.palette.update(frame=texel(m,25,30),body=texel(m,17,28),metal=texel(m,17,2))
        b(0,0,0,31,19,3,'frame')
        m.drum(-9,0,3,5.5,25,texel(m,6,9),10)
        m.drum(-9,0,3,6,4,'frame',10)
        b(-9,6,4,10,3,4,'frame',front=cut(m,1,24,12,28))
        m.drum(5,0,3,10,2,'body',12)
        m.drum(5,0,5,8.8,25,texel(m,19,12),12)
        m.drum(5,0,30,10,3,'metal',12)
        for x in (-3,13):
            b(x,4,4,1.4,3,27,'metal')
            b(x,5,15,4,6,3,'frame')
        m.panel(5,9,5,12,25,cut(m,15,4,27,28))
    elif style=='cryo':
        m.drum(0,0,0,14,3,'dark',14)
        m.drum(0,0,3,14,5,texel(m,12,56),14,.83)
        m.drum(0,0,8,12,2,texel(m,14,54),14)
        m.drum(0,0,10,11,30,texel(m,15,22),14)
        m.drum(0,0,40,11,3,texel(m,6,32),14,.8)
        m.drum(0,0,43,8.8,1,'body',14,.76)
        for i in range(6):
            k = len(m.faces)
            b(0,12,0,1.8,4,7,'body',front='metal')
            m.rotate_parts(k,0,0,cos(tau*i/6),sin(tau*i/6))
        for x in (-9,9):
            b(x,6.5,9,1,1,31,texel(m,5,22))
        m.panel(0,11.05,10,12,30,cut(m,9,7,21,43))
    else:
        # The tall-looking south sprite of the cryosleep pod depicts a
        # horizontal bunk in plan. Its E/W frames reveal the depth of the lid.
        b(0,0,0,18,30,4,'frame')
        b(0,0,4,16,29,2,'dark')
        b(0,-11,4,19,8,13,'body',front='frame')
        b(0,-11,17,18,7,2,'metal')
        b(0,13,4,19,5,5,'frame',front=cut(m,7,27,24,31) if direction<=1 else 'body')
        for x in (-8,8): b(x,0,5,2,26,4,'body')
        y = -4 if 'open' in state else 1
        length = 9 if 'open' in state else 20
        b(0,y,6,14,length,7,'accent')
        b(0,y,13,11,length,1.5,'accent')


def appliances(m,style,state):
    b = m.box
    if style=='washer':
        b(0,0,0,14,15,1,'frame')
        b(0,-1,1,14,15,18,'body',top=cut(m,10,7,22,12),front=cut(m,9,17,23,29))
        b(0,6.7,15,14,2,4,'dark',front=cut(m,9,13,23,17))
        # Axis of the washer drum points toward the user.
        for i in range(12):
            a,c = tau*i/12,tau*(i+1)/12
            def edge(angle,r,y):
                return (r*cos(angle),y,8+r*sin(angle))
            m.quad((edge(a,5,6.5),edge(c,5,6.5),edge(c,5,7.5),edge(a,5,7.5)),'frame')
            m.quad((edge(a,5,7.5),edge(c,5,7.5),edge(c,4,7.5),edge(a,4,7.5)),'metal')
        if state.startswith('wm_1_'):
            b(-6,11,4,1.4,8,8,'frame')
            b(-5.2,11,5,.45,6,6,'metal')
    elif style=='oven':
        b(0,-1,0,28,20,25,'body',top=cut(m,3,1,29,11))
        b(-3,9,1,21,3,21,'frame',front=cut(m,3,13,24,31))
        b(-3,11,19,18,1.5,1.4,'dark')
        b(10.5,9,1,6,2,22,'metal',front=cut(m,24,12,30,30))
        for z in (13,17): b(10,10.7,z,2,1.6,2,'frame')
    elif style=='double_oven':
        b(0,-1,0,23,15,22,'dark')
        b(0,0,17,23,16,6,'accent',front=cut(m,5,4,27,11))
        for i in range(2):
            z = 9-8*i
            b(0,6,z,22,3,8,'frame',front=cut(m,5,11+8*i,27,19+8*i))
            b(8,8,z+.8,1.2,1.6,6.4,'dark')
    elif style=='fryer':
        for x in (-11,11):
            for y in (-8,8): b(x,y,0,3,3,2,'dark')
        b(0,0,2,28,20,10,'body',front=cut(m,2,18,29,29))
        for x,u in ((-7,3),(7,16)):
            b(x,0,12,13,18,1,'frame',top=cut(m,u,4,u+12,17))
            b(x,10,13,2,8,2,'dark')
        for x in (-13.5,0,13.5): b(x,0,12,1,20,2,'metal')
        for y in (-9.5,9.5): b(0,y,12,27,1,2,'metal')
    elif style=='jukebox':
        b(0,0,0,20,13,2,'dark')
        b(0,0,2,20,14,21,'frame',front=cut(m,6,10,27,30))
        for side in (-1,1):
            a = 6 if side<0 else 24
            b(side*9,6,4,3,4,20,'body',front=cut(m,a,10,a+3,27))
        b(0,7,16,12,3,5,'dark',front=cut(m,10,12,23,19))
        for i,w in enumerate((20,18,15,11)):
            a = (33-w)//2
            b(0,0,23+2.5*i,w,14,2.5,'frame',front=cut(m,a,8-i*2,a+w,10-i*2))
    elif style=='generator':
        b(0,0,4,24,16,11,'frame',front=cut(m,3,12,27,25))
        for x,a in ((-6,4),(6,16)):
            b(x,-1,15,11,15,7,'body',front=cut(m,a,5,a+11,14))
            b(x,-2,22,8,12,1,'frame')
        for x,a in ((-10,2),(10,22)):
            for y in (-6,7):
                m.drum(x,y,0,3,11,'dark',8)
                for z in (2,5,8): m.drum(x,y,z,3.4,1.5,texel(m,a+2,25),8)
            b(x,8,11,6,3,5,'frame',front=cut(m,a,14,a+6,20))
        b(0,8,7,4,3,11,'frame',front=cut(m,13,10,17,23))


def wall_device(m,style):
    # The mounting transform places local (0,0,0) at the top of the
    # fixture, flush with the wall. Positive Y protrudes into the room.
    b = m.box
    if style=='monitor':
        t = m.bounds[1]
        b(0,1,-22,29,2,21,'frame')
        b(0,2.3,-4,30,2,4,'body',front=cut(m,1,t,31,8))
        b(0,2.3,-23,30,2,3,'frame',front=cut(m,1,24,31,27))
        for x in (-14.5,14.5): b(x,2.2,-20,2.5,2,16,'frame')
        m.panel(0,2.15,-20,27,16,cut(m,3,8,29,24))
    elif style=='apc':
        b(0,1.5,-11,17,3,11,'frame',front=cut(m,8,9,25,20))
        b(-3,3,-9,10,1.4,8,'body',front=cut(m,9,10,19,18))
        b(0,1,-14,15,2,3,'dark',front=cut(m,9,20,24,23))
        for z in (-3,-5,-7,-9): b(5.5,3,z,3,.7,.55,'frame')
    elif style=='airalarm':
        b(0,1.25,-9,22,2.5,9,'frame',front=cut(m,5,9,27,18))
        b(-5.5,2.7,-8,9,1,7,'dark',front=cut(m,6,10,15,17))
        b(0,1,-13,14,2,4,'dark',front=cut(m,9,18,23,22))
        for x in (-8,-6,-4,-2,0,2,4,6,8): b(x,2,-11,1,1,2,'metal')
    elif style=='firealarm':
        b(0,1.4,-13,8,2.8,13,texel(m,12,14),front=cut(m,12,9,20,22))
        b(0,3,-7,2.6,1.5,3,'accent',front=cut(m,15,13,17,16))
        b(0,3,-10,4,1,2,'frame',front=cut(m,14,17,18,19))
    elif style=='switch':
        b(0,.75,-11,7,1.5,11,'body',front=cut(m,13,11,20,22))
        b(0,1.7,-7,3,1,4,'frame',front=cut(m,15,13,18,17))
    elif style=='wallmed':
        b(0,2,-21,14,4,21,'body',front=cut(m,9,7,23,28))
        b(0,4,-15,12,1,11,'frame',front=cut(m,10,11,22,22))
        b(3,4.6,-20,5,2,1,'metal')
    elif style=='wall_healer':
        b(0,2,-22,19,4,22,texel(m,8,23),front=cut(m,7,5,26,27))
        b(0,4,-5,18,2,5,'light',front=cut(m,8,5,25,10))
        for x in (-8,-4,0,4,8): b(x,4,-13,1,1.2,8,'metal')
        b(0,4.5,-20,6,2,4,'frame',front=cut(m,13,21,19,25))


def experimentor(m):
    b = m.box
    b(0,0,0,56,19,4,'frame',front=cut(m,1,28,58,32))
    for a,c in ((2,13),(13,27),(27,43)):
        x = (a+c-59)/2
        b(x,-1,4,c-a,17,21,'body',front=cut(m,a,7,c,28))
        b(x,8,5,c-a,3,10,'frame',front=cut(m,a,17,c,27))
    b(20.5,0,4,15,19,4,'frame',front=cut(m,43,25,58,28),top=cut(m,43,19,58,26))
    for x in range(14,28,3): b(x,0,8,1,17,.6,'metal')


def profile(m):
    # Lesser-known machines: split the sprite into runs of similar width.
    # Preserve cut-outs and changes in depth (shoulders, legs, plinths);
    # avoid a single cuboid carrying the whole 2D elevation.
    l,t,r,b = m.bounds
    scale = min(1,31/(r-l),42/(b-t))
    spans = {}
    pixels = m.image.load()
    for y in range(t,b+1):
        runs = []
        start = None
        for x in range(l,r+1):
            solid = y<b and x<r and pixels[x,y][3]>8
            if solid and start is None: start=x
            if not solid and start is not None:
                runs.append((start,x))
                start = None
        for a,c in list(spans):
            top = spans[a,c]
            if (a,c) in runs and y-top<7: continue
            del spans[a,c]
            z = (b-y)*scale
            depth = min(21,(c-a)*.56+4)*scale
            if top==t or y==b: depth *= 1.09
            mat = texel(m,a+min(1,c-a-1),top)
            m.box((a+c-l-r)*.5*scale,0,z,(c-a)*scale,depth,(y-top)*scale,
                  mat,front=cut(m,a,top,c,y),top=texel(m,(a+c)//2,top))
        for run in runs: spans.setdefault(run,y)
    if len(m.faces)>720:
        m.faces.clear()
        m.relief(10,scale)


def machine_mesh(image,style,state,direction):
    m = Mesh(image)
    if style=='console': console(m)
    elif style in WALL_STYLES: wall_device(m,style)
    elif style=='experimentor': experimentor(m)
    elif style=='arcade': arcade(m)
    elif style=='vendor': vending(m,state)
    elif style in ('autolathe','protolathe','imprinter'): lathe(m,style)
    elif style=='microwave': microwave(m,state in ('mwo','mwb','mwbloodyo'))
    elif style=='mixer' and m.bounds[2]-m.bounds[0]>20: chemical(m,'chemmaster')
    elif style in ('mixer','dispenser','chemmaster','drinks'): chemical(m,style)
    elif style in ('oven','double_oven','fryer','washer','jukebox','generator'): appliances(m,style,state)
    elif style in ('suit','cryo','scanner','cryopod'): pod(m,style,state,direction)
    elif style=='profile': profile(m)
    else: lab(m,style)
    if not m.faces:
        raise ValueError((style,state,image.size))
    return m, MACHINE | (TALL if m.h>32 else 0) | (WALL if style in WALL_STYLES else 0)
