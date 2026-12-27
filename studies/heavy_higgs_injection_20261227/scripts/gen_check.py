import json,sys,zlib,numpy as np,uproot,pathlib
S=sys.argv[1]; R=pathlib.Path.home()/'Research/heavy_higgs_raw_20261227/nanoaod'
out={}
for rid,M in ((43165,500),(43225,800)):
    md=json.load(open(f'{S}/rec_{rid}.json'))['metadata']; n=0; ms=[]; neg=0; bad=0; nA=0; sw=0
    for f in [x for i in md['_file_indices'] for x in i['files']]:
        p=R/f['uri'].split('/')[-1]; b=p.read_bytes(); ad='adler32:%08x'%zlib.adler32(b)
        assert ad==f['checksum'] and len(b)==f['size'],(p,ad,f['checksum'])
        t=uproot.open(p)['Events']; a=t.arrays(['genWeight','GenPart_pdgId','GenPart_mass','GenPart_genPartIdxMother','GenPart_statusFlags'],library='np')
        n+=len(a['genWeight']); neg+=int((a['genWeight']<0).sum()); sw+=a['genWeight'].astype(float).sum()
        for q,m,mo,fl in zip(a['GenPart_pdgId'],a['GenPart_mass'],a['GenPart_genPartIdxMother'],a['GenPart_statusFlags']):
            i=np.nonzero((q==36)&((fl>>13)&1==1))[0]
            if len(i)!=1: bad+=1; continue
            nA+=1; ms.append(float(m[i[0]])); d=sorted(q[mo==i[0]].tolist())
            if [x for x in d if abs(x)!=22]!=[-13,13]: bad+=1
    ms=np.array(ms); assert n==md['distribution']['number_events']
    out[rid]=dict(M=M,n_events=n,sum_genWeight=sw,neg_genWeight=neg,events_with_one_A=nA,events_not_A_to_mumu=bad,gen_mass_median=float(np.median(ms)),gen_mass_q16_q84=[float(x) for x in np.quantile(ms,[.16,.84])],gen_mass_iqr_half_eq_BW_gamma_over_2=float(np.subtract(*np.quantile(ms,[.75,.25]))/2),min=float(ms.min()),max=float(ms.max()))
print(json.dumps(out,indent=1)); json.dump(out,open(S+'/gen_check.json','w'),indent=1)
