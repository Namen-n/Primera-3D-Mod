# SPDX-License-Identifier: AGPL-3.0-only
"""Render an orthographic contact sheet directly from the exported GLB meshes (optional NumPy)."""
from pathlib import Path
import argparse
import io
import json
import struct
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent/'models'
SAMPLES = [
    ('chair','Стул'), ('chair/wood','Деревянный стул'), ('chair/office','Офисное кресло'),
    ('chair/comfy/shuttle','Кресло шаттла'),
    ('table','Стол'), ('rack','Стеллаж'), ('bed','Кровать'), ('chair/stool/bar','Барный стул'),
    ('closet/secure_closet/security','Шкаф СБ'), ('closet/crate/medical','Медицинский ящик'),
    ('reagent_dispensers/fueltank','Топливный бак'), ('bookcase','Книжный шкаф'),
]


def read_glb(path):
    data = path.read_bytes()
    magic,version,total,n,kind = struct.unpack_from('<4sIII4s',data)
    assert magic==b'glTF' and version==2 and total==len(data) and kind==b'JSON'
    doc = json.loads(data[20:20+n])
    size,typ = struct.unpack_from('<I4s',data,20+n)
    binary = memoryview(data)[28+n:]
    assert typ==b'BIN\0' and len(binary)==size==doc['buffers'][0]['byteLength']
    def view(idx):
        desc = doc['bufferViews'][idx]
        start = desc['byteOffset']
        end = start+desc['byteLength']
        assert start % 4 == 0 and end<=size
        return binary[start:end]
    def array(index):
        acc = doc['accessors'][index]
        return np.frombuffer(view(acc['bufferView']),dtype={5126:'<f4',5123:'<u2'}[acc['componentType']]).reshape(acc['count'],-1)
    mesh = doc['meshes'][0]['primitives'][0]
    xyz, uv, color, normal = [array(mesh['attributes'][k]) for k in ('POSITION','TEXCOORD_0','COLOR_0','NORMAL')]
    ids = array(mesh['indices']).reshape(-1,3)
    assert ids.max()<len(xyz) and np.isfinite(xyz).all() and (uv>=0).all() and (uv<=1).all()
    assert len(xyz)==len(color)==len(normal)==len(uv) and np.allclose(np.linalg.norm(normal,axis=1),1)
    image = Image.open(io.BytesIO(view(doc['images'][0]['bufferView'])))
    return xyz,uv,color,ids,np.array(image.convert('RGBA'))


def render(model, width, height, a=.57, b=.37):
    xyz,uv,color,ids,tex = model
    # A fixed, three-quarter view with a z buffer and nearest-texel sampling.
    co,si = np.cos(a),np.sin(a)
    cp,sp = np.cos(b),np.sin(b)
    rot = np.array([[co,0,-si],[si*sp,-cp,co*sp],[si*cp,sp,co*cp]])
    points = xyz@rot.T
    scale = min(width*.77/np.ptp(points[:,0]),height*.86/np.ptp(points[:,1]))
    points[:,:2] -= (points.min(0)[:2]+points.max(0)[:2])/2
    points[:,:2] *= scale
    points[:,:2] += width/2,height/2
    depth = np.full((height,width),-np.inf)
    y,x = np.mgrid[:height,:width]
    shadow = np.exp(-((x/width-.5)**2*37+(y/height-.82)**2*210))
    rgb = np.clip(np.array([224,232,235])-shadow[:,:,None]*47,0,255).astype('uint8')
    # Transparent panes are drawn after the opaque frame and the hardware.
    for tri in sorted(ids,key=lambda tri: color[tri[0],3]<1):
        p,q,r = points[tri]
        x0,y0 = np.maximum(np.floor(np.minimum(np.minimum(p,q),r)[:2]).astype(int),0)
        x1,y1 = np.minimum(np.ceil(np.maximum(np.maximum(p,q),r)[:2]).astype(int),[width,height])
        if x1<=x0 or y1<=y0: continue
        v,w = q-p,r-p
        det = v[0]*w[1]-v[1]*w[0]
        if abs(det)<1e-7: continue
        yy,xx = np.mgrid[y0:y1,x0:x1]
        dx,dy = xx+.5-p[0],yy+.5-p[1]
        j,k = (dx*w[1]-dy*w[0])/det,(dy*v[0]-dx*v[1])/det
        z = p[2]+j*v[2]+k*w[2]
        mask = (j>=-1e-6)&(k>=-1e-6)&(j+k<=1.000001)&(z>depth[yy,xx])
        if not mask.any(): continue
        st = np.stack([1-j[mask]-k[mask],j[mask],k[mask]],axis=1)@uv[tri]
        sy,sx = tex.shape[:2]
        tx,ty = np.clip(st*[sx,sy],0,[sx-1,sy-1]).astype(int).T
        pixels = tex[ty,tx]
        keep = pixels[:,3]>8
        rows,cols = yy[mask][keep],xx[mask][keep]
        tint = color[tri[0],:3]**(1/2.2)
        alpha = color[tri[0],3]
        rgb[rows,cols] = pixels[keep,:3]*tint*alpha + rgb[rows,cols]*(1-alpha)
        depth[rows,cols] = z[mask][keep]
    return Image.fromarray(rgb)


def font(size,bold=False):
    file = Path('C:/Windows/Fonts')/('segoeuib.ttf' if bold else 'segoeui.ttf')
    return ImageFont.truetype(str(file) if file.exists() else 'DejaVuSans.ttf',size)


def comparison(entries, samples, title, filename, status, prefix='/obj/structure/', root=ROOT):
    width,height = 1264,116+266*((len(samples)+1)//2)
    sheet = Image.new('RGB',(width,height),'#142431')
    draw = ImageDraw.Draw(sheet)
    draw.text((34,16),'PRIMERA   /   3D',font=font(20,True),fill='#77dfcd')
    draw.text((34,46),title,font=font(31,True),fill='white')
    draw.text((width-35,78),'Исходный спрайт   /   Модель GLB',font=font(19),fill='#dfe7ec',anchor='rs')
    for i,(key,caption) in enumerate(samples):
        entry = entries[prefix+key]
        assert entry['status']==status, key
        model = read_glb(root/entry['model'])
        x,y = 34+(i%2)*610,104+(i//2)*266
        draw.rectangle((x,y,x+588,y+208),fill='#e0e8eb')
        sprite = Image.fromarray(model[-1])
        sprite = sprite.crop(sprite.getbbox())
        scale = max(1,min(178//sprite.width,162//sprite.height))
        sprite = sprite.resize((sprite.width*scale,sprite.height*scale),Image.Resampling.NEAREST)
        sheet.paste(sprite,(x+115-sprite.width//2,y+104-sprite.height//2),sprite)
        draw.line((x+228,y+16,x+228,y+192),fill='#b4c5cd',width=2)
        sheet.paste(render(model,710,416).resize((355,208),Image.Resampling.LANCZOS),(x+232,y))
        draw.text((x+1,y+214),caption,font=font(20,True),fill='#f6f8fb')
    sheet.save(ROOT/filename)


def layout_preview(structures, machines):
    def part(key, machine=False):
        if machine: return read_glb(ROOT/'machines'/machines['/obj/machinery/'+key]['model'])
        return read_glb(ROOT/structures['/obj/structure/'+key]['model'])

    def group(parts):
        # Assemble in tile coordinates. Each source texture has its own strip.
        vertices,coords,tints,triangles,textures = [],[],[],[],[]
        first = 0
        for i,((xyz,uv,color,ids,tex),x,z,angle) in enumerate(parts):
            c,s = np.cos(angle),np.sin(angle)
            vertices.append(xyz@np.array([[c,0,-s],[0,1,0],[s,0,c]])+[x,0,z])
            coords.append((uv+[0,i])/[1,len(parts)])
            tints.append(color)
            triangles.append(ids+first)
            textures.append(tex)
            first += len(xyz)
        return tuple(np.concatenate(elements) for elements in (vertices,coords,tints,triangles,textures))

    sheet = Image.new('RGB',(1264,844),'#142431')
    draw = ImageDraw.Draw(sheet)
    draw.text((34,18),'PRIMERA   /   3D',font=font(20,True),fill='#77dfcd')
    draw.text((34,48),'Положение техники и секций перил',font=font(31,True),fill='white')
    row = [part('vending/'+name,True) for name in ('coffee','medical','snack')]
    # The player is east of all three vendors. They turn one quarter-turn together.
    for i,caption in enumerate(('По направлению на карте','Лицом к игроку · поворот на 90°')):
        parts = [(model,0,z,np.pi/2 if i else 0) for z,model in zip((-1,0,1),row)]
        x = 34+i*610
        sheet.paste(render(group(parts),1176,578,1.24,.29).resize((588,289),Image.Resampling.LANCZOS),(x,108))
        draw.text((x,404),caption,font=font(21,True),fill='white')
    rail = part('railing')
    left,right = part('railing/corner/end'),part('railing/corner/end/flip')
    parts = []
    for z in range(4):
        x = -1 if z%2 else 0
        parts.extend([(rail,x,z,0),(rail,x+1,z,0),(left,x,z,0),(right,x+1,z,0)])
    sheet.paste(render(group(parts),2396,628,.18,.57).resize((1198,314),Image.Resampling.LANCZOS),(34,460))
    draw.text((34,784),'Четыре независимые секции с проходами по разным сторонам',font=font(21,True),fill='white')
    sheet.save(ROOT/'layout.png')


def engineering_preview(entries):
    comparison(entries, [
        ('power/emitter','Эмиттер'), ('mech_bay_recharge_port','Зарядный порт меха'),
        ('power/energy_accumulator/tesla_coil','Катушка Теслы'),
        ('power/energy_accumulator/grounding_rod','Заземлитель'),
        ('power/shieldwallgen','Генератор силовой стены'), ('shieldgen','Генератор щита'),
        ('teleport/station','Станция телепорта'), ('flasher/portable','Переносная вспышка'),
        ('power/smes/connector','Порт накопителя SMES'), ('ai_slipper','Распылитель пены'),
    ],'Энергетика и оборудование станции','engineering.png','bound','/obj/machinery/',ROOT/'machines')


def workshop_preview(entries):
    comparison(entries, [
        ('seed_extractor','Экстрактор семян'), ('produceporter','Телепорт урожая'),
        ('vatgrower','Чан для выращивания'), ('vatgrower/small','Малый чан для образцов'),
        ('processor','Кухонный комбайн'), ('processor/slime','Переработчик слаймов'),
        ('gibber','Промышленный измельчитель'), ('plate_press','Пресс для номерных знаков'),
        ('module_duplicator','Дубликатор модулей'), ('rnd/destructive_analyzer','Деструктивный анализатор'),
        ('drone_dispenser','Станция сборки дронов'), ('pipedispenser','Раздатчик труб'),
        ('ore_silo','Хранилище руды'), ('brm','Матрица приёма валунов'),
        ('mineral/processing_unit','Плавильная печь'), ('sheetifier','Листовой станок'),
    ],'Ботаника, переработка и производство','workshop.png','bound','/obj/machinery/',ROOT/'machines')


def research_preview(entries):
    comparison(entries, [
        ('bci_implanter','Установщик нейроинтерфейсов'), ('mod_installer','Установщик MOD'),
        ('destructive_scanner','Деструктивный сканер'), ('fat_sucker','Камера липосакции'),
        ('hypnochair','Гипнокресло'), ('atmospherics/components/binary/crystallizer','Кристаллизатор'),
        ('atmospherics/components/binary/tank_compressor','Компрессор баллонов'),
        ('research/anomaly_refinery','Очиститель аномалий'),
        ('ecto_sniffer','Детектор эктоплазмы'), ('doppler_array','Доплеровский радар'),
        ('artifact_analyser','Анализатор артефактов'), ('xenoarch_spectrometer','Спектрометр'),
        ('artifact_harvester','Сборщик экзотических частиц'), ('exoscanner','Сканирующая антенна'),
    ],'Исследования и медицинские установки','research.png','bound','/obj/machinery/',ROOT/'machines')


def service_preview(entries):
    comparison(entries, [
        ('computer/order_console/mining','Автомат шахтёрского снаряжения'),
        ('mineral/processing_unit_console','Консоль переработки руды'),
        ('bouldertech/refinery/smelter','Плавильня валунов'), ('flatpacker','Упаковочный станок'),
        ('computer/order_console/bitrunning','Автомат битраннеров'), ('byteforge','Байт-кузня'),
        ('computer/trade_hub','Торговый терминал'), ('materials_market','Биржа материалов'),
        ('suit_storage_unit/industrial/loader','Шкаф снаряжения грузчика'),
        ('normandy_suit_storage','Шкаф брони «Нормандия»'),
        ('central_telephone_exchange','Телефонная станция'), ('greenscreen_camera','Студийная камера'),
        ('power/thermoelectric_generator','Термоэлектрогенератор'),
        ('chem_dispenser/abductor','Инопланетный дозатор'),
        ('concert_player','Концертный проигрыватель'), ('jukebox/disco','Диско-шар'),
    ],'Снабжение, торговля и сервис','service.png','bound','/obj/machinery/',ROOT/'machines')


def machinery():
    root = ROOT/'machines'
    index = json.loads((root/'index.json').read_text(encoding='utf-8'))
    entries = index['machinery']
    filenames = {r['model'] for r in entries.values() if r['model']}
    assert len(filenames) == index['summary']['models']
    for filename in sorted(filenames):
        read_glb(root/filename)
    print('Verified machinery GLB files:',len(filenames))
    engineering_preview(entries)
    workshop_preview(entries)
    research_preview(entries)
    service_preview(entries)
    comparison(entries, [
        ('atmospherics/miner','Газодобытчик'), ('electrolyzer','Электролизёр'),
        ('portable_atmospherics/pump','Переносной насос'), ('portable_atmospherics/pipe_scrubber','Трубный скруббер'),
        ('portable_atmospherics/scrubber','Мобильный скруббер'), ('portable_atmospherics/scrubber/huge','Промышленный скруббер'),
        ('plumbing/fermenter','Ферментер'), ('plumbing/bottler','Машина розлива'),
        ('plumbing/synthesizer/soda','Синтезатор газировки'), ('plumbing/reaction_chamber','Реакционная камера'),
        ('plumbing/tank','Бак для реагентов'), ('plumbing/pill_press','Пресс для таблеток'),
    ],'Атмосфера и химическое оборудование','process.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('chem_mass_spec','Масс-спектрометр'), ('computer/pandemic','Анализатор'),
        ('experimental_cloner','Капсула клонирования'), ('dna_infuser','Инфузор ДНК'),
        ('limbgrower','Выращиватель конечностей'), ('medipen_refiller','Заправщик медипенов'),
        ('netpod','Сетевая капсула'), ('quantum_server','Квантовый сервер'),
    ],'Медицина и лаборатория','laboratory.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('gateway','Врата'), ('dna_vault','Хранилище ДНК'),
        ('atmospherics/components/binary/overmap_fusion_core','Термоядерное ядро'),
        ('mineral/unloading_machine','Разгрузочная машина'),
        ('mineral/ore_redemption','Переработка руды'), ('bouldertech/refinery','Укладчик'),
        ('ctf/spawner/red','Красный маяк'), ('doomsday_device','Терминал самоуничтожения'),
        ('power/floodlight','Прожектор'), ('smoke_machine','Дымовая машина'),
    ],'Инженерия и крупные установки','facilities.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('food_cart','Тележка с едой'), ('icecream_vat','Тележка с мороженым'),
        ('stove','Плита'), ('oven/range','Плита с духовкой'),
        ('nutrient_paste/processor','Переработчик пищевой пасты'),
        ('nutrient_paste/dispenser','Раздатчик пищевой пасты'),
        ('teapot','Чайная станция'), ('biogenerator','Биогенератор'),
        ('space_heater','Обогреватель'), ('photobooth','Фотокабина'),
    ],'Кухня и бытовая техника','hospitality.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('computer/security/wooden_tv','Телевизор'), ('computer/libraryconsole','Библиотечный терминал'),
        ('libraryscanner','Сканер книг'), ('papershredder','Шредер'),
        ('medical_kiosk','Медицинский киоск'), ('pdapainter','Покрасочная станция КПК'),
        ('telecomms/receiver','Приёмник'), ('blackbox_recorder','Бортовой самописец'),
        ('telecomms/relay','Ретранслятор'), ('ai_law_rack/base/core','Стойка законов ИИ'),
    ],'Связь, вычислительная техника и сервис','communications.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('computer/records/medical/laptop','Ноутбук'), ('expedition_sample_analyzer','Микроскоп'),
        ('fax','Факс'), ('bookbinder','Переплётчик'),
        ('grill','Гриль'), ('cell_charger','Зарядное устройство'),
        ('power/weather_tower','Метеовышка'), ('restaurant_portal','Портал ресторана'),
        ('atmospherics/components/unary/ship_engine_heater','Нагреватель двигателя'),
        ('nebula_shielding/radiation','Радиационная защита'),
    ],'Приборы и оборудование','instruments.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('door/airlock/command','Командный шлюз'), ('door/airlock/multi_tile','Двойной шлюз'),
        ('door/airlock/glass','Стеклянный шлюз'), ('door/window','Раздвижная дверь'),
        ('door/firedoor','Открытая пожарная дверь'), ('door/poddoor','Защитная дверь'),
    ],'Двери и шлюзы','doors.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('atmospherics/components/binary/pump','Газовый насос'),
        ('atmospherics/components/unary/vent_pump','Вентиляция'),
        ('portable_atmospherics/canister/oxygen','Баллон с кислородом'), ('iv_drip','Капельница'),
        ('light','Светильник'), ('camera','Камера наблюдения'),
        ('coffeemaker','Кофеварка'), ('reagentgrinder','Измельчитель'),
        ('scanner_gate','Рамка сканера'), ('computer/slot_machine','Игровой автомат'),
    ],'Системы и приборы станции','systems.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('computer/crew','Монитор экипажа'), ('computer/arcade','Игровой автомат'),
        ('vending/snack','Автомат с закусками'), ('vending/medical','Медицинский автомат'),
        ('autolathe','Автолат'), ('rnd/production/protolathe','Протолат'),
        ('chem_dispenser','Химический раздатчик'), ('power/smes','Накопитель SMES'),
        ('suit_storage_unit','Хранилище скафандров'), ('recharge_station','Зарядная станция'),
    ],'Техника станции','machinery.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('cryo_cell','Криокамера'), ('dna_scannernew','Сканер ДНК'),
        ('microwave','Микроволновая печь'), ('smartfridge','Умный холодильник'),
        ('hydroponics','Гидропоника'), ('photocopier','Копировальный аппарат'),
        ('mecha_part_fabricator','Фабрикатор мехов'), ('power/rtg','Радиоизотопный генератор'),
    ],'Оборудование отделов','equipment.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('power/apc','Контроллер питания'), ('airalarm','Контроль атмосферы'),
        ('firealarm','Пожарная сигнализация'), ('light_switch','Выключатель'),
        ('wall_healer','Медицинская панель'), ('vending/wallmed','Настенный медавтомат'),
        ('status_display','Статус станции'), ('vitals_reader','Монитор пациента'),
    ],'Настенные приборы','panels.png','bound','/obj/machinery/',root)
    comparison(entries, [
        ('power/port_gen','Переносной генератор'), ('rnd/experimentor','Экспериментатор'),
        ('oven','Духовка'), ('deepfryer','Фритюрница'),
        ('jukebox','Музыкальный автомат'), ('washing_machine','Стиральная машина'),
    ],'Мастерская и бытовая техника','appliances.png','bound','/obj/machinery/',root)
    return entries


def flag_preview(entries):
    comparison(entries, [
        ('structure/sign/flag/nanotrasen','Флаг Нанотрейзен'), ('structure/sign/flag/syndicate','Флаг Синдиката'),
        ('structure/sign/flag/terragov','Флаг Транс-Солнечной Федерации'),
        ('structure/sign/flag/trade_hub/free_sectors','Флаг Свободных Секторов'),
        ('item/banner/command','Знамя командования'), ('item/banner/engineering','Знамя инженеров'),
        ('item/banner/security','Знамя службы безопасности'), ('item/banner/science','Знамя научного отдела'),
        ('item/banner/trade_hub/tsf','Штандарт ТСФ'), ('item/ctf_flag/red','Красное знамя'),
        ('item/sign/flag/nanotrasen','Сложенный флаг Нанотрейзен'),
        ('item/sign/flag/trade_hub/tsf','Сложенный флаг ТСФ'),
    ],'Флаги, знамёна и штандарты','flags.png','bound','/obj/')


def flora_preview(entries):
    comparison(entries, [
        ('flora/bush/flowers_yw','Белые и жёлтые цветы'), ('flora/bush/flowers_br','Голубые и красные цветы'),
        ('flora/bush/flowers_pp','Розовые и фиолетовые цветы'), ('flora/bush/lavendergrass','Лаванда'),
        ('flora/bush/ferny','Папоротник'), ('flora/bush/fullgrass','Высокая трава'),
        ('flora/ash/vahrezjia','Цветочные стручки'),
        ('flora/ash/plasma_flower','Плазменный цветок'),
        ('flora/ash/fireblossom','Огненный цветок'), ('flora/ash/fonarstolbe','Фонарный плод'),
        ('flora/ash/cacti','Кактусы'), ('flora/ash/seraka','Грибы с Лаваленда'),
    ],'Клумбы и дикая флора','flora.png','bound')


def potted_preview(items):
    comparison(items, [
        ('organic/plant1','Комнатная пальма'), ('organic/plant8','Плодовое дерево'),
        ('organic/plant9','Светящееся растение'), ('organic/plant10','Цветущая вишня'),
        ('organic/plant13','Солнечный цветок'), ('organic/plant14','Красная лилия'),
        ('organic/plant16','Кувшинчики'), ('organic/plant19','Синие бутоны'),
        ('organic/plant21','Бонсай'), ('synthetic/plant28','Искусственная пальма'),
        ('random/dead','Засохшее растение'), ('fern','Папоротник'),
    ],'Растения в горшках','potted.png','bound','/obj/item/kirbyplants/')


def archives(structures,items,machines):
    """Pack only models referenced by the current library, excluding obsolete GLBs."""
    from flora_meshes import potted_items
    from flag_meshes import flag_items
    sources=potted_items() | flag_items()
    if sources.keys()!=items.keys():
        raise ValueError('Rebuild the item index with compile_structures.py first')
    bundles=[
        ('structures',ROOT,structures | items,'primera.json',
         'preview comparison full_tiles stairs-tables layout potted flora flags'),
        ('machinery',ROOT/'machines',machines,'machinery.json',
         'machinery equipment panels appliances doors systems layout instruments facilities '
         'process laboratory hospitality communications engineering workshop research service'),
    ]
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        for name,folder,entries,snapshot,previews in bundles:
            target=Path(tmp)/f'Primera-{name}.zip'
            with ZipFile(target,'w',compression=ZIP_DEFLATED) as archive:
                for filename in sorted({r['model'] for r in entries.values() if r['model']}):
                    archive.write(folder/filename,filename)
                archive.write(folder/'index.json','index.json')
                archive.write(ROOT/snapshot,snapshot)
                if name=='structures':
                    archive.writestr('items.json',json.dumps(sources,indent=2)+'\n')
                for key in previews.split():
                    archive.write(ROOT/(key+'.png'),key+'.png')
                for file in ('THIRD_PARTY.md','LICENSE'):
                    archive.write(ROOT.parent/file,file)
            with ZipFile(target) as archive:
                bad=archive.testzip()
                if bad: raise ValueError(f'Corrupt entry: {bad}')
        for file in Path(tmp).glob('*.zip'):
            file.replace(ROOT/file.name)
            print('Verified library archive:',file.name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives',action='store_true',help='Refresh the two local GLB packages')
    args=parser.parse_args()
    machines = machinery()
    index = json.loads((ROOT/'index.json').read_text(encoding='utf-8'))
    entries = index['structures']
    potted_preview(index['items'])
    flora_preview(entries)
    flag_preview(entries | index['items'])
    filenames = {r['model'] for r in (entries | index['items']).values() if r['model']}
    assert len(filenames) == index['summary']['models']
    for filename in sorted(filenames):
        read_glb(ROOT/filename)
    print('Verified mesh data, indices, normals, UV and PNG:',len(filenames))
    layout_preview(entries,machines)
    sheet = Image.new('RGB',(1280,950),'#142431')
    draw = ImageDraw.Draw(sheet)
    draw.text((35,20),'PRIMERA   /   3D',font=font(22,True),fill='#77dfcd')
    draw.text((35,50),'Структуры станции',font=font(38,True),fill='white')
    draw.text((1244,84),'12 моделей из библиотеки GLB',font=font(20),fill='#dfe7ec',anchor='rs')
    for i,(key,title) in enumerate(SAMPLES):
        entry = entries['/obj/structure/'+key]
        assert entry['status']=='bound'
        model = read_glb(ROOT/entry['model'])
        x,y = 36+306*(i%4),122+269*(i//4)
        sheet.paste(render(model,580,414).resize((290,207),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+2,y+215),title,font=font(20,True),fill='#f6f8fb')
    sheet.save(ROOT/'preview.png')
    comparison(entries, [
        ('table/wood','Деревянный стол'), ('table/glass','Стеклянный стол'),
        ('ladder','Вертикальная лестница'), ('stairs','Лестничный марш'),
        ('railing','Секция перил'), ('railing/corner/end','Торцевая стойка перил'),
    ],'Столы, лестницы и перила','stairs-tables.png','bound')
    comparison(entries, [
        ('reagent_dispensers/fueltank','Топливный бак'),
        ('reagent_dispensers/fueltank/large','Большой топливный бак'),
        ('closet/crate/medical','Медицинский ящик'),
        ('closet/crate/preopen','Открытый ящик'),
        ('closet/secure_closet/security','Шкаф службы безопасности'),
        ('closet','Обычный шкаф'),
        ('reagent_dispensers/watertank','Бак для воды'),
        ('closet/crate/secure','Ящик с замком'),
    ],'Баки, ящики и шкафы','comparison.png','bound')
    comparison(entries, [
        ('falsewall','Фальшстена'), ('window/fulltile','Окно на целый тайл'),
        ('shipping_container/blue','Грузовой контейнер'), ('foamedmetal','Металлическая пена'),
    ],'Пробные модели · отключены в игре','full_tiles.png','legacy')
    if args.archives:
        archives(entries,index['items'],machines)


if __name__ == '__main__':
    main()
