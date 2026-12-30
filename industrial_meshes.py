# SPDX-License-Identifier: AGPL-3.0-only
"""Station engineering and industrial appliances, in 32 px tile coordinates."""
from math import cos, sin, tau

from machinery_meshes import cut
from structure_parts import texel

SHEETS = {
    'mech_bay': {'recharge_port':'mech_port'},
    'singularity': {'emitter':'emitter'},
    'tesla_coil': {'coil0':'tesla_coil','grounding_rod0':'grounding_rod'},
    'shield_generator': {'shield_wall_gen':'field_pylon','shieldoff':'shield_tower'},
    'other': {'battery_port':'battery_socket'},
    'tool': {'ai-slipper0':'foam_jet'},
    'sec': {'pflash1-p':'flash_stand'},
    'teleporter': {'controller':'teleport_control'},
    'equipment': {'sextractor':'seed_extractor'},
    'vatgrowing': {'growing_vat':'culture_vat','growing_vat_small':'sample_vat'},
    'kitchen': {'processor':'food_processor','processor_slime':'slime_processor','grinder':'gibber'},
    'prison': {'offline':'plate_press','produceporter_off':'produceporter'},
    'sheetifier': {'base_machine':'sheetifier'},
    'wiremod_fab': {'module-fab-idle':'module_printer'},
    'research': {'d_analyzer':'destructive_analyzer'},
    'lathes': {'pipe_d':'pipe_dispenser'},
    'ore_silo': {'silo':'ore_silo'},
    'mining_machines': {'furnace':'furnace','brm':'boulder_matrix'},
    'drone_dispenser': {'on':'drone_factory'},
}
STYLES = {v for sheet in SHEETS.values() for v in sheet.values()}
FLOOR = {'foam_jet','battery_socket'}
FIXED = FLOOR | {'mech_port','emitter','tesla_coil','grounding_rod','field_pylon',
                 'shield_tower','flash_stand','teleport_control','ore_silo','furnace','boulder_matrix'}
# Each key denotes a complete body, never a lamp, power arc or panel overlay.
STATES = {
    'recharge_port': ('recharge_port-o',),
    'emitter': ('emitter_open',),
    'coil0': ('coil1','coil_open0','coil_open1','coilhit'),
    'grounding_rod0': ('grounding_rod1','grounding_rod_open0','grounding_rod_open1','grounding_rodhit'),
    'shield_wall_gen': ('shield_wall_gen_on',),
    'shieldoff': ('shieldon','shieldoffbr','shieldonbr'),
    'battery_port': ('battery_port-o',),
    'ai-slipper0': ('ai-slipper1',),
    'controller': ('controller-p','controller-o','controller-c'),
    'sextractor': ('sextractor_open',),
    'growing_vat': ('growing_vat_emagged',),
    'processor': ('processor_open',),
    'processor_slime': ('processor_slime_open',),
    'grinder': ('grinder_open','grinder_bloody'),
    'offline': ('online','online_loaded','loop'),
    'produceporter_off': ('produceporter','produceporter_active'),
    'base_machine': ('base_machine_processing',),
    'module-fab-idle': ('module-fab-o','module-fab-scan','module-fab-print'),
    'd_analyzer': ('d_analyzer_la','d_analyzer_l','d_analyzer_t','d_analyzer_process'),
    'pipe_d': ('pipe_d_l',),
    'silo': ('silo_active',),
    'furnace': ('furnace-off',),
    'brm': ('brm-off','brm-toggled','brm-flash'),
    'on': ('off','make','recharge'),
}


def accumulator(m,style):
    b,d=m.box,m.drum
    d(0,0,0,7,1.5,'dark',12)
    d(0,0,1.5,6,4,'frame',12,.86)
    m.panel(0,5.95,1.8,5,3,cut(m,13,26,18,29))
    if style=='tesla_coil':
        d(0,0,5.5,4.5,2,'body')
        d(0,0,7.5,3.2,18,'accent')
        # Individually wound turns behind four guard rods.
        for i in range(8):
            d(0,0,8+i*2.15,3.85,1.1,'frame',10)
        for x,y in ((5,0),(-5,0),(0,5),(0,-5)):
            b(x,y,6,1.2,1.2,20,'body',top='metal')
        d(0,0,24,5.3,3,'body',12,.65)
        d(0,0,27,2.5,4,'frame',8,.45)
    else:
        d(0,0,5.5,6.2,1.8,texel(m,13,22,'accent'),12,.8)
        d(0,0,7.3,2,17,'body',8)
        for j in range(5):
            d(0,0,7.5+3*j,4.8-.36*j,2,'light',10,.59)
        d(0,0,23,2.5,2,'metal',12,1.65)
        d(0,0,25,4.125,3.5,'light',12)
        d(0,0,28.5,4.125,2.5,'edge',12,.5)
        m.panel(0,4.15,25.5,2,2.5,cut(m,15,3,17,6))


def shield(m,style):
    b,d=m.box,m.drum
    if style=='field_pylon':
        d(0,0,0,8.7,2.4,'frame',12,.9)
        d(0,0,2.4,7.8,2,'body',12,.64)
        d(0,0,4.4,4,17,'accent',12)
        for i in range(4):
            j=len(m.faces)
            b(0,4.5,4,1.8,1.8,17,'frame',front='light')
            for z in (8,14):
                b(0,6,z,2.5,4,1.6,'body',top='light')
            m.rotate_parts(j,0,0,cos(i*tau/4),sin(i*tau/4))
        d(0,0,20,6.5,2,'frame',12)
        d(0,0,22,4.8,3,'dark',12)
        d(0,0,25,6.5,2,'body',12,.8)
        d(0,0,27,3.5,1.4,'accent',12,.68)
    else:
        d(0,0,0,9,2,'frame',12)
        d(0,0,2,8.5,2,'body',12,.75)
        b(0,0,4,9,9,5,'dark',front=cut(m,12,22,20,27))
        for z in (9,18.5):
            d(0,0,z,6,1.7,'frame',12)
            d(0,0,z+1.7,5.8,6,'body',12,.91)
            d(0,0,z+7.7,5.3,1.8,'light',12,.82)
            for x in (-3.6,3.6):
                b(x,4,z+1.7,1.2,2,6,'metal')
            m.panel(0,5.85,z+1.75,5,5.8,cut(m,14,15 if z==9 else 6,19,20 if z==9 else 11))
        d(0,0,28,3,1,'dark',10)


def engineering(m,style,direction):
    b,d=m.box,m.drum
    if style=='emitter':
        b(0,0,0,15,22,2,'frame',top='body')
        for x in (-5,5):
            b(x,-1,2,2,15,2,'dark')
            b(x,5,4,2,3,12,'body')
            # Brace slopes towards the emitter's trunnion.
            for dx in (-1,1):
                u=x+dx
                m.quad(((u,-9,4),(u,-6,4),(u,3,16),(u,0,16)),'frame',.86)
            for y in (-9,-6):
                m.quad(((x-1,y,4),(x+1,y,4),(x+1,y+9,16),(x-1,y+9,16)),'body')
        m.disk(0,-10,16,5.3,17,'body',12)
        for y in (-9,-5,0,5): m.disk(0,y,16,5.7,1.25,'frame',12)
        m.disk(0,7,16,3.8,6,'metal')
        m.disk(0,13,16,3,1,'dark')
        m.disk(0,14,16,1.7,.55,'accent')
        b(0,-1,21.5,5,20,1,'light')
        # Side views place the power indicator next to the rear breech.
        lens = {3:(6,9),4:(25,9)}.get(direction,(16,9))
        b(0,-7,22.5,2,3,.6,texel(m,*lens,'accent'))
        for x in (-5.5,5.5): b(x,-5,15,1.5,8,1.4,'accent')
    elif style=='mech_port':
        cable = {2:(25,16),3:(24,20),4:(22,25)}.get(direction,(25,19))
        m.palette['accent'] = texel(m,*cable,'accent')
        b(0,0,0,20,17,3,'dark')
        b(0,-2,3,18,13,16,'frame',top='body')
        b(0,-2,19,16,11,2,'body',top='light')
        for x in (-7,7):
            b(x,5,5,3,5,13,'dark')
            b(x,9,13,2,10,2,'metal')
            b(x,11,11,3,3,5,'accent',top='light')
            b(x,8,6,1.6,6,1.6,'accent')
            b(x,10.2,6,1.6,1.6,6,'accent')
        # The control strip stays at the bottom in all four DMI views.
        l,_,r,bottom=m.bounds
        b(0,6,1,18,3,5,'dark',front=cut(m,l,bottom-5,r,bottom))
        for z in (9,11,13,15): b(0,4.7,z,8,1,.65,'dark')
    elif style=='teleport_control':
        b(-2,0,0,22,19,2,'dark')
        b(-2,-2,2,21,14,22,'body',front=cut(m,3,3,23,24))
        b(-2,-2,24,22,15,2,'frame',top=cut(m,6,2,19,6))
        b(-2,7,3,21,5,6,'frame',front=cut(m,3,24,22,30))
        b(7,6,2,6,7,16,'frame',front=cut(m,16,12,23,30))
        b(7,10,12,5,1,6,'dark',front=cut(m,17,13,22,19))
        b(11,-2,3,5,12,15,'dark',front=cut(m,25,11,29,25))
        for z in (6,9,12,15): b(13.5,-2,z,1,10,1,'accent')
    elif style=='flash_stand':
        d(0,0,0,5,1.5,'frame',10,.7)
        b(0,0,1.5,8,6,8,'frame',front=cut(m,11,16,20,23))
        d(0,0,9.5,1.5,5,'metal',8)
        d(0,0,14,3.4,1.5,'accent')
        d(0,0,15.5,2.7,5,'light',10,.85)
        d(0,0,20.5,2.6,1,'metal',10,.55)
    elif style=='battery_socket':
        d(0,0,0,15.5,1.8,'frame',12)
        d(0,0,1.8,15.5,1.4,'light',12,.88)
        d(0,0,3.2,11,1,'dark',12)
        d(0,0,4.2,4,1,'accent',8)
        for x in (-12,12): b(x,0,3,2,5,1,'metal')
    elif style=='foam_jet':
        b(0,0,0,20,20,.6,'dark',top=cut(m,6,6,26,26))
        d(0,0,.6,5,.45,'frame',12)
        d(0,0,1.05,3.6,.3,'dark',10)
        b(0,0,1.35,4,4,.15,'frame',top=cut(m,14,14,18,18))


def grower(m,small):
    b,d=m.box,m.drum
    # Separate open tank with a recessed liquid surface. Its UVs also
    # pick up the live reagent colour and the animated bubbles.
    r,h,x=(5,8,-3) if small else (10,13,-4)
    d(x,0,0,r-1,2,'frame',12,r/(r-1))
    d(x,0,2,r,h-2,'body',12)
    d(x,0,h-1.2,r+.4,1.2,'light',12)
    fluid=cut(m,14,14,19,18) if small else cut(m,10,6,21,12)
    d(x,0,h,r-.9,.1,texel(m,16,16 if small else 9),12)
    b(x,0,h+.1,1.28*r,.77*r,.08,'frame',top=fluid)
    for i in range(12):
        a,c=i*tau/12,(i+1)*tau/12
        def p(angle,radius,z): return x+radius*cos(angle),radius*sin(angle),z
        for radius,mat in ((r+.4,'light'),(r-1,'frame')):
            m.quad((p(a,radius,h+1.5),p(c,radius,h+1.5),p(c,radius,h),p(a,radius,h)),mat,.86+.12*sin(a))
        m.quad((p(a,r+.4,h+1.5),p(c,r+.4,h+1.5),p(c,r-1,h+1.5),p(a,r-1,h+1.5)),'edge')
    u=5 if small else 10
    b(u,0,0,7,9,h+4,'frame',front=cut(m,20,15,26,24) if small else cut(m,22,11,29,26))
    d(u,-1,h+4,1.9,3,'metal',8,.64)
    b(u-3,-1,h+6,7,1.5,1.5,'body')
    d(u-6,-1,h+3,1,3,'dark',8)
    if not small:
        for z in (4,8): b(5,7,z,11,1.6,1.6,'metal')
        b(10,5.5,4,1.6,4,5,'frame')


def processing(m,style,state):
    b,d=m.box,m.drum
    if style=='seed_extractor':
        b(-4,0,0,18,15,22,'frame',front=cut(m,4,7,20,30))
        b(-4,0,22,18,16,3,texel(m,9,4),front=cut(m,4,3,20,7))
        b(-4,7.8,11,13,1,9,'dark',front=cut(m,6,10,18,19))
        b(-4,9,7,17,6,1.8,'body',top=cut(m,4,21,20,24))
        b(9,1,0,8,12,8,'frame',front=cut(m,22,24,29,30))
        d(9,1,8,4,2,'light')
        d(9,1,10,3.25,7,'metal')
        d(9,1,17,3.6,1.4,'edge',10,.7)
        m.panel(9,4.35,11,4,4,cut(m,24,15,28,19))
    elif style=='gibber':
        for x in (-9,9):
            for y in (-6,6): b(x,y,0,3,3,3,'dark')
        b(0,0,3,22,16,13,'body',front=cut(m,8,16,29,27))
        m.disk(0,-6,10,4,15,'frame')
        b(0,9,7,9,1,4,'dark',front=cut(m,14,21,23,25))
        for x in (-11,11): b(x,0,16,2,19,6,'body',top='light')
        for y in (-8.5,8.5): b(0,y,16,20,2,6,'frame',top='light')
        b(0,0,16,20,15,1,'dark',top=cut(m,12,7,25,13))
        for x in (-4,4):
            m.disk(x,-7,17,3,14,'frame',8)
            for y in (-6,-2,2,6): m.disk(x,y-1,17,3.8,2,'metal',8)
        b(-13,0,10,5,8,6,'metal')
    elif style=='produceporter':
        b(0,0,0,22,17,3,'frame')
        b(0,0,3,21,16,11,'body',front=cut(m,7,16,27,30))
        b(0,-2,14,19,12,4,'frame',top='light')
        b(0,-2,18,10,9,5,'body',front=cut(m,11,2,21,11))
        b(-5,9,6,10,3,6,'dark',front=cut(m,7,19,17,25))
        for x in (-8,-5,-2): b(x,11,7,1,1,4,'metal')
        for z in (6,15): b(-11,0,z,5,1.5,1.5,'light')
        b(-13,0,7,1.5,1.5,9,'frame')
    else:
        slime=style=='slime_processor'
        b(0,0,0,14,12,1.5,'dark')
        b(0,0,1.5,14,11,11,'accent',front=cut(m,9,14,22,26))
        b(0,0,12.5,12,10,2,'metal')
        d(0,0,14.5,3.4,5,'light',8,1.8)
        d(0,0,19.5,6.4,1,'edge',8)
        d(0,0,20.5,4.7,.15,'frame',8)
        m.disk(0,5,6,4.3,4,'metal')
        m.disk(0,9,6,3,.4,'dark')
        if not slime: m.panel(0,9.5,3,6,6,cut(m,13,20,19,26))
        if state.endswith('_open'): b(9,3,2,4,1,9,'frame',front=cut(m,23,16,27,25))


def workshop(m,style):
    b,d=m.box,m.drum
    if style=='ore_silo':
        for x,r,h in ((-5,9,24),(9,5,19)):
            d(x,0,0,r,3,'dark',12)
            d(x,0,3,r-.3,h-4,'body',12)
            for z in (5,h-4): d(x,0,z,r+.25,1.3,'frame',12)
            d(x,0,h-1,r,4,'light',12,.6)
            d(x,0,h+3,r*.6,1,'metal',12)
            b(x,r,7,r*1.2,2,10,'frame',front=cut(m,5,13,14,21) if x<0 else cut(m,23,13,28,21))
        b(0,8,1,27,4,5,'frame',front=cut(m,3,23,29,29))
        b(1.8,8.55,6,1.5,2,17,'accent')
        b(5,-3,16,7,2,2,'metal')
    elif style=='boulder_matrix':
        b(0,0,0,28,22,3,'frame',front=cut(m,4,23,28,27))
        b(0,0,3,29,23,2,'body',top=cut(m,6,14,26,22))
        d(0,0,5,8,.65,'frame',12)
        d(0,0,5.65,6,.45,'accent',12)
        for x in (-13,13):
            b(x,0,5,3,19,3,'frame',top='light')
            for y in (-7,7):
                b(x,y,8,3,4,6,'body',front='metal')
                b(x*.91,y,14,5,4,2,'light',front='accent')
    elif style=='plate_press':
        b(0,0,0,29,19,5,'frame',front=cut(m,3,25,30,29))
        b(-7,-4,5,13,8,12,'dark')
        b(-7,0,17,14,17,8,'body',front=cut(m,5,5,17,13))
        b(-7,3,14,10,9,3,'frame',front='metal')
        b(-7,5,5,12,10,2,'metal',top=cut(m,6,17,15,21))
        b(7,0,5,12,16,14,'frame',front=cut(m,17,12,29,24))
        d(7,0,19,5,4,'dark')
        d(7,0,23,4.5,4,'accent')
        d(7,0,27,4,1.3,'metal',10,.7)
        for x in (1.5,12.5): b(x,0,19,1.5,6,6,'light')
    elif style=='sheetifier':
        b(2,-2,0,24,15,17,'body',front=cut(m,9,9,30,30))
        b(4,-3,17,11,11,6,'frame',front=cut(m,11,3,21,13))
        b(12,-1,16,5,12,9,'body',front=cut(m,23,4,29,15))
        b(-9,0,0,9,25,5,'dark',top=cut(m,3,14,10,29))
        for y in range(6,13,2): b(-9,y,5,7,1,.65,'metal')
        for x in (-13,-5): b(x,1,5,1.4,24,1.5,'frame')
        b(-9,-4,5,10,10,20,'frame',front=cut(m,2,2,11,15))
        b(4,6,6,13,3,7,'frame',front=cut(m,11,15,23,21))
    elif style=='module_printer':
        b(0,0,0,28,18,5,'frame',front=cut(m,3,27,29,31))
        b(0,-4,5,15,10,17,'dark',front=cut(m,10,7,23,20))
        b(0,1,5,12,14,3,'metal',front=cut(m,11,22,21,26))
        for x,l in ((-10,3),(10,22)):
            b(x,0,5,8,17,18,'body',front=cut(m,l,12,l+7,26))
            b(x,0,23,8,18,4,'light',top=cut(m,l,4,l+7,11))
        b(0,2,18,13,9,3,'frame',front='light')
        d(0,3,15,2.2,3,'metal',8,1.4)
    elif style=='destructive_analyzer':
        b(0,0,0,28,17,4,'frame',front=cut(m,2,26,30,29))
        b(0,-4,4,26,9,16,'body')
        b(0,4,4,16,10,2,'dark',top=cut(m,9,19,24,25))
        for x in (-11,11): b(x,4,4,6,10,15,'frame',front=cut(m,2,15,8,26))
        b(0,0,19,29,20,3,'light',top=cut(m,2,5,30,14))
        b(0,1,22,16,12,1.6,'accent')
        b(0,4,6,16,9,13,'accent',front=cut(m,9,14,24,25),alpha=.69)
    elif style=='pipe_dispenser':
        b(0,0,0,27,18,4,'frame',front=cut(m,3,26,29,30))
        b(-3,0,4,21,17,15,'body',front=cut(m,3,12,22,24))
        b(-3,0,19,21,18,3,'light')
        b(10,-1,4,6,14,16,'frame',front=cut(m,23,6,29,23))
        m.disk(0,8,12,5,3,'frame')
        m.disk(0,11,12,3.6,.4,'dark')
        for x in (-9,-5): d(x,0,22,1.6,1.7,'frame',8)
    elif style=='drone_factory':
        b(0,0,0,26,19,3,'frame')
        b(0,-2,3,25,14,17,'body')
        b(0,0,20,26,19,3,'light',top=cut(m,4,4,29,13))
        b(1,6,13,20,4,6,'frame',front=cut(m,9,15,28,21))
        b(1,6,4,15,5,8,'dark',front=cut(m,11,22,26,29))
        b(1,10,3,16,7,2,'frame',top='metal')
        for x in (-11,11): b(x,6,3,4,7,17,'frame',front=cut(m,4,15,8,28))
    elif style=='furnace':
        b(0,0,0,28,20,3,'dark')
        b(-8,0,3,11,19,16,'frame',front=cut(m,4,18,13,29))
        b(5,-3,3,15,13,16,'frame',front=cut(m,15,18,28,29))
        for x in (-1.5,11.5): b(x,7,3,2,7,16,'body')
        for z in (5,9,13): b(5,7,z,11,1.6,1.2,'metal')
        b(0,0,19,29,21,5,'body',top=cut(m,3,2,29,13))


def build(m,style,state,direction):
    if style in ('tesla_coil','grounding_rod'): accumulator(m,style)
    elif style in ('field_pylon','shield_tower'): shield(m,style)
    elif style in ('culture_vat','sample_vat'): grower(m,style=='sample_vat')
    elif style in ('seed_extractor','food_processor','slime_processor','gibber','produceporter'):
        processing(m,style,state)
    elif style in ('mech_port','emitter','teleport_control','flash_stand','battery_socket','foam_jet'):
        engineering(m,style,direction)
    else: workshop(m,style)
