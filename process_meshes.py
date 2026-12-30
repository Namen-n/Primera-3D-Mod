# SPDX-License-Identifier: AGPL-3.0-only
"""Atmospheric, plumbing and medical equipment in local 32-pixel coordinates."""
from math import cos, sin, tau
from machinery_meshes import cut
from structure_parts import texel, wheel

AIR = {'miner':'gas_miner', 'electrolyzer-off':'electrolyzer', 'pipe_scrubber':'pipe_scrubber',
       'siphon':'portable_pump','scrubber':'portable_scrubber','bluespace_scrubber':'portable_scrubber',
       'hugescrubber':'industrial_scrubber','bluespace_gas_receiver':'gas_receiver'}
PLUMBING = {'pump':'liquid_pump', 'acclimator':'acclimator', 'bottler':'bottler','buffer':'buffer',
            'disposal':'liquid_drain','fermenter':'fermenter','grinder_chemical':'mill',
            'tap_output':'tap','pill_press':'pill_press','reaction_chamber':'reaction_chamber',
            'recipient':'recipient','beacon':'liquid_sender','tank':'liquid_tank',
            'synthesizer':'synthesizer', 'synthesizer_booze':'synthesizer','synthesizer_soda':'synthesizer'}
MEDICAL = {'HPLC':'mass_spec','HPLC_debug':'mass_spec','pandemic0':'analyser','condimaster':'condimaster',
           'infuser':'infuser','pod_0':'cloning_pod','limbgrower_idleoff':'limb_grower',
           'medipen_refiller':'refiller','netpod':'netpod','qserver':'quantum_server'}
FIXED = set(AIR.values()) | set(PLUMBING.values())
STYLES = FIXED | set(MEDICAL.values())
SHEETS = {
    'atmos': {k:v for k,v in AIR.items() if k!='miner'},
    'miners': {'miner':AIR['miner']},
    'plumbers': PLUMBING,
    'chemical': {k:MEDICAL[k] for k in ('HPLC','HPLC_debug','pandemic0','condimaster')},
    'cloning': {k:MEDICAL[k] for k in ('infuser','pod_0')},
    'limbgrower': {'limbgrower_idleoff':MEDICAL['limbgrower_idleoff']},
    'medipen_refiller': {'medipen_refiller':MEDICAL['medipen_refiller']},
    'bitrunning': {k:MEDICAL[k] for k in ('netpod','qserver')},
}
# Only complete body frames belong here. The game composites indicator
# lights, access panels and pipe connectors onto these separately.
STATES = {
    'siphon': ('siphon_0','siphon_1'),
    'scrubber': ('scrubber_0','scrubber_1'),
    'bluespace_scrubber': ('bluespace_scrubber_0','bluespace_scrubber_1'),
    'hugescrubber': ('hugescrubber_0','hugescrubber_1','hugescrubber_T'),
    'bluespace_gas_receiver': ('bluespace_gas_receiver_0','bluespace_gas_receiver_1'),
    'electrolyzer-off': ('electrolyzer-standby','electrolyzer-working'),
    'pipe_scrubber': ('pipe_scrubber_active',),
    'pump': ('pump-on','pump_open'),
    'acclimator': ('acclimator_fill','acclimator_hot','acclimator_cold','acclimator_empty'),
    'buffer': ('buffer_red','buffer_green','buffer_yellow'),
    'disposal': ('disposal_working',),
    'reaction_chamber': ('reaction_chamber_on',),
    'recipient': ('recipient_open','recipient_flash'),
    'beacon': ('beacon_idle','beacon_flash'),
    'synthesizer': ('synthesizer_inactive',),
    'pandemic0': ('pandemic1','pandemic0_nopower','pandemic1_nopower','pandemic0_b','pandemic1_b'),
    'infuser': ('infuser_open','infuser_panel','infuser_on'),
    'pod_0': ('pod_1','pod_g'),
    'limbgrower_idleoff': ('limbgrower_fill','limbgrower_unfill','limbgrower_idleon','limbgrower_panelopen'),
    'medipen_refiller': ('medipen_refiller_open',),
    'netpod': ('netpod_closed_active','netpod_closed','netpod_closing','netpod_open_active',
               'netpod_opening','netpod_panel'),
    'qserver': ('qserver_on','qserver_off','qserver_panel'),
}


def atmosphere(m,style,state):
    b,d=m.box,m.drum
    if style=='gas_miner':
        d(0,0,0,14,3,'frame',16)
        d(0,0,3,14,2,'body',16,.88)
        d(0,0,5,11,1,'dark',16)
        d(0,0,6,7,3,'metal',12,.77)
        b(0,0,9,8,8,.2,'body',top=cut(m,12,12,20,20))
        for i in range(8):
            j=len(m.faces)
            b(0,9,6,2,5,1,'frame')
            m.rotate_parts(j,0,0,cos(i*tau/8),sin(i*tau/8))
    elif style=='electrolyzer':
        b(0,0,0,28,12,2,'dark')
        b(0,0,2,12,13,18,'frame',front=cut(m,10,10,22,30))
        b(0,0,20,11,12,2,'body')
        for x in (-11,11):
            d(x,0,1,4,3,'frame',8,.45)
            d(x,0,4,1.6,16,'metal',8)
            for z in (14,17,20): d(x,0,z,2.75,1.5,'body',8,.8)
            d(x,0,21.5,2,2,'light',8,1.4)
            d(x,0,23.5,2.8,2.6,'metal',8,.63)
            b(x*.6,0,19,7,1.4,1.5,'dark')
        d(0,0,22,.6,5,'dark',6)
    elif style in ('portable_pump','gas_receiver'):
        b(-2,0,1,14,12,19,'body',front=cut(m,8,7,21,26))
        b(-2,0,20,13,11,1,'metal')
        for y in (-3,0,3): b(-2,y,21,9,1,.5,'dark')
        for x in (-6,3): b(x,-3,0,2,3,2,'frame')
        wheel(m,5,4,2.8,2.8,2,'dark','metal')
        for y in (-3,3): b(6,y,8,4,1,2,'frame')
        b(8,0,8,1,7,2,'dark')
        if style=='gas_receiver':
            d(-2,0,21,4,3,'frame',8)
            d(-2,0,24,3,1,'accent',8)
    elif style=='portable_scrubber':
        b(0,0,2,25,16,9,'light',front=cut(m,4,20,26,29))
        for x in (-12,12):
            wheel(m,x,5,3,3,3,'frame','dark')
            b(x,-5,0,2,3,4,'frame')
        b(0,0,11,20,14,3,'metal',top=cut(m,7,12,24,20))
        for x in (-10,10): b(x,0,11,1,14,3,'frame')
        b(0,-7,2,1.5,1,10,'accent')
        b(0,7.6,2,1.5,1,9,'accent')
    elif style in ('industrial_scrubber','pipe_scrubber'):
        tall=style=='industrial_scrubber'
        x=-5 if tall else -6
        b(x,0,0,16,16,2,'frame')
        b(x,0,2,17,17,22,'light',front=cut(m,3,10,18,28))
        b(x,0,24,15,16,3,'metal',top=cut(m,5,2,16,10))
        for z in (6,9,12): b(x,8.6,z,13,.5,1,'body')
        b(9,0,0,9,12,18 if tall else 12,'body',
          front=cut(m,21,8 if tall else 18,29,29))
        b(4,0,8,7,4,3,'dark')
        if not tall:
            b(4,-3,19,10,3,3,'dark')
            b(9,-3,12,3,3,10,'dark')
    else:
        raise ValueError(style)


def medical(m,style,state):
    b,d=m.box,m.drum
    if style=='mass_spec':
        b(0,0,0,24,17,6,'frame',front=cut(m,5,27,27,31))
        b(-4,0,6,12,13,16,'body')
        b(-4,7,10,11,2,9,'frame',front=cut(m,8,11,18,19))
        b(6,0,6,7,13,20,'metal',front=cut(m,18,4,24,24))
        for x in (-7,-2): d(x,0,22,2,2,'dark',8)
        b(-4,7,6,10,5,1,'body')
    elif style=='condimaster':
        m.legs(9,6,5,2)
        b(0,0,5,26,15,5,'frame')
        b(-5,-3,10,16,10,15,'body',front=cut(m,4,10,20,22))
        b(-4,5,9,17,7,2,'metal',top=cut(m,5,23,21,26))
        b(0,-2,25,26,11,5,'metal',front=cut(m,4,2,28,9))
        d(8,-2,20,2,5,'frame',8)
        b(8,-2,10,8,9,2,'dark',top=cut(m,21,17,29,21))
    elif style=='analyser':
        for x in (-9,9):
            for y in (-7,7): b(x,y,0,2.6,2.6,3,texel(m,10,10))
        b(0,0,3,22,18,7,'body',front=cut(m,5,23,25,29))
        b(-9,0,10,6,18,12,texel(m,10,12),front=cut(m,3,11,7,22))
        b(2,0,10,14,13,2,'metal',top=cut(m,10,15,23,21))
        b(0,-2,22,23,12,7,'light',front=cut(m,4,2,26,10))
        for x in (-2,2): d(x,-2,19,1,3,'metal',6)
    elif style=='infuser':
        d(-6,0,0,9,26,'body',12)
        d(-6,0,26,9,5,'light',12,.64)
        for j in range(8):
            q=tau*j/8
            b(-6+8.7*cos(q),8.7*sin(q),0,1,1,26,'frame')
        b(9,0,0,12,15,20,'light',front=cut(m,21,10,31,30))
        b(9,8,5,10,2,8,'dark',front=cut(m,22,16,31,24))
    elif style=='cloning_pod':
        d(0,0,0,12,3,'dark',12,.8)
        d(0,0,3,7,4,'body',12,1.4)
        d(0,0,7,10,2,'metal',12)
        d(0,0,9,9,1,'accent',12)
        # The cylinder is hollow. Share cropped glass UVs around the
        # curved wall instead of repeating the feet on every side.
        for i in range(12):
            def pt(j,r,z): return (sin(tau*j/12)*r,cos(tau*j/12)*r,z)
            for r1,z1,r2,z2 in ((9,9,9,28),(9,28,6,32),(6,32,2,33)):
                m.quad((pt(i,r1,z1),pt(i+1,r1,z1),pt(i+1,r2,z2),pt(i,r2,z2)),
                       cut(m,10,5,20,17),1,.48)
        d(0,0,32,2,1,'metal',8)
        b(0,9,6,9,2,4,'dark',front=cut(m,10,18,21,22))
    elif style=='limb_grower':
        for z,r,h,mat in ((0,6,4,'light'),(4,5,14,texel(m,7,16)),(18,6,4,'metal'),
                          (22,5,1,'frame'),(23,3,1,'dark')):
            d(-8,0,z,r,h,mat,10)
        b(7,0,0,14,15,18,'body',front=cut(m,16,10,29,28))
        b(7,0,18,14,15,3,'metal')
        d(7,0,21,2,3,texel(m,22,4,'accent'),8)
        for h in (7,11,15): b(-1,0,h,6,2,1,'frame')
    elif style=='refiller':
        b(0,0,0,19,12,2,'dark')
        b(-5,0,2,7,11,25,'frame',front=cut(m,8,3,14,29),top='metal')
        b(4,0,2,10,11,14,'body',front=cut(m,15,12,25,29))
        b(4,0,16,9,10,1,'accent')
        d(4,0,17,2,1,'frame',8)
    elif style=='netpod':
        b(-3,0,0,19,18,2,'frame')
        b(-3,-7,2,18,4,31,'dark')
        for x in (-11,5): b(x,0,2,2,16,30,'frame')
        b(-3,0,32,17,15,3,'body')
        b(-3,0,8,14,13,2,'frame')
        if state in ('netpod_closed_active','netpod_closed','netpod_closing'):
            b(-3,8,2,14,1,30,'dark',front=cut(m,7,3,20,29))
        b(10,0,0,3,5,22,'frame')
        b(10,1,19,9,4,11,'body',front=cut(m,22,5,31,16))
        b(10,2,14,8,6,2,'frame')
    elif style=='quantum_server':
        b(0,0,0,18,17,30,'frame')
        for i in range(3):
            z=2+9*i
            b(0,9,z,17,2,7,'dark',front=cut(m,6,22-i*9,24,29-i*9))
        for x in (-6,-3,0,3,6): b(x,0,30,1,11,.25,'dark')
    else:
        raise ValueError(style)


def build(m,style,state):
    if style in AIR.values():
        atmosphere(m,style,state)
    elif style in PLUMBING.values():
        plumbing(m,style,state)
    else:
        medical(m,style,state)


def plumbing(m,style,state):
    b,d=m.box,m.drum
    if style in ('liquid_tank','acclimator','buffer'):
        d(0,0,0,8.5,2,'dark',12)
        d(0,0,2,9,7,texel(m,16,24),12)
        d(0,0,9,9,9,texel(m,16,16),12)
        for z in (2,9,17): d(0,0,z,9.4,1.4,'frame',12)
        d(0,0,18.4,9.2,2,'body',12,.89)
        d(0,0,20.4,7.2,.5,'frame',12)
        for y in (-4,0,4): b(0,y,21,10,1,.35,'body')
        if style=='acclimator':
            for x in (-10,10):
                b(x,0,3,3,8,12,'frame')
                for z in (4,8,12): b(x,0,z,3.5,9,1.5,'dark')
        if style!='liquid_tank':
            b(0,9,12,6,1,4,'frame',front=cut(m,13,16,19,20))
    elif style in ('mill','fermenter'):
        b(0,0,0,26,15,3,'frame',front=cut(m,5,26,27,29))
        d(-5,0,3,6,6,texel(m,16,16),10,.8)
        d(-5,0,9,4,5,texel(m,16,10),10,1.75)
        d(-5,0,14,7,1,texel(m,16,8),10)
        d(-5,0,15,6,.3,texel(m,16,6),10)
        b(3,0,6,7,2,2,'accent')
        if style=='fermenter':
            d(8,0,3,4,10,texel(m,24,13,'accent'),10)
            for z in (5,10): d(8,0,z,4.3,1,texel(m,24,16,'light'),10)
            d(8,0,13,4,2,'light',10,.72)
        else:
            d(8,0,3,4,3,texel(m,21,19),10)
            for x in (6,8,10): b(x,0,6,1,4,.3,'frame')
    elif style=='synthesizer':
        b(0,0,0,22,18,3,'frame',top='accent')
        d(0,0,3,4,13,'body',8)
        for i in range(4):
            start=len(m.faces)
            b(7,0,3,1.8,2,12,'dark')
            b(6,0,14,3,2,2,'frame')
            m.rotate_parts(start,0,0,cos(tau*i/4),sin(tau*i/4))
        b(0,0,16,16,12,3,'accent',top=cut(m,10,5,22,10))
        d(0,0,19,3,1,'frame',8,.8)
    elif style=='bottler':
        b(0,0,0,14,13,3,'accent')
        b(0,-4,3,4,4,13,'frame')
        b(0,-1,16,5,10,2,'accent')
        d(0,3,12,1.2,4,'metal',8)
        d(0,3,3,2,7,'light',8)
        d(0,3,10,2,1,'body',8,.45)
    elif style=='tap':
        b(0,0,0,14,12,3,'frame',front=cut(m,10,17,21,22))
        d(0,-2,3,1.4,8,'dark',8)
        b(0,1,9,3,8,2,'body')
        d(0,4,7,1.3,2,'frame',8)
        d(0,-2,11,2,6,texel(m,16,6),8,1.25)
    elif style=='liquid_pump':
        b(0,0,0,19,14,2,'frame')
        b(0,0,2,14,11,7,'body',front=cut(m,9,9,23,18))
        d(0,0,9,6,2,'metal',10,.87)
        d(0,0,11,4,1,'dark',10)
    elif style=='liquid_drain':
        b(0,0,0,15,18,1.5,'frame')
        b(0,-3,1.5,11,11,2,'body')
        d(0,-3,3.5,5,1,'frame',10)
        d(0,-3,4.5,4,.2,'dark',10)
        for x in (-2,0,2): b(x,-3,4.7,.6,6,.4,'body')
    elif style=='reaction_chamber':
        d(0,0,0,5,3,'frame',8)
        d(0,0,3,4,10,'dark',10)
        b(0,0,13,11,10,7,'body',front=cut(m,11,7,21,14))
        for x in (-7,7):
            d(x,0,1,3,13,'accent',8)
            d(x,0,14,3,2,'metal',8,.35)
            b(.76*x,0,16,4,1.5,1,'dark')
        b(0,4.3,5,5,1,3,'frame',front=cut(m,14,18,19,21))
    elif style=='pill_press':
        b(0,0,0,18,18,4,'dark')
        b(0,-5,4,18,9,14,'body')
        b(6,3,4,6,10,14,'frame',front=cut(m,19,4,25,23))
        b(-3,3,14,12,10,4,'body')
        for y in range(5):
            b(-3,1+y*2,4,10,2,6-y,texel(m,16,14+2*y))
    elif style=='recipient':
        b(0,0,0,16,13,3,'frame')
        b(0,0,3,11,10,15,'body',front=cut(m,11,12,21,26))
        d(0,0,18,4,6,'accent',8)
        b(0,4,19,6,1,5,'frame',front=cut(m,13,5,19,10))
    elif style=='liquid_sender':
        b(0,0,0,15,15,2,'body')
        for i in range(4):
            j=len(m.faces)
            b(0,5.5,2,4,4,.8,'frame')
            b(0,5.5,2.8,2,4,.35,'metal')
            m.rotate_parts(j,0,0,cos(i*tau/4),sin(i*tau/4))
        b(0,0,2,7,7,1.5,'frame',top=cut(m,13,13,19,19))
    else:
        raise ValueError(style)
