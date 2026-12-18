"""Textures répétables du jeu : gris (multipliées par la couleur du matériau) + relief."""
import numpy as np, cv2
S='/home/claude/v2/jeu/web/textures/'; rng=np.random.default_rng(4)
def bruit(n,b,sx=1,sy=1):
    f=np.hypot(np.fft.fftfreq(n)[:,None]*n*sy,np.fft.rfftfreq(n)[None]*n*sx); a=np.where(f>0,1/np.maximum(f,1)**b,0); z=np.fft.irfft2(np.fft.rfft2(rng.standard_normal((n,n)))*a,(n,n)); z-=z.min(); return (z/z.max()).astype('f4')
def sauve(nom,c,h,force=2.,q=84):
    c=np.clip(c,0,1); c=c if c.ndim==3 else np.repeat(c[...,None],3,2); cv2.imwrite(S+nom+'.jpg',(c[...,::-1]*255).astype('u1'),[1,q]); g=cv2.copyMakeBorder(h.astype('f4'),2,2,2,2,cv2.BORDER_WRAP); dx=cv2.Sobel(g,-1,1,0,ksize=3)[2:-2,2:-2]*force; dy=cv2.Sobel(g,-1,0,1,ksize=3)[2:-2,2:-2]*force; n=np.stack([-dx,dy,np.ones_like(dx)],2); n/=np.linalg.norm(n,axis=2,keepdims=True); cv2.imwrite(S+nom+'_n.jpg',((n*.5+.5)[...,::-1]*255).astype('u1'),[1,q])
n=1024; y,x=np.mgrid[0:n,0:n]/n
# brique : 1.92 m x 1.92 m, 8 briques x 24 rangs
r=np.floor(y*24); u=x*8+(r%2)*.5; v=y*24; c=np.floor(u)%8; du=np.minimum(u%1,1-u%1)*.24; dv=np.minimum(v%1,1-v%1)*.08; d=np.minimum(du,dv); w=bruit(n,1.2); b=np.clip((d-.004-w*.003)/.004,0,1); t=rng.random((24,8))[r.astype(int),c.astype(int)]; g=.62+.5*t+(bruit(n,.7)-.5)*.5; col=np.stack([g,g*(.94+.08*t),g*(.92+.1*(1-t))],2); m=np.array([.95,1.35,1.75])*(.75+.4*w[...,None]); sauve('brique',col*b[...,None]+m*(1-b[...,None])*.55,b*.8+w*.3*b,2.2)
# parquet : 2.4 m x 1.92 m
r=np.floor(y*16); dec=rng.random(16)[r.astype(int)]; u=x*2+dec; c=np.floor(u)%2; t=rng.random((16,2))[r.astype(int),c.astype(int)]; d=np.minimum(np.minimum(u%1,1-u%1)*1.2,np.minimum(y*16%1,1-y*16%1)*.12); jo=np.clip(d/.0022,0,1); fi=bruit(n,1.1,1.,.05); f2=bruit(n,.6,1.,.03); g=(.62+.42*t+(fi-.5)*.75+(f2-.5)*.45); sauve('parquet',g*(.25+.75*jo),jo*.5+f2*.12,1.6)
# carrelage : 2 m, 4x4
t=rng.random((4,4))[(y*4).astype(int),(x*4).astype(int)]; d=np.minimum(np.minimum(x*4%1,1-x*4%1),np.minimum(y*4%1,1-y*4%1))*.5; jo=np.clip(d/.004,0,1); g=.82+.12*t+(bruit(n,1.5)-.5)*.35+(bruit(n,.3)-.5)*.2; sauve('carrelage',g*(.45+.55*jo),jo*.4,1.4)
n=512; y,x=np.mgrid[0:n,0:n]/n
w=bruit(n,1.6); sauve('platre',.86+(w-.5)*.32+(bruit(n,.4)-.5)*.1,bruit(n,.7)*.5,.8)
w=bruit(n,1.5); sauve('beton',.8+(w-.5)*.65+(bruit(n,.5)-.5)*.25,bruit(n,.8)*.6,1.1)
w=bruit(n,.35); sauve('asphalte',.75+(w-.5)*1.1+(bruit(n,1.7)-.5)*.7,w,2.6)
w=bruit(n,1.1,1.,.05); sauve('bois',.8+(w-.5)*.9+(bruit(n,.5,1.,.03)-.5)*.5,w*.5,1.)
w=bruit(n,.8); sauve('cuir',.85+(bruit(n,1.6)-.5)*.5,w,2.4)
w=bruit(n,.9,1,.06); sauve('metal',.9+(bruit(n,1.7)-.5)*.45+(w-.5)*.12,w*.2,.5)
z=bruit(n,.5); mo=.5+.5*np.sin(x*2*np.pi*4)*np.sin(y*2*np.pi*4); mo2=.5+.5*np.cos(x*2*np.pi*12)*np.cos(y*2*np.pi*12); sauve('tapis',.72+(z-.5)*.6+(mo-.5)*.16-(mo2>.86)*.06,z,2.5)
# ville floue derrière les fenêtres
n=512; im=np.zeros((n,n,3),'f4'); gy=np.linspace(1,0,n)[:,None,None]; im[:]=np.array([.66,.72,.80])*(.75+.35*gy)
for k,(h0,c0) in enumerate(((.62,.60),(.45,.47),(.30,.36))):
    X=0
    while X<n:
        W=int(rng.integers(26,70)); H=int(n*(h0+rng.uniform(-.14,.12))); t=np.array([c0*1.0,c0*1.04,c0*1.12])*rng.uniform(.9,1.1); im[n-H:,X:X+W]=t
        for yy in range(n-H+8,n,13):
            for xx in range(X+5,min(X+W-5,n-3),10):
                if rng.random()<.8: im[yy:yy+6,xx:xx+4]=t*(.72 if rng.random()<.88 else 1.7)
        X+=W
cv2.imwrite(S+'ville.jpg',(np.clip(cv2.GaussianBlur(im,(0,0),2.4),0,1)[...,::-1]*255).astype('u1'),[1,82])
