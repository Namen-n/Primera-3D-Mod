# SPDX-License-Identifier: AGPL-3.0-only
"""Small, tile-scale meshes. Local +Y is south, +Z is up, one tile is 32 units."""
from collections import Counter
from math import cos, sin, tau
import struct
from structure_parts import furniture

WALL, OPEN, GLAZING, TALL = 1, 2, 4, 8
# x/y/z at four corners (1/64 of a world pixel), UV rectangle, light, opacity.
FACE = struct.Struct('<12h4HBB')
HINT = struct.Struct('<QIHHHBBBBH')


class Mesh:
    def __init__(self, image):
        self.image = image
        self.faces = []
        self.w, self.h = image.size
        self.bounds = image.getbbox()
        # Select actual opaque texels, so material colours also follow BYOND
        # tint, overlays and the lighting of the live sprite.
        pixels = image.load()
        points = [(x, y) for y in range(self.h) for x in range(self.w) if pixels[x, y][3] > 8]
        if not points:
            raise ValueError('Invisible texture')
        threshold = min(230, max(pixels[p][3] for p in points))
        points = [p for p in points if pixels[p][3] >= threshold]
        points.sort(key=lambda p: sum(a*b for a, b in zip(pixels[p], (3, 6, 1))))
        palette = {}
        for role, quantile in [('dark', .18), ('frame', .4), ('body', .61), ('light', .86), ('edge', .96)]:
            palette[role] = points[int((len(points) - 1) * quantile)]
        counts = Counter(pixels[p] for p in points)
        def saturation(p):
            rgb = pixels[p][:3]
            return (max(rgb) - min(rgb)) * min(1, counts[pixels[p]] / 5)
        accent = max(points, key=saturation)
        palette['accent'] = accent if saturation(accent) >= 22 else palette['body']
        neutral = [p for p in points if max(pixels[p][:3])-min(pixels[p][:3]) < 30]
        palette['metal'] = neutral[int(len(neutral)*.82)] if neutral else palette['light']
        self.palette = {k: self.sample(*p) for k, p in palette.items()}
        l, t, r, b = self.bounds
        self.palette['art'] = (l / self.w, t / self.h, r / self.w, b / self.h)
        self.palette['full'] = (0, 0, 1, 1)

    def sample(self, x, y):
        return ((x + .5) / self.w, (y + .5) / self.h) * 2

    def rotate_parts(self, start, x, y, co, si):
        for i in range(start,len(self.faces)):
            part = list(FACE.unpack(self.faces[i]))
            for j in range(0,12,3):
                dx,dy = part[j:j+2]
                part[j] = round(64*x+dx*co-dy*si)
                part[j+1] = round(64*y+dx*si+dy*co)
            self.faces[i] = FACE.pack(*part)

    def region(self, rect, fallback):
        # The 2D artwork frequently contains both the top and front face.
        # Keep the front lip out of the tabletop and the pillow off the blanket.
        x,y,u,v = rect
        if x >= u or y >= v or self.image.crop(rect).getchannel('A').getextrema()[0] <= 8:
            return fallback
        return (x/self.w,y/self.h,u/self.w,v/self.h)

    def quad(self, points, mat, shade=1, alpha=1):
        uv = self.palette[mat] if isinstance(mat, str) else mat
        record = FACE.pack(*(round(c * 64) for pt in points for c in pt),
                           *(round(c * 65535) for c in uv), round(255 * shade), round(255 * alpha))
        self.faces.append(record)

    def panel(self, x, y, z, width, height, mat='art', alpha=1):
        a, b = x - width / 2, x + width / 2
        self.quad(((a,y,z+height), (b,y,z+height), (b,y,z), (a,y,z)), mat, 1, alpha)

    def box(self, x, y, z, width, depth, height, mat='body', front=None, top=None, alpha=1):
        a, b, c, d, e = x - width/2, x + width/2, y - depth/2, y + depth/2, z + height
        ring = [(a,d), (b,d), (b,c), (a,c)]
        for i, shade in enumerate((.94, .76, .71, .83)):
            u, v = ring[i], ring[(i+1) % 4]
            self.quad(((*u,e), (*v,e), (*v,z), (*u,z)), front if front and i == 0 else mat,
                      1 if front and i == 0 else shade, alpha)
        self.quad(((a,c,e), (b,c,e), (b,d,e), (a,d,e)), top or mat, 1, alpha)
        self.quad(((a,d,z), (b,d,z), (b,c,z), (a,c,z)), mat, .55, alpha)

    def drum(self, x, y, z, r, h, mat='body', sides=10, taper=1):
        # Truncated cylinder with polygon caps. Generate caps as a fan of quads.
        assert sides % 2 == 0
        ring = [(sin(i*tau/sides), cos(i*tau/sides)) for i in range(sides)]
        low = [(x+r*u,y+r*v,z) for u,v in ring]
        high = [(x+r*u*taper,y+r*v*taper,z+h) for u,v in ring]
        for i, (u, v) in enumerate(ring):
            j = (i + 1) % sides
            self.quad((high[i], high[j], low[j], low[i]), mat, .78 + .14*v - .10*u)
        for i in range(1, sides-1, 2):
            self.quad((high[0], high[i+2], high[i+1], high[i]), mat)
            self.quad((low[0], low[i], low[i+1], low[i+2]), mat, .58)

    def legs(self, x, y, height, size=2, shoes=True):
        for dx in (-x, x):
            for dy in (-y, y):
                self.box(dx,dy,0,size,size,height,'frame')
                if shoes:
                    self.box(dx,dy,0,size+.45,size+.45,1.4,'dark')

    def relief(self, depth, scale=1, lift=0):
        # A closed extrusion for each run on the alpha contour. Long edges
        # share a single side quad. Both broad faces keep the source cutout.
        l, t, r, b = self.bounds
        scale = min(scale, 46/(b-t), 64/(r-l))
        half, width, height = depth/2, (r-l)*scale, (b-t)*scale
        self.panel(0,half,lift,width,height)
        u,v,a,c = self.palette['art']
        self.panel(0,-half,lift,-width,height,(a,v,u,c))
        pixels = self.image.load()
        # Bound the cost of large or noisy artwork by coarsening the side profile.
        stride = max(1, (max(r-l,b-t)+31)//32)
        solid = {}
        for y in range(t,b):
            for x in range(l,r):
                if pixels[x,y][3] > 32:
                    solid[(x-l)//stride, (y-t)//stride] = (x,y)
        for dx,dy in ((0,-1),(1,0),(0,1),(-1,0)):
            edges = {(x,y) for x,y in solid if (x+dx,y+dy) not in solid}
            for x,y in sorted(edges):
                if (x-abs(dy),y-abs(dx)) in edges:
                    continue
                end = 1
                while (x+end*abs(dy),y+end*abs(dx)) in edges:
                    end += 1
                left = min(r-l,(x+(dx>0))*stride)*scale - width/2
                top = lift + height - min(b-t,(y+(dy>0))*stride)*scale
                right = min(r-l,(x+end)*stride)*scale - width/2 if dy else left
                bottom = lift + height - min(b-t,(y+end)*stride)*scale if dx else top
                p = ((left,-half,top),(right,-half,bottom),(right,half,bottom),(left,half,top))
                self.quad(p if dx > 0 or dy < 0 else p[::-1], self.sample(*solid[x,y]),
                          .95 if dy < 0 else .72)


def recipe(path, icon, state):
    parts = path.split('/')[3:]
    root = parts[0] if parts else ''
    if root == 'chair':
        if 'bench' in path: return 'bench'
        if 'sofa' in path or 'pew' in path: return 'sofa'
        if 'stool' in path: return 'bar' if '/bar' in path else 'stool'
        if 'office' in path: return 'office'
        if 'shuttle' in path: return 'shuttle'
        if 'comfy' in path or 'e_chair' in path: return 'armchair'
        if 'wood' in path: return 'wood'
        return 'chair'
    if root in ('sign','plaque','noticeboard','detectiveboard','fish_mount','mirror','wallmount_circuit'):
        return 'plaque'
    if root in ('extinguisher_cabinet','fireaxecabinet','guncase') or 'wallcloset' in icon:
        return 'wall_case'
    if root == 'closet':
        if 'body_bag' in path: return 'mat'
        if '/crate' in path: return 'crate'
        if 'supplypod' in icon: return 'pod'
        return 'locker'
    if root in ('secure_safe','safe','filingcabinet','dresser','bedsheetbin','ore_box','votebox'):
        return 'chest'
    if root in ('bookcase','outfit_wardrobe','server'): return 'shelf'
    if root == 'table': return 'glass_table' if 'glass' in icon else 'table'
    if root in ('rack','table_frame','frame'): return 'rack'
    if root == 'bed':
        if 'dogbed' in state or 'mattress' in state or 'nest' in icon: return 'mat'
        return 'gurney' if 'medical_bed' in icon else 'bed'
    if root in ('railing','handrail'): return 'railing'
    if root in ('fence','barricade','plasticflaps','curtain','mineral_door','billboard'): return 'partition'
    if root in ('grille','girder','wall_support'): return 'girder' if root != 'grille' else 'grille'
    if root == 'window': return 'window' if 'fulltile' in path or 'smooth_structures' in icon else 'pane'
    if root in ('ladder','hololadder'): return 'ladder'
    if root in ('stairs','fake_stairs','stairs_frame','steps'): return 'steps'
    if root in ('lattice','platform','broken_flooring','stone_tile','trap','cable','tripwire',
                'disposalpipe','disposalconstruct','transit_tube','c_transit_tube','minecart_rail',
                'speaking_tile','filler','pitgrate','steam_vent','ore_vent','puzzgrid_effect'): return 'deck'
    if root in ('door_assembly','firelock_frame','windoor_assembly','scanner_gate_shell'): return 'doorframe'
    if root in ('reagent_dispensers','fermenting_barrel','water_source','tank_holder'): return 'tank'
    if root in ('displaycase','displaycase_chassis','showcase','aquarium'): return 'case'
    if root == 'sink': return 'basin'
    if root in ('toilet','urinal'): return 'toilet'
    if (root in ('flora','decoration','glowshroom','spacevine') or '/flora/' in icon) and 'rock' not in icon: return 'flora'
    if root in ('statue','mannequin'): return 'statue'
    if root in ('light_construct','light_fake'): return 'lamp' if not state.startswith('floor') else 'deck'
    if root in ('falsewall','shipping_container','foamedmetal'): return 'block'
    if root in ('signboard','signpost','trader_sign','easel'): return 'stand'
    if root in ('bonfire','firepit','legionnaire_bonfire'): return 'brazier'
    if root in ('chess','tipjar','desk_bell','spirit_board','life_candle'): return 'small'
    return 'relief'


# Keep the legacy semantic classes used by support heights, wall attachment,
# connected seats, window passes, and item placement. 54 is a free-standing prop.
KINDS = {'plaque':14,'wall_case':14,'lamp':14,'locker':21,'crate':22,'table':3,'glass_table':11,
         'rack':3,'bed':27,'gurney':28,'railing':10,'deck':17,'steps':38,'window':6,'pane':2,
         'grille':7,'sofa':8,'bench':24,'chair':51,'armchair':9,'shuttle':9,'office':51,
         'wood':51,'stool':51,'bar':51,'shelf':46}
SEATS = {'chair','wood','armchair','shuttle','office','bar','stool','bench','sofa'}


def railing(m, state, direction):
    # A diagonal BYOND direction blocks two edges of the SAME tile.
    # A *_corner or *_end is only a connector, often on top of a straight.
    b = m.box
    wood = state.startswith('wooden')
    platform = state.startswith(('metal','plasteel'))
    if state == 'handrail':
        b(0,-14,13,22,2,2,'frame',top='accent')
        for x in (-8,8): b(x,-12,11,2,5,2,'metal')
        return
    if 'corner' in state or 'end' in state:
        if platform:
            b(12.5,12.5,0,7,7,5,'frame',top='light')
            return
        x = -14.5 if (state == 'railing_end' or state == 'wooden_railing_corner') else 14.5
        b(x,14.5,0,2,2,16,'frame')
        b(x,14.5,0,3,3,2,'dark')
        b(x,14.5,15,3,3,2,'light')
        return
    for side in range(2 if direction >= 5 else 1):
        start = len(m.faces)
        # Trim the second beam at the inside of the joint.
        trim = (7 if platform else 3) if side else 0
        if platform:
            b(trim/2,12.5,0,32-trim,7,4,'frame',top='body')
            b(trim/2,14.5,4,32-trim,2,1,'light')
        elif wood:
            for x in (-9,9): b(x,14,0,5,4,18,'accent',top='light')
            for z in (4,11): b(trim/2,14,z,32-trim,2,3,'frame',top='body')
        else:
            b(0,14.5,0,2,2,16,'frame')
            b(0,14.5,0,3,3,2,'dark')
            b(trim/2,14.5,6,32-trim,1.2,1.4,'body')
            b(trim/2,14.5,15,32-trim,3,2,'light')
        if side: m.rotate_parts(start,0,0,0,-1)


def build_mesh(style, image, state, opened=False, direction=0):
    m = Mesh(image)
    box, drum = m.box, m.drum
    l,t,r,b = m.bounds
    w, h = r-l, b-t
    flags = OPEN if opened else 0
    if style in ('chair','wood','armchair','office','shuttle'):
        padded = style in ('armchair','office','shuttle')
        width = 18 if padded else 16
        if style == 'office':
            drum(0,0,2,1.75,8,'light',8)
            for x,y in ((-6,-6),(6,-6),(-6,6),(6,6)):
                box(x/2,y/2,1.7,abs(x)+1,1.6,1.2,'frame')
                box(x,y/2,.7,1.6,abs(y)+1,2,'frame')
                box(x,y,0,2.6,2.6,2,'dark')
        elif padded:
            box(0,0,0,15,14,2,'dark')
            box(0,0,2,17,15,7,'frame')
        else:
            m.legs(6.4,6,10,1.65)
            box(0,0,8.6,15,14,1.1,'dark')
        seat = 'light'
        if state == 'chair':
            seat = m.region((9,18,22,25),'light')
        elif style == 'shuttle':
            seat = m.region((10,19,21,24),'light')
        box(0,0,9.5,width,16,2.8 if padded else 1.6,'body',top=seat)
        if padded:
            box(0,-6.8,11.5,width,3,12,'frame')
            fabric = m.region((10,4,21,14),'accent') if style == 'shuttle' else 'accent'
            box(0,-5.2,12,width-2,2,10.8,'accent',front=fabric,top='light')
            box(0,-4.1,15,width-3,.6,1,'frame')
            for side in (-1,1):
                box(side*8,-1,11,2.2,13,5,'frame')
                box(side*8,-1,16,2.6,14,1.3,'light')
            if style == 'shuttle':
                box(0,-6,23.5,12,4,3,'body')
                for side in (-1,1):
                    box(side*5,-3.3,12.5,1.7,1.5,12,'dark')
                    box(side*5,-2.4,13.5,2,.8,2,'edge')
        else:
            for x in (-6.4,6.4):
                box(x,-6,11,1.7,1.8,10.5,'frame')
            if style == 'wood':
                for x in (-3,0,3): box(x,-6,11,1,1,9,'body')
                box(0,-6,20,16,2,2.3,'light')
            else:
                back = m.region((9,4,22,16),'body') if state == 'chair' else 'body'
                box(0,-6,15,15.8,2.1,6.2,'body',front=back,top='light')
                for x in (-5.7,5.7): box(x,-4.86,18,.75,.28,.75,'edge')
    elif style in ('stool','bar'):
        z = 14 if style == 'bar' else 10
        if style == 'bar':
            drum(0,0,0,7,1.5,'metal',10,.74)
            drum(0,0,1.5,1.5,z-1.5,'metal',8)
            box(0,3,5,10,1,1,'metal')
            box(0,1.6,5,1.2,3.2,1,'metal')
        else:
            m.legs(4.2,4.2,z,1.4)
        drum(0,0,z,7,1.4,'frame',12)
        drum(0,0,z+1.4,7,1.6,'accent',12,.92)
    elif style in ('sofa','bench'):
        box(0,0,1,31,16,7,'frame')
        box(0,1,8,32,19,3,'body',top='light')
        if style == 'sofa':
            box(0,-8,9,32,4,12,'body')
            box(0,-5.6,11,31,1.6,9,'accent')
        for sign, end in ((-1,'left'),(1,'right')):
            if end in state or 'solo' in state or (sign == -1 and 'corner' in state):
                box(sign*14.5,0,10,3,19,6,'frame',top='light')
    elif style in ('table','glass_table','rack'):
        m.legs(12.5,12.5,10.5,2.4)
        for i in (-1,1):
            box(0,i*14.45,9,31,1.6,2,'frame')
            box(i*14.45,0,9,1.6,27,2,'frame')
        if style == 'rack':
            for i in range(-12,13,4):
                box(0,i,10.5,31,2.4,1.5,'light')
        else:
            # The corners, apron and legs can be in different places on each
            # of the 47 smoothing variants. Sample only the top's interior.
            surface = m.region((l+w//5,t+h//6,r-w//5,t+max(2,h*3//5)),'body')
            box(0,0,10.5,32,32,1.5,'body',top=surface,alpha=.66 if style=='glass_table' else 1)
    elif style in ('bed','gurney'):
        z = 14 if style == 'gurney' else 10
        width = 28 if m.w == 32 else min(m.w-2,62)
        m.legs(width/2-2,13,z-4)
        box(0,0,z-4,width,32,2,'frame')
        cover = m.region((l+2,t+2,r-8,b-6),'light') if state == 'bed' else 'art'
        box(0,0,z-2,width-1,31,2,'body',top=cover)
        box(0,-10,z,width*.68,7,1.1,'light')
        for i in (-1,1):
            box(0,15.3*i,z-3,width,1.2,5 if i==1 else 8,'frame',top='light')
    elif style in ('locker','crate','chest','shelf','pod','tank'):
        furniture(m,style,state,opened)
        if m.h>32 and style not in ('locker','crate'):
            flags |= TALL
    elif style in ('plaque','wall_case','lamp'):
        flags |= WALL
        depth = {'plaque':.7, 'wall_case':4, 'lamp':2}[style]
        # Origin is the upper edge on the supporting wall.
        box(0,depth/2,-h,w,depth,h,'frame',front='art',top='light')
    elif style == 'railing':
        railing(m,state,direction)
    elif style in ('window','pane','grille'):
        flags |= GLAZING
        z = 26 if style == 'pane' else 25 if style == 'grille' else 48
        planes = (15,) if style=='pane' else (0,) if style=='grille' else (-14.9,14.9)
        for y in planes:
            if style=='grille':
                for x in (-15.6,-8,0,8,15.6): m.panel(x,y,0,.55,z,'frame',.53)
                for k in (0,6,12,18,24.45): m.panel(0,y, k,32,.52,'light',.48)
            else:
                for k in (0,z-1.5): box(0,y,k,32,1.8,1.5,'frame')
                for x in (-15,15): box(x,y,1.5,1.5,1.5,z-3,'light')
                m.panel(0,y,1.5,30,z-3,'light',.15)
        if style == 'window':
            for x in (-15,15):
                for k in (0,z-1.5): box(x,0,k,1.8,28,1.5,'frame')
                m.quad(((x,-15,z-1.5),(x,15,z-1.5),(x,15,1.5),(x,-15,1.5)),'light',.9,.15)
    elif style=='ladder':
        up = state in ('ladder10','ladder11')
        down = state in ('ladder01','ladder11')
        # The upper landing shows the two handholds above the hatch.
        top = 48 if up else 14 if down else 24
        base = -6 if down else 0
        for x in (-8,8):
            box(x,4,base,2.4,2.8,top-base,'frame',front='body')
            box(x,4,top-1,2.7,3,1,'metal')
        for z in range(base+3,top-1,6):
            box(0,4,z,14,2,1.7,'body',front='light',top='metal')
        if down:
            for x in (-11,11): box(x,9,0,2,14,.9,'frame')
            for y in (3,15): box(0,y,0,21,2,.9,'frame')
    elif style in ('girder','doorframe'):
        x = 11 if style=='girder' else 14
        for side in (-1,1):
            box(side*x,0,0,2.5,3,48,'frame',front='light')
        if style == 'doorframe':
            box(0,0,41,26,4,7,'body',front='art')
            box(-11,0,18,4,4,8,'accent')
        else:
            for z in range(3,48,11):
                box(0,0,z,x*2,2,1.6,'light')
    elif style == 'steps':
        small = state=='iron' and m.h>32
        if small: flags |= TALL
        count,rise = (3,2) if small else (12,4)
        depth = 32/count
        for i in range(count):
            y = 16-depth*(i+.5)
            box(0,y,rise*i,32,depth,rise,'dark',front='dark',top='light')
            box(0,y+depth/2-.3,rise*(i+1)-.5,32,.75,.55,'metal')
            if not small:
                for x,suffix in ((-15,'-r'),(15,'-l')):
                    if not state.endswith(('-m',suffix)):
                        box(x,y,rise*i,1.6,depth,rise+1,'frame')
    elif style in ('deck','mat'):
        box(0,0,0,m.w,m.h,.45 if style=='deck' else 3,'full',top='full')
    elif style == 'block':
        box(0,0,0,min(96,m.w),32,48,'body',front='art',top='light')

    elif style == 'case':
        box(0,0,0,26,24,12,'body',front='art')
        box(0,0,12,28,26,2,'frame')
        for i in (-1,1):
            for j in (-1,1): box(i*12,j*11,14,1,1,16,'light')
        box(0,0,14,24,22,15,'edge',alpha=.25)
        box(0,0,29,26,24,1,'light')
    elif style in ('basin','toilet'):
        drum(0,0,0,6,9,'body',8,.85)
        drum(0,1,9,6,4,'light',10,1.55)
        drum(0,1,13,7,.2,'dark',10)
        if style=='toilet':
            box(0,-8,3,16,6,16,'body',top='light')
        else:
            box(0,-6,13,2,2,5,'frame')
            box(0,-4,17,2,6,1.5,'light')
    elif style == 'stand':
        box(0,0,0,16,10,2,'dark')
        box(0,0,2,3,3,15,'body')
        box(0,0,14,w,2,min(h,22),'frame',front='art')
    elif style == 'brazier':
        drum(0,0,0,12,4,'dark',10)
        m.relief(7,1,3)
    else:
        if m.h > 32: flags |= TALL
        depth = {'partition':2,'flora':6,'statue':10,'small':3}.get(style, min(15,max(2,w*.42)))
        if style=='statue':
            box(0,0,0,22,18,3,'frame',top='light')
        m.relief(depth,1.15 if style=='statue' else 1,3 if style=='statue' else 0)
    return m, flags
