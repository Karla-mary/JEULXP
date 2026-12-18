"""Débruite la lumière précalculée et l'enregistre."""
import sys,json,os,numpy as np,cv2,pyoidn
O='/home/claude/v2/decor/out/'; D='/home/claude/v2/jeu/web/decors/'
for n in sys.argv[1:]:
    a=np.load(f'/tmp/lm_{n}.npy').astype('f4'); a=np.clip(a,0,60); r=np.ascontiguousarray(pyoidn.denoise(a,hdr=True,filter_type='RTLightmap')); e=float(np.clip(np.percentile(r[r.sum(2)>0],99.3),1,5)); v=np.clip(r/e,0,1); s=np.where(v<=.0031308,v*12.92,1.055*v**(1/2.4)-.055); cv2.imwrite(D+n+'_lumiere.jpg',(s[::-1,:,::-1]*255+.5).astype('u1'),[1,92]); j=json.load(open(O+n+'.json')); j['echelle']=e; json.dump(j,open(D+n+'.json','w'),ensure_ascii=False); os.system(f'cp {O}{n}.glb {D}'); print(n,a.shape,'echelle',round(e,2))
