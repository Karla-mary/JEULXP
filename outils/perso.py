"""Fabrique un personnage : corps MakeHuman (CC0) + vêtements, cheveux et peinture procéduraux -> GLB.  python perso.py nom"""
import sys,ctypes,math,os
sys.path.insert(0,'/home/claude/v2/perso')
from base import *
import bpy
V0,VT,F=obj(); WB=poids(len(V0)); CAN=forme(V0,macro('male',40)); TC=tetes(CAN)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def dep(c,n=len(V0)):
    i,x=cible(c); a=np.zeros(n); a[i]=np.linalg.norm(x,axis=1); return a/a.max()
LEV=np.clip((dep('mouth/mouth-lowerlip-volume-incr')+dep('mouth/mouth-upperlip-volume-incr'))*1.5,0,1)
OR=np.clip(sum(dep(f'ears/{c}-ear-scale-incr') for c in 'lr')*2,0,1) if os.path.exists(D+'targets/ears/l-ear-scale-incr.target') else np.zeros(len(V0))
_b=np.unique([a[0] for f in F['body'] for a in f]); _b=_b[(np.abs(CAN[_b,0])<.30)&(CAN[_b,1]>7.14)&(CAN[_b,1]<7.56)&(CAN[_b,2]>.3)&(CAN[_b,2]<1.36)]; _q=CAN[_b]
_i=[(((np.abs(_q[:,0]-a[0])<.09)&(np.abs(_q[:,1]-a[1])<.09)&(_q[:,2]>a[2]+.1)).any()) for a in _q]; LEV[_b[np.array(_i)]]=-1
# ---- bruit
_r=np.random.default_rng(5); _g=_r.random((64,64,64)).astype('f4')
def bruit(P,f):
    Q=np.asarray(P,'f4')*f; I=np.floor(Q).astype(int); t=Q-I; t=t*t*(3-2*t); r=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                r=r+_g[(I[...,0]+a)&63,(I[...,1]+b)&63,(I[...,2]+c)&63]*(t[...,0] if a else 1-t[...,0])*(t[...,1] if b else 1-t[...,1])*(t[...,2] if c else 1-t[...,2])
    return r
def fbm(P,f,o=4): return sum(bruit(P,f*2**k)/2**k for k in range(o))/sum(.5**k for k in range(o))

class Part:
    """Morceau : X positions réelles, C positions canoniques, W poids, faces, id, morph (dict)."""
    def __init__(s,X,C,W,f,id,E=None): s.X,s.C,s.W,s.f,s.id=X.astype(float),C.astype(float),W.astype(float),f,id; s.E=np.zeros(len(X)) if E is None else E; s.M={}
def extraire(X,faces,id,M=None,E=None):
    i=np.unique([a for f in faces for a in f]); r=-np.ones(len(X),int); r[i]=range(len(i))
    p=Part(X[i],CAN[i],WB[i],[[r[a] for a in f] for f in faces],id,None if E is None else E[i])
    if M: p.M={k:d[i] for k,d in M.items()}
    return p
def subdiv(p,n=1,lisse=True):
    """Catmull-Clark maison (positions, canoniques, poids et morphs ensemble)."""
    for _ in range(n):
        K=[k for k in p.M]; A=np.hstack([p.X,p.C,p.W,p.E[:,None]]+[p.M[k] for k in K]); nv=len(A); Ed={}; fp=[]; ef={}
        for fi,f in enumerate(p.f):
            fp.append(A[f].mean(0))
            for a,b in zip(f,f[1:]+f[:1]):
                e=(min(a,b),max(a,b)); ef.setdefault(e,[]).append(fi)
        fp=np.array(fp); E=list(ef); ep=np.zeros((len(E),A.shape[1])); q=np.zeros_like(A); r=np.zeros_like(A); val=np.zeros(nv); bord=np.zeros((nv,A.shape[1])); nb=np.zeros(nv)
        for k,e in enumerate(E):
            Ed[e]=nv+k; m=(A[e[0]]+A[e[1]])/2; fs=ef[e]
            ep[k]=(m*2+fp[fs[0]]+fp[fs[1]])/4 if len(fs)==2 and lisse else m
            for v in e: r[v]+=m; val[v]+=1
            if len(fs)!=2:
                for v in e: bord[v]+=m; nb[v]+=1
        nf=np.zeros(nv)
        for fi,f in enumerate(p.f):
            for v in f: q[v]+=fp[fi]; nf[v]+=1
        B=A.copy()
        if lisse:
            ok=(nb==0)&(nf>0); n_=val[ok][:,None]; B[ok]=(q[ok]/nf[ok][:,None]+2*r[ok]/n_+(n_-3)*A[ok])/n_
            bo=nb==2; B[bo]=A[bo]*.5+bord[bo]/4
        G=np.vstack([B,ep,fp]); ff=[]
        for fi,f in enumerate(p.f):
            c=nv+len(E)+fi; L=len(f)
            for k in range(L):
                a,b,z=f[k],f[(k+1)%L],f[k-1]; ff.append([a,Ed[(min(a,b),max(a,b))],c,Ed[(min(a,z),max(a,z))]])
        nw=p.W.shape[1]; p=Part(G[:,:3],G[:,3:6],G[:,6:6+nw],ff,p.id,G[:,6+nw]); o=7+nw
        for k in K: p.M[k]=G[:,o:o+3]; o+=3
    return p
def normales(X,f):
    N=np.zeros_like(X); f=np.array([g if len(g)==4 else g+g[-1:] for g in f]); n=np.cross(X[f[:,2]]-X[f[:,0]],X[f[:,3]]-X[f[:,1]])
    for k in range(4): np.add.at(N,f[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
def lisser(X,f,n,m=None,k=.5):
    a=np.array([(x,y) for g in f for x,y in zip(g,g[1:]+g[:1])]); a=np.vstack([a,a[:,::-1]]); d=np.bincount(a[:,0],minlength=len(X))[:,None]
    for _ in range(n):
        S=np.zeros_like(X); np.add.at(S,a[:,0],X[a[:,1]]); Y=X+(S/np.maximum(d,1)-X)*k; X=Y if m is None else X+(Y-X)*m[:,None]
    return X
def faces(g,cond):
    """Faces du groupe dont le centre canonique vérifie cond(centre, poids)."""
    R=[]
    for f in F[g]:
        a=[c[0] for c in f]
        if cond(CAN[a].mean(0),WB[a].mean(0)): R.append(a)
    return R
w_=lambda W,*n: sum(W[...,NOMS.index(k)] for k in n)
L=lambda W,n: w_(W,n+'.L',n+'.R')
def ligne(y,pts): return np.interp(y,[p[0] for p in pts],[p[1] for p in pts])

def Vlarg(y,bas): return np.clip((y-bas)/(6.75-bas),0,1)**.85*.60
def tube(p,axes,rayon,marge):
    """Écarte les sommets de l'axe d'un membre pour un tissu qui tombe droit."""
    a,b=axes; d=b-a; t=np.clip(((p-a)@d)/(d@d),0,1.15); c=a+t[:,None]*d; v=p-c; r=np.linalg.norm(v,axis=1); R=np.maximum(r+marge,rayon(t)); return c+v/np.maximum(r,1e-6)[:,None]*R[:,None]

def cheveux_ligne(C,recul=0):
    a=np.abs(np.arctan2(C[...,0],C[...,2]-.25)); y=ligne(a,[(0,8.80+recul),(.35,8.80+recul*1.3),(.75,8.66+recul*.8),(1.0,8.42),(1.15,8.12),(1.42,8.10),(1.62,8.16),(1.85,7.85),(2.2,7.62),(3.15,7.52)])
    return C[...,1]-y
def construire(s):
    g=s['genre']; fe=g=='female'
    X=forme(V0,macro(g,s['age'],s.get('muscle',0),s.get('poids',0),s.get('ethnie'),s.get('taille',0),s.get('traits')))
    T=tetes(X); P=[]; ten=s['tenue']
    ex=lambda *n:[sum(forme(np.zeros_like(X),{f'expression/units/caucasian/{c}':w}) for c,w in n)]
    M={'bouche':ex(('mouth-open',.55))[0],'clin':ex(('eye-left-closure',1),('eye-right-closure',1))[0],'sourire':ex(('mouth-corner-puller',.9),('mouth-elevation',.2))[0],
       'colere':ex(('eyebrows-left-down',1),('eyebrows-right-down',1),('mouth-compression',.5),('eye-left-slit',.4),('eye-right-slit',.4))[0],'triste':ex(('eyebrows-left-inner-up',1),('eyebrows-right-inner-up',1),('mouth-depression',.7))[0]}
    # --- peau : tête, cou, mains (et jambes sous une jupe)
    jupe=ten.get('bas')=='jupe'
    cp=lambda c,w:(c[1]>6.25 and abs(c[0])<1.4) or L(w,'main')+L(w,'doigts')+L(w,'pouce')>.25
    P.append(extraire(X,faces('body',cp),0,M,LEV))
    for c in('helper-upper-teeth','helper-lower-teeth'): P.append(extraire(X,[[a[0] for a in f] for f in F[c]],5,M))
    for c in'lr':
        i=np.unique([a[0] for f in F[f'helper-{c}-eye'] for a in f]); o=X[i].mean(0); r=(X[i][:,0].max()-X[i][:,0].min())/2; oc=CAN[i].mean(0); n,m=14,20; v=[];co=[];f=[]
        for a in range(n+1):
            for b in range(m):
                t=math.pi*a/n; u=2*math.pi*b/m; d=np.array([math.sin(t)*math.cos(u),math.sin(t)*math.sin(u),math.cos(t)]); v.append(o+d*r*(1.0 if a>2 else 1.0)); co.append(d)
        f=[[a*m+b,(a+1)*m+b,(a+1)*m+(b+1)%m,a*m+(b+1)%m] for a in range(n) for b in range(m)]
        W=np.zeros((len(v),len(NOMS))); W[:,NOMS.index('tete')]=1; P.append(Part(np.array(v),np.array(co),W,f,6))
        if fe: P.append(extraire(X,[[a[0] for a in f] for f in F[f'helper-{c}-eyelashes']],8,M))
    # --- pantalon / jupe / chaussures
    def jambe(p,c): return L(p.W,'cuisse')+L(p.W,'tibia')+L(p.W,'pied')
    if jupe:
        p=extraire(X,faces('helper-tights',lambda c,w:-7.45<c[1]<1.5 and L(w,'cuisse')+L(w,'tibia')+w_(w,'bassin')>.5),9); N=normales(p.X,p.f); p.X+=N*.02; P.append(subdiv(p))
        hy=ten.get('ourlet',-2.9); p=extraire(X,faces('helper-skirt',lambda c,w:c[1]>hy),2); N=normales(p.X,p.f); p.X+=N*.11; p.X[:,0]*=1-.02*ss(0,-3,p.C[:,1]); p=subdiv(p); P.append(p)
        kx=ss(-.9,.9,p.C[:,0]); k=.75*ss(1.4,-1.2,p.C[:,1]); p.W[:]=0; p.W[:,NOMS.index('bassin')]=1-k; p.W[:,NOMS.index('cuisse.L')]=k*kx; p.W[:,NOMS.index('cuisse.R')]=k*(1-kx)
    else:
        p=extraire(X,faces('helper-tights',lambda c,w:-7.5<c[1]<2.6 and abs(c[0])<3 and L(w,'bras')+L(w,'avantbras')<.1),2); N=normales(p.X,p.f); p.X+=N*.07
        Y=p.X.copy()
        for c,si in(('L',1),('R',-1)):
            h,k,a=T['cuisse.'+c],T['tibia.'+c],T['pied.'+c]; m=p.C[:,0]*si>0; b=p.C[:,1]
            j=m&(b<TC['tibia.L'][1]+.1); Y[j]=tube(p.X[j],(k,a),lambda t:(.72+.06*t)*(.9 if fe else 1.),.05)
            z=m&(b>=TC['tibia.L'][1]+.1)&(b<.2); q=tube(p.X[z],(h*[1.15,1,1],k),lambda t:(.98-.24*t)*(.9 if fe else 1.),.04); u=ss(.2,-1.2,b[z])[:,None]; Y[z]=p.X[z]*(1-u)+q*u
        p.X=Y; bas=p.C[:,1]<-7.05; p.X[bas,1]-=.28*ss(-7.05,-7.4,p.C[bas,1]); p.X=lisser(p.X,p.f,2,k=.35); P.append(subdiv(p))
    p=extraire(X,faces('helper-tights',lambda c,w:c[1]<-7.0),3); N=normales(p.X,p.f); p.X+=N*.07; y0=X[F['body'][0][0][0]]*0; ymin=p.X[:,1].min(); p=subdiv(p); bas=p.X[:,1]<ymin+.22; p.X[bas,1]=ymin+.02+(p.X[bas,1]-ymin-.02)*.25; p.X[:,2]+=.12*ss(1.2,2.2,p.X[:,2]); P.append(p)
    # --- haut
    haut=ten['haut']; veste=haut in('costume','manteau','blouson','tailleur'); bV=ten.get('v',3.6); off=dict(costume=.15,tailleur=.11,manteau=.24,blouson=.2,pull=.11,chemise=.09,uniforme=.11,capuche=.22)[haut]
    p=subdiv(extraire(X,faces('helper-tights',lambda c,w:c[1]>1.7 and (abs(c[0])<3 or 1) and c[1]<7.02+.0*c[2]),1)); p=subdiv(p) if 1 else p
    N=lisser(normales(p.X,p.f),p.f,3); C=p.C; bras=L(p.W,'bras')+L(p.W,'avantbras')+L(p.W,'main')
    o=np.full(len(C),off)
    if veste or haut in('capuche',):
        dv=np.abs(C[:,0])-Vlarg(C[:,1],bV); av=ss(.2,.7,C[:,2])
        if veste: o=np.where(av>0, .045+(off-.045)*(1-av*(1-ss(-.03,.16,dv))), o); o*=1; o=np.where((C[:,1]>6.62),np.minimum(o,.045+(off-.045)*ss(7.05,6.6,C[:,1])),o)
    o=np.where(C[:,1]>6.45,np.minimum(o,.03+(off-.03)*ss(7.0,6.45,C[:,1])),o); p.X=p.X+N*o[:,None]
    for c,si in(('L',1),('R',-1)):
        a,b,d=T['bras.'+c],T['avantbras.'+c],T['main.'+c]; e=off*(.7)
        m=(C[:,0]*si>0)&(w_(p.W,'avantbras.'+c)+w_(p.W,'main.'+c)>.5); p.X[m]=tube(p.X[m],(b,d),lambda t:(.455+off*.4-.05*t)*(.86 if fe else 1.),.0)
        m=(C[:,0]*si>0)&(w_(p.W,'bras.'+c)>.5)&(C[:,0]*si>2.1); p.X[m]=tube(p.X[m],(a,b),lambda t:(.52+off*.4-.06*t)*(.85 if fe else 1.),.0)
    if veste or haut=='uniforme':   # épaules structurées
        for c,si in(('L',1),('R',-1)):
            dd=np.linalg.norm(C-(TC['bras.'+c]+[.05*si,.35,0]),axis=1); k=np.exp(-(dd/.75)**2)*(.16 if veste else .05)*(.7 if fe else 1); p.X+=k[:,None]*np.array([.35*si,1,0])
    plis=(fbm(C*[1,.6,1],1.6,3)-.5)*.16*(.4+bras*1.1)*(1.2 if haut!='uniforme' else .6); p.X+=N*plis[:,None]
    p.X=lisser(p.X,p.f,2,k=.4)
    cnt={}   # bord du col : on lisse la boucle
    for f_ in p.f:
        for a_,b_ in zip(f_,f_[1:]+f_[:1]): e_=(min(a_,b_),max(a_,b_)); cnt[e_]=cnt.get(e_,0)+1
    bd_=[e_ for e_,c_ in cnt.items() if c_==1 and C[e_[0],1]>6.2 and abs(C[e_[0],0])<1.4]; vo={}
    for a_,b_ in bd_: vo.setdefault(a_,[]).append(b_); vo.setdefault(b_,[]).append(a_)
    for Q in(p.X,):
        for _ in range(40):
            Z_={v_:(Q[v_]*.4+.6*np.mean([Q[n_] for n_ in ns_],0)) for v_,ns_ in vo.items()}
            for v_,q_ in Z_.items(): Q[v_]=q_
        ma=ss(6.55,6.95,C[:,1])*np.array([0 if i_ in vo else 1 for i_ in range(len(Q))]); p.X=lisser(Q,p.f,10,ma,.5)
    P.append(p)
    # basque de la veste
    ou=dict(costume=.35,tailleur=.9,manteau=ten.get('long',-3.3),blouson=1.45,pull=1.35,chemise=None,uniforme=None,capuche=1.2)[haut]
    if ou is not None:
        q=extraire(X,faces('helper-skirt',lambda c,w:c[1]>ou),1); N=normales(q.X,q.f); N[:,1]=0; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-6); h=2.55-q.C[:,1]; q.X+=N*(off+.02+.045*np.clip(h,0,9)**.8)[:,None]
        hm=q.C[:,1].min(); q=subdiv(subdiv(q)); k=.6*ss(1.0,-2.2,q.C[:,1]); kx=ss(-1.1,1.1,q.C[:,0]); q.W[:]=0; q.W[:,NOMS.index('bassin')]=(1-k)*(1-ss(1.6,2.5,q.C[:,1])); q.W[:,NOMS.index('dos')]=ss(1.6,2.5,q.C[:,1]); q.W[:,NOMS.index('cuisse.L')]=k*kx; q.W[:,NOMS.index('cuisse.R')]=k*(1-kx)
        if haut in('blouson','pull','capuche'): z=ss(1.9,1.4,q.C[:,1]); c0=q.X.mean(0); q.X[:,[0,2]]=c0[[0,2]]+(q.X[:,[0,2]]-c0[[0,2]])*(1-.07*z)[:,None]
        if haut=='manteau':  # fente avant et plis du tissu
            fr=(q.C[:,2]>0)&(np.abs(q.C[:,0])<.5)&(q.C[:,1]<1.8); q.X[fr,0]+=np.sign(q.C[fr,0]+1e-3)*.22*ss(1.8,-3,q.C[fr,1]); q.X+=normales(q.X,q.f)*(np.sin(np.arctan2(q.C[:,0],q.C[:,2])*9)*.07*ss(1,-3,q.C[:,1]))[:,None]
        P.append(q)
    # --- cheveux
    ch=s['cheveux']; st=ch['style']
    if st!='chauve' and st!='cagoule':
        rec=ch.get('recul',0); ep=ch.get('ep',.16)
        p=subdiv(extraire(X,[f for f in faces('body',lambda c,w:c[1]>7.3 and w_(w,'tete')>.5) if OR[f].mean()<.45 and cheveux_ligne(CAN[f],rec).max()>-.08],4)); p=subdiv(p)
        N=lisser(normales(p.X,p.f),p.f,8); C=p.C; h=cheveux_ligne(C,rec); a=np.arctan2(C[:,0],C[:,2]-.25); haut_=ss(8.5,9.05,C[:,1]); t=ep*ss(-.06,.22 if st in('raie','boucle') else .45,h)
        if st=='court': t*=.55+.75*haut_
        if st=='raie': t*=.6+1.0*haut_*(1+.45*np.sin(np.clip(a,-1.6,1.6)-.5))+.0; t-= .07*np.exp(-((C[:,0]-.38)/.05)**2)*ss(8.8,9.0,C[:,1])*ss(-.6,.2,C[:,2])
        if st=='arriere': t*=.6+.9*haut_
        if st in('carre','long'): t=ep*ss(-.06,.16,h)*(1+.3*haut_)
        if st=='chignon': t*=.75+.35*haut_
        if st=='boucle': t*=1.15+.5*haut_
        me=fbm(np.stack([a*2.2,C[:,1]*.6,C[:,2]*1.2],1),2.4 if st!='boucle' else 4.5,3)-.5; t*=1+me*(.55 if st!='boucle' else 1.3)
        p.X+=N*(t+.012-.05*(1-ss(-.06,.05,h)))[:,None]; p.X=lisser(p.X,p.f,1,k=.4); P.append(p); tete=T['tete']; ech=(X[:,1].max()-T['tete'][1])/(CAN[:,1].max()-TC['tete'][1])
        if st in('carre','long'):
            yb=7.15 if st=='carre' else 5.9; n,m=22,64; v=[];co=[]; i=np.unique([a for f in faces('body',lambda c,w:c[1]>6.2 and abs(c[0])<2.2) for a in f]); B=CAN[i]; Bx=X[i]; A=np.arctan2(B[:,0],B[:,2]-.2)
            for k in range(n):
                y=8.75+(yb-8.75)*k/(n-1)
                for j in range(m):
                    an=1.02+(2*math.pi-2.04)*j/(m-1); an2=(an+math.pi)%(2*math.pi)-math.pi; u=abs(an-math.pi)/(math.pi-1.18)
                    kk=k/(n-1); rx=.80+ep*.5+.16*min(1,kk*3.2)+.05*math.sin(math.pi*kk)+(.14 if st=='carre' else .05+.35*max(0,(7.2-y)/1.3)*(1 if u>.55 else .2)); rz=.98+ep*.6+.10*min(1,kk*3)-(.25*max(0,(7.9-y)) if st=='carre' else .12*max(0,7.9-y)); rr=1+.035*math.sin(j*1.7)+.02*math.sin(j*3.9+k*.3)
                    v.append([math.sin(an)*rx*rr*.86,y+.05*math.sin(j*2.3)*(k/(n-1)),.2+math.cos(an)*rz*rr*(.92 if abs(an2)>1.6 else .75)])
            v=np.array(v); f=[[k*m+j,k*m+j+1,(k+1)*m+j+1,(k+1)*m+j] for k in range(n-1) for j in range(m-1)]
            Xr=v.copy(); e0=CAN[np.unique([a for f_ in faces('body',lambda c,w:c[1]>7.9) for a in f_])]; e1=X[np.unique([a for f_ in faces('body',lambda c,w:c[1]>7.9) for a in f_])]; sc=(e1.max(0)-e1.min(0))/(e0.max(0)-e0.min(0)); Xr=e1.mean(0)+(v-e0.mean(0))*sc
            W=np.zeros((len(v),len(NOMS))); z=ss(7.1,5.9,v[:,1])*.75; W[:,NOMS.index('tete')]=1-z; W[:,NOMS.index('torse')]=z; q=Part(Xr,v,W,f,4); P.append(q); r=Part(Xr-normales(Xr,f)*.05,v,W,[g_[::-1] for g_ in f],4); P.append(r)
        if st=='chignon':
            n,m=14,20; c0=X[np.argmin(CAN[:,2]+1e3*(np.abs(CAN[:,1]-8.35)>.1)+1e3*(np.abs(CAN[:,0])>.15))]+[0,.05,-.18]; v=[c0+np.array([math.sin(t)*math.cos(u)*.46,math.cos(t)*.42,math.sin(t)*math.sin(u)*.36])*(1+.06*math.sin(u*5+t*4)) for t in np.linspace(0,math.pi,n) for u in np.arange(m)*2*math.pi/m]; f=[[a*m+b,a*m+(b+1)%m,(a+1)*m+(b+1)%m,(a+1)*m+b] for a in range(n-1) for b in range(m)]
            W=np.zeros((len(v),len(NOMS))); W[:,NOMS.index('tete')]=1; P.append(Part(np.array(v),np.array(v)*[1,1,1],W,f,4))
    # --- accessoires
    def rigide(v,f,id,os_='tete'):
        W=np.zeros((len(v),len(NOMS))); W[:,NOMS.index(os_)]=1; P.append(Part(np.array(v,float),np.array(v,float),W,f,id))
    def tore(c,rx,ry,r,id,n=26,m=6,z=lambda a:0):
        v=[];
        for a in np.arange(n)*2*math.pi/n:
            for b in np.arange(m)*2*math.pi/m: v.append(c+np.array([(rx+r*math.cos(b))*math.cos(a),(ry+r*math.cos(b))*math.sin(a),r*math.sin(b)+z(a)]))
        rigide(v,[[a*m+b,((a+1)%n)*m+b,((a+1)%n)*m+(b+1)%m,a*m+(b+1)%m] for a in range(n) for b in range(m)],id)
    def barre(a,b,r,id,os_='tete'):
        a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); u=np.cross(d,[0,1,.1]); u/=np.linalg.norm(u); w=np.cross(d,u); v=[q+(u*math.cos(t)+w*math.sin(t))*r for q in(a,b) for t in np.arange(6)*math.pi/3]; rigide(v,[[k,(k+1)%6,6+(k+1)%6,6+k] for k in range(6)],id,os_)
    ey=[X[np.unique([a[0] for f in F[f'helper-{c}-eye'] for a in f])] for c in'lr']; e=[q.mean(0) for q in ey]
    if s.get('lunettes'):
        for k,q in enumerate(e): tore(q+[0,-.03,.27],.205,.155,.016,7,z=lambda a:-.05*abs(math.cos(a)) )
        nz=e[0][2]+.27; barre([e[0][0]-.2,e[0][1]+.02,nz],[e[1][0]+.2,e[1][1]+.02,nz],.015,7)
        for k,q in enumerate(e): si=np.sign(q[0]); barre([q[0]+si*.2,q[1]+.02,nz-.04],[si*(abs(X[(OR>.3)&(CAN[:,0]*si>0)][:,0]).mean()+.0),q[1]+.0,T['tete'][2]-.1],.014,7)
    if s.get('casquette'):
        top=X[:,1].max(); c=np.array([0,top-.62,X[np.argmax(X[:,1])][2]+.05]); R=1.03*(X[CAN[:,1]>8.4][:,0].max())+.08; Rz=R*1.22; pr=[(0,1.0),(.28,1.02),(.42,1.30),(.50,1.36),(.62,1.28),(.74,.7),(.78,0.01)]; m=36; v=[c+np.array([math.cos(a)*R*q,h+.12*math.sin(a)*(q>1.1),math.sin(a)*Rz*q*(.97)]) for h,q in pr for a in np.arange(m)*2*math.pi/m]; rigide(v,[[a*m+b,(a+1)*m+b,(a+1)*m+(b+1)%m,a*m+(b+1)%m] for a in range(len(pr)-1) for b in range(m)],10)
        v=[]; A=np.linspace(.35,math.pi-.35,18)
        for r_ in(0,1):
            for a in A: v.append(c+np.array([math.cos(a)*R*(1+.02*r_),.03-.26*r_*math.sin(a),math.sin(a)*Rz*1.0+r_*.5*math.sin(a)]))
        n=len(A); f=[[k,k+1,n+k+1,n+k] for k in range(n-1)]; rigide(v,f,3); rigide([q-[0,.025,0] for q in v],[g_[::-1] for g_ in f],3)
    if s.get('plaque'):   # insigne doré
        i=np.argmin(np.linalg.norm(P[[q.id for q in P].index(1)].C-np.array([.95,5.1,1.2]),axis=1)); q=P[[q.id for q in P].index(1)]; c=q.X[i]; n_=normales(q.X,q.f)[i]; u=np.cross([0,1,0],n_); u/=np.linalg.norm(u); w=np.cross(n_,u); pts=[(0,.2),(.14,.13),(.15,-.05),(0,-.2),(-.15,-.05),(-.14,.13)]; v=[c+n_*.05+u*a+w*b for a,b in pts]+[c-n_*.03+u*a*1.1+w*b*1.1 for a,b in pts]; rigide(v,[[0,3,2,1],[0,5,4,3]]+[[k,(k+1)%6,6+(k+1)%6,6+k] for k in range(6)],11,'torse')
    return P,T,X
# ---------------------------------------------------------------- peinture
def mel(a,b,t): return a*(1-t[:,None])+np.asarray(b,'f4')*t[:,None]
def peindre(s,P,id,E):
    """P : positions canoniques des texels ; renvoie couleur sRGB 0..1 et rugosité."""
    n=len(P); col=np.zeros((n,3),'f4'); ru=np.full(n,.85,'f4'); x,y,z=P.T; ten=s['tenue']; fe=s['genre']=='female'; H=lambda h:np.array([int(h[i:i+2],16)/255 for i in(1,3,5)],'f4')
    m=id==0
    if m.any():
        p=P[m]; X,Y,Z=p.T; ax=np.abs(X); c=np.tile(H(s['peau']),(m.sum(),1)); k=fbm(p,3.2)-.5; c*=(1+k*.16)[:,None]; c*=(1+(bruit(p,38)-.5)*.07)[:,None]; tet=Y>6.9
        ro=np.array([1.02,.80,.76]); g=np.exp(-(((ax-.46)/.2)**2+((Y-7.72)/.17)**2))*.45+np.exp(-((ax/.13)**2+((Y-7.68)/.13)**2))*.4; c*=1-(1-ro)*(g*(Z>.6))[:,None]
        orb=np.exp(-(((ax-.29)/.2)**2+((Y-8.1)/.12)**2))*(Z>.9); c*=1-.22*orb[:,None]
        cern=np.exp(-(((ax-.28)/.15)**2+((Y-7.95)/.035)**2))*(Z>.9)*ss(30,60,np.array(float(s['age']))); c*=1-.16*cern[:,None]
        ride=ss(38,65,np.array(float(s['age']))); pl=np.exp(-((ax-(.2+.35*(7.7-Y)))/.022)**2)*ss(7.3,7.4,Y)*ss(7.72,7.6,Y)*(Z>1); c*=1-.2*ride*pl[:,None]
        for yy in(8.56,8.64,8.72): c*=1-.05*ride*(np.exp(-((Y-yy-.02*np.cos(X*4))/.012)**2)*(ax<.42)*(Z>.9))[:,None]
        ba=s.get('barbe',0)
        if ba: bz=ss(7.62,7.5,Y+.0*ax)*ss(6.75,6.95,Y)*ss(.35,.75,Z)+ss(7.9,7.6,Y)*ss(.62,.72,ax)*ss(.2,.5,Z)*ss(1.1,.9,Z)*.8; mo=np.exp(-((Y-7.53)/.045)**2)*ss(.34,.2,ax)*(Z>1.2); bz=np.clip(np.maximum(bz,mo),0,1)*ba*(.65+.6*bruit(p*[1,.35,1],42)); c=mel(c,H(s['cheveux']['c'])*.8 if ba>.5 else np.array([.16,.15,.16]),np.clip(bz,0,.93)*(1-np.clip(E[m]*1.6,0,1)))
        lv=np.clip(E[m]*1.4-.15,0,1)*(Z>1.2); lc=H(s.get('levres','#9a5a4c')); c=mel(c,lc*(.9+.2*bruit(p*[3,.5,1],16))[:,None],lv*(.85 if fe else .5)); c*=1-.45*(np.exp(-((Y-7.395)/.012)**2)*(ax<.27)*(Z>1.3))[:,None]
        # sourcils
        u=(ax-.10)/.43; yb=8.315+.075*np.sin(np.clip(u,0,1)*2.2)-.03*np.clip(u,0,1)**3; ep=(.036 if not fe else .023)*s.get('sourcils',1)*(1-.55*np.clip(u,0,1)); sb=np.exp(-((Y-yb)/ep)**2)*ss(-.02,.06,u)*ss(1.03,.85,u)*(Z>.7); sb*=.55+.75*bruit(np.stack([X*55+Y*30,Y*14,Z],1),1.); c=mel(c,H(s['cheveux'].get('sb',s['cheveux']['c']))*.75,np.clip(sb*1.15,0,.95))
        nar=np.exp(-(((ax-.075)/.032)**2+((Y-7.60)/.02)**2))*(Z>1.3); c*=1-.65*np.clip(nar,0,1)[:,None]
        if s['cheveux']['style'] not in('chauve','cagoule'): h=cheveux_ligne(p,s['cheveux'].get('recul',0)); t=ss(-.10,.07,h+(bruit(p*[4,1,4],9)-.5)*.1)*(Y>7.3); c=mel(c,H(s['cheveux']['c'])*.7,t*.95)
        elif s['cheveux']['style']=='chauve': t=ss(-.1,.2,cheveux_ligne(p))*.28*s.get('tondu',1); c=mel(c,[.12,.11,.11],t)
        c[E[m]<-.5]=np.array([.24,.075,.07])
        c*=(1-.3*ss(7.0,6.6,Y)*tet-.12*ss(7.2,6.9,Y))[:,None]; r=.52+.1*k
        mains=ax>3.5; ongle=0; c*=np.where(mains,.96+.1*bruit(p,12),1)[:,None]
        if s['cheveux']['style']=='cagoule': t=(tet|(Y>6.2))&(ax<2)&~((np.abs(Y-8.1)<.16)&(ax<.56)&(Z>.8)); c[t]=H('#15171b')*(.8+.4*bruit(p[t]*[1,3,1],20))[:,None]; r=np.where(t,.95,r)
        if s.get('gants'): c[mains]=H('#17181b')*(.8+.4*bruit(p[mains],8))[:,None]
        col[m]=c; ru[m]=r
    m=(id==1)
    if m.any():
        p=P[m]; X,Y,Z=p.T; ax=np.abs(X); h=ten['haut']; base=H(ten['c']); f=fbm(p*[1,.55,1],1.7,4)-.5; tr=(bruit(p,60)-.5); bras=ss(1.75,2.2,ax)*(Y>2.4); c=np.tile(base,(m.sum(),1)); ve=h in('costume','manteau','blouson','tailleur'); bV=ten.get('v',3.6); r=np.full(m.sum(),.9)
        if ten.get('rayures'): c*=(1+.22*(np.abs(((X+Z*.4)*3.2)%1-.5)<.045))[:,None]
        if h=='pull': c*=(1+.13*np.sin(Y*55))[:,None]; c*=(1-.22*ss(1.75,1.7,Y)*(np.sin(np.arctan2(X,Z)*60)>0))[:,None]
        c*=(1+f*.45+tr*.16)[:,None]
        co=h!='capuche' and h!='pull'
        if h in('chemise','uniforme'):
            bd=np.exp(-((X-.13)/.012)**2)*(Z>.2)*(Y<6.7); c*=(1-.35*bd)[:,None]
            for yy in np.arange(2.3,6.6,.62): b=((X)**2+(Y-yy)**2<.045**2)&(Z>.3); c[b]=base*.6+.25
            q=(Z>.4)&(np.abs(ax-.95)<.42)&(np.abs(Y-4.75)<.48); bo=q&((np.abs(np.abs(ax-.95)-.40)<.015)|(np.abs(Y-4.29)<.015)|(np.abs(Y-5.0)<.02)); c[bo]*=.6
            if h=='uniforme': cr=(Z>.2)&(ax<.11)&(Y<6.75)&(Y>2.4); c[cr]=H('#0c1120')*(.9+.2*f[cr])[:,None]; ec=(ax>1.75)&(ax<2.25)&(np.abs(Y-5.35)<.34)&(Z>-.2); c[ec]=H('#b8923a')*.8
            if ten.get('cravate'): cv=(Z>.2)&(ax<np.where(Y>6.45,.14,.10+.05*np.clip((6.4-Y)/4,0,1)))&(Y<6.8)&(Y>2.2); c[cv]=H(ten['cravate'])*(1+f[cv]*.5+.16*(np.sin((X[cv]+Y[cv])*22)>.5))[:,None]
            if ten.get('bretelles'): bt=np.abs(ax-.85+.12*(Y-4)*(Z<0))<.11; c[bt]=H('#3b2a20')
        if ve:
            vl=Vlarg(Y,bV); d=ax-vl; av=Z>.15; dedans=av&(d<0)&(Y>bV)&(ax<1.2); ch=H(ten.get('chemise','#d9dbdc')); c[dedans]=ch*(1+f[dedans]*.22+tr[dedans]*.05)[:,None]
            cr=ten.get('cravate')
            if cr: cv=dedans&(ax<np.where(Y>6.42,.15,.095+.05*np.clip((6.4-Y)/3,0,1))); c[cv]=H(cr)*(1+f[cv]*.5+.18*(np.sin((X[cv]+Y[cv])*24)>.4))[:,None]; r[cv]=.6; bo=dedans&(np.abs(ax-np.where(Y>6.42,.15,.095+.05*np.clip((6.4-Y)/3,0,1)))<.025); c[bo]*=.72
            elif h!='blouson': bd=dedans&(np.abs(X-.06)<.012); c[bd]*=.75
            kv=dedans&(np.abs(d)<.12); c[kv]*=(1-.38*(1-np.abs(d[kv])/.12))[:,None]
            if h!='blouson':
                lr=.40*np.clip((Y-bV)/(5.9-bV),0,1)**.7*np.where(Y>5.95,.75,1); lap=av&(d>=0)&(d<lr)&(Y>bV)&(Y<6.75); c[lap]*=1.13; bl=av&(np.abs(d-lr)<.022)&(Y>bV)&(Y<6.75); c[bl]*=.66; cran=av&(np.abs(Y-5.95-(ax-.6)*.25)<.02)&(d>.12)&(d<.42); c[cran]*=.66
                pli=av&(Y<=bV)&(np.abs(X-.16-.02*(bV-Y))<.018); c[pli]*=.5
                for yy in([bV-.15,bV-.95] if h!='manteau' else [bV-.1,bV-1.1,bV-2.1]): b=av&((X-.02)**2+(Y-yy)**2<.055**2); c[b]=base*.45+.04
                q=av&(np.abs(ax-1.12)<.42)&(np.abs(Y-(1.35 if h!='manteau' else .9)-.1*(ax-1.1))<.13); bo=q&((np.abs(np.abs(ax-1.12)-.40)<.02)|(np.abs(np.abs(Y-(1.35 if h!='manteau' else .9)-.1*(ax-1.1))-.11)<.02)); c[bo]*=.55
                if h!='manteau': q=av&(np.abs(X-1.0)<.28)&(np.abs(Y-5.0-.12*(X-1))<.05); c[q]*=.72
            else:
                r[:]=.5; zi=av&(ax<.03)&(Y<=bV); c[zi]=H('#8a8d90'); co_=(np.abs(d)<.2)&av&(Y>6.0); c[co_&(d>0)]*=1.2; bas=Y<1.72; c[bas]*=(.8+.25*np.sin(np.arctan2(X,Z)*70)[bas])[:,None]
            man=(ax>4.40); c[man]=ch*.92
        if h=='capuche': c[(Z>.2)&(ax<.02)&(Y<6.6)]=H('#777a7d'); q=(Z>.2)&(np.abs(np.abs(ax-.75)-.42)<.02)&(np.abs(Y-2.6)<.5); c[q]*=.6
        ac=np.exp(-((ax-1.72)/.28)**2-((Y-4.95)/.5)**2); c*=(1-.35*ac)[:,None]; c*=(1-.18*np.exp(-((Y-1.9)/.3)**2)*(h in('chemise','uniforme')))[:,None]
        ceint=(Y<1.95)&(h in('chemise','uniforme')); c[ceint]=H('#17130f')
        col[m]=c; ru[m]=r
    for k in(2,9):
        m=id==k
        if not m.any(): continue
        p=P[m]; X,Y,Z=p.T; ax=np.abs(X); f=fbm(p*[1,.5,1],1.6,4)-.5; b=H(ten.get('cb','#2b2d33')) if k==2 else np.array([.10,.09,.095]) if ten.get('bas_noir',1) else H(s['peau']); c=np.tile(b,(m.sum(),1))*(1+f*.45+(bruit(p,55)-.5)*(.16 if k==2 else .03))[:,None]
        if k==2 and ten.get('bas')!='jupe':
            pl=np.exp(-((ax-1.55)/.03)**2)*(Z>.1)*(Y<.5); c*=(1+.16*pl)[:,None]; c*=(1-.08*np.exp(-((ax)/.35)**2)*(Y<1.1))[:,None]; kn=np.exp(-((Y+3.1)/.5)**2); c*=(1-.05*kn)[:,None]
            if ten.get('jean'): c*=(1+.22*np.exp(-((ax-1.5)/.4)**2)*ss(1,-1,Y)*ss(-6,-3,Y)*(Z>0))[:,None]
            if ten['haut']=='uniforme': c[(np.abs(X)>1.8)&(Y<1)&(np.abs(Z-.2)<.12)]=H('#0a0f1c')
            c[(Y>1.75)&(Y<2.02)]=H('#17130f'); bo=(Y>1.77)&(Y<2.0)&(ax<.14)&(Z>0); c[bo]=H('#a09a88')
        col[m]=c; ru[m]=.88 if k==2 else .6
    m=id==3
    if m.any(): p=P[m]; c=H(ten.get('chaussures','#1c1512'))*(1+(fbm(p,4)-.5)*.5)[:,None]; c[p[:,1]<-8.1]*=.4; col[m]=c; ru[m]=.38
    m=id==4
    if m.any():
        p=P[m]; X,Y,Z=p.T; a=np.arctan2(X,Z+.15); e=np.arctan2(Y-8.2,np.hypot(X,Z-.1)); st=s['cheveux']['style']; me=bruit(np.stack([a*(11+6*(Y>8.7)),e*1.1,a*0+3],1),2.4)*.5+bruit(np.stack([a*32,e*1.6,a*0],1),2.)*.5
        if st=='boucle': me=fbm(p,7,3)
        b=H(s['cheveux']['c']); c=b*(.5+me*1.05)[:,None]; gr=s['cheveux'].get('gris',0)
        if gr: t=np.clip(gr*(1.2-.8*ss(8.3,8.9,Y))+(me-.5)*.8,0,1); c=mel(c,np.array([.52,.52,.52])*(.6+me*.7)[:,None],t)
        c*=(.72+.4*ss(8.0,9.1,Y))[:,None]; col[m]=c; ru[m]=.55
    m=id==5
    if m.any(): col[m]=np.array([.80,.77,.68])*(.85+.2*bruit(P[m],9))[:,None]; ru[m]=.3
    m=id==6
    if m.any():
        d=P[m]; t=np.arccos(np.clip(d[:,2],-1,1)); an=np.arctan2(d[:,1],d[:,0]); c=np.tile(np.array([.83,.80,.77],'f4'),(m.sum(),1)); c*=(1-.25*ss(.6,1.4,t))[:,None]; ir=H(s.get('yeux','#4a3424')); fi=bruit(np.stack([an*9,t*3,t*0],1),1.); R=.50
        k=t<R; c[k]=ir*(.55+.8*fi[k]+.25*ss(.2,.45,t[k]))[:,None]; b=(t>R-.07)&(t<R+.03); c[b]*=.35; c[t<.2]=.012; c*=(1-.35*ss(.15,.75,d[:,1]))[:,None]; col[m]=c; ru[m]=.08
    for k,h,r in((7,s.get('lunettes') if isinstance(s.get('lunettes'),str) else '#181614',.3),(8,'#14100e',.9),(10,'#141b2e',.85),(11,'#c79a35',.28)):
        m=id==k; col[m]=H(h); ru[m]=r
    return np.clip(col,0,1),np.clip(ru,.05,1)
# ---------------------------------------------------------------- export
LIB=ctypes.CDLL('/home/claude/v2/perso/raster.so'); fp_=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); ip_=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
def exporter(nom,s,S=2048):
    import cv2
    bpy.ops.wm.read_factory_settings(use_empty=True); P,T,X=construire(s); sol=min(p.X[:,1].min() for p in P); n0=0; V=[];C=[];W=[];FF=[];ID=[];E=[];MO={k:[] for k in('bouche','clin','sourire','colere','triste')}
    for p in P:
        V.append(p.X);C.append(p.C);W.append(p.W);E.append(p.E);FF+=[[a+n0 for a in f] for f in p.f];ID+=[p.id]*len(p.f);n0+=len(p.X)
        for k in MO: MO[k].append(p.M.get(k,np.zeros_like(p.X)))
    V=np.vstack(V);C=np.vstack(C);W=np.vstack(W);E=np.concatenate(E);MO={k:np.vstack(v)*.1 for k,v in MO.items()}; V[:,1]-=sol; V*=.1; bl=lambda A:np.stack([A[:,0],-A[:,2],A[:,1]],1)
    me=bpy.data.meshes.new(nom); me.from_pydata(bl(V).tolist(),[],FF); me.shade_smooth(); ob=bpy.data.objects.new(nom,me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
    ID=np.array(ID); me.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(70),island_margin=.0,correct_aspect=True); bpy.ops.object.mode_set(mode='OBJECT')
    # plus de place pour le visage
    ls=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_start',ls); lt=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_total',lt); lv=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',lv); U=np.zeros(len(me.loops)*2,'f4'); me.uv_layers[0].data.foreach_get('uv',U); U=U.reshape(-1,2); fl=np.repeat(np.arange(len(ls)),lt)
    ec={0:2.6,6:1.5,5:.8,8:.7,7:.6,4:1.,3:.8,2:.75,9:.5,1:1.15}; U*=np.array([ec.get(i,1) for i in ID])[fl][:,None]; me.uv_layers[0].data.foreach_set('uv',U.ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True,margin=.002); bpy.ops.object.mode_set(mode='OBJECT'); me.uv_layers[0].data.foreach_get('uv',U:=U.ravel()); U=U.reshape(-1,2)
    tri=[];tid=[]
    for a,n,i in zip(ls,lt,ID):
        for k in range(1,n-1): tri+=[a,a+k,a+k+1]; tid.append(i)
    tri=np.array(tri); at=np.hstack([C,E[:,None]]).astype('f4')[lv[tri]]; u=np.ascontiguousarray(U[tri],'f4'); tid=np.array(tid,'i4'); out=np.zeros((S*S,4),'f4'); ido=np.full(S*S,-1,'i4'); at=np.ascontiguousarray(at); LIB.raster(len(tid),fp_(u),fp_(at),4,ip_(tid),S,fp_(out),ip_(ido)); idd=np.where(ido<-1,-2-ido,ido); k=idd>=0
    img=np.zeros((S*S,3),'f4'); rug=np.full(S*S,.9,'f4'); c,r=peindre(s,out[k,:3],idd[k],out[k,3]); img[k]=c; rug[k]=r; img=(img.reshape(S,S,3)*255).astype('u1'); vide=(~k).reshape(S,S).astype('u1')
    dil=cv2.dilate(img,np.ones((7,7),'u1')); img[vide>0]=dil[vide>0]; pt=f'/tmp/{nom}_c.png'; cv2.imwrite(pt,img[::-1,:,::-1]); orm=np.zeros((S,S,3),'u1'); orm[...,1]=(rug.reshape(S,S)*255); orm=cv2.resize(orm[::-1],(S//2,S//2)); cv2.imwrite(f'/tmp/{nom}_r.png',orm[:,:,::-1])
    mt=bpy.data.materials.new('corps'); mt.use_nodes=True; n=mt.node_tree.nodes; l=mt.node_tree.links; b=n['Principled BSDF']; t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(pt); l.new(t.outputs[0],b.inputs['Base Color']); t2=n.new('ShaderNodeTexImage'); t2.image=bpy.data.images.load(f'/tmp/{nom}_r.png'); t2.image.colorspace_settings.name='Non-Color'; se=n.new('ShaderNodeSeparateColor'); l.new(t2.outputs[0],se.inputs[0]); l.new(se.outputs[1],b.inputs['Roughness']); mt.use_backface_culling=False; me.materials.append(mt)
    ar=bpy.data.armatures.new('squelette'); ao=bpy.data.objects.new('squelette',ar); bpy.context.scene.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT'); tb={k:bl(((v-[0,sol,0])*.1)[None])[0] for k,v in T.items()}; EB={}
    for k in NOMS: e=ar.edit_bones.new(k.replace('.','_')); e.head=tb[k]; e.tail=Vector_(tb[k],.08); EB[k]=e
    for k,(p,_) in OS.items():
        if p: EB[k].parent=EB[p]
    bpy.ops.object.mode_set(mode='OBJECT'); W[W<.02]=0; W/=np.maximum(W.sum(1,keepdims=True),1e-6)
    for j,k in enumerate(NOMS):
        vg=ob.vertex_groups.new(name=k.replace('.','_')); i=np.nonzero(W[:,j])[0]
        for a in i: vg.add([int(a)],float(W[a,j]),'REPLACE')
    ob.parent=ao; md=ob.modifiers.new('a','ARMATURE'); md.object=ao; ob.shape_key_add(name='Basis')
    for k,d in MO.items():
        sk=ob.shape_key_add(name=k); sk.data.foreach_set('co',(bl(V+d)).ravel()); sk.value=0
    return ob,ao
def Vector_(h,d): return (h[0],h[1],h[2]+d)
