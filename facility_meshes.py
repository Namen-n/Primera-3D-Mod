# SPDX-License-Identifier: AGPL-3.0-only
"""Primera equipment with separate moving parts, housings and working surfaces."""
from math import cos, sin, tau

from machinery_meshes import MACHINE, cut
from structure_meshes import Mesh, TALL
from structure_parts import texel, wheel
import process_meshes
import industrial_meshes
import research_meshes
import service_meshes

GROUPS = (process_meshes, industrial_meshes, research_meshes, service_meshes)

# Match both the DMI and its state. "core", "processor" and "dispenser"
# also occur on unrelated sheets.
SHEETS = {
    'gateway': {'portal_frame':'gateway'},
    'dna_vault': {'vault':'dna_vault'},
    'fusion_core': {'core':'fusion_core'},
    # Same bitmap and chassis as the powered-down broadcast dish.
    'exploration': {'launcher':'dish'},
    'law_rack': {k:'law_rack' for k in ('law_rack','core_rack','small_rack','broadcast_rack')},
    'telecomms': {'broadcast receiver':'dish', 'broadcaster':'dish', 'blackbox':'recorder',
                  'hub':'comms_hub', 'message_server':'messages', 'processor':'comms_cpu',
                  'relay':'comms_relay', 'bus':'comms_bus', 'AAS_On':'announcer'},
    'beacon': {k:'warp_beacon' for k in ('bluebeacon','syndbeacon','greenbeacon','yellowbeacon')},
    'nuke_terminal': {'nuclearbomb_base':'station_terminal'},
    'mining_machines': {'unloader':'unloader', 'ore_redemption':'redemption', 'stacker':'stacker'},
    'computer': {'oldcomp':'terminal_crt', 'television':'wooden_tv'},
    'library': {'bigscanner':'book_scanner'},
    'medical_kiosk': {'kiosk':'kiosk'},
    'biogenerator': {'biogenerator':'biogenerator'},
    'papershredder': {'papershredder0':'shredder'},
    'pda': {'pdapainter':'pda_painter'},
    'photobooth': {'booth_open':'photobooth'},
    'atmos': {'sheater-off':'radiator'},
    'chemical': {'smoke0':'smoke_machine'},
    'lighting': {'floodlight':'floodlight'},
    'nutrient_paste': {'dispenser':'paste_tap', 'processor':'paste_mill'},
    'kitchen': {'foodcart':'food_cart','icecream_vat':'icecream_cart','range_off':'range'},
    'kitchen_stove': {'stove':'stove'},
    'teapot': {'teapot_empty':'tea_station'},
}
for group in GROUPS:
    for sheet, entries in group.SHEETS.items():
        SHEETS.setdefault(sheet,{}).update(entries)
STYLES = {v for states in SHEETS.values() for v in states.values()}
LARGE = {'gateway','dna_vault','fusion_core'}
FIXED = LARGE.union(*(group.FIXED for group in GROUPS)) | {
    'warp_beacon','dish','floodlight','stacker','redemption','unloader','station_terminal'}
FLOOR = industrial_meshes.FLOOR
TABLETOP = {'sample_vat'} | research_meshes.TABLETOP
# The only non-machine users of these exact states are the stationary
# showcase televisions and the Syndicate warp beacon.
REPLICAS = {
    ('icons/obj/machines/computer.dmi','television'):'/obj/machinery/computer/security/wooden_tv',
    ('icons/obj/machines/beacon.dmi','syndbeacon'):'/obj/machinery/ctf/spawner/red',
}


def phases(style, state):
    for group in GROUPS:
        if style in group.STYLES:
            return group.STATES.get(state,())
    if style in ('comms_hub','messages','comms_cpu','comms_bus','comms_relay','dish'):
        return [state+s for s in ('_off','_o','_o_off','_send')]
    if style in ('paste_tap','paste_mill'):
        return [state+s for s in ('_off','_open','_working','_ready')]
    return {
        'announcer': ('AAS_Off','AAS_On_Open','AAS_Off_Open'),
        'fusion_core': ('core_open','core_normal','core_overdrive','core_quiet','core_emergency'),
        'station_terminal': ('nuclearbomb_safetyoff','nuclearbomb_timing','nuclearbomb_exploding'),
        'shredder': tuple(f'papershredder{i}' for i in range(1,6)),
        'range': ('range_on',),
        'book_scanner': ('bigscanner1','bigscanner2'),
        'kiosk': ('kiosk_active','kiosk_off','kiosk_open'),
        'photobooth': ('booth_closed','booth_off'),
        'pda_painter': ('pdapainter-off','pdapainter-broken'),
        'radiator': ('sheater-standby',),
        'redemption': ('ore_redemption-off','ore_redemption-open'),
        'stacker': ('stacker-off',),
        'smoke_machine': ('smoke1','smoke0-o'),
        'tea_station': ('teapot_cup',),
    }.get(style,())


def gateway(m):
    # The opening must be empty even when the portal is inactive. Keep
    # the live light/effect overlays on separate, alpha-tested surfaces.
    b = m.box
    b(0,-12,0,36,21,3,'dark')
    for i in range(3):
        b(0,3-i*5,0,16,5,1.5+i*1.5,'frame',top='light')
    for x in (-12,12):
        b(x,-6,3,7,16,5,'body')
    zc = 24
    for j in range(24):
        a,c = tau*j/24,tau*(j+1)/24
        def p(angle,r,y):
            return (r*sin(angle),y,zc+r*cos(angle))
        # Two continuous rails and thicker housings at the eight joints.
        for lo,hi,depth,mat in [(17.5,21.5,3,'frame'),(20,21,3.4,'light')]:
            for y in (-12+depth,-12-depth):
                m.quad((p(a,hi,y),p(c,hi,y),p(c,lo,y),p(a,lo,y)),mat)
            for r in (lo,hi):
                m.quad((p(a,r,-12-depth),p(a,r,-12+depth),p(c,r,-12+depth),p(c,r,-12-depth)),'dark')
        if j%3==0:
            x,z = 19.7*sin(a),zc+19.7*cos(a)
            m.disk(x,-16,z,3.8,8,'body',8)
            m.disk(x,-8,z,2.9,1,'dark',8)
            m.disk(x,-7,z,1.6,.5,'metal',8)
    # These regions are transparent until BYOND adds the effect and lights.
    m.panel(0,-12,7,34,34,cut(m,28,20,67,59))
    m.panel(0,-6.35,40,5,7,cut(m,44,8,51,22))
    m.panel(0,-6.35,5,9,5,cut(m,40,46,55,56))
    for x,u in ((-20,5),(20,82)):
        m.panel(x,-6.35,21,5,6,cut(m,u,34,u+8,44))



def vault(m):
    # The sprite covers three rows. Only its rear row and the two side
    # columns are solid in Primera. The middle lane is a walk-in alcove.
    b=m.box
    b(0,-32,0,96,32,24,'dark')
    b(0,-32,24,96,32,12,'frame')
    for x in (-39,39):
        b(x,-32,36,12,30,3,'metal',top=cut(m,1,6,9,34))
    for x in (-25,25):
        m.drum(x,-31,36,8,4,'frame',8,.82)
        m.drum(x,-31,40,6,1,texel(m,18,20),8)
    m.drum(0,-31,36,13,4,'body',12)
    m.drum(0,-31,40,10,2,'frame',12,.76)
    b(0,-31,42,10,10,.7,'metal',top=cut(m,41,23,55,32))
    for side in (-1,1):
        x=side*32
        u=0 if side<0 else 64
        b(x,16,0,32,64,4,'dark')
        b(x+side*9,16,4,13,64,31,'frame',top=cut(m,u+(0 if side<0 else 21),32,u+(11 if side<0 else 32),96))
        for row in range(3):
            y=-5+row*21
            b(x-side*6,y,4,18,19,26,'body',top=cut(m,u+10,36+row*19,u+22,50+row*19))
            b(x-side*8,y,29,14,15,3,'dark')
            b(x-side*14,y,8,3,12,17,texel(m,20,22))
            b(x+side*15.7,y,6,1,18,26,'body')
            b(x+side*16.4,y,12,.5,13,9,texel(m,5,64))
            b(x-side*7,y,32,10,12,2,'frame')
            b(x-side*7,y,34,7,9,.5,texel(m,44,30))
            for z in (7,15,24): b(x-side*14,y,z,3.6,15,1,'metal')
        b(x,47.5,3,30,1.5,29,'dark',front=cut(m,u,65,u+32,95))
        b(side*20,-18,13,9,7,18,'metal',front=cut(m,17 if side<0 else 68,15,28 if side<0 else 79,32))
    b(0,-15,6,29,3,26,'dark',front=cut(m,33,1,63,36))
    b(0,-10,10,20,7,4,'frame',top=cut(m,40,26,56,32))
    for x in (-10,0,10):
        m.disk(x,-14,34,4,4,'metal')
        m.disk(x,-10,34,2.4,1,'accent')


def fusion_core(m):
    # The core is centred on a three-by-three footprint. Its luminous
    # panels read the live quiet/overdrive/emergency frames.
    b,d=m.box,m.drum
    b(0,0,0,84,79,5,'dark')
    b(0,0,5,80,75,3,'frame',top='body')
    d(0,0,8,33,22,'frame',12,.88)
    d(0,0,30,28,3,'metal',12)
    d(0,0,33,20,5,'dark',8,.82)
    d(0,0,38,12,3,'body',8)
    b(0,0,41,14,14,1,'frame',top=cut(m,41,35,55,49))
    for s in (-1,1):
        b(s*37,0,8,15,12,14,'dark',top=cut(m,3 if s<0 else 79,41,17 if s<0 else 93,49))
        for t in (-1,1):
            x,y=s*28,t*27
            d(x,y,8,12,21,'body',8,.82)
            d(x,y,26,10,3,texel(m,20,12,'accent'),8)
            d(x,y,29,9.5,4,'dark',8,.82)
            u,v=18 if s<0 else 69,21 if t<0 else 58
            b(x,y,33,10,10,1,'metal',top=cut(m,u,v,u+9,v+9))
            for height in (12,18): b(s*38,t*17,height,3,23,3,'accent')
        b(0,s*29,8,25,13,21,'body',top=cut(m,36,11 if s<0 else 60,60,24 if s<0 else 73))
    b(0,38,1,65,5,7,'dark',front=cut(m,17,86,79,95))
    b(0,36,8,21,4,18,'frame',front=cut(m,37,34,59,51))


def cart(m,ice):
    b,d=m.box,m.drum
    # Large spoked wheels on one end, small support feet under the handle.
    frame=texel(m,21,21)
    wood=texel(m,20,14)
    for x in (-11,11):
        wheel(m,x,5,5.5,5.5,2.2,'dark',texel(m,8,26,'metal'))
        b(x,-7,0,1.7,1.7,8,'frame')
    b(0,0,4,20,18,8,frame,front=cut(m,16,19,26,25))
    b(0,0,12,26,20,2,'dark',top='metal')
    b(0,0,14,26,20,3,wood)
    for x in (-11,11):
        b(x,-12,15,1.5,6,1.5,'metal')
    b(0,-14.5,15,23,1.8,1.8,'metal')
    for i,x in enumerate((-7.8,0,7.8)):
        b(x,0,17,7,14,1.2,'frame')
        if ice or i==1:
            b(x,0,18.2,6.6,13,2,'metal',top=texel(m,15,10))
            b(x,3,20.2,2,1,.7,'frame')
        elif i==0:
            for y,u in ((-3,6),(3,10)):
                d(x,y,18,2.2,4,texel(m,u,12),8)
                d(x,y,22,2.2,1,texel(m,u,10),8,.5)
                d(x,y,23,1,1.6,'light',8)
        else:
            for y in (-5,0,5):
                b(x,y,18,6,2,1.5,'dark')
    d(-9,-7,17,.55,11,'frame',6)
    # Striped parasol with a shallow conical roof.
    for i in range(12):
        def point(j,r,h):
            return (-9+r*sin(tau*j/12),-7+r*cos(tau*j/12),h)
        color=texel(m,6,2,'accent') if i%2 else texel(m,4,3,'edge')
        m.quad((point(i,1,31),point(i+1,1,31),point(i+1,6,28),point(i,6,28)),color)
        m.quad((point(i,6,28),point(i+1,6,28),point(i+1,6,26.8),point(i,6,26.8)),color,.86)
    d(-9,-7,27,1,4.4,'accent',8)


def kitchen(m,style,state):
    b,d=m.box,m.drum
    if style in ('food_cart','icecream_cart'):
        cart(m,style=='icecream_cart')
    elif style in ('range','stove'):
        oven=style=='range'
        m.legs(10,8,2,2,False)
        b(0,0,2,26,21,12,'body')
        b(0,0,14,28,23,1.5,'metal')
        b(0,-11,15.5,28,1,1.8,'frame')
        for x in (-6.5,6.5):
            for y in ((0,) if oven else (-5,5)):
                r=5.5 if oven else 4.1
                d(x,y,15.5,r,.7,'dark',12)
                d(x,y,16.2,r*.69,.2,'frame',10)
                d(x,y,16.4,r*.4,.25,'dark',8)
        if oven:
            b(-2,11,3,18,1,9,'frame',front=cut(m,6,19,22,28))
            b(-2,12,12,18,1,1,'metal')
            b(10,11,3,5,1,10,'light',front=cut(m,23,18,28,30))
        else:
            for x in (-9,-3,3,9):
                m.disk(x,10.5,11,1.45,1.3,'frame',8)
                b(x,11.9,11,.5,.3,1,'edge')
            b(7,10.8,4,5,1,4,'dark',front=cut(m,22,39,27,44))
            b(-6,10.8,4,9,1,3,'body',front=cut(m,4,40,14,45))
    elif style=='paste_tap':
        b(0,-6,0,28,8,24,'frame')
        b(0,0,0,28,19,3,'body')
        b(-3,3,3,18,10,.6,'metal')
        b(-13,2,3,2,14,12,'body')
        b(10,2,3,7,14,12,'frame',front=cut(m,23,14,30,29))
        b(0,0,15,29,19,10,'metal',front=cut(m,3,1,29,12))
        d(-3,3,11,1.6,4,'light',8,2.4)
    elif style=='paste_mill':
        b(0,0,0,26,20,10,'body',front=cut(m,3,23,29,31))
        b(0,-8,10,26,4,16,'frame')
        trim=texel(m,11,20,'light')
        for x in (-12,12): b(x,0,10,2,20,16,trim)
        for x in (-7,0,7):
            for z in (14,21):
                m.disk(x,-6,z,3.25,13,'frame',8)
                m.disk(x,7,z,2.4,1.5,'metal',6)
                m.disk(x,8.5,z,.95,.5,'dark',6)
        b(0,0,26,27,21,2,trim,top='edge')
        b(0,0,28,19,13,.4,'dark')
        b(0,10,10,26,1,1,trim)
    elif style=='tea_station':
        b(0,0,0,20,14,2,'dark')
        b(-4,0,2,11,12,1,'frame',top=cut(m,7,24,17,29))
        b(6,0,2,7,13,17,'body',front=cut(m,18,8,25,30))
        b(0,0,19,20,15,4,'metal',front=cut(m,7,2,24,7))
        d(-4,0,16,4,3,'frame',10)
        for x in (-5.3,-2.7): d(x,0,13,1,3,'metal',6)
        if state=='teapot_cup':
            d(-4,0,3,3,6,'light',10,1.2)
            d(-4,0,9,3,.3,'dark',10)


def services(m,style,state):
    b,d=m.box,m.drum
    if style=='radiator':
        for x in (-9,9):
            for y in (-3,3): wheel(m,x,y,1.6,1.6,1,'dark','frame')
        for z in (5,19): b(0,0,z,24,2,2,'frame')
        for x in range(-10,11,5):
            b(x,0,3,3,8,17,'frame',front=cut(m,5+x+10,9,7+x+10,24))
            b(x,0,20,3,7,2,'light')
            b(x,0,22,2,6,1,'metal')
        b(-12,0,8,1.5,6,10,'frame',front=cut(m,2,8,5,20))
    elif style=='shredder':
        b(0,0,0,14,12,12,'frame')
        b(0,6,1,11,1,10,'body',front=cut(m,10,17,22,29))
        b(0,0,12,16,13,4,'light',front=cut(m,8,12,24,16))
        b(0,0,16,14,11,1,'body')
        b(0,0,17,11,1.2,.2,'dark')
    elif style=='pda_painter':
        b(0,0,0,24,17,7,'body',front=cut(m,5,23,27,29))
        b(0,0,7,26,19,4,'frame')
        b(8,0,11,7,19,6,'light')
        b(-4,1,11,16,15,.4,'dark')
        b(-4,-7,11.4,17,4,12,'metal')
        b(-7,9,9,9,2,1.5,'dark')
    elif style=='book_scanner':
        m.legs(10,6,10,1.8)
        b(0,0,10,23,16,2,'frame',front=cut(m,6,17,25,20))
        b(0,0,12,21,14,1,'metal',top=cut(m,7,8,24,16))
        b(0,-7,13,23,2,1,'frame')
        b(12,2,10,3,9,4,'frame',front=cut(m,27,9,30,16))
    elif style=='kiosk':
        b(0,0,0,20,15,2,'dark')
        b(-7,0,2,6,13,30,'body',front=cut(m,8,2,13,29))
        b(3,-1,2,14,12,28,'frame')
        b(3,6,13,14,3,10,'dark',front=cut(m,13,10,27,20))
        b(3,7,8,13,6,4,'frame',front=cut(m,14,21,26,25))
        b(3,0,23,15,14,8,'light',front=cut(m,13,2,27,9))
        b(4,6,2,11,1,5,'frame',front=cut(m,15,25,26,30))
    elif style=='biogenerator':
        m.legs(11,7,3,3,False)
        b(0,0,3,26,18,19,'frame')
        b(-4,9,8,17,2,11,'dark',front=cut(m,3,12,20,21))
        b(8,9,7,6,3,13,'metal',front=cut(m,21,11,27,23))
        b(-3,11,4,20,6,2,'dark')
        b(0,0,22,28,20,5,'body',front=cut(m,1,3,27,9))
        b(0,0,27,21,14,.5,'accent')
        for z in (8,15): b(14,0,z,3,5,3,'metal')
    elif style=='photobooth':
        b(0,0,0,28,26,1,'frame')
        b(0,-12,1,24,2,29,'dark')
        b(0,-6,10,17,9,2,'frame',top='accent')
        for x in (-13,13):
            b(x,0,1,2,26,29,'frame')
            b(x*.72,12,1,8,2,29,'frame',front=cut(m,3 if x<0 else 21,10,10 if x<0 else 28,31))
        if state=='booth_closed': b(0,11.5,1,11,1,29,'dark',front=cut(m,10,10,21,31))
        b(0,0,30,28,26,8,'dark',front=cut(m,2,1,29,10))
        b(0,-7,1,6,5,9,'frame')
    elif style=='smoke_machine':
        b(0,0,0,24,18,6,'body',front=cut(m,5,23,27,29))
        d(0,0,6,9,10,'frame',12,1.15)
        d(0,0,16,11,2,'metal',12)
        d(0,0,18,9,.3,'dark',12)
        for x in range(-6,7,3):
            b(x,0,18.4,.8,16-abs(x)*.7,.5,'light')
            b(0,x,18.9,16-abs(x)*.7,.8,.5,'body')
        for x in (-12,12): b(x,0,7,2,5,6,'frame')
    elif style=='floodlight':
        for i in range(3):
            j=len(m.faces)
            b(0,4,0,2,9,2,'frame')
            m.rotate_parts(j,0,0,cos(i*tau/3),sin(i*tau/3))
        d(0,0,1,2,25,'dark',8)
        for x in (-2,2): b(x,0,4,1,3,21,'body')
        b(0,0,25,7,6,6,'frame',front=cut(m,12,1,19,7))
        b(0,0,31,7,6,1,'dark')


def network(m,style,state):
    b,d=m.box,m.drum
    if style=='law_rack':
        height,rows,lip = {'core_rack':(43,10,10),'law_rack':(30,5,25),
                           'small_rack':(23,3,32),'broadcast_rack':(23,3,32)}[state]
        b(0,0,0,24,18,3,texel(m,16,45))
        b(0,-1,3,24,16,height-4,texel(m,16,lip))
        b(0,7.5,4,19,1,rows*3+1,texel(m,16,40))
        b(0,0,height-2,24,18,2,'metal')
        for i in range(rows):
            z=5+3*i
            pixel=lip+1 if i==rows-1 and rows>3 else 39-i*3
            b(0,8,z,18,2,2,texel(m,16,pixel))
            b(8,9.1,z+.5,1,.4,1,'light')
        if state=='broadcast_rack':
            for x in (-9,-6): d(x,-5,height,.65,6,'metal',6)
    elif style=='recorder':
        b(0,0,0,27,15,5,'dark',front=cut(m,3,27,29,31))
        b(0,-2,5,28,11,22,'body')
        b(0,0,26,26,14,3,'frame')
        for x in (-6.6,6.6):
            m.disk(x,3,15,6.2,3,'frame',12)
            m.disk(x,6,15,5.3,.8,'light',12)
            m.disk(x,6.8,15,1.5,.4,'frame',8)
            for i in range(3):
                angle=i*tau/3
                m.disk(x+3.5*sin(angle),6.8,15+3.5*cos(angle),1.15,.25,'body',6)
        m.panel(0,7.35,6,26,17,cut(m,3,10,29,25),.33)
    elif style=='dish':
        receiving=state.startswith('broadcast receiver')
        d(0,0,0,5,2,'frame',8)
        d(0,0,2,2,5,'metal',8)
        for i in range(12):
            def rim(j,r,z): return (r*sin(j*tau/12),r*cos(j*tau/12),z)
            for ra,za,rb,zb,mat in ((1.6,6,7,7,'body'),(7,7,12,10,'metal'),
                                    (12,10,12,11,'accent'),(12,10,7,5,'frame'),(7,5,1.6,4,'dark')):
                m.quad((rim(i,ra,za),rim(i+1,ra,za),rim(i+1,rb,zb),rim(i,rb,zb)),mat)
        d(0,0,5,1,10,'body',8)
        d(0,0,14,2 if receiving else 1.4,2,'accent',8)
    elif style=='comms_hub':
        b(0,0,0,22,18,30,'frame')
        b(0,9.3,25,20,1,4,'metal')
        for i in range(5):
            b(0,9.5,3+4.3*i,18,2,3.7,'dark',front=cut(m,8,23-4*i,26,27-4*i))
    elif style=='messages':
        b(0,0,0,27,18,4,'dark')
        b(0,0,4,26,17,14,texel(m,15,5))
        b(-5,9,7,12,2,5,'frame',front=cut(m,4,16,16,23))
        b(7,9,6,9,2,7,'dark',front=cut(m,18,16,27,24))
    elif style in ('comms_cpu','comms_bus','comms_relay'):
        relay,bus=style=='comms_relay',style=='comms_bus'
        b(0,0,0,26,18,13,'frame',front=cut(m,4,16,29,29))
        b(-9 if relay else 8,0,13,8,14,5,'body')
        x=1 if relay else -6
        b(x,-1,13,11,14,13,'body',front=cut(m,11 if relay else 6,5,22 if relay else 17,16))
        if relay or bus:
            for i in (0,1): d(x+i*3,-4,26,.65,6-i*3,'dark',6)
        b(x,8,12,10,4,2,'frame',top='accent')
    elif style=='announcer':
        b(-9,0,0,6,14,28,'body',front=cut(m,3,3,9,30))
        b(6,0,0,13,14,22,'body',front=cut(m,15,9,28,30))
        for h in (9,12,15): b(-3,0,h,6,1,1,texel(m,11,20))
    elif style=='warp_beacon':
        d(0,0,0,12,5,'frame',10,.87)
        d(0,0,5,9,12,'body',10,.7)
        for i in range(6):
            j=len(m.faces)
            b(0,9,4,6,4,11,'body')
            b(0,10,15,3,2,6,'frame')
            m.rotate_parts(j,0,0,cos(i*tau/6),sin(i*tau/6))
        d(0,0,17,5,6,'metal',10,.75)
        d(0,0,23,1.1,8,'accent',6)
        for z in (6,9): b(2,11,z,6,.6,1,'accent')
    elif style=='wooden_tv':
        m.legs(8,5,3,2,False)
        b(0,0,3,23,14,18,'body')
        b(-3,7,5,14,2,14,'frame',front=cut(m,7,11,20,23))
        for z in (8,15): m.disk(8,7,z,1.8,1.4,'metal',8)
        for x in range(-7,5,2): b(x,0,21,1,6,.25,'dark')
        for x in (-1,1):
            m.quad(((6,0,21),(7,0,21),(7+x*4,0,28),(6+x*4,0,28)),'metal')
    elif style=='terminal_crt':
        b(0,-3,0,22,14,9,texel(m,14,27))
        b(0,-4,9,18,13,14,'body')
        b(0,3,10,17,2,12,'dark',front=cut(m,8,6,24,17))
        b(0,7,6,21,11,2,'metal',top=cut(m,7,22,25,27))
        for x in (-8,8): b(x,6,0,2,10,6,texel(m,14,27))
    elif style=='station_terminal':
        b(0,0,0,22,15,2,'frame')
        b(0,-2,2,18,12,25,'body')
        b(0,4,9,13,2,12,'frame',front=cut(m,9,11,22,22))
        b(0,5,22,16,3,5,'dark',front=cut(m,9,4,22,9))
        b(0,7,4,16,8,2,'frame',top=cut(m,8,23,24,27))
        for x in (-8,8): b(x,5,2,2.3,3,19,'metal')


def ore_works(m,style):
    b=m.box
    if style=='unloader':
        b(0,0,0,30,23,3,'dark')
        b(0,-5,3,6,16,16,'metal',front=cut(m,13,3,19,18))
        for x in (-9,9):
            b(x,0,3,11,22,6,'frame',front=cut(m,1 if x<0 else 20,24,12 if x<0 else 31,30))
            for y in range(-9,10,4): b(x,y,9,10,2,1,'metal')
        b(0,6,3,5,10,8,'body',top=cut(m,14,18,18,22))
    elif style=='redemption':
        b(0,0,0,27,19,16,'frame')
        b(0,0,16,30,21,5,'body',top=cut(m,3,4,29,12))
        b(0,9.8,6,10,1,9,'dark',front=cut(m,10,15,22,22))
        for x in (-10,10): b(x,10,7,8,2,7,'frame',front=cut(m,3 if x<0 else 22,15,10 if x<0 else 29,21))
        for i in range(4): b(0,10+i*1.8,0,10,2,6-i*1.4,'frame',top='body')
    else:
        b(0,0,0,25,19,3,'dark',front=cut(m,4,26,28,31))
        b(-3,0,3,20,19,19,'body')
        b(10,0,3,6,19,20,'metal',front=cut(m,22,2,29,24))
        for z in (6,15):
            b(-3,10,z,17,2,6,'frame',front=cut(m,4,13 if z==6 else 3,21,21 if z==6 else 9))


def facility_mesh(image,style,state,direction=0):
    m=Mesh(image)
    if style in industrial_meshes.STYLES: industrial_meshes.build(m,style,state,direction)
    elif style in research_meshes.STYLES: research_meshes.build(m,style,state)
    elif style in service_meshes.STYLES: service_meshes.build(m,style,state,direction)
    elif style in process_meshes.STYLES: process_meshes.build(m,style,state)
    elif style=='gateway': gateway(m)
    elif style=='dna_vault': vault(m)
    elif style=='fusion_core': fusion_core(m)
    elif style in ('stove','range','food_cart','icecream_cart','paste_mill','paste_tap','tea_station'):
        kitchen(m,style,state)
    elif style in ('radiator','shredder','pda_painter','book_scanner','kiosk','biogenerator',
                   'photobooth','smoke_machine','floodlight'):
        services(m,style,state)
    elif style in ('unloader','redemption','stacker'): ore_works(m,style)
    else: network(m,style,state)
    if not m.faces: raise ValueError(f'Missing geometry for {style} / {state}')
    # 96x96 machines are drawn around the centre of a multi-tile sprite.
    # Tall machines, including the Normandy booth, use a bottom-row anchor.
    return m, MACHINE | (TALL if image.height>32 and style not in LARGE else 0)
