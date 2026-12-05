import importlib.util, json, sys, hashlib
from pathlib import Path
import anndata as ad
import numpy as np
import pandas as pd
import scipy
from scipy import sparse
from scipy.stats import false_discovery_control
from illico.asymptotic_wilcoxon import asymptotic_wilcoxon

# Import the reporter's exact reference function, not a reimplementation.
path=Path("illico-src/tests/test_asymptotic_wilcoxon.py")
spec=importlib.util.spec_from_file_location("upstream_reference_tests",path)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print("SCIPY",scipy.__version__,"REFERENCE",path,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
data=ad.read_h5ad("data/kang_2018.h5ad")
assert {"ctrl","stim"} <= set(data.obs["label"].astype(str))
assert data.X.dtype == np.float32, data.X.dtype
assert data.var_names.is_unique
print("DATA",data.shape,str(data.X.dtype),data.obs["label"].value_counts().to_dict(),flush=True)
def dense(x):
    return x.toarray() if sparse.issparse(x) else np.asarray(x)
def exact(a,b):
    y=np.sort(b)
    return int(np.searchsorted(y,a,"left").sum(dtype=np.int64)+np.searchsorted(y,a,"right").sum(dtype=np.int64))/2
def reference(d, baseline):
    # Bound memory by feature blocks, never alter input values or sample sizes.
    frames=[]
    for start in range(0,d.n_vars,64):
        q=d[:,start:start+64]
        frames.append(mod.scipy_mannwhitneyu(q,"label",baseline,True,"two-sided"))
    return pd.concat(frames)
def by_gene(df,target,baseline,genes,kind):
    # illico includes the reference group in its returned MultiIndex;
    # the SciPy reference explicitly skips it. Validate each contract
    # separately, then select only the named target group.
    assert isinstance(df.index,pd.MultiIndex), type(df.index)
    expected_names=["target","feature"] if kind=="reference" else ["pert","feature"]
    names=list(df.index.names)
    assert names==expected_names, (kind,names)
    group_level=names[0]
    observed=set(df.index.get_level_values(group_level))
    expected_groups={target} if kind=="reference" else {target,baseline}
    assert observed==expected_groups, (kind,names,observed,expected_groups)
    assert df.index.is_unique, "duplicate group/feature pairs"
    for g in observed:
        sub=df.xs(g,level=group_level)
        assert sub.index.name=="feature", sub.index.name
        assert sub.index.is_unique and len(sub)==len(genes)
        assert set(sub.index)==set(genes), ("feature identity mismatch",g)
    aligned=df.xs(target,level=group_level).reindex(genes)
    assert aligned.index.equals(genes), "feature order mismatch"
    assert aligned[["statistic","p_value"]].notna().all().all(), "missing target numerical results"
    return aligned
def adj(p):
    return false_discovery_control(np.asarray(p,dtype=np.float64))
# Exercise real upstream output alignment on two actual features before the
# full run. This changes no full-experiment data or numerical criteria.
probe=data[:,:2].copy()
for baseline,target in (("ctrl","stim"),("stim","ctrl")):
    ref_probe=reference(probe,baseline)
    own_probe=asymptotic_wilcoxon(adata=probe,group_keys="label",reference=baseline,is_log1p=False,
        use_continuity=True,tie_correct=True,n_threads=1,batch_size=16,alternative="two-sided",use_rust=False)
    print("PREFLIGHT",baseline,ref_probe.index.names,own_probe.index.names,
        list(ref_probe.index.get_level_values(0).unique()),list(own_probe.index.get_level_values(0).unique()),flush=True)
    by_gene(ref_probe,target,baseline,probe.var_names,"reference")
    by_gene(own_probe,target,baseline,probe.var_names,"illico")
print("PREFLIGHT_ALIGNMENT_PASS",flush=True)
summary=[]
orders=[np.arange(data.n_obs),np.arange(data.n_obs)[::-1],np.random.default_rng(20261206).permutation(data.n_obs)]
for baseline,target in (("ctrl","stim"),("stim","ctrl")):
    e=[]
    for start in range(0,data.n_vars,64):
        sub=data[:,start:start+64]
        a=dense(sub[sub.obs["label"]==target].X)
        b=dense(sub[sub.obs["label"]==baseline].X)
        e.extend(exact(a[:,j],b[:,j]) for j in range(a.shape[1]))
    e=np.asarray(e,dtype=np.float64)
    frames=[by_gene(reference(data[o,:],baseline),target,baseline,data.var_names,"reference") for o in orders]
    u=np.stack([f.statistic.to_numpy(dtype=np.float64) for f in frames])
    p=np.stack([f.p_value.to_numpy(dtype=np.float64) for f in frames])
    # The reporter's original test demands exact equality of U and 1e-12 relative p.
    # Independently run the actual illico implementation with the same test settings.
    own=asymptotic_wilcoxon(adata=data,group_keys="label",reference=baseline,is_log1p=False,
        use_continuity=True,tie_correct=True,n_threads=1,batch_size=16,alternative="two-sided",use_rust=False)
    if "target" in own.columns and "feature" in own.columns:
        own=own.set_index(["target","feature"])
    own=by_gene(own,target,baseline,data.var_names,"illico")
    iu=own.statistic.to_numpy(dtype=np.float64)
    ip=own.p_value.to_numpy(dtype=np.float64)
    assert np.all(np.isfinite(p)) and np.all(np.isfinite(ip))
    a=np.stack([adj(x) for x in p]); ia=adj(ip)
    expected=np.asarray(e,dtype=np.float32).astype(np.float64)
    mismatch=u!=expected
    delta=np.any(u!=u[0],axis=0)
    pdelta=np.any(p!=p[0],axis=0)
    flip=np.any((p<.05)!=(p[0]<.05),axis=0)
    aflip=np.any((a<.05)!=(a[0]<.05),axis=0)
    def cutoff_diff(values,k):
        order=np.argsort(values,kind="stable")
        if not values[order[k-1]]<values[order[k]]: return None
        return set(order[:k])
    top={}
    for k in (50,100,500,1000):
        groups=[cutoff_diff(v,k) for v in p]
        top[str(k)]=None if any(g is None for g in groups) else [len(groups[0]^g) for g in groups[1:]]
    rec={"baseline":baseline,"target":target,"features":len(e),"calls":int(u.size),
        "rounded_u_mismatch":int(mismatch.sum()),"negative":int((u<0).sum()),
        "permutation_dependent_u":int(delta.sum()),"permutation_dependent_p":int(pdelta.sum()),
        "p_threshold_flip":int(flip.sum()),"bh_threshold_flip":int(aflip.sum()),
        "illico_exact_u_mismatch":int((iu!=e).sum()),
        "reference_exact_u_mismatch":int((u!=e).sum()),
        "reference_p_not_close_to_illico":int((~np.isclose(p,ip,rtol=1e-12,atol=0)).sum()),
        "top_k_symmetric_difference_if_no_boundary_ties":top}
    print("RESULT",json.dumps(rec),flush=True)
    summary.append(rec)
    pd.DataFrame({"gene":data.var_names,"exact_u":e,"illico_u":iu,"illico_p":ip,"illico_bh":ia,
        **{f"u_{i}":u[i] for i in range(3)},**{f"p_{i}":p[i] for i in range(3)},
        **{f"bh_{i}":a[i] for i in range(3)}}).to_csv("receipts/"+baseline+".csv",index=False)
    for j in np.flatnonzero(flip|aflip)[:20]:
        print("WITNESS",data.var_names[j],e[j],u[:,j].tolist(),p[:,j].tolist(),a[:,j].tolist(),flush=True)
Path("receipts/summary.json").write_text(json.dumps(summary,indent=2))
