# SPDX-License-Identifier: AGPL-3.0-only
"""Research equipment, medical pods and field instruments in local tile coordinates."""
from math import cos, sin, tau

from machinery_meshes import cut
from structure_parts import texel

SHEETS = {
    'bci_implanter': {'bci_implanter':'bci_chamber'},
    'mod_installer': {'mod_installer':'mod_chamber'},
    'destructive_scanner': {'tube_open':'scan_tube'},
    'fat_sucker': {'fat':'extraction_pod'},
    'implant_chair': {'hypnochair':'hypnochair'},
    'machines': {'crystallizer-off':'crystallizer'},
    'research': {'tank_compressor-open':'tank_compressor','explosive_compressor':'refinery',
                 'ecto_sniffer':'ectoscope','tdoppler':'doppler'},
    'study': {'analyser':'artifact_reader'},
    'dig_machines': {'spectrometer':'spectrometer'},
    'use': {'harvester':'collector'},
    'exploration': {'scanner_off':'scan_dish'},
}
STYLES = {style for sheet in SHEETS.values() for style in sheet.values()}
FIXED = {'scan_tube','crystallizer','tank_compressor','scan_dish','doppler','collector',
         'bci_chamber','mod_chamber','hypnochair','extraction_pod'}
TALL_BODIES = {'bci_chamber','mod_chamber','scan_tube','crystallizer'}
TABLETOP = {'spectrometer','ectoscope'}
STATES = {
    'bci_implanter': ('bci_implanter_open','bci_implanter_occupied','bci_implanter_active',
                      'bci_implanter_raising','bci_implanter_falling'),
    'mod_installer': ('mod_installer_open','mod_installer_active','mod_installer_raising','mod_installer_falling'),
    'tube_open': ('tube_down','tube_up','tube_on'),
    'hypnochair': ('hypnochair_occupied','hypnochair_active','hypnochair_maintenance',
                   'hypnochair_open','hypnochair_open_maintenance'),
    'crystallizer-off': ('crystallizer-on','crystallizer-open'),
    'tank_compressor-open': ('tank_compressor-closed',),
    'explosive_compressor': ('explosive_compressor-off',),
    'ecto_sniffer': ('ecto_sniffer_open','ecto_sniffer_flick','ecto_sniffer-p'),
    'analyser': ('analyser_working','analyser_off','analyser_open','analyser_alert'),
    'spectrometer': ('spectrometer_processing','spectrometer_open'),
    'harvester': ('harvester_loaded','harvester_on'),
    'scanner_off': ('scanner_open','scanner_ready','scanner_on'),
}


def glass(m,x,y,z,r,h,mat,alpha):
    # A single transparent skin, no internal caps across the view.
    def point(j,height):
        return x+r*sin(j*tau/12),y+r*cos(j*tau/12),height
    for i in range(12):
        m.quad((point(i,z+h),point(i+1,z+h),point(i+1,z),point(i,z)),
               mat,.9+.09*cos(i*tau/12),alpha)


def implanter(m,style,state):
    b,d=m.box,m.drum
    mod=style=='mod_chamber'
    # The lift is encoded by the top of the opaque shell, not by a
    # separate BYOND transform. Both directions visit the same positions.
    lift=max(0,min(6,33-m.bounds[1]))
    x=-1
    d(x,0,0,12,2,'dark',12)
    d(x,0,2,12,2,'frame',12,.92)
    d(x,0,4,9,1,'light',12)
    b(11,0,0,5,8,24,'frame',front=cut(m,26,40,30,58),top='metal')
    b(-13,0,0,4,6,7,'body',front=cut(m,2,53,7,60))
    for side in (-1,1):
        b(x+side*8,-4,4,2,3,20,'metal')
    b(x,-5,4,14,6,21,'frame',front='dark')
    b(x,1,5,12,10,3,'body',top='light')
    b(x,-1,19,10,3,5,'body',front='light')
    for h in (10,17):
        b(9,0,h,5,3,1.8,'metal')
    b(8,-1,21,2,3,5+lift,'metal')
    b(5,-1,25+lift,8,3,2,'frame')
    d(x,0,24+lift,9,2,'body',12)
    d(x,0,26+lift,9,3,'light',12,.61)
    if not state.endswith('_open'):
        d(x,0,4+lift,9,1.6,'metal',12)
        glass(m,x,0,5.6+lift,9,18.4,'light',.48)
        # The glass carries the occupant silhouette and the moving work lights.
        top=m.bounds[1]
        m.panel(x,9.15,6+lift,12,17,cut(m,10,top+4,22,top+22),.85 if mod else .68)
    if mod:
        b(x,3,26+lift,6,6,2,'frame',front='metal')


def scan_tube(m):
    b,d=m.box,m.drum
    # The sprite collapses to just the scanner rim in tube_on.
    rise=max(0,min(31,36-m.bounds[1]))
    d(0,0,0,15,2,texel(m,15,61,'frame'),16)
    d(0,0,2,15,3,'body',16,.93)
    d(0,0,5,14,1,'frame',16)
    for j in range(12):
        start=len(m.faces)
        b(0,14.95,.5,1.75,.6,1.4,'accent')
        m.rotate_parts(start,0,0,cos(j*tau/12),sin(j*tau/12))
    if rise:
        d(0,0,6,11.5,rise,'frame',16)
        for x in (-8,8):
            b(x,8,6,1.5,2,rise,'body',top='metal')
        if rise>12:
            b(0,11,6+rise*.25,14,1.6,11,'dark',front=cut(m,9,29,23,42))
            d(0,0,6+rise*.7,12,1.2,'metal',16)
    d(0,0,6+rise,12.2,4,'light',16)
    d(0,0,10+rise,10.8,.5,texel(m,15,61,'frame'),16)
    t=m.bounds[1]
    b(0,0,10.5+rise,15,14,.15,'dark',top=cut(m,9,t+5,24,t+15))
    for x in (-6,-3,0,3,6): b(x,0,10.65+rise,.8,13,.45,'frame')


def medical(m,style,state):
    b,d=m.box,m.drum
    if style=='extraction_pod':
        d(2,0,0,13,2,'frame',12)
        d(2,0,2,13,2,'light',12,.85)
        b(2,-6,4,17,7,22,'frame',front='dark')
        b(2,0,4,13,10,4,'body')
        for x in (-7,11):
            b(x,1,3,4,11,22,'body',front='light')
            for h in (7,19): b(x,7,h,4,2,2,'frame')
        d(2,0,24,11,4,'body',12,.77)
        d(2,0,28,8.5,3,'light',12,.48)
        m.panel(2,7.4,5,15,19,cut(m,11,9,26,29),.73)
        b(-12,1,0,5,8,19,'frame',front=cut(m,1,10,5,27),top='light')
        for h in (4,13): b(-9,-1,h,6,2,1.5,'metal')
    else:
        frame=texel(m,15,16,'frame')
        b(4,0,0,22,17,3,frame)
        b(4,-4,3,16,8,25,texel(m,22,6,'body'))
        b(4,2,4,14,11,4,'body')
        for x in (-4,12):
            b(x,-2,3,2,6,25,'metal')
            b(x,3,12,2,9,2,'dark')
        b(4,-1,28,20,13,2,frame,top='metal')
        m.panel(4,8,3,15,25,cut(m,12,3,27,29),.65 if '_open' in state else .88)
        b(-10,4,0,8,7,7,frame)
        b(-10,4,7,10,6,9,'dark',front=cut(m,2,22,11,28))
        for x,z in ((-13,29),(-11,24),(-9,21)):
            b(x,2,16,.75,.75,z-16,'metal')
            b((x-4)/2,2,z-.5,-4-x,.75,.75,'metal')
            b(-6.3,2,z-.75,1.3,1.3,1.3,texel(m,11,1))


def gas_lab(m,style,state):
    b,d=m.box,m.drum
    if style=='crystallizer':
        b(0,0,0,26,22,3,'frame')
        b(0,0,3,25,21,7,'body',front=cut(m,4,53,28,62))
        d(0,0,10,12,2,'metal',16)
        d(0,0,12,10,1,'dark',16)
        for x in (-8,8): b(x,-7,12,1.7,1.7,28,'frame')
        glass(m,0,0,12.5,10.8,27.5,texel(m,6,28),.38)
        m.panel(0,1,13,17,26,cut(m,7,14,24,46),.68)
        d(0,0,40,11,1.8,'light',16,.92)
        d(0,0,41.8,10,1.3,'body',16,.68)
        for x in (-8,8): b(x,11,3,5,1,6,'frame',front=cut(m,6 if x<0 else 22,55,10 if x<0 else 26,60))
    elif style=='tank_compressor':
        b(0,0,0,22,18,2,'frame')
        b(0,-4,2,20,9,17,texel(m,8,16,'dark'))
        b(6,3,2,9,11,17,'body',front=cut(m,18,13,26,28))
        b(-10,3,2,2,11,17,'frame')
        b(0,0,19,22,18,6,'light',front=cut(m,6,4,26,12))
        for x in (-6,-2): d(x,3,2,1.5,3,'frame',8)
        if state.endswith('-closed'):
            b(-4,8,2,10,1.5,17,'frame',front=cut(m,7,14,16,28))
        else:
            m.panel(-4,.7,2,10,16,cut(m,7,14,16,28))
            b(-9,11,2,1.3,6,16,'frame',top='metal')
    else:
        b(0,0,0,23,16,3,'dark')
        b(0,-1,3,16,13,9,'body',front=cut(m,9,21,23,29))
        for x in (-10,10): b(x,0,3,5,12,5,'metal',top='light')
        d(0,0,12,5,2,'frame')
        d(0,0,14,3,9,'metal')
        m.disk(0,-4,25,5.3,8,'light',12)
        m.disk(0,4,25,4.4,1,'frame',12)
        m.panel(0,5.1,21.5,7,7,cut(m,12,2,20,9))
        for x in (-2,2): b(x,2,14,.8,1.4,7,'frame')


def dish(m):
    # Tilt a shallow paraboloid up from the floor on a rotating pedestal.
    m.box(0,0,0,21,20,4,'frame',front=cut(m,6,26,26,31),top='light')
    m.drum(0,0,4,6,2,'metal',12)
    m.drum(0,0,6,2.2,10,'frame',8)
    def point(i,r,offset):
        a=i*tau/16
        x,v,h=r*cos(a),r*sin(a),offset+.03*r*r
        return x,.8*v+.6*h,17-.6*v+.8*h
    for i in range(16):
        for lo,hi,off,mat in ((.6,5,0,'light'),(5,10,0,'light'),(.6,10,-1,'body')):
            m.quad((point(i,lo,off),point(i,hi,off),point(i+1,hi,off),point(i+1,lo,off)),
                   mat,.87+.11*cos(tau*i/16))
        m.quad((point(i,10,0),point(i+1,10,0),point(i+1,10,-1),point(i,10,-1)),'metal')
    for i in range(4):
        m.quad((point(i*4,1,0),point(i*4+4,1,0),point(i*4+4,.55,9),point(i*4,.55,9)),'frame')
    m.box(0,5.4,23.9,2.4,2.4,2.4,'dark',front='accent')


def instruments(m,style,state):
    b,d=m.box,m.drum
    if style=='ectoscope':
        b(0,0,0,11,9,3,'body',front=cut(m,12,14,21,17))
        d(0,0,3,3.3,1.6,'frame',8)
        d(0,0,4.6,2.9,10,'body',10)
        d(0,0,14.6,2.9,1.7,'metal',10,.52)
        m.panel(0,3,5,4,9,cut(m,14,4,19,13))
        for z in (7,10,13): d(0,0,z,3.15,.7,'dark',10)
    elif style=='spectrometer':
        b(0,0,0,27,18,2,'dark')
        b(0,0,2,27,17,8,'body',front=cut(m,3,21,29,30))
        b(0,-1,10,27,14,8,'frame',front=cut(m,3,10,29,21))
        b(0,-1,18,28,15,2,'metal',top=cut(m,4,2,28,8))
        b(-2,6.5,11,8,1,6,'dark',front=cut(m,12,12,20,19))
        for x in (-10,5,9): m.disk(x,6,13,1.3,2,'light',8)
    elif style=='artifact_reader':
        b(0,0,0,20,16,2,'dark')
        b(0,-1,2,18,14,10,'frame',front=cut(m,7,26,25,30))
        b(0,1,12,21,19,2,'body',top='metal')
        b(0,-4,14,18,9,14,'frame',front=cut(m,8,7,24,18))
        b(0,-4,28,18,10,3,texel(m,11,26,'light'))
        m.quad(((-8,1,16),(8,1,16),(8,10,14.2),(-8,10,14.2)),cut(m,7,22,25,27))
        for x in (-9,9): b(x,1,14,1,1,13,'metal')
    else:
        collector=style=='collector'
        frame=texel(m,22,26,'frame')
        b(0,0,0,27,17,2,frame)
        b(0,0,2,27,16,10,'body',front=cut(m,3,21,29,30))
        b(0,0,12,28,18,1.5,'metal')
        b(-7,-3,13.5,13,8,12,texel(m,4,11,'dark'),front=cut(m,4,5,15,13))
        b(-7,4,13.5,13,6,1,frame,top=cut(m,4,14,15,19))
        for x in (4,10): b(x,0,13.5,1.4,2,8,frame)
        d(7,0,13.5,3,6,'metal',8,.44)
        d(7,0,19.5,4.6,2,frame,12)
        if collector and state=='harvester':
            d(7,0,21.5,4,1,'dark',12)
        else:
            d(7,0,21.5,4.7,3.4,'body',12,.85)
            d(7,0,24.9,4,2.2,'light',12,.4)
            m.panel(7,4.85,21.6,6,4,cut(m,20,3,26,9))
        if collector:
            for z in (6,15): b(-13.5,1,z,3,2,1.6,'accent')
            b(-14.6,1,6,1.4,2,10,'accent')


def build(m,style,state):
    if style in ('mod_chamber','bci_chamber'): implanter(m,style,state)
    elif style=='scan_tube': scan_tube(m)
    elif style in ('hypnochair','extraction_pod'): medical(m,style,state)
    elif style in ('crystallizer','tank_compressor','refinery'): gas_lab(m,style,state)
    elif style=='scan_dish': dish(m)
    else: instruments(m,style,state)
