# SPDX-License-Identifier: AGPL-3.0-only
"""Bind machine bodies to native sprite frames without matching their loose overlays."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from PIL import Image

from asset_utils import fingerprint, alpha_fingerprint
from machinery_meshes import machine_mesh, FLOOR_MACHINE, COUNTER_MACHINE, WALL_STYLES
from structure_glb import glb
import facility_meshes as facility
from door_meshes import DOORS, door_mesh, door_style, phases
from station_devices import (equipment, runtime_states, device_mesh, PLANS, MOUNTS, MOUNT_ONLY,
                             FLOOR_DEVICE, MOUNTED, COLOURED, GAS, SPECIAL)

# Standalone machines with a sprite-specific contoured profile.
PROFILES = set("""
ai_law_rack announcement_system artifact_analyser artifact_harvester bci_implanter
big_manipulator biogenerator blackbox_recorder bookbinder bouldertech brm
central_telephone_exchange chem_mass_spec concert_player deepfryer dna_infuser
doppler_array drone_dispenser electrolyzer experimental_cloner fax flatpacker
food_cart gibber griddle grill icecream_vat jukebox libraryscanner limbgrower
mailsorter materials_market medical_kiosk medipen_refiller mineral mod_installer
module_duplicator monkey_recycler ninja_blood_scanner ninja_clonepod ntnet_relay
ore_silo oven overmap_bluespace_drive overmap_droid_relay papershredder pdapainter
pipedispenser processor produceporter quantum_server relay_fabricator relay_resource_storage
rnd seed_extractor sheetifier smesbank smoke_machine space_heater stove telecomms
trade_hub_core vatgrower washing_machine xenoarch_spectrometer
""".split())
TABLES = {'recharger','microwave','chem_heater','papershredder','bookbinder','processor',
          'coffeemaker','reagentgrinder','teapot','cell_charger','ticket_machine'}
BODIES = {
    'autolathe':'autolathe','protolathe':'protolathe','circuit_imprinter':'imprinter',
    'dispenser':'dispenser','minidispenser':'dispenser','soda_dispenser':'drinks',
    'booze_dispenser':'drinks','chemmaster':'chemmaster','mixer0b':'mixer',
    'mw_complete':'microwave','recharger':'charger','smartfridge-icon':'fridge',
    'fab-idle':'fabricator','photocopier':'photocopier','comm_server':'server',
    'RD-server-on':'server','borgcharger0':'dock','rtg':'rtg','smes':'smes',
    'hydrotray':'tray','scanner':'scanner','pod-off':'cryo',
    'hydrotray3':'planter','hydrotray3-alt':'planter','engi_mw_complete':'double_oven',
    'oven_off':'oven','fryer_off':'fryer','wm_1_0':'washer','jukebox':'jukebox',
}
EXTRA = {
    'console':('console-off',),
    'autolathe':('autolathe_n','autolathe_t'),
    'protolathe':('protolathe_n','protolathe_t'),
    'circuit_imprinter':('circuit_imprinter_t','circuit_imprinter_ani'),
    'smartfridge-icon':('smartfridge','smartfridge-broken'),
    'mw_complete':('mw','mw1','mwo','mw-o','mwb','mwbloody','mwbloody0','mwbloody1','mwbloodyo'),
    'scanner':('scanner_open','scanner_occupied','scanner_unpowered','scanner_open_unpowered'),
    'pod-off':('pod-on','pod-open'),
    'cryopod-open':('cryopod',),'cryopod-open-s':('cryopod-s',),'prisonpod':('prisonpod-open',),
    'mixer0b':('mixer1b','mixer0','mixer1','mixer0_nopower','mixer1_nopower'),
    'smes':('smes-o',),'borgcharger0':('borgcharger1','borgcharger2','borgcharger-u0','borgcharger-u1'),
    'RD-server-on':('RD-server-off',),'comm_server':('comm_server_off',),
    'jukebox':('jukebox-active','jukebox-broken'),
    'wm_1_0':('wm_0_0','wm_1_1','wm_0_1','wm_running_0','wm_running_1','wm_1_blood','wm_0_blood'),
    'sheater-off':('sheater-on','sheater-heat','sheater-cool'),
    'oven_off':('oven_on',),'fryer_off':('fryer_on','fryer_open'),
    'h_lathe':('h_lathe_load','h_lathe_leave','h_lathe_wloop','h_lathe_t'),
    'light-nopower':('light-on','light-off'),
    'fire0':('firex',),'wallmed':('wallmed-off','wallmed-broken','wallmed-deny'),
}


# Only independent bodies with a usable front. A profile can be a turret,
# a plumbing attachment or part of a machine spanning several tiles.
FRONT_PROFILES = (PROFILES - {'big_manipulator','bouldertech','doppler_array','electrolyzer',
                              'mailsorter','mineral','ore_silo','overmap_bluespace_drive'}) | {
    'cell_charger','normandy_suit_storage','suit_storage_unit','teapot',
    'destructive_scanner','plate_press','photobooth','tanya_fabricator','byteforge',
    'chem_master','chem_recipe_debug','expedition_sample_analyzer'}


def can_turn(family,style,kind,width):
    if style=='console': return False
    if style in facility.FIXED: return False
    if width!=32 or kind not in (FLOOR_MACHINE,COUNTER_MACHINE): return False
    if family in ('atmospherics','portable_atmospherics','plumbing','door'): return False
    if style=='profile': return family in FRONT_PROFILES
    return style not in ('disposals','iv_stand','tray','planter','cryo','dock','generator','rtg',
                         'scan_gate','field_gen','crystal','shower','sleeper','stasis','crossing','roulette',
                         'radar','portal','heater','compact_core','shield_generator')


def recipe(path, row):
    icon,state,base,dense,_,opaque,*layers = row
    family = path.removeprefix('/obj/machinery/').split('/')[0]
    if family=='door' and icon: return door_style(icon,state)
    if not icon or opaque or not state:
        return None
    facility_style = facility.SHEETS.get(Path(icon).stem,{}).get(state)
    if facility_style: return facility_style
    extra = equipment(path,icon,state)
    if extra: return extra
    if family=='power' and state=='apc0': return 'apc'
    if family=='firealarm' and state=='fire0': return 'firealarm'
    if family=='airalarm' and state=='alarmp': return 'airalarm'
    if family=='light_switch' and state=='light-nopower': return 'switch'
    if family=='vending' and state=='wallmed': return 'wallmed'
    if family=='wall_healer' and state=='wall_healer': return 'wall_healer'
    if family in ('status_display','vitals_reader') and state=='frame': return 'monitor'
    if family=='rnd' and state=='h_lathe': return 'experimentor'
    if family=='computer':
        if state in ('computer','arcade') and icon=='icons/obj/machines/computer.dmi':
            return 'console' if state=='computer' else 'arcade'
        if state=='oldcomp': return 'profile'
        return None
    if family=='modular_computer' and state=='console': return 'console'
    if family=='vending' and state!='wallmed' and dense: return 'vendor'
    if family=='smartfridge' and state=='donkvendor': return 'vendor'
    if family=='suit_storage_unit': return 'suit' if state=='classic' else 'profile'
    if family=='cryopod' and state.startswith(('cryopod','prisonpod')): return 'cryopod'
    if family in ('dna_scannernew','experimental_cloner_scanner') and state=='scanner': return 'scanner'
    if family in ('power','chem_dispenser','chem_heater','chem_master','cryo_cell','smartfridge',
                  'mecha_part_fabricator','component_printer','debug_component_printer','recharger',
                  'microwave','recharge_station','autolathe','rnd','telecomms','photocopier','hydroponics',
                  'oven','deepfryer','washing_machine','jukebox'):
        if state in BODIES: return BODIES[state]
    if family=='power' and state.startswith('portgen'): return 'generator'
    if family=='power' and state.startswith(('grounding_rod','coil0','shield_wall_gen')):
        return 'profile'
    if dense and family in PROFILES:
        return 'profile'
    return None


def variants(state,style,layers,states):
    if style in DOORS: return phases(style,state,states)
    names = [state,*EXTRA.get(state,()),*runtime_states(style,state,states)]
    if style in facility.STYLES:
        names.extend(facility.phases(style,state))
    if style=='vendor':
        names += [state+'-off',state+'-broken',*layers]
    elif style in ('dispenser','drinks'):
        names += [state+'_nopower',state+'_working']
    elif state=='engi_mw_complete':
        names += ['engi_'+s for s in EXTRA['mw_complete']]
    elif state.startswith('portgen'):
        names += [s for s in states if re.fullmatch('portgen[0-3]_[01]',s)]
    return [s for s in dict.fromkeys(names) if s and s in states]


def compile_machinery(root,output,export,blocked,read_sheet,write_if_changed,records_out=None):
    catalog = json.loads(Path(__file__).with_name('models').joinpath('machinery.json').read_text(encoding='utf-8'))
    shared = set(catalog['shared'])
    sheets = defaultdict(list)
    records, exported = {},set()
    for path,row in catalog['machinery'].items():
        style = recipe(path,row)
        records[path] = {'shape':style,'status':'no_frame' if style else 'legacy','model':None}
        if style:
            sheets[row[0]].append((path,row,style))
    matches, conflicts, touched = {}, set(), defaultdict(set)
    # Smart pipes replace their map-editor art with a connection bitmask.
    # None of these masks represents an extra DM type.
    pipe_icon = 'icons/obj/pipes_n_cables/!pipes_bitmask.dmi'
    sheet,states = read_sheet(root/pipe_icon)
    for name,frames in states.items():
        if not re.fullmatch(r'\d+_[1-5]',name): continue
        for _,rect in frames:
            tile = sheet.crop(rect)
            if not tile.getbbox(): continue
            key = (fingerprint(tile),*tile.size)
            if key in blocked or key in matches: continue
            mesh,flags = device_mesh(tile,'pipe',name)
            matches[key]=(b''.join(mesh.faces),0,FLOOR_DEVICE,flags,'pipe',False)
    for icon,entries in sorted(sheets.items()):
        sheet, states = read_sheet(root/icon)
        cache = {}
        def frame(rect):
            if rect not in cache:
                image = sheet.crop(rect)
                cache[rect] = image,(fingerprint(image),*image.size)
            return cache[rect]
        for path,(_,base,_,_,_,_,*layers),style in entries:
            family = path.split('/')[3]
            kind = COUNTER_MACHINE if family in TABLES or style in facility.TABLETOP else FLOOR_MACHINE
            if style in WALL_STYLES: kind = 14
            if style in DOORS: kind = 1
            if style in PLANS or style in facility.FLOOR: kind = FLOOR_DEVICE
            if style in GAS: kind = COLOURED
            if style in MOUNTS: kind = 14
            if style=='luminaire': kind = 16
            if style=='surveillance': kind = 12
            if base in MOUNT_ONLY and style in MOUNTS: kind = MOUNTED
            # Other users here are stationary replicas, or wall frames
            # guarded by a real mounting offset in volume.cpp.
            equivalent = kind==MOUNTED or style in ('warp_beacon','unloader','surveillance','sensor','slots','sleeper',
                                                    'scope','laptop','turret_base') or (
                icon=='icons/obj/machines/computer.dmi' and base=='television'
            ) or (
                icon.endswith('/telecomms.dmi') and base in ('processor','broadcast receiver','broadcaster')
            ) or (icon.endswith('/sleeper.dmi') and style=='cryopod')
            if not equivalent and f'{icon}#{base}' in shared:
                records[path]['status']='shared'
                continue
            for state in variants(base,style,layers,states):
                if not equivalent and f'{icon}#{state}' in shared: continue
                for i,(direction,rect) in enumerate(states[state]):
                    image,key = frame(rect)
                    if style in facility.LARGE:
                        if image.size!=(96,96): continue
                    elif image.width not in (32,48,64) or image.height>64:
                        continue
                    if image.getchannel('A').getextrema()[1]<=8: continue
                    if style in DOORS and image.height not in (32,64): continue
                    if image.width==64 and style not in DOORS and style not in (
                            'experimentor','wall_screen','profile','map_table','shield_generator','normandy'): continue
                    l,t,r,b = image.getbbox()
                    if style=='vendor' and (r-l<18 or b-t<24): continue
                    if style=='profile' and (r-l<7 or b-t<9): continue
                    if state==base: touched[path].add(key)
                    # The native directional texture table remaps all layers
                    # of a console to their S view before compositing them.
                    filling = None
                    if style in DOORS:
                        face_index = i
                        if direction and (image.size==(64,64) or Path(icon).stem.startswith('shutters')):
                            face_index = i-direction+1
                            image = frame(states[state][face_index][1])[0]
                        if direction and style not in ('windoor','edge_firelock'):
                            direction = 2 if direction in (3,4) else 1
                        fills = states.get('fill_'+state,())
                        if face_index < len(fills):
                            filling = frame(fills[face_index][1])[0]
                    elif style in PLANS:
                        direction = 0
                    elif direction and (style in ('console','arcade') or icon.endswith('/computer.dmi')):
                        image = frame(states[state][i-direction+1][1])[0]
                    elif direction and (style in WALL_STYLES or style=='luminaire'):
                        # Matches the upright north-facing wall front used in
                        # compile_geometry.py regardless of mounting edge.
                        image = frame(states[state][i-direction+2][1])[0]
                    if key in blocked:
                        conflicts.add(key)
                        continue
                    def build():
                        if style in facility.STYLES: return facility.facility_mesh(image,style,state,direction)
                        if style in DOORS: return door_mesh(image,style,state,filling)
                        if style in PLANS or style in MOUNTS or style in GAS or style in SPECIAL:
                            return device_mesh(image,style,state)
                        return machine_mesh(image,style,state,direction)
                    turnable = can_turn(family,style,kind,image.width)
                    if key in matches:
                        payload,old_direction,old_kind,flags,old_style,old_turnable = matches[key]
                        if (kind,style)!=(old_kind,old_style): conflicts.add(key)
                        matches[key]=(payload,direction if old_direction==direction else 0,
                                      kind,flags,style,turnable and old_turnable)
                    else:
                        mesh,flags = build()
                        matches[key]=(b''.join(mesh.faces),direction,kind,flags,style,turnable)
                    if style in GAS:
                        # GAGS recolours the body at runtime. Match only these
                        # distinct non-rectangular silhouettes, never a full tile.
                        mask = (alpha_fingerprint(image),*image.size)
                        if mask not in blocked and image.getbbox()!=(0,0,*image.size):
                            matches.setdefault(mask,matches[key])
                    if state!=base or records[path]['model']: continue
                    # Preview the default overlays. Runtime UVs always read
                    # the live composite, including changed screen contents.
                    display = image
                    if filling is not None and not ('/glass' in path):
                        display = Image.alpha_composite(image,filling)
                    if family=='computer':
                        for layer in layers:
                            if layer and layer in states:
                                display = Image.alpha_composite(display,frame(states[layer][0][1])[0])
                    slug = re.sub('[^a-zA-Z0-9_-]+','_',state)[:40]
                    filename = f'glb/{style}/{slug}_{fingerprint(display):016x}.glb'
                    if export and filename not in exported:
                        mesh,_ = build()
                        mesh.image = display
                        write_if_changed(output/'models/machines'/filename,glb(mesh,path))
                    exported.add(filename)
                    records[path]['model']=filename
    for key in conflicts:
        matches.pop(key,None)
    for path,keys in touched.items():
        valid = keys-conflicts
        records[path]['status']='bound' if valid==keys else 'partial' if valid else 'shared'
    if not matches: raise ValueError('No usable machinery frames')
    if records_out is not None:
        records_out.update(records)
    report = {'types':len(records),'models':len(exported),'frames':len(matches),
              'shapes':len({v[4] for v in matches.values()}),
              'status':dict(Counter(row['status'] for row in records.values()))}
    if export:
        write_if_changed(output/'models/machines/index.json',
                         (json.dumps({'summary':report,'machinery':records},indent=2)+'\n').encode('utf-8'))
    print('Machinery library:',report)
    return matches
