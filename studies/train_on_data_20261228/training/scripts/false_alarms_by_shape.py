"""Which held-out shapes give the false alarms (Z > 5, no signal)? Made after the results, for information only. Usage: script RUN_FOLDER"""
import numpy as np,sys,collections,re
R=sys.argv[1]; S='heldout'
pz=np.load(f'{R}/prediction_152430741/test/{S}/percent_with_signal_0.0/pred_z.npy',allow_pickle=True)
nm=np.load(f'{R}/merged/test/{S}/percent_with_signal_0.0/names.npy',allow_pickle=True).reshape(-1)
c=collections.Counter();tot=collections.Counter();pos=[];c2=collections.Counter()
for p,x in zip(pz,nm):
    x=re.sub(r'(width_10\.0)_.*',r'\1',str(x)); p=np.asarray(p,float).ravel(); L=len(p); s=int(.1*L); tot[x]+=1
    if p[s:].max()>5: c[x]+=1; pos.append((s+p[s:].argmax())/L)
    if p[int(.2*L):].max()>5: c2[x]+=1
print(len(tot),'shapes; false alarms cut10',sum(c.values()),'in',len(c),'shapes; cut20',sum(c2.values()),'in',len(c2))
for k,v in c.most_common(4): print('  ',v,'of',tot[k],k,'cut20:',c2[k])
print('  position (fraction of range) median',np.median(pos))
