import uproot, numpy as np, sys, json
N="/Users/matan/Desktop/CMS_delivary_13_Dec/MC/"
summ=uproot.open(N+"CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc.root")
s=uproot.open(N+"per_sample/CMS_Run2016GH_MC-ST_s-channel_4f_leptonDecays-amcatnlo-pythia8-rec64635_16p393invfb_build2026-11-29_tailskept2026-12-12_mc.root")
tot=0;tot64=0;rows=[]
for k in summ.keys(cycle=False):
    if summ[k].classname.startswith("TH1"):
        a=summ[k].values().sum(); b=s[k].values().sum() if k in s else 0.0
        tot+=a; tot64+=b; rows.append((b/a if a>0 else 0,k,a,b))
rows.sort(reverse=True)
print("overall share %.4f%%  n_hist %d"%(100*tot64/tot,len(rows)))
for r in rows[:8]: print("%.3f%%  %s  nominal=%.1f  64635=%.2f"%(100*r[0],r[1],r[2],r[3]))
print("hists with share>1%%: %d, >5%%: %d"%(sum(r[0]>0.01 for r in rows),sum(r[0]>0.05 for r in rows)))
