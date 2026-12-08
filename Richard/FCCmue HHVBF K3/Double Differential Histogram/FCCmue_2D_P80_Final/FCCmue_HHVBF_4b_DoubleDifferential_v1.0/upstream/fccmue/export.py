"""Compact numerical export, channel combination and uncertainty covariance."""
import csv
import math
from collections import defaultdict
from pathlib import Path
import numpy as np
from .common import ROOT,cfg,load,write_csv,write_json,label_k,sha
from .analysis import hist_statistics,normalized,select_rate
from .workflow import collect

def rates(items,s,o):
    """Combine independent channels in absolute cross-section space."""
    h=items[0]["histograms"][s][o]
    edges=np.array(h["edges"])
    n=len(edges)-1
    sums=np.zeros(n); mc=np.zeros((n,n)); integration=mc.copy()
    extras={k:0. for k in h["extra"]}; selected=0.
    for r in items:
        q=r["histograms"][s][o]
        if q["edges"]!=h["edges"]: raise ValueError("Incompatible histogram edges")
        x,c,i=hist_statistics(q,r["total"],r["sigma_fb"],r["sigma_error_fb"])
        sums+=x; mc+=c; integration+=i
        for k,y in q["extra"].items():
            extras[k]+=r["sigma_fb"]*y[1]/r["total"][1]
        selected+=r["sigma_fb"]*r["cutflow"][s]["mass"][1]/r["total"][1]
    if not math.isclose(float(sums.sum())+sum(extras.values()),selected,rel_tol=1e-8,abs_tol=1e-12):
        raise ValueError("Bin sum + undefined/tails != selected rate")
    shape,smc=normalized(sums,mc)
    _,sint=normalized(sums,integration)
    return dict(edges=edges,y=sums,mc=mc,integration=integration,shape=shape,
                shape_mc=smc,shape_int=sint,extras=extras,selected=selected)

def ratio(n,d,cn,cd,same=False):
    valid=(d>0)&np.isfinite(n)&np.isfinite(d)
    y=np.full_like(n,np.nan)
    cov=np.full_like(cn,np.nan)
    ix=np.where(valid)[0]
    if len(ix):
        y[ix]=n[ix]/d[ix]
        if same:
            cov[np.ix_(ix,ix)]=0
        else:
            D=1/d[ix]; N=-n[ix]/d[ix]**2
            cov[np.ix_(ix,ix)]=cn[np.ix_(ix,ix)]*np.outer(D,D)+cd[np.ix_(ix,ix)]*np.outer(N,N)
    return y,cov

def err(c):
    return np.sqrt(np.maximum(np.diag(c),0))

def textval(x):
    if isinstance(x,(float,np.floating)) and not math.isfinite(x):
        return ""
    return x

def export_group(records,out,energy,channel,selection,obs,covariance=False):
    """Numerical CSV for all available P,k, plus optional covariance matrices."""
    ds={key:rates(values,selection,obs) for key,values in records.items()}
    rows=[]; covariance_data={}
    for (pol,k),r in sorted(ds.items()):
        e=r["edges"]; width=np.diff(e); n=len(width)
        y=r["y"]; mc=r["mc"]; it=r["integration"]; norm=r["shape"]
        ref=ds.get((pol,1))
        if ref is not None:
            ry,rc=ratio(y,ref["y"],mc+it,ref["mc"]+ref["integration"],k==1)
            rn,rnc=ratio(norm,ref["shape"],r["shape_mc"]+r["shape_int"],ref["shape_mc"]+ref["shape_int"],k==1)
        else:
            ry=rn=np.full(n,np.nan);rc=rnc=np.full((n,n),np.nan)
        me,ie=err(mc),err(it); sme,sie=err(r["shape_mc"]),err(r["shape_int"])
        re,rne=err(rc),err(rnc)
        for i in range(n):
            row=dict(energy=energy,channel=channel,selection=selection,observable=obs,pol=pol,kappa3=k,
                bin=i,low=e[i],high=e[i+1],sigma_bin_fb=y[i],dsigma_fb=y[i]/width[i],
                mc_error_fb=me[i]/width[i],integration_error_fb=ie[i]/width[i],
                normalized=norm[i]/width[i],normalized_mc_error=sme[i]/width[i],
                normalized_integration_error=sie[i]/width[i],ratio=ry[i],ratio_error=re[i],
                normalized_ratio=rn[i],normalized_ratio_error=rne[i],
                selected_sigma_fb=r["selected"],inrange_sigma_fb=float(y.sum()),
                undefined_sigma_fb=r["extras"]["undefined"],underflow_sigma_fb=r["extras"]["underflow"],
                overflow_sigma_fb=r["extras"]["overflow"])
            rows.append({a:textval(b) for a,b in row.items()})
        if covariance:
            key=f"P{pol:03d}_k{label_k(k)}"
            covariance_data.update({key+"_rate_mc":mc,key+"_rate_integration":it,
                    key+"_shape_mc":r["shape_mc"],key+"_shape_integration":r["shape_int"],
                    key+"_ratio_total":rc,key+"_shape_ratio_total":rnc})
    p=Path(out)/"histograms"/energy/channel/selection/(obs+".csv")
    write_csv(p,rows)
    if covariance_data:
        c=Path(out)/"covariances"/energy/channel/selection/(obs+".npz")
        c.parent.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(c,**covariance_data)

def export(eos,stage,out,allow_partial=False,covariance=False):
    report=collect(eos,stage,"analysis")
    if report["status"]!="COMPLETE" and not allow_partial:
        raise ValueError("Analysis incomplete; use --allow-partial only for deliberately partial/pilot outputs")
    if not report["accepted"]: raise ValueError("No validated analyses")
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    grouped=defaultdict(dict)
    summary=[]; flows=[]; allrefs=[]
    prod={r["job"]["id"]:r for r in collect(eos,stage)["accepted"]}
    accepted=list(report["accepted"])
    if stage=="supplementary":
        # Join each supplementary benchmark to the *matching* production SM
        # at the same energy/channel/polarization. No fit interpolation for shapes.
        sm=collect(eos,"baseline","analysis")
        smrows=[r for r in sm["accepted"] if r["job"]["kappa3"]==1]
        have={(r["job"]["energy"],r["job"]["channel"],r["job"]["pol"]) for r in smrows}
        need={(r["job"]["energy"],r["job"]["channel"],r["job"]["pol"]) for r in accepted}
        if need-have and not allow_partial:
            raise ValueError("Missing matching baseline SM analyses for supplementary ratios")
        accepted+=smrows
        prod.update({r["job"]["id"]:r for r in collect(eos,"baseline")["accepted"] if r["job"]["kappa3"]==1})
    for item in accepted:
        r=load(item["path"]); j=r["job"]; key=(j["pol"],j["kappa3"])
        grouped[(j["energy"],j["channel"])][key]=[r]
        p=prod[j["id"]]["result"]
        summary.append(dict(job_id=j["id"],energy=j["energy"],channel=j["channel"],pol=j["pol"],kappa3=j["kappa3"],events=j["events"],
                    sigma_HH_fb=p.get("stable",{}).get("sigma_fb",""),
                    sigma_HH_error_fb=p.get("stable",{}).get("error_fb",""),
                    raw_decayed_fb=p["decayed"]["sigma_fb"],physical_4b_fb=r["sigma_fb"],
                    physical_4b_integration_error_fb=r["sigma_error_fb"],
                    pairing_efficiency=r["pairing"]["correct"]/r["pairing"]["total"],
                    ambiguous_pairings=r["pairing"]["ambiguous"],scalar_azimuth_pass=r["scalar_azimuth"]["pass"]))
        dst=out/"sufficient_statistics"/(j["id"]+".json")
        write_json(dst,r)
        allrefs.append(dict(job=j,analysis_sha256=item["sha256"],production_payload_sha256=prod[j["id"]]["payload_sha256"],analysis_file=str(dst.relative_to(out))))
    for e in cfg("physics")["energies"]:
        cc=grouped.get((e,"CC"),{}); nc=grouped.get((e,"NC"),{})
        for k in cc.keys()&nc.keys(): grouped[(e,"TOTAL")][k]=cc[k]+nc[k]
    for (energy,channel),records in sorted(grouped.items()):
        for (pol,k),items in sorted(records.items()):
            for s in cfg("cuts"):
                for stage_name in ("enter","pt","eta","dr","mass"):
                    vals=[select_rate(r["cutflow"][s][stage_name],r["total"],r["sigma_fb"],r["sigma_error_fb"]) for r in items]
                    rate=sum(v[0] for v in vals)
                    flows.append(dict(energy=energy,channel=channel,pol=pol,kappa3=k,selection=s,step=stage_name,
                                      n_selected=sum(r["cutflow"][s][stage_name][0] for r in items),
                                      sigma_fb=rate,mc_error_fb=math.hypot(*(v[1] for v in vals)),
                                      integration_error_fb=math.hypot(*(v[2] for v in vals)),
                                      acceptance=rate/sum(r["sigma_fb"] for r in items)))
        for s in cfg("cuts"):
            for o in cfg("binning"):
                export_group(records,out,energy,channel,s,o,covariance)
    write_csv(out/"cross_sections.csv",summary)
    write_csv(out/"cutflows.csv",flows)
    write_json(out/"manifest.json",{"stage":stage,"project_namespace":report["project_namespace"],"expected":report["expected"],"validated":report["validated"],
               "complete":report["status"]=="COMPLETE","analysis_signature":report["analysis_signature"],
               "production_signature":report["production_signature"],"entries":allrefs,
               "covariances_written":covariance,
               "normalization":"Absolute bin rates include the physical BR once. Normalized distributions use in-range valid bins; tails/undefined accounted separately. Direct pilot uses raw generator rate only.",
               "covariance":"Sufficient statistics preserve bin counts, sumw, sumw2 and total; covariance functions in fccmue.analysis and fccmue.export. Ratio uncertainties include independent numerator/denominator; common denominator correlations between different BSM ratios recoverable from denominator covariance."})
    return out

def covariance_from_export(out,energy,channel,selection,obs):
    """Recompute full bin covariance matrices offline from compact statistics."""
    out=Path(out); records=defaultdict(list)
    for p in sorted((out/"sufficient_statistics").glob("*.json")):
        r=load(p);j=r["job"]
        if j["energy"]==energy and (channel=="TOTAL" or j["channel"]==channel):
            records[(j["pol"],j["kappa3"])].append(r)
    if channel=="TOTAL": records={k:v for k,v in records.items() if {r["job"]["channel"] for r in v}=={"CC","NC"}}
    if not records: raise ValueError("No matching statistics")
    export_group(records,out,energy,channel,selection,obs,True)
