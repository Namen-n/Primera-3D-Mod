# SPDX-License-Identifier: AGPL-3.0-only
"""Potted plants and rooted vegetation. All colours are samples of the live DMI."""
from math import cos, sin, tau

from structure_parts import texel


def potted_items():
    # After Initialize, random plants use one of these bodies too. Neither
    # the map editor marker nor potty_light is an independent world object.
    pots = {f'organic/plant{i}':f'plant-{i:02d}' for i in range(1,25)}
    pots.update({f'synthetic/plant{i}':f'plant-{i}' for i in range(26,30)})
    pots.update({'organic/applebush':'applebush','random/dead':'plant-25',
                 'potty':'potty','fern':'fern','photosynthetic':'plant-09'})
    return {'/obj/item/kirbyplants/'+path:('icons/obj/fluff/flora/plants.dmi',state,'')
            for path,state in pots.items()}


def colours(m, bottom):
    # Keep ceramics, the manufacturer's logo and shadows out of the crown.
    rgb = m.image.load()
    points = [(x,y) for y in range(bottom) for x in range(m.w) if rgb[x,y][3]>=130]
    if not points:
        points = [(x,y) for y in range(m.h) for x in range(m.w) if rgb[x,y][3]>8]
    def value(p):
        r,g,b,_=rgb[p]
        return r*3+g*6+b
    points.sort(key=value)
    def tone(group,q):
        return m.sample(*group[int(q*(len(group)-1))])
    green,petals,wood=[],[],[]
    for p in points:
        r,g,b,_=rgb[p]
        if g>r+4 and g>b+3: green.append(p)
        if b>g+12 or (r>g+22 and r>b+15) or (r>b+45 and g>b+45 and min(r,g)>145):
            petals.append(p)
        if r>=g and g>b and r-b>13 and r<155: wood.append(p)
    leaves=green or points
    flowers=petals or points
    m.palette.update(leaf=tone(leaves,.51), bud=tone(leaves,.87), vein=tone(leaves,.21),
                     bark=tone(wood or leaves,.26), bloom=tone(flowers,.66),
                     blush=tone(flowers,.92), pollen=tone(points,.98), shadow=tone(points,.06))


def twig(m,p,q,r,mat='bark',taper=.65):
    """Tapered stem between two points at different heights."""
    def ring(point,w):
        x,y,z=point
        return [(x-w,y+w,z),(x+w,y+w,z),(x+w,y-w,z),(x-w,y-w,z)]
    low,high=ring(p,r),ring(q,r*taper)
    for i,shade in enumerate((.98,.78,.69,.86)):
        m.quad((high[i-1],high[i],low[i],low[i-1]),mat,shade)
    m.quad(high,mat)


def leaf(m,p,angle,length,width,rise,droop,mat='leaf'):
    # Two folded sections with a raised midrib and an inclined tip.
    x,y,z=p
    c,s=cos(angle),sin(angle)
    def point(f,w,h):
        return x+c*length*f-s*w,y+s*length*f+c*w,z+h
    start=point(0,0,0)
    spine=point(.51,0,rise*.68+droop)
    tip=point(1,0,rise)
    for side,shade in ((1,.98),(-1,.76)):
        base=point(0,side*width*.14,-width*.04)
        edge=point(.5,side*width,rise*.68+droop-width*.37)
        end=point(.97,side*width*.09,rise-width*.11)
        m.quad((start,base,edge,spine),mat,shade)
        m.quad((spine,edge,end,tip),mat,shade)


def rosette(m,p,n,radius,width,rise,droop,start=0):
    for i in range(n):
        a=start+tau*i/n
        leaf(m,p,a,radius*(.88+.12*cos(3*a)),width,rise+.16*radius*sin(2*a),droop,
             ('leaf','bud','leaf','vein')[i%4])


def bloom(m,p,r,petals=6,mat='bloom',centre='pollen'):
    x,y,z=p
    for i in range(petals):
        a=tau*i/petals+.3
        c,s=cos(a),sin(a)
        # Cup the petals up and tilt the flower slightly forward.
        def pt(f,w,h):
            u,v=c*f-s*w,s*f+c*w
            return x+r*u,y+r*v,z+r*(h-.41*v)
        m.quad((pt(.08,-.09,0),pt(.08,.09,0),pt(.88,.33,.34),pt(1,-.25,.40)),
               mat if i%3 else 'blush',.92+.08*c)
    m.drum(x,y,z-.18*r,.33*r,.52*r,centre,6,.82)


def crown(m,p,r,h,mat='leaf',top='bud'):
    """A low-poly tuft or fruit, with a faceted shoulder and crown."""
    x,y,z=p
    def ring(scale,offset):
        return [(x+r*scale*cos(i*tau/6),y+r*scale*sin(i*tau/6),z+h*offset) for i in range(6)]
    lo,mid,hi=ring(.51,-.84),ring(1,0),ring(.59,.81)
    for i in range(6):
        shade=.87+.11*sin(i*tau/6)
        m.quad((mid[i-1],mid[i],lo[i],lo[i-1]),mat,shade*.81)
        m.quad((hi[i-1],hi[i],mid[i],mid[i-1]),mat,shade)
    for i in (1,3):
        m.quad(tuple(hi[j] for j in (0,i,i+1,i+2)),top)
        m.quad(tuple(lo[j] for j in (0,i+2,i+1,i)),mat,.58)


def pot(m,num):
    b,d=m.box,m.drum
    ceramic=texel(m,14,28)
    lip=texel(m,12,24)
    soil=texel(m,15,23,'dark')
    if num in (0,10,13,14,16,19):
        frame=texel(m,21,25)
        if num==14:
            frame=texel(m,16,25)
            lip=texel(m,16,24)
        b(0,0,0,14,12,1,frame)
        b(0,0,1,15,13,6,frame,front=m.region((9,25,23,30),'body'))
        b(0,0,7,16,14,1.6,lip)
        b(0,0,8.6,13,11,.22,soil)
        return 8.8
    if num in (1,2,3,4,11,20,25,30,31):
        # Rectangular planters have a stepped foot and an overhanging rim.
        b(0,0,0,12,10,1.2,texel(m,13,26))
        b(0,0,1.2,13.5,11.5,4.8,ceramic,front=m.region((10,26,22,30),ceramic))
        b(0,0,6,16,14,2,lip)
        b(0,0,8,13,11,.25,texel(m,10,27) if num==25 else soil)
        return 8.25
    r,h=(4.5,6) if num in (7,9,12,17,23,24) else (8,6) if num==21 else (6.4,9)
    d(0,0,0,r*.64,.9,texel(m,13,27),12)
    d(0,0,.9,r*.64,h-2.9,ceramic,12,1.43)
    d(0,0,h-2,r,2,texel(m,13,24),12)
    d(0,0,h,r*.78,.23,texel(m,15,22,'dark'),12)
    return h+.23


def tree(m,num,z):
    # Apple, flowering cherry, bonsai and dwarf fruit tree.
    h={0:7,8:9,10:12,21:9}[num]
    base=(0,0,z)
    fork=(1,0,z+h*.63)
    twig(m,base,fork,1.55)
    for i in range(5):
        a=i*tau/5+.24
        span=(6 if num in (10,21) else 4.3) if i else 0
        p=(span*cos(a),span*sin(a),z+h+(4 if not i else 1.8*sin(3*a)))
        twig(m,fork,p,.77)
        mat=('blush' if i%2 else 'bloom') if num==10 else ('leaf' if i%2 else 'bud')
        crown(m,p,5.1 if num in (10,21) else 4.5,4.6,mat,'pollen' if num==10 else 'bud')
        if num==8 and i:
            crown(m,(p[0]*1.94,p[1]*1.94,p[2]-.6),1.45,1.55,'bloom','blush')
        if num==10:
            bloom(m,(p[0]*1.54,p[1]*1.54,p[2]+3.35),2,5,'pollen','bloom')
        else:
            rosette(m,(p[0],p[1],p[2]+2.6),6,5.7,1.55,-2.2,2,a)


def potted(m,state):
    special={'applebush':0,'potty':30,'fern':31}
    n=special[state] if state in special else int(state.split('-')[1])
    colours(m,20 if n!=25 else 22)
    # Some flowers have a dark outline larger than the coloured centre.
    for role,xy in {
        8:{'bark':(15,17),'bloom':(15,6)},
        9:{'bloom':(14,1),'blush':(14,4)},
        13:{'bloom':(11,4),'blush':(16,3),'bark':(15,7)},
        14:{'pollen':(17,3),'bark':(16,15)},
        19:{'bloom':(9,2),'blush':(8,2)},
    }.get(n,{}).items():
        m.palette[role]=texel(m,*xy)
    z=pot(m,n)
    foot=(0,0,z)
    if n in (0,8,10,21):
        tree(m,n,z)
    elif n in (1,2,24,28,30):
        h=19 if n in (24,28) else 14
        elbow=(1.6,0,z+h*.56)
        top=(0,0,z+h)
        twig(m,foot,elbow,1.1)
        twig(m,elbow,top,.94)
        if n==28:
            rosette(m,top,7,14,2.25,-2,3.8)
        else:
            rosette(m,elbow,7,10,2.2,-4,4.4,n*.42)
            rosette(m,top,9,9,2.6,-5 if n!=2 else -2,4,n*.73)
            rosette(m,top,5,5,1.7,2,1.3)
        if n==30:
            m.drum(0,0,z+h+2,5,2,texel(m,14,4),10,.85)
            m.panel(0,4.9,z+h+2,9,2,(11/32,3/32,21/32,5/32))
            m.drum(0,0,z+h+4,.4,2,'shadow',6)
            m.panel(0,.45,z+h+5,3,2,(15/32,0,18/32,2/32))
    elif n in (7,9,19,20):
        for i in range(5 if n==19 else 3):
            a=i*2.4
            span=0 if i==0 else (6 if n==7 else 9)
            p=(span*cos(a),span*sin(a),z+(18 if i==0 else 11+3*sin(a)))
            twig(m,foot,p,.65,'bark' if n==20 else 'vein')
            r={7:1.85,9:4.5,19:3,20:4.5}[n]*(.8 if i else 1)
            if n==7: crown(m,p,r,r,'shadow','blush')
            elif n==20: crown(m,p,r,r,'pollen','blush')
            else:
                crown(m,p,r,r*1.23,'bloom','blush')
                for j in range(5):
                    leaf(m,(p[0],p[1],p[2]-r),j*tau/5,r*.62,r*.23,r*1.85,.12,'vein')
    elif n in (3,13,14,15,18):
        if n!=13: rosette(m,foot,8,12 if n==14 else 6,1.9,-3 if n==14 else 3,4)
        heights={3:15,13:15,14:13,15:6,18:11}
        for i in range({3:4,13:1,14:1,15:3,18:2}[n]):
            x=0 if n in (13,14) else (4 if not i else -4+3*(i-1))
            p=(x,2*sin(i*2),z+heights[n]-i*2.4)
            twig(m,foot,p,.94 if n in (13,14) else .47,'bark')
            if n==14:
                for j in range(6):
                    leaf(m,p,j*tau/6,10,3.4,-6,2,'bloom')
                for u in (-2,0,2): twig(m,p,(u,0,p[2]+6),.5,'pollen')
            else:
                bloom(m,p,{3:3.6,13:6.7,15:2.6,18:3.4}[n],10 if n==13 else 6)
                if n==13: bloom(m,(0,0,p[2]+1),4.8,8,'pollen','bark')
    elif n in (6,22,27):
        twig(m,foot,(0,0,z+16),.85)
        for i in range(4):
            rosette(m,(0,0,z+5+3.7*i),7,(6.6-i) if n!=6 else 4,1.65,-3.3,1.2,i*.65)
            if n==6: crown(m,(3*cos(i*2),3*sin(i*2),z+4+3.5*i),1,1,'bloom','blush')
    elif n==16:
        for i in range(7):
            x,y=5*cos(i*2.4),5*sin(i*2.4)
            p=(x,y,z+10+3*cos(3*i))
            twig(m,(x*.5,y*.5,z),p,.96,'leaf',1.1)
            m.drum(*p,1.5,3,'bud',8,1.8)
            m.drum(x,y,p[2]+3,2,.18,'vein',8)
    elif n in (17,26,29):
        twig(m,foot,(0,0,z+17),.8)
        for i in range(5):
            a=i*2.4
            p=(5*cos(a),5*sin(a),z+7+2.6*i)
            twig(m,(0,0,p[2]-3),p,.44)
            rosette(m,p,4,3.5,1.26,-1,1.2,a)
    elif n==25:
        rosette(m,foot,9,7,1.2,-1,3)
        rosette(m,foot,6,4,.85,3,1)
    elif n==31:
        for j in range(7):
            a=j*tau/7
            p=(9*cos(a),9*sin(a),z+5+3*cos(2*a))
            twig(m,foot,p,.42,'leaf')
            for i in range(1,5):
                q=tuple(u+(v-u)*i/4 for u,v in zip(foot,p))
                for s in (-1,1): leaf(m,q,a+s*.96,4.2-i*.44,.73,1,.5,'bud' if i%2 else 'leaf')
    else:
        h={4:16,5:19,11:10,12:18,23:14}[n]
        rosette(m,foot,8,6,1.6,h*.54,1.8,n)
        rosette(m,foot,6,3.6,1.55,h,1.3,n*.45)


ROOTED = {'flowerbed','grass','shrub','lunar','ash_plant','mushrooms'}


def rooted_style(icon,state):
    # The natural and artificial versions sometimes use identical pixels.
    if icon.endswith('/ausflora.dmi'):
        if 'flowers_' in state or state.startswith('lavendergrass_'): return 'flowerbed'
        if state.startswith(('sparsegrass','fullgrass','grassybush')): return 'grass'
        if 'bush' in state: return 'shrub'
    if icon.endswith(('/jungleflora.dmi','/largejungleflora.dmi','/snowflora.dmi')):
        if state.startswith(('grass','snowgrass')): return 'grass'
        if state.startswith(('bush','snowbush')): return 'shrub'
    if icon.endswith('/ash_flora.dmi') and state[-1:].isdigit():
        return 'mushrooms' if 'mushroom' in state else 'ash_plant'
    if icon.endswith('/xenoflora.dmi') and state.startswith('lunar_plant'): return 'lunar'


def flowerbed(m,lavender):
    # Find local clusters of coloured pixels, leaving the green stalks out.
    # Use their DMI X and Y as a planting plan. Preserve mixed petal colours.
    pixels=m.image.load()
    candidates=[]
    for y in range(m.h):
        for x in range(m.w):
            r,g,b,a=pixels[x,y]
            if a>120 and (b>g+14 or r>g+26 or min(r,g,b)>180 or min(r,g)>150>b):
                candidates.append((x,y))
    if not candidates: candidates=[(m.w//2,m.h//2)]
    count=0
    while candidates and count<10:
        x,y=candidates[0]
        cluster=[p for p in candidates if (p[0]-x)**2+(p[1]-y)**2<=18]
        x=sum(p[0] for p in cluster)/len(cluster)
        y=sum(p[1] for p in cluster)/len(cluster)
        candidates=[p for p in candidates if (p[0]-x)**2+(p[1]-y)**2>22]
        angle=count*2.4
        u,v=(x-15.5)*.83,(y-15.5)*.83
        h=5.8+2.8*abs(cos(x-y))
        tip=(u,v,h)
        twig(m,(u-.8*cos(angle),v-.8*sin(angle),0),tip,.32,'vein')
        for side in (-1,1):
            leaf(m,(u-.6*cos(angle),v-.6*sin(angle),h*.25),angle+side*1.34,2.9,.8,2.4,.85,'leaf')
        if lavender:
            m.drum(u,v,h-.55,.82,2.1,'bloom',6,.76)
            m.drum(u,v,h+1.55,.74,1.7,'blush',6,.35)
        else:
            m.palette['blush']=m.sample(*cluster[-1])
            bloom(m,tip,2.5 if len(cluster)>4 else 1.95,5,m.sample(*cluster[0]),'pollen')
        count+=1


def shrub(m,state,angle):
    if m.w>32 or state.startswith(('ferny','bush','leafy')):
        r=20 if m.w>32 else 11
        for j in range(3):
            rosette(m,(0,0,.45),7,r*(1-j*.27),r*.17,r*(.32+.51*j),r*.5,angle+j*1.5)
    elif state.startswith(('reed','stalky')):
        for i in range(6):
            a=i*2.4+angle
            p=(6*cos(a),6*sin(a),12+6*abs(cos(i)))
            twig(m,(p[0]*.64,p[1]*.64,0),p,.42,'bark')
            leaf(m,(p[0],p[1],4),a,4,.83,6,1.5)
            crown(m,p,.93,2.5,'bark','bud')
    else:
        twig(m,(0,0,0),(0,0,13),1)
        for i in range(6):
            a=i*2.4+angle
            radius=(6-i*.8) if state.startswith('pointy') else 6.5
            p=(radius*cos(a),radius*sin(a),7+1.8*i)
            twig(m,(0,0,2+i),p,.55)
            rosette(m,p,5,5.6,1.66,1.5,2.7,a)
        rosette(m,(0,0,14),6,5,1.65,5,1.6,angle)


def ash_plant(m,state,a):
    harvested=state.endswith('p')
    base=state.removesuffix('p')[:-1]
    if base in ('flower','flowerpod','cactus','drakebeet'):
        for i in range(4 if base in ('flowerpod','cactus') else 2):
            angle=a+tau*i/(4 if base in ('flowerpod','cactus') else 2)
            x,y=8*cos(angle),8*sin(angle)
            if base=='cactus':
                crown(m,(x,y,2.94),4,3.5,'leaf','bud')
                if not harvested: bloom(m,(x,y,5.6),2.2,5)
                continue
            if base=='flowerpod':
                crown(m,(x,y,3),4,3.6,'bloom','blush')
            else: rosette(m,(x,y,.5),6,5,1.38,4,1,angle)
            if not harvested:
                tip=(x+1.8,y,10+2*sin(i))
                twig(m,(x,y,0),tip,.53,'vein')
                bloom(m,tip,3,5,'bud','pollen')
    elif base=='lamppostfruit':
        shades=[(x,y) for y in range(m.h) for x in range(m.w)
                if m.image.getpixel((x,y))[1]>140 and m.image.getpixel((x,y))[3]>100]
        for i in range(3):
            p=((i-1)*8,sin(a+i)*3,20 if i==1 else 13)
            twig(m,(0,0,0),p,.85,'shadow')
            crown(m,p,2 if harvested else 4.5,3 if harvested else 5.5,
                  m.sample(*shades[0]) if shades else 'vein','pollen')
    elif base=='shrub':
        twig(m,(0,0,0),(0,0,12),1.2,'light')
        for i in range(7):
            angle=a+2.4*i
            p=(9*cos(angle),9*sin(angle),12+i)
            twig(m,(0,0,3+i),p,.95,'body')
            if not harvested: rosette(m,p,4,4,1,1.5,1,angle)
    elif base=='glowgrowth':
        for i in range(6):
            crown(m,(i*3-7,5*cos(i+a),2.1),4.8,2.5,'frame','light')
        if not harvested: rosette(m,(0,0,3),6,8,1.4,2.6,1.9,a)
    else:
        rosette(m,(0,0,.5),9,8,1.9,4,2,a)
        if not harvested:
            twig(m,(0,0,0),(0,0,11),.81)
            if base=='chilly_pepper': crown(m,(0,0,12),3,5,'leaf','bud')
            else:
                bloom(m,(0,0,10),7,8)
                bloom(m,(0,0,13),4,6,'blush','pollen')


def rooted(m,style,state):
    colours(m,m.h)
    angle=sum((i+1)*ord(char) for i,char in enumerate(state.removesuffix('p')))*.37
    if style=='flowerbed': flowerbed(m,state.startswith('lavender'))
    elif style=='shrub': shrub(m,state,angle)
    elif style=='grass':
        n=4 if state.startswith(('sparse','snowgrass')) else 7
        for i in range(n):
            a=angle+i*2.4
            r=10*i/n
            rosette(m,(r*cos(a),r*sin(a),.25),4,4,1.05,5+3*abs(sin(a)),1,a)
    elif style=='lunar':
        rosette(m,(0,0,.4),7,11,2.6,1,2,angle)
        twist=(4*cos(angle),4*sin(angle),9)
        twig(m,(0,0,0),twist,1,'bloom')
        twig(m,twist,(0,0,17),.9,'bloom')
        crown(m,(0,0,19),5,5,'bloom','pollen')
    elif style=='mushrooms':
        for i in range(5):
            a=angle+i*2.4
            x,y=(i+2)*1.9*cos(a),(i+2)*1.9*sin(a)
            h=6+(i*5)%8
            if i%2==0 and state.endswith('p'): h*=.36
            m.drum(x,y,0,1.8,h,'light',6,.72)
            r=2 if h<6 else 4.2
            m.drum(x,y,h,r,1.1,'dark',8)
            m.drum(x,y,h+1.1,r,r*.75,'accent' if state.startswith('seraka') else 'body',8,.47)
    else: ash_plant(m,state,angle)
