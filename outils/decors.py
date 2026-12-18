"""Décors jouables : géométrie + lumière précalculée (lightmap Cycles) -> GLB + JSON.  python decors.py <lieu> <taille lightmap> <spp>"""
import bpy,sys,math,random,json,os
import numpy as np
from mathutils import Vector
nom=sys.argv[1]; LM=int(sys.argv[2]); SPP=int(sys.argv[3]); R=random.Random(7); SORTIE='/home/claude/v2/decor/out/'; os.makedirs(SORTIE,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; COL=S.collection
COLL=[]; META=dict(points=[],pnj=[],lumieres=[]); LIBRE=[False]
def collision(x,y,z,sx,sy,sz,rz,incline):
    if LIBRE[0] or z>1.25 or z+sz<.22 or incline or sx*sy<.006: return
    COLL.append([round(v,3) for v in (x,y,sx,sy,rz,z+sz)])
class libre:
    def __enter__(s): LIBRE.append(LIBRE[0]); LIBRE[0]=True
    def __exit__(s,*a): LIBRE[0]=LIBRE.pop()
def mat(name,c,rough=.6,metal=0,emit=0,bump=0,scale=20,var=.12,kind=None,c2=None,tr=0):
    """Le nom porte le type de texture : « brique|murA »."""
    k=kind or ('lumiere' if emit else 'cuir' if 'cuir' in name else 'bois' if name.startswith(('bois','zinc','porteb')) else 'tapis' if name.startswith('tapis') else 'asphalte' if name=='asph' else 'beton' if name.startswith(('beton','gris')) else 'metal' if metal>.25 else 'platre' if name.startswith(('mur','beige','bas','sou','plaf','lam')) else 'verre' if tr else 'uni')
    n=f'{k}|{name}'
    if n in bpy.data.materials: return bpy.data.materials[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; col=(*c,1)
    b.inputs['Base Color'].default_value=col; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal if metal<.8 else .8
    if emit: b.inputs['Emission Color'].default_value=col; b.inputs['Emission Strength'].default_value=min(emit,12)
    if tr: b.inputs['Alpha'].default_value=.35 if tr>.7 else .85
    return m
beige=lambda:mat('beige',(.50,.45,.36),.8); gris=lambda:mat('gris',(.30,.32,.34),.75); bois=lambda:mat('bois',(.16,.085,.045),.42); boisC=lambda:mat('boisC',(.30,.19,.11),.5); metal=lambda:mat('metal',(.36,.38,.40),.35,.85); noir=lambda:mat('noir',(.022,.024,.03),.45); papier=lambda:mat('papier',(.74,.71,.62),.9); kraft=lambda:mat('kraft',(.56,.42,.24),.85); jaune=lambda:mat('jaune',(.86,.60,.02),.5); marine=lambda:mat('marine',(.035,.055,.10),.75); blanc=lambda:mat('blanc',(.72,.72,.69),.6); rouge=lambda:mat('rougefil',(.45,.03,.02),.7)
exec(open('/home/claude/v2/decor/outils.py').read())
_ch,_bi=chaise,bibli
def chaise(x,y,rz=0,m=None,couche=False):
    with libre(): _ch(x,y,rz,m,couche)
    if not couche: collision(x,y,0,.46,.46,.9,rz,0)
def bibli(x,y,rz,L=1.6,H=2.3):
    with libre(): _bi(x,y,rz,L,H)
    collision(x,y,0,L,.34,H,rz,0)
def verre_s(): return mat('verre',(.8,.85,.85),.05,tr=.95)
def brique(n='briq',c=(.20,.09,.06)): return mat(n,c,.85,kind='brique')
def point_(nom_,x,y,ax,ay,h=.9): META['points'].append(dict(nom=nom_,x=x,y=y,ax=ax,ay=ay,h=h))      # (x,y) où se tenir, (ax,ay) ce qu'on regarde
def pnj_(x,y,r): META['pnj'].append([x,y,r])
def lum_(x,y,z,c,i,d): META['lumieres'].append([x,y,z,list(c),i,d])
def ville(axe,pos,a0,a1,z0,z1,cote):
    """Panneau lumineux derrière les fenêtres."""
    m=mat('ville',(.62,.70,.80),emit=1.6,kind='ville')
    with libre():
        if axe=='x': box(pos,(a0+a1)/2,z0,.02,a1-a0,z1-z0,m,bev=0)
        else: box((a0+a1)/2,pos,z0,a1-a0,.02,z1-z0,m,bev=0)
def porte(x,y,axe='y',c=(.13,.10,.08),nom_='porteb'):
    m=mat(nom_,c,.45); f=-1 if y>0 else 1; g=-1 if x>0 else 1
    if axe=='y':
        box(x,y,0,1.16,.10,2.28,bois(),bev=0); box(x,y+f*.04,.02,.96,.08,2.12,m)
        for z in(.25,1.2): box(x,y+f*.085,z,.68,.02,.7,bois())
        sph(x+.38,y+f*.13,1.02,.035,metal())
    else:
        box(x,y,0,.10,1.16,2.28,bois(),bev=0); box(x+g*.04,y,.02,.08,.96,2.12,m)
        for z in(.25,1.2): box(x+g*.085,y,z,.02,.68,.7,bois())
        sph(x+g*.13,y+.38,1.02,.035,metal())
def plafond(L,l,h,c=(.48,.48,.45),cx=0,cy=0): box(cx,cy,h,L,l,.08,mat('plafond',c,.9),bev=0)
def plinthe(x0,x1,y0,y1,c=blanc,h=.16):
    with libre():
        box((x0+x1)/2,y1-.03,0,x1-x0,.04,h,c()); box((x0+x1)/2,y0+.03,0,x1-x0,.04,h,c()); box(x0+.03,(y0+y1)/2,0,.04,y1-y0,h,c()); box(x1-.03,(y0+y1)/2,0,.04,y1-y0,h,c())
def silhouette(x,y,rz=0):
    """Contour à la craie."""
    P=[(0,.86),(.11,.80),(.12,.66),(.09,.58),(.24,.52),(.50,.66),(.72,.60),(.70,.50),(.50,.52),(.24,.36),(.20,.0),(.26,-.36),(.42,-.78),(.30,-.84),(.10,-.36),(0,-.12),(-.12,-.40),(-.10,-.86),(-.24,-.86),(-.28,-.38),(-.20,.0),(-.24,.34),(-.40,.10),(-.52,.14),(-.34,.50),(-.09,.58),(-.12,.66),(-.11,.80)]
    c,s=math.cos(rz),math.sin(rz); P=[(x+c*a-s*b,y+s*a+c*b) for a,b in P]; m=mat('craie',(.85,.85,.82),.9)
    with libre():
        for a,b in zip(P,P[1:]+P[:1]): L_=math.dist(a,b); box((a[0]+b[0])/2,(a[1]+b[1])/2,.022,L_+.03,.035,.004,m,math.atan2(b[1]-a[1],b[0]-a[0]),0)
def feuilles(n,x0,x1,y0,y1,z=.02):
    with libre():
        for _ in range(n): box(R.uniform(x0,x1),R.uniform(y0,y1),z+R.random()*.004,.21,.29,.001,papier(),R.uniform(0,3),0)
def marques(l,z=.02):
    with libre():
        for n,x,y in l: marqueur(n,x,y,R.uniform(-.3,.3),z)
def tab_liege(x,y,L_=3.4):
    box(x,y,1.05,L_,.04,1.45,bois()); box(x,y-.025,1.11,L_-.12,.03,1.33,mat('liege',(.36,.22,.11),.95)); pts=[]
    for i in range(18):
        px,z=x-L_/2+.25+(i%9)*(L_-.5)/8+R.uniform(-.05,.05),1.22+(i//9)*.6+R.uniform(-.04,.06); w,h=R.choice([(.2,.26),(.28,.2),(.18,.22)]); box(px,y-.048,z,w,.004,h,papier(),bev=0,ry=R.uniform(-.1,.1))
        if R.random()<.8: box(px,y-.052,z+.04,w-.04,.003,h-.07,mat(f'ph{i%4}',[(.07,.08,.1),(.14,.13,.12),(.22,.2,.18),(.10,.07,.05)][i%4],.4),bev=0)
        pts.append((px,y-.065,z+h*.9))
    for a,b in((0,4),(4,14),(14,6),(2,12),(12,15),(10,2),(7,15)): barre(pts[a],pts[b],.004,rouge())
    for p in pts: sph(*p,.014,rouge())

def appartement():
    monde((.55,.64,.75),.25); box(0,0,-.1,9,8,.1,mat('parquet',(.24,.14,.078),.38,kind='parquet'),bev=0); mu=mat('murA',(.42,.43,.40),.85); H=3.2
    mur_fen('x',-4.5,-4,4,H,[(-2.4,-.9,.7,2.75),(.6,2.1,.7,2.75)],mu); box(0,4,0,9,.2,H,mu,bev=0); box(4.5,0,0,.2,8,H,mu,bev=0); box(0,-4,0,9,.2,H,mu,bev=0); plafond(9,8,H); plinthe(-4.4,4.4,-3.9,3.9)
    with libre():
        for z,h,e in((.95,.05,.04),(3.05,.15,.10)): box(0,3.89,z,8.8,e,h,blanc()); box(0,-3.89,z,8.8,e,h,blanc()); box(4.39,0,z,e,7.8,h,blanc())
    ville('x',-5.1,-4,4,-.5,4,1)
    for a,b in((-2.4,-.9),(.6,2.1)): store(-4.36,a+.03,b-.03,1.35,2.72); aire(-4.9,(a+b)/2,1.8,2,1.5,230,(.74,.84,1),(0,-math.pi/2,0))
    soleil((0,math.radians(-57),math.radians(-14)),4.2,(1,.93,.82)); lum_(-3.4,0,2.4,(.75,.85,1),1,0)
    with libre():
        for i,(n_,c,L_,l_) in enumerate((('tapis',(.20,.045,.045),3.8,2.7),('tapis2',(.09,.085,.11),3.4,2.3),('tapis3',(.24,.075,.06),3.1,2.0))): box(.0,.1,i*.004,L_,l_,.012,mat(n_,c,.95),.04,0)
    cuir=mat('cuir',(.085,.05,.035),.38); box(.2,2.65,.12,2.3,.95,.30,cuir,bev=.05); box(.2,3.05,.3,2.3,.25,.62,cuir,bev=.09)
    for s in(-1,1): box(.2+s*1.12,2.65,.12,.24,.95,.55,cuir,bev=.08); box(.2+s*.5,2.56,.41,.97,.74,.15,cuir,bev=.05)
    box(-.45,2.8,.56,.42,.16,.42,marine(),.2,.06,rx=.25); box(.9,1.2,.36,1.2,.62,.05,bois(),.05)
    for a in(-.5,.5):
        for b in(-.24,.24): box(.9+a,1.2+b,0,.06,.06,.36,bois())
    cyl(.7,1.15,.41,.035,.10,verre_s()); cyl(1.2,1.3,.41,.04,.24,mat('whisky',(.35,.13,.02),.1,tr=.6)); cyl(1.2,1.3,.65,.015,.07,noir()); dossiers(.95,1.1,.41,2)
    bibli(2.35,3.72,0); bibli(3.75,3.72,0,1.1); cadre(.2,3.88,1.45,1.2,.85,(.10,.13,.15)); cadre(-1.5,3.88,1.5,.55,.7,(.17,.12,.08)); cadre(-3.0,3.88,1.4,.7,.9,(.12,.12,.10)); cadre(1.9,-3.88,1.4,1.0,.8,(.14,.12,.10)); cadre(-2.3,-3.88,1.4,.6,.8,(.10,.12,.14))
    cyl(-1.6,3.2,0,.15,.03,noir()); cyl(-1.6,3.2,0,.015,1.5,noir()); cyl(-1.6,3.2,1.45,.24,.32,mat('abat',(.9,.7,.42),emit=2.2),.15); point(-1.6,3.2,1.4,45,(1,.72,.42),.14); lum_(-1.6,3.2,1.5,(1,.74,.45),5,6)
    box(-3.95,-.1,0,.55,1.0,.8,bois()); cyl(-3.95,-.1,.8,.11,.28,mat('vase',(.12,.17,.2),.2),.07)
    for k in range(14): a=R.uniform(0,6.3); barre((-3.95,-.1,1.05),(-3.95+.25*math.cos(a),-.1+.25*math.sin(a),1.45+R.random()*.2),.006,mat('tige',(.08,.1,.05)))
    # bureau côté est
    box(4.0,-.6,.72,.7,1.5,.05,bois()); box(4.0,-1.15,0,.6,.36,.72,bois()); box(4.0,-.05,0,.6,.36,.72,bois()); lampe_bureau(4.12,-1.0,.77,14); dossiers(4.0,-.3,.77,9); box(3.9,-.7,.77,.3,.22,.02,noir(),.2); chaise(3.3,-.65,-math.pi/2-.3,bois()); lum_(4.0,-1.0,1.2,(1,.8,.5),2.5,3.5)
    box(3.9,2.0,0,.7,.7,.42,cuir,-.5,.06); box(4.12,2.15,.3,.25,.75,.6,cuir,-.5,.06)
    with libre(): chaise(-1.7,.75,.7,bois(),True)
    feuilles(10,-1.7,-.5,-.9,.4); silhouette(.1,-.1,.9); box(1.75,-.55,.02,.16,.10,.025,noir(),.4); marques([(1,1.5,-.7),(2,.75,.55),(3,-1.1,-.75),(4,2.5,.8),(5,-2.1,1.3)])
    box(3.1,-2.6,0,.45,.3,.28,metal(),.3); porte(-.6,-3.88)
    with libre(): ruban((-2.6,-3.0),(1.4,-3.05),1.0,1.05,.14)
    for x in(-2.6,1.4): cyl(x,-3.03,0,.02,1.15,metal()); cyl(x,-3.03,0,.16,.02,noir())
    aire(1.2,-.4,3.1,1.2,1.2,55,(1,.88,.72)); cyl(1.2,-.4,3.02,.26,.16,mat('globe',(1,.9,.75),emit=2.5),.14)
    point_('la bibliothèque',2.6,2.95,2.6,3.7,1.3); point_('la table basse',.95,.55,.9,1.2,.4); point_('le canapé',-.3,1.85,-.2,2.6,.5); point_('le buffet',-3.25,-.1,-3.95,-.1,.8); point_('le bureau',3.3,-1.35,4.0,-.9,.8); point_('les papiers au sol',-1.1,-1.15,-1.1,-.3,.05)
    pnj_(2.6,-1.7,2.6); pnj_(-2.9,2.6,-.8); META.update(entree=[-.6,-2.1,0],sortie=[-.6,-3.75],policier=[1.75,-3.3,0.0],arene=[0.1,-.4],nom='appartement')

def commissariat():
    monde((.5,.58,.68),.12); H=3.1; box(1.5,0,-.1,15,10,.1,mat('lino',(.32,.32,.28),.35,kind='carrelage'),bev=0); mu=mat('murC',(.43,.40,.31),.85); mi=mat('murI',(.25,.29,.30),.8)
    fx=[(-3.4,-1.8,1.0,2.6),(-.8,.8,1.0,2.6),(1.8,3.4,1.0,2.6)]; mur_fen('x',-6,-5,5,H,fx,mu); box(-.5,5,0,11,.2,H,mu,bev=0); box(-.5,-5,0,11,.2,H,mu,bev=0)
    # cloison vers la salle d'interrogatoire (x=5)
    box(5,3.3,0,.2,3.6,H,mu,bev=0); box(5,-2.6,0,.2,4.8,H,mu,bev=0); box(5,.65,2.2,.2,1.7,.9,mu,bev=0)
    for y in(-.2,1.5): box(5,y,0,.28,.08,2.24,bois(),bev=0)
    box(5,.65,2.2,.28,1.78,.08,bois(),bev=0)
    box(9,0,0,.2,10,H,mi,bev=0); box(7,3.4,0,4,.2,H,mi,bev=0); box(7,-2.4,0,4,.2,H,mi,bev=0); box(5.11,2.45,0,.03,1.8,H,mi,bev=0); box(5.11,-1.3,0,.03,2.2,H,mi,bev=0); plafond(15.2,10.2,H,cx=1.5)
    v=mat('soubass',(.15,.19,.18),.6); w=mat('soubasI',(.10,.13,.14),.6)
    with libre():
        box(-.5,4.885,0,10.8,.03,1.0,v); box(-.5,-4.885,0,10.8,.03,1.0,v); box(-5.885,0,0,.03,9.8,1.0,v); box(4.885,3.3,0,.03,3.5,1.0,v); box(4.885,-2.6,0,.03,4.7,1.0,v); box(7,3.285,0,3.8,.02,1.1,w); box(7,-2.285,0,3.8,.02,1.1,w); box(8.885,.5,0,.02,5.6,1.1,w); box(5.135,2.45,0,.02,1.8,1.1,w); box(5.135,-1.3,0,.02,2.2,1.1,w)
    ville('x',-6.6,-5,5,0,4,1)
    for a,b,_,_ in fx: store(-5.86,a+.03,b-.03,1.35,2.58); aire(-6.4,(a+b)/2,1.8,1.6,1.6,120,(.7,.8,1),(0,-math.pi/2,0))
    soleil((0,math.radians(-60),math.radians(-18)),1.7,(.85,.92,1))
    for x in(-3.8,-.8,2.4):
        for y in(-2.2,1.6): neon(x,y,3.0,1.3,46)
    lum_(-1,0,2.8,(.9,1,.95),1,0); tab_liege(-1.6,4.86)
    bureau(-3.4,1.6); bureau(-3.4,-1.8); bureau(.2,1.8); bureau(.4,-1.6,0,True,False); chaise(-3.3,.8,math.pi+.3); chaise(.3,1.0,math.pi-.4); chaise(.7,-2.45,math.pi+.2); chaise(-3.6,-2.65,math.pi)
    for i in range(3): classeur(1.6+i*.48,4.55); dossiers(1.6+i*.48,4.55,1.35,R.randint(5,14))
    for i in range(4): classeur(-5.6,-4.5+i*.48+.1,math.pi/2) if i<3 else None
    box(3.9,4.4,0,1.4,.6,.8,gris()); box(3.6,4.45,.8,.45,.4,.45,mat('cafe',(.07,.07,.08),.3)); cyl(4.0,4.4,.8,.06,.18,verre_s())
    for k in range(3): cyl(4.25+k*.1,4.35,.8,.035,.1,blanc())
    # banc et distributeur
    box(2.3,-4.55,.4,2.0,.45,.06,boisC()); [box(x,-4.55,0,.06,.4,.4,metal()) for x in(1.5,3.1)]; box(4.35,-4.4,0,.9,.8,1.9,mat('distrib',(.10,.16,.30),.4)); box(4.35,-3.99,.5,.7,.02,1.2,mat('distrib2',(.7,.85,1),emit=1.1),bev=0); lum_(4.2,-3.6,1.2,(.6,.8,1),1.6,3)
    with libre(): cyl(.8,4.86,2.5,.17,.04,noir(),rx=math.pi/2); cyl(.8,4.835,2.5,.15,.03,papier(),rx=math.pi/2); barre((.8,4.81,2.52),(.8,4.81,2.64),.007,noir()); barre((.8,4.81,2.52),(.87,4.81,2.48),.009,noir())
    cadre(-4.6,4.88,1.4,.6,.8,(.12,.16,.22)); porte(-2,-4.88,c=(.16,.19,.20))
    # salle d'interrogatoire
    box(7.2,.6,.72,.9,1.75,.04,metal())
    for a in(-.33,.33):
        for b in(-.75,.75): box(7.2+a,.6+b,0,.05,.05,.72,metal())
    chaise(8.1,.6,-math.pi/2,metal()); chaise(6.3,.2,math.pi/2,noir()); chaise(6.3,1.1,math.pi/2+.15,noir()); box(7.0,1.15,.76,.24,.34,.07,noir(),.1,.01); dossiers(7.05,.35,.76,5); cyl(7.4,.1,.76,.04,.1,blanc()); sph(6.95,1.05,.84,.008,mat('led',(1,.05,.02),emit=12))
    box(7.0,3.28,1.1,2.4,.06,1.2,noir()); box(7.0,3.255,1.17,2.26,.03,1.06,mat('miroir',(.12,.16,.18),.06,.9)); box(8.6,-2.0,2.5,.11,.22,.11,gris(),.7); neon(7.2,.6,2.75,1.25,95,c=(.86,.97,1),rz=1); lum_(7.2,.6,2.6,(.86,.97,1),9,6)
    point_('le tableau d\'enquête',-1.6,4.0,-1.6,4.8,1.6); point_('les archives',2.1,3.85,2.1,4.5,1.0); point_('votre bureau',-2.3,-1.2,-3.1,-1.7,.8)
    pnj_(8.1,.6,-math.pi/2); META.update(entree=[-2,-3.6,0],sortie=[-2,-4.75],capitaine=[1.9,-.3,-1.9],policier=[3.4,-3.2,.6],interro=[6.1,.65],chaise=[8.1,.6],arene=[0,0],nom='commissariat')

def ruelle():
    monde((.55,.62,.70),.55); box(0,4,-.1,16,30,.1,mat('asph',(.06,.063,.07),.3),bev=0); bG,bD,bF=brique('briqG',(.22,.085,.055)),brique('briqD',(.17,.10,.075)),brique('briqF',(.20,.09,.06))
    fen=lambda on:mat('fenOn',(1,.68,.32),emit=1.8) if on else mat('fenOff',(.05,.07,.09),.08,.3)
    for sx,m in((-1,bG),(1,bD)):
        X=sx*3.6; box(X+sx*.75,5,0,1.5,24,11,m,bev=0); box(X-sx*.04,5,0,.12,24,.5,gris())
        for et in range(3):
            for k in range(6):
                y=-4.6+k*3.3; z=1.6+et*3; on=R.random()<.12
                with libre(): box(X-sx*.02,y,z,.08,1.1,1.7,noir()); box(X-sx*.05,y,z+.06,.04,.98,1.56,fen(on),bev=0); box(X-sx*.08,y,z+.8,.04,1.0,.05,noir(),bev=0); box(X-sx*.07,y,z-.12,.22,1.35,.12,gris()); box(X-sx*.04,y,z+1.7,.12,1.35,.18,gris())
    fer=mat('fer',(.045,.04,.04),.6,.5)
    with libre():
        for et in range(3):
            z=3.1+et*3
            for k in range(9): box(-3.47+k*.11,3.2,z,.05,4.2,.03,fer,bev=0)
            for yy in(1.1,2.1,3.2,4.2,5.3): barre((-2.55,yy,z),(-2.55,yy,z+1),.018,fer)
            for zz in(.35,.7,1.0): barre((-2.55,1.1,z+zz),(-2.55,5.3,z+zz),.016,fer)
            for yy in(1.1,5.3): barre((-3.5,yy,z-.55),(-2.55,yy,z),.02,fer); barre((-3.55,yy,z+1),(-2.55,yy,z+1),.016,fer)
            if et<2:
                for xx in(-3.25,-2.7): barre((xx,1.5,z),(xx,4.6,z+3),.028,fer)
                for q in range(11): u=q/11; box(-2.97,1.5+3.1*u,z+3*u,.55,.18,.025,fer,bev=0)
        for xx in(-2.95,-2.6): barre((xx,1.35,1.1),(xx,1.35,3.2),.018,fer)
        for q in range(8): barre((-2.95,1.35,1.2+q*.26),(-2.6,1.35,1.2+q*.26),.012,fer)
    bv=mat('benne',(.045,.10,.085),.5,.3); box(2.7,3.0,.15,1.1,2.0,1.1,bv,.04,.03); box(2.65,3.0,1.25,1.2,2.1,.06,noir(),.04,.02,ry=-.09)
    for k in range(5): box(2.13,2.2+k*.4,.2,.05,.06,1.0,bv,.04)
    for x,y,r in((2.4,1.45,.3),(2.95,1.3,.36),(2.7,.95,.26),(-2.9,7.6,.34),(-3.0,8.2,.3)): s=sph(x,y,r*.62,r,mat('sac',(.02,.02,.023),.28)); s.scale=(1,1.25,.7); collision(x,y,0,r*1.6,r*1.8,.5,0,0)
    for x,y,z in((-3.0,-.8,0),(-2.95,-1.3,0),(-3.0,-1.0,.34)): box(x,y,z,.5,.4,.34,kraft(),R.uniform(-.3,.3))
    cyl(3.4,-.1,0,.06,9,fer); porte(-3.55,6.4,'x',(.20,.22,.22),'porteb2'); box(-3.4,6.4,2.5,.35,1.4,.08,fer)
    for k in range(3): box(3.35,8.2,k*.18,.7-k*.2,1.4,.18,gris()); 
    porte(3.55,8.2,'x',(.28,.10,.08),'porteb3'); box(3.45,5.6,4.0,.35,.16,.1,noir()); sph(3.25,5.6,3.95,.08,mat('amp',(1,.8,.5),emit=12)); spot(3.2,5.6,3.9,(.6,4.8,0),260,(1,.74,.42),120); lum_(3.1,5.6,3.6,(1,.76,.45),7,7)
    box(0,17.5,0,16,1,12,bF,bev=0)
    with libre():
        for k in range(5):
            for e in range(3): box(-4.4+k*2.2,16.97,1.4+e*3,1.0,.06,1.7,fen(R.random()<.2),bev=0)
    # voiture de police au bout de la ruelle
    def roue(x,y): cyl(x,y,0,.33,.22,noir(),rx=math.pi/2).location.z=.33
    cb=mat('caisse',(.05,.08,.16),.25,.3); box(0,12.9,.32,4.5,1.8,.50,cb,bev=.14); box(.1,12.9,.80,2.3,1.56,.52,mat('vitres',(.02,.025,.03),.08,.4),bev=.22); box(.1,12.9,1.28,1.7,1.4,.06,blanc(),bev=.03); box(0,11.985,.42,2.0,.02,.28,blanc(),bev=0); texte('POLICE',0,11.97,.56,.26,marine()); [roue(x,y) for x in(-1.45,1.45) for y in(12.05,13.75)]
    for x,c in((-2.24,(1,.95,.8)),(2.24,(1,.1,.05))): box(x,12.4,.5,.04,.3,.12,mat(f'phare{x}',c,emit=2)); box(x,13.4,.5,.04,.3,.12,mat(f'phare{x}',c,emit=2))
    box(-.2,12.9,1.34,.45,.25,.12,mat('gyR',(1,.03,.02),emit=10)); box(.45,12.9,1.34,.45,.25,.12,mat('gyB',(.03,.12,1),emit=10)); point(-1.4,12,2.0,60,(1,.05,.03),.3); point(1.6,11.8,2.0,90,(.06,.2,1),.3); META['gyro']=[.1,12.9,1.5]
    # grillage au sud
    gr=mat('grille',(.30,.32,.33),.4,.6)
    with libre():
        for k in range(26): barre((-3.6+k*.29,-6.2,0),(-3.6+k*.29,-6.2,2.5),.012,gr)
        for z in(.1,1.2,2.45): barre((-3.6,-6.2,z),(3.6,-6.2,z),.025,gr)
        box(0,-12,0,16,1,10,bF,bev=0)
    COLL.append([0,-6.2,7.4,.1,0,2.5]); aire(0,3,13,6,26,2300,(.76,.84,.96))
    marques([(1,-.75,1.0),(2,.45,2.1),(3,-1.15,3.2),(4,1.05,.35)],0); box(-.35,1.35,0,.16,.09,.02,noir(),.8); silhouette(-.1,2.3,.5)
    with libre(): ruban((-3.5,10.2),(3.5,10.4),1.05,1.0,.14)
    COLL.append([0,10.3,7.2,.1,0,1.1])
    point_('la benne',1.75,3.0,2.7,3.0,1.0); point_('les sacs poubelle',1.9,1.1,2.7,1.25,.3); point_('les cartons',-2.3,-1.0,-3,-1.0,.4); point_('le pied de l\'échelle',-2.2,1.35,-2.8,1.35,.3); point_('la porte de service',-2.7,6.4,-3.5,6.4,1.0); point_('le perron',2.5,8.2,3.3,8.2,.4)
    pnj_(1.9,6.6,2.6); pnj_(-1.9,4.6,-.9); META.update(entree=[0,-4.6,0],sortie=[0,-6.0],policier=[-1.8,9.4,3.1],arene=[0,4.5],nom='ruelle',exterieur=True)

def entrepot():
    monde((.35,.45,.55),.10); H=7; box(0,0,-.1,16,16,.1,mat('beton2',(.19,.195,.195),.38),bev=0); b=brique('briqE',(.19,.10,.075)); fx=[(-5.4,-3,2.8,5.6),(-1.2,1.2,2.8,5.6),(3,5.4,2.8,5.6)]
    mur_fen('y',8,-8,8,H,fx,b); mur_fen('x',-8,-8,8,H,fx,b); box(8,0,0,.2,16,H,b,bev=0); box(0,-8,0,16,.2,H,b,bev=0); plafond(16,16,H,(.12,.13,.14)); ville('y',8.8,-8,8,1,7,1); ville('x',-8.8,-8,8,1,7,1)
    for a,c,_,_ in fx: aire((a+c)/2,8.5,4.2,2.4,2.8,420,(.66,.79,1),(-math.pi/2,0,0)); aire(-8.5,(a+c)/2,4.2,2.8,2.4,520,(.7,.82,1),(0,-math.pi/2,0))
    soleil((0,math.radians(-52),math.radians(-12)),3,(.92,.94,1)); ac=mat('acier',(.10,.13,.15),.5,.6)
    for y in(-3.5,3.5):
        for x in(-4,4): box(x,y,0,.28,.28,6.4,ac)
        box(0,y,6.2,15.8,.3,.35,ac)
    C=[mat('cont0',(.06,.11,.16),.5,.4),mat('cont1',(.26,.09,.05),.55,.3),mat('cont2',(.22,.24,.23),.5,.4)]
    def cont(x,y,z,m,rz=0):
        c,s=math.cos(rz),math.sin(rz); box(x,y,z,2.2,4.4,2.2,m,rz)
        with libre():
            for sd in(-1,1):
                for k in range(20): d=-2.1+k*.22; e=sd*1.11; box(x+e*c-d*s,y+e*s+d*c,z+.12,.05,.1,1.96,m,rz,0)
            for k in range(4): d=-.85+k*.56; box(x+d*c+2.22*s,y+d*s-2.22*c,z+.1,.05,.05,2.0,metal(),rz,0)
    cont(6.2,5.2,0,C[0]); cont(6.2,5.0,2.2,C[1],.03); cont(3.2,5.6,0,C[2],-.04); cont(-6.2,5.0,0,C[1],.05); cont(6.4,-.6,0,C[2],.02)
    def caisse(x,y,z,s,r):
        box(x,y,z,s,s,s,boisC(),r)
        with libre(): [box(x,y,z+q*s,s*1.03,s*1.03,.09*s,bois(),r,0) for q in(0,.46,.92)]
    for a in((1.4,2.6,0,1,.1),(2.6,2.4,0,1,-.15),(2.0,2.5,1,.9,.3),(-6.4,-.4,0,1.1,.2),(-6.5,1.0,0,.9,-.1),(-6.45,-.3,1.1,.7,.5),(5.2,-5.6,0,1.1,.1),(6.4,-5.4,0,1.0,-.2),(-2.6,-5.8,0,1,.2)): caisse(*a)
    for x,y in((-3.0,4.6),(-2.4,5.0),(-2.9,5.3)): cyl(x,y,0,.3,.9,mat('baril',(.06,.10,.13),.45,.5)); cyl(x,y,.88,.31,.03,metal())
    box(-.4,.3,.72,1.5,.8,.05,boisC(),.1)
    for a in(-.65,.65):
        for c in(-.3,.3): box(-.4+a,.3+c,0,.06,.06,.72,boisC())
    dossiers(-.75,.3,.77,6); moniteur(-.1,.45,.77,.1); box(-7.6,-4.5,0,.6,2.6,.9,metal()); box(-7.7,-4.5,.9,.1,2.6,.9,boisC()); [box(-7.62,-5.5+k*.35,1.1+.1*(k%3),.05,.06,.3,metal(),0,0) for k in range(7)]
    with libre(): chaise(.4,-.9,1.0,couche=True); feuilles(9,-1.7,.8,-1.6,-.3,.002); silhouette(-1.9,-1.6,-.6); marques([(1,-1.1,-1.3),(2,.9,-1.7),(3,-2.6,-.4),(4,1.5,.4)],0)
    for x,y,e in((-.3,.4,420),(0,-4.6,330),(.2,5,260)): barre((x,y,4.1),(x,y,6.2),.012,noir()); cyl(x,y,3.85,.36,.25,ac,.06); sph(x,y,3.87,.09,mat('amp2',(1,.86,.62),emit=12)); spot(x,y,3.82,(x,y,0),e*2,(1,.83,.58),110)
    lum_(-.3,.4,3.7,(1,.84,.6),12,8); lum_(0,-4.6,3.7,(1,.84,.6),9,8); box(0,-7.86,0,3.6,.08,3.4,mat('rideau',(.20,.23,.25),.5,.5)); [box(0,-7.8,.1+k*.22,3.6,.03,.1,metal(),0,0) for k in range(15)]
    with libre(): ruban((-2.6,-6.0),(2.6,-6.1),.95,1.0,.14)
    for x in(-2.6,2.6): box(x,-6.05,0,.06,.06,1.1,jaune())
    point_('la table de travail',-.4,-.35,-.4,.3,.8); point_('les barils',-2.4,4.0,-2.7,4.8,.9); point_('les caisses en bois',2.0,1.6,2.0,2.4,.8); point_('l\'établi',-6.9,-4.5,-7.6,-4.5,1.0); point_('le conteneur gris',3.2,3.0,3.2,3.6,1.1); point_('les palettes du fond',5.6,-4.6,5.6,-5.4,.7)
    pnj_(3.4,-1.5,2.2); pnj_(-4.2,1.6,-1.2); META.update(entree=[0,-6.9,0],sortie=[0,-7.7],policier=[-1.9,-6.9,.2],arene=[0,-2.6],nom='entrepot')

def bar():
    monde((.4,.5,.6),.08); H=3.2; box(0,0,-.1,10,9,.1,mat('parquetB',(.15,.09,.055),.32,kind='parquet'),bev=0); m=brique('briqB',(.19,.08,.055)); fx=[(-2.8,-.8,.9,2.6),(.4,2.4,.9,2.6)]
    box(0,4.5,0,10,.2,H,m,bev=0); mur_fen('x',-5,-4.5,4.5,H,fx,m); box(5,0,0,.2,9,H,m,bev=0); box(0,-4.5,0,10,.2,H,m,bev=0); plafond(10,9,H,(.20,.18,.16)); ville('x',-5.6,-4.5,4.5,0,4,1)
    for a,b in((-2.8,-.8),(.4,2.4)): store(-4.86,a+.03,b-.03,1.55,2.58); aire(-5.4,(a+b)/2,1.7,1.7,2,230,(.7,.82,1),(0,-math.pi/2,0))
    soleil((0,math.radians(-58),math.radians(-10)),3,(.95,.95,1)); box(1.2,2.3,0,5.6,.6,1.02,bois()); box(1.2,2.25,1.02,5.9,.8,.06,mat('zinc',(.16,.09,.05),.16),bev=.02); [box(-1.2+k*.77,1.99,.15,.62,.02,.7,boisC()) for k in range(7)]
    with libre(): barre((-1.5,1.82,.22),(3.9,1.82,.22),.025,mat('laiton',(.5,.34,.12),.25,.9))
    box(1.2,4.2,0,5.4,.45,.95,bois()); box(1.2,4.36,.95,5.4,.04,1.75,mat('miroirB',(.2,.23,.24),.08,.9)); vb=[mat('b0',(.30,.13,.03),.08),mat('b1',(.04,.12,.06),.08),mat('b2',(.45,.50,.50),.06),mat('b3',(.16,.05,.03),.1)]
    with libre():
        for et in range(3):
            z=.95+et*.55; box(1.2,4.18,z,5.4,.3,.03,bois()); c=-1.35
            while c<3.8:
                if R.random()<.9: h=R.uniform(.2,.28); r=R.uniform(.03,.042); q=R.choice(vb); cyl(c,4.16,z+.03,r,h,q,v=8); cyl(c,4.16,z+.03+h,r,.05,q,.012,v=8); cyl(c,4.16,z+.08+h,.012,.06,noir(),v=6); cyl(c,4.16,z+.08,r*1.02,.08,papier(),v=8)
                c+=R.uniform(.11,.16)
            aire(1.2,4.05,1.46+et*.55,5,.05,18,(1,.72,.4))
    sk=mat('cuirR',(.14,.035,.03),.35)
    for x in(-.9,0,.9,1.9,2.9): y=1.35+R.uniform(-.1,.1); cyl(x,y,0,.19,.02,metal()); cyl(x,y,0,.025,.74,metal()); cyl(x,y,.74,.18,.07,sk)
    for x in(-.5,1.2,2.9): barre((x,2.2,2.35),(x,2.2,3.2),.008,noir()); cyl(x,2.2,2.12,.17,.24,mat('abatB',(.03,.07,.06),.3),.05); sph(x,2.2,2.15,.05,mat('amp3',(1,.8,.5),emit=12)); spot(x,2.2,2.12,(x,2.1,0),120,(1,.76,.45),125); lum_(x,2.0,2.0,(1,.76,.45),3.5,4)
    for x,y,k in((-3.5,-1.6,0),(-3.5,1.2,1),(1.9,-1.6,2),(3.8,-.6,1)):
        cyl(x,y,0,.26,.03,noir()); cyl(x,y,0,.04,.72,noir()); cyl(x,y,.72,.42,.04,bois()); chaise(x+.1,y+.68,-.1,bois())
        if k<2: chaise(x-.1,y-.7,math.pi+.2,bois())
        else:
            with libre(): chaise(x-.85,y-.35,1.9,bois(),True)
    for x,y in((-3.4,1.2),(1.8,-1.5),(.4,2.15),(3.8,-.5)): cyl(x,y,.76 if y<2 else 1.08,.035,.12,verre_s())
    box(-.9,2.2,1.08,.34,.3,.22,mat('caisseE',(.07,.07,.075),.35)); cadre(-2.6,4.36,1.5,.9,.65,(.10,.12,.13)); cadre(-3.8,4.36,1.35,.5,.7,(.16,.12,.08)); cadre(2.4,-4.36,1.5,1.1,.7,(.13,.10,.09))
    # juke-box et comptoir d'angle
    box(-4.5,3.7,0,.7,.8,1.5,bois(),0,.08); box(-4.14,3.7,.75,.03,.6,.55,mat('juke',(1,.55,.2),emit=2.2),bev=0); lum_(-3.9,3.6,1.1,(1,.6,.3),3,3.5); point(-3.95,3.6,1.1,18,(1,.6,.3)); box(4.6,-2.9,.4,.6,2.2,.1,sk,0,.04); box(4.85,-2.9,.3,.12,2.2,.8,sk,0,.04)
    with libre(): silhouette(-.5,-.5,1.2); [box(.75+R.uniform(-.3,.3),-.5+R.uniform(-.3,.3),.002,R.uniform(.02,.07),.03,.006,verre_s(),R.uniform(0,6),0) for _ in range(9)]
    marques([(1,.35,-.95),(2,1.2,-.2),(3,-.9,.4),(4,-1.7,-1.0)],0); porte(-.5,-4.38,c=(.10,.14,.12)); aire(0,-1.6,3.1,2,2,70,(1,.86,.68)); cyl(0,-1.6,3.02,.26,.16,mat('globe',(1,.9,.75),emit=2),.14)
    with libre(): ruban((-2.6,-3.4),(1.6,-3.45),1.0,1.05,.14)
    for x in(-2.6,1.6): cyl(x,-3.43,0,.02,1.15,metal()); cyl(x,-3.43,0,.16,.02,noir())
    point_('le comptoir',-.5,1.7,-.5,2.2,1.1); point_('les étagères à bouteilles',1.5,3.2,1.5,4.1,1.4); point_('le juke-box',-3.7,3.7,-4.4,3.7,1.0); point_('la table renversée',1.1,-1.4,1.8,-1.5,.7); point_('la banquette',3.9,-2.9,4.6,-2.9,.5); point_('la table près de la fenêtre',-2.8,-1.0,-3.4,-1.5,.8)
    pnj_(3.6,1.5,-1.9); pnj_(-2.6,2.6,-1.2); META.update(entree=[-.5,-2.6,0],sortie=[-.5,-4.25],policier=[2.0,-3.9,.1],arene=[0,-.8],nom='bar')

globals()[nom]()
# ---------------------------------------------------------------- fusion, UV et lumière précalculée
for c in list(bpy.data.objects):
    if c.type=='FONT': bpy.context.view_layer.objects.active=c; bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.ops.object.convert(target='MESH')
bpy.ops.object.select_all(action='DESELECT'); ms=[o for o in bpy.data.objects if o.type=='MESH']
for o in ms: o.select_set(True)
bpy.context.view_layer.update(); bpy.context.view_layer.objects.active=ms[0]; bpy.ops.object.convert(target='MESH'); bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); bpy.ops.object.join(); ob=bpy.context.object; me=ob.data
for l in list(me.uv_layers): me.uv_layers.remove(l)
u0=me.uv_layers.new(name='UVMap').name; u1=me.uv_layers.new(name='Lumiere').name; np_=len(me.polygons); nl=len(me.loops); print(nom,'faces',np_,'collisions',len(COLL),flush=True)
co=np.zeros(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); lv=np.zeros(nl,int); me.loops.foreach_get('vertex_index',lv); no=np.zeros(np_*3,'f4'); me.polygons.foreach_get('normal',no); no=np.abs(no.reshape(-1,3)); lt=np.zeros(np_,int); me.polygons.foreach_get('loop_total',lt); ax=no.argmax(1)[np.repeat(np.arange(np_),lt)]; P=co[lv]
UV=np.where((ax==2)[:,None],P[:,[0,1]],np.where((ax==0)[:,None],P[:,[1,2]],P[:,[0,2]])); me.uv_layers[u0].data.foreach_set('uv',UV.astype('f4').ravel()); me.uv_layers[u1].active=True; me.uv_layers[u1].active_render=True
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=False,margin_method='ADD',margin=1.4/LM); bpy.ops.object.mode_set(mode='OBJECT')
import time; t=time.time(); im=bpy.data.images.new('lm',LM,LM,float_buffer=True); im.colorspace_settings.name='Linear Rec.709' if 'Linear Rec.709' in [i.name for i in bpy.types.ColorManagedInputColorspaceSettings.bl_rna.properties['name'].enum_items] else 'Non-Color'
for m in me.materials: n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im; m.node_tree.nodes.active=n
S.render.engine='CYCLES'; S.cycles.samples=SPP; S.cycles.max_bounces=5; S.cycles.diffuse_bounces=4; S.cycles.use_denoising=False; S.cycles.sample_clamp_indirect=6; S.render.bake.margin=6; S.render.bake.use_pass_color=False
bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},use_clear=True); A=np.zeros(LM*LM*4,'f4'); im.pixels.foreach_get(A); A=A.reshape(LM,LM,4)[...,:3]; np.save(f'/tmp/lm_{nom}.npy',A.astype('f2')); print('lumière',round(time.time()-t),'s max',A.max(),'moy',A.mean(),flush=True)
for m in me.materials:
    for n in list(m.node_tree.nodes):
        if n.type=='TEX_IMAGE': m.node_tree.nodes.remove(n)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=SORTIE+nom+'.glb',use_selection=True,export_format='GLB',export_yup=True,export_texcoords=True,export_animations=False)
META['collisions']=COLL; json.dump(META,open(SORTIE+nom+'.json','w'),ensure_ascii=False)
