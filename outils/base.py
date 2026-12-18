"""Corps humain de base : MakeHuman (CC0). Chargement, formes, squelette simplifié."""
import numpy as np, json, os, re
D='/home/claude/v2/mh2/makehuman/data/'
def obj():
    V=[];VT=[];F={};g=None
    for l in open(D+'3dobjs/base.obj'):
        if l[:2]=='v ': V.append([float(x) for x in l.split()[1:4]])
        elif l[:3]=='vt ': VT.append([float(x) for x in l.split()[1:3]])
        elif l[:2]=='g ': g=l.split()[1]; g=re.sub(r'-[12]$','',g)
        elif l[:2]=='f ': F.setdefault(g,[]).append([[int(a)-1 for a in t.split('/')[:2]] for t in l.split()[1:]])
    return np.array(V),np.array(VT),F
_c={}
def cible(p):
    if p not in _c:
        I=[];X=[]
        for l in open(D+'targets/'+p+'.target'):
            if l[0]=='#' or not l.strip(): continue
            a=l.split(); I.append(int(a[0])); X.append([float(x) for x in a[1:4]])
        _c[p]=(np.array(I,int),np.array(X).reshape(-1,3))
    return _c[p]
def forme(V,d):
    V=V.copy()
    for p,w in d.items():
        i,x=cible(p); np.add.at(V,i,x*w)
    return V
def macro(genre,age,muscle=0.,poids=0.,ethnie=None,taille=0.,extra=None):
    """age 25..75 ; muscle/poids/taille de -1 à 1."""
    d={}; a=min(max((age-25)/50,0),1); e=ethnie or {'caucasian':1}
    for tr,wa in(('young',1-a),('old',a)):
        if wa==0: continue
        for r,wr in e.items(): d[f'macrodetails/{r}-{genre}-{tr}']=wa*wr
        mu={'averagemuscle':1-abs(muscle),('maxmuscle' if muscle>0 else 'minmuscle'):abs(muscle)}
        po={'averageweight':1-abs(poids),('maxweight' if poids>0 else 'minweight'):abs(poids)}
        for m,wm in mu.items():
            for p,wp in po.items():
                w=wa*wm*wp
                if w: 
                    d[f'macrodetails/universal-{genre}-{tr}-{m}-{p}']=w
                    if taille: d[f'macrodetails/height/{genre}-{tr}-{m}-{p}-{"maxheight" if taille>0 else "minheight"}']=w*abs(taille)
    d.update(extra or {}); return d
OS={'bassin':(None,['root','pelvis']),'dos':('bassin',['spine05','spine04']),'torse':('dos',['spine03','spine02','spine01','breast']),
 'cou':('torse',['neck']),'tete':('cou',['head','jaw','levator','oculi','orbic','oris','risor','special','tempor','tongue','eye'])}
for c in 'LR':
    OS.update({f'clavicule.{c}':('torse',[f'clavicle.{c}',f'shoulder01.{c}']),f'bras.{c}':(f'clavicule.{c}',[f'upperarm01.{c}',f'upperarm02.{c}']),
     f'avantbras.{c}':(f'bras.{c}',[f'lowerarm01.{c}',f'lowerarm02.{c}']),f'main.{c}':(f'avantbras.{c}',[f'wrist.{c}',f'metacarpal']),
     f'doigts.{c}':(f'main.{c}',['finger2','finger3','finger4','finger5']),f'pouce.{c}':(f'main.{c}',['finger1']),
     f'cuisse.{c}':('bassin',[f'upperleg01.{c}',f'upperleg02.{c}']),f'tibia.{c}':(f'cuisse.{c}',[f'lowerleg01.{c}',f'lowerleg02.{c}']),f'pied.{c}':(f'tibia.{c}',[f'foot.{c}','toe'])})
NOMS=list(OS)
DEBUT={'bassin':'root','dos':'spine04','torse':'spine02','cou':'neck01','tete':'head'}
for c in 'LR': DEBUT.update({f'clavicule.{c}':f'clavicle.{c}',f'bras.{c}':f'upperarm01.{c}',f'avantbras.{c}':f'lowerarm01.{c}',f'main.{c}':f'wrist.{c}',f'doigts.{c}':f'finger3-1.{c}',f'pouce.{c}':f'finger1-1.{c}',f'cuisse.{c}':f'upperleg01.{c}',f'tibia.{c}':f'lowerleg01.{c}',f'pied.{c}':f'foot.{c}'})
_sk=json.load(open(D+'rigs/default.mhskel')); _w=json.load(open(D+'rigs/default_weights.mhw'))['weights']
def _os(n):
    for k,(p,pre) in OS.items():
        for q in pre:
            if n.startswith(q) and (('.' not in k) or n.endswith('.'+k[-1])) : 
                if q=='root' and n!='root': continue
                return k
def poids(nv):
    W=np.zeros((nv,len(NOMS)),'f4')
    for b,l in _w.items():
        k=_os(b)
        if k is None: print('os ignoré',b); continue
        a=np.array(l); np.add.at(W[:,NOMS.index(k)],a[:,0].astype(int),a[:,1])
    s=W.sum(1,keepdims=True); return W/np.maximum(s,1e-9)
def joint(V,b,bout='head'):
    n=_sk['bones'][b][bout]; return V[_sk['joints'][n]].mean(0)
def tetes(V): return {k:joint(V,DEBUT[k]) for k in NOMS}
