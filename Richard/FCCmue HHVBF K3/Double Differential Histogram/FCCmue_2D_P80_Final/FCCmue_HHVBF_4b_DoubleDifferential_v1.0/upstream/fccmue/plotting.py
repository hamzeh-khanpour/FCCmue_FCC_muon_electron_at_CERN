"""Offline publication-style figures from exported CSV files only."""
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .common import cfg,label_k,load,sha,write_json

LABELS={"O_Phi":r"$O_\Phi$","O_Theta":r"$O_\Theta$","cosPhi":r"$\cos\Phi$",
        "cosTheta":r"$\cos\Theta$","alpha12":r"$\alpha_{12}$ [rad]","alpha34":r"$\alpha_{34}$ [rad]",
        "mHH":r"$m_{HH}$ [GeV]","pT_HH":r"$p_T(HH)$ [GeV]","yHH":r"$y_{HH}$"}
for k in ("O_Phi","O_Theta","cosPhi","cosTheta"):
    LABELS["abs_"+k]=r"$|"+LABELS[k].strip("$")+"|$"

def read_groups(path):
    groups=defaultdict(list)
    with Path(path).open() as f:
        for r in csv.DictReader(f):
            groups[int(r["pol"]),float(r["kappa3"])].append(r)
    return groups

def series(rows,key):
    return np.array([float(r[key]) if r[key] not in ("",None) else np.nan for r in rows])

def save(fig,out,caption):
    out=Path(out); out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out.with_suffix(".pdf"),bbox_inches="tight")
    fig.savefig(out.with_suffix(".png"),dpi=cfg("plotting")["dpi"],bbox_inches="tight")
    plt.close(fig)
    out.with_suffix(".txt").write_text(caption+"\n")

def overlay(groups,keys,labels,title,obs,out,ratio_panel=True,reference=None):
    if not keys: return
    fig,axs=plt.subplots(2 if ratio_panel else 1,2,figsize=(12,7 if ratio_panel else 4.8),
                         squeeze=False,gridspec_kw={"height_ratios":[3,1]} if ratio_panel else {})
    colors=plt.get_cmap("tab10")
    for j,(key,label) in enumerate(zip(keys,labels)):
        rows=groups[key]
        edges=np.r_[series(rows,"low"),series(rows,"high")[-1]]
        x=(edges[:-1]+edges[1:])/2
        color="black" if key[1]==1 and ratio_panel else colors(j%10)
        for col,(v,a,b,rr,er) in enumerate([
            ("dsigma_fb","mc_error_fb","integration_error_fb","ratio","ratio_error"),
            ("normalized","normalized_mc_error","normalized_integration_error","normalized_ratio","normalized_ratio_error")]):
            y=series(rows,v); e=np.hypot(series(rows,a),series(rows,b))
            axs[0,col].stairs(y,edges,label=label,color=color,lw=1.8)
            axs[0,col].fill_between(edges,np.r_[y-e,(y-e)[-1]],np.r_[y+e,(y+e)[-1]],step="post",color=color,alpha=.11)
            if ratio_panel:
                z=series(rows,rr); ze=series(rows,er)
                axs[1,col].stairs(z,edges,color=color,lw=1.4)
                axs[1,col].fill_between(edges,np.r_[z-ze,(z-ze)[-1]],np.r_[z+ze,(z+ze)[-1]],step="post",color=color,alpha=.10)
    unit=" / GeV" if obs in ("mHH","pT_HH") else " / rad" if obs.startswith("alpha") else ""
    axs[0,0].set_ylabel(r"$d\sigma/dX$ [fb"+unit+"]")
    axs[0,1].set_ylabel(r"$(1/\sigma)\,d\sigma/dX$")
    for col in range(2):
        axs[0,col].set_ylim(bottom=0); axs[0,col].legend(fontsize=8,frameon=False)
        if ratio_panel:
            axs[1,col].axhline(1,color="gray",ls="--",lw=1)
            axs[1,col].set_ylabel("BSM / SM")
            axs[1,col].set_xlabel(LABELS[obs])
        else: axs[0,col].set_xlabel(LABELS[obs])
    for a in axs.flat: a.grid(alpha=.18)
    fig.suptitle(title)
    fig.tight_layout(rect=(0,0,1,.94))
    save(fig,out,title+". Bands combine finite-event and integration uncertainties as independent. Ratios use the SM at the same polarization; undefined denominators are masked. Unit-area shapes use valid in-range bins.")

def heatmap(groups,obs,title,out):
    pols=sorted({p for p,k in groups}); ks=sorted({k for p,k in groups})
    if not pols or not ks: return
    fig,axs=plt.subplots(len(pols),2,figsize=(11,2.6*len(pols)),squeeze=False)
    for i,p in enumerate(pols):
        for col,v in enumerate(("dsigma_fb","normalized_ratio")):
            available=[(k,groups[p,k]) for k in ks if (p,k) in groups]
            rows=available[0][1]
            edges=np.r_[series(rows,"low"),series(rows,"high")[-1]]
            data=np.full((len(ks),len(edges)-1),np.nan)
            for k,r in available: data[ks.index(k)]=series(r,v)
            ax=axs[i,col]
            im=ax.pcolormesh(edges,np.arange(len(ks)+1)-.5,data,shading="flat",cmap="viridis" if col==0 else "coolwarm")
            ticks=list(range(0,len(ks),max(1,len(ks)//6)))
            ax.set_yticks(ticks)
            ax.set_yticklabels([f"{ks[j]:g}" for j in ticks])
            ax.set_ylabel(fr"$\kappa_3$, $P={p}\%$")
            ax.set_xlabel(LABELS[obs])
            fig.colorbar(im,ax=ax,pad=.02,label="fb per unit X" if col==0 else "Shape / SM")
    axs[0,0].set_title("Absolute differential cross section")
    axs[0,1].set_title("Normalized BSM/SM shape ratio")
    fig.suptitle(title);fig.tight_layout(rect=(0,0,1,.98))
    save(fig,out,title+". Every available coupling and polarization is shown; the coupling axis is categorical. Empty cells indicate missing samples or zero SM denominators.")

def cutflow_plot(data,out):
    path=Path(data)/"cutflows.csv"
    if not path.is_file(): return
    groups=defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            if r["step"]=="mass":
                groups[r["energy"],r["channel"],r["selection"]].append(r)
    for (e,c,s),rows in groups.items():
        fig,ax=plt.subplots(figsize=(7,4.8))
        for p in sorted({int(r["pol"]) for r in rows}):
            a=sorted((float(r["kappa3"]),float(r["acceptance"])) for r in rows if int(r["pol"])==p)
            if a:
                x,y=zip(*a); ax.plot(x,y,"o-",label=f"P={p}%")
        ax.set(xlabel=r"$\kappa_3$",ylabel="Selected / inclusive rate",ylim=(0,1.05),title=f"FCC-mue {e} {c} {s}: selection acceptance")
        ax.legend(ncol=2,fontsize=8);ax.grid(alpha=.2)
        save(fig,Path(out)/"acceptance"/e/c/s,f"{e} {c}, {s}: cut acceptance. Numerical cut-flow and errors in cutflows.csv.")

def plot_all(data,out,mode="focused",observables=None,selections=None,channels=None,energies=None):
    data=Path(data);out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    p=cfg("plotting")
    supplementary=load(data/"manifest.json").get("stage")=="supplementary"
    plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"font.family":"DejaVu Sans"})
    count=0
    for file in sorted((data/"histograms").glob("*/*/*/*.csv")):
        e,c,s,name=file.relative_to(data/"histograms").parts
        obs=Path(name).stem
        if obs not in (observables or list(LABELS)[:9]) or s not in (selections or p["selections"]) or c not in (channels or p["channels"]) or e not in (energies or ["E1","E2"]):
            continue
        groups=read_groups(file)
        if not groups:continue
        dest=out/e/c/s/obs
        title=f"FCC-mue | sqrt(s)={1 if e=='E1' else 2} TeV | {c} | {s}"
        heatmap(groups,obs,title,dest/"all_couplings_polarizations")
        for pol in sorted({g[0] for g in groups}):
            keys=sorted([k for k in groups if k[0]==pol],key=lambda z:z[1])
            if mode=="focused":
                keys=[k for k in keys if supplementary or k[1] in p["selected_kappa3"]]
                chunks=[keys] if keys else []
            else:
                non=[k for k in keys if k[1]!=1]
                chunks=[non[i:i+int(p["coupling_group_size"])-1] for i in range(0,len(non),int(p["coupling_group_size"])-1)] or [[]]
                chunks=[([ (pol,1) ] if (pol,1) in groups else [])+v for v in chunks]
            for i,chunk in enumerate(chunks):
                if not chunk:continue
                overlay(groups,chunk,[fr"$\kappa_3={k[1]:g}$" for k in chunk],title+f" | P={pol}%",obs,dest/f"P{pol:03d}_couplings_{i+1}",True)
        kvals=sorted({x[1] for x in groups})
        for k in kvals if mode=="complete" else [k for k in kvals if k in p["polarization_kappa3"]]:
            keys=sorted([a for a in groups if a[1]==k])
            overlay(groups,keys,[f"P={a[0]}%" for a in keys],title+fr" | $\kappa_3={k:g}$",obs,dest/f"k{label_k(k)}_polarizations",False)
        count+=1
    cutflow_plot(data,out)
    if not count:
        raise ValueError("No accepted histogram groups matched plotting filters")
    write_json(out/"plot_metadata.json",{"data_manifest_sha256":sha(data/"manifest.json"),
               "mode":mode,"groups_plotted":count,"filters":{"observables":observables,"selections":selections,"channels":channels,"energies":energies},
               "pdf_count":len(list(out.rglob("*.pdf")))})
