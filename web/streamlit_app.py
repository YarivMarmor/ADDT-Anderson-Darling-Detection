"""ADDT cloud research preview, using unchanged legacy core and transforms."""
from pathlib import Path
import sys
import hashlib
import io
import math
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st
from matplotlib.figure import Figure
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from add_core import analyze
from add_io import default_parameters, transform

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = {
    "Measurement precision change":"data_mu=5_sd=.20 from normal. Acuracy change from 3 to 1 points in 400.txt",
    "Normal-to-Uniform example":"data_mu=100_sd=10 to unif.txt",
}
MODES = ["Normal","Uniform","Exponential"]
MAX_OBSERVATIONS = 2000
MAX_BYTES = 250_000

def parse_data(raw):
    if len(raw)>MAX_BYTES: raise ValueError("File must be at most 250 KB.")
    try: lines = raw.decode("utf-8-sig").splitlines()
    except UnicodeDecodeError: raise ValueError("Use a UTF-8 TXT file.") from None
    vals=[]
    for i, line in enumerate(lines, 1):
        if not line.strip(): continue
        try: v=float(line.strip())
        except ValueError: raise ValueError(f"Non-numeric observation at line {i}.") from None
        if not math.isfinite(v): raise ValueError(f"Non-finite observation at line {i}.")
        vals.append(v)
        if len(vals)>MAX_OBSERVATIONS: raise ValueError("Cloud preview supports up to 2,000 observations.")
    if len(vals)<3: raise ValueError("At least three observations are required.")
    return np.asarray(vals,dtype=float)

def run_analysis(raw, mode, p1, p2, minimum):
    if minimum<1 or minimum*2>len(raw): raise ValueError("Require at least one observation on each side and at most half the sample.")
    if not math.isfinite(p1) or (p2 is not None and not math.isfinite(p2)):
        raise ValueError("Distribution parameters must be finite.")
    if mode==2 and np.any(raw<0):
        raise ValueError("Exponential data must be nonnegative.")
    x = transform(raw,mode,p1,p2)
    # Legacy scores use squares in Uniform and Exponential modes.
    if not np.isfinite(x).all(): raise ValueError("Invalid transformed values.")
    rows = analyze(x,mode)
    df=pd.DataFrame([(r.checkpoint,r.ad_left,r.ad_right,r.ad_difference) for r in rows],columns=["Checkpoint","AD Left","AD Right","AD difference"])
    if not np.isfinite(df.to_numpy()).all(): raise ValueError("Legacy computation produced nonfinite scores.")
    valid = df[df.Checkpoint.between(minimum,len(raw)-minimum)]
    peak = valid.loc[valid["AD difference"].idxmax()]
    return df,int(peak.Checkpoint),float(peak["AD difference"])

def png(df,best,minimum):
    fig=Figure(figsize=(10,5),layout="constrained")
    ax=fig.subplots()
    for metric in ("AD Left","AD Right","AD difference"):
        ax.plot(df.Checkpoint,df[metric],label=metric)
    ax.axvline(best,color="black",linestyle="--",label=f"Peak: {best}")
    ax.axvspan(0,minimum,alpha=.08,color="gray")
    ax.axvspan(len(df)-minimum,len(df),alpha=.08,color="gray")
    ax.set(xlabel="Checkpoint",ylabel="Legacy AD score")
    ax.legend(); ax.grid(alpha=.2)
    buf=io.BytesIO();fig.savefig(buf,format="png",dpi=180)
    return buf.getvalue()

def main():
    st.set_page_config(page_title="ADDT — Anderson–Darling Detection Tool", layout="wide")
    st.title("ADDT — Anderson–Darling Detection Tool")
    st.caption("Legacy VBA research preview · v0.2.1")
    st.markdown("Marmor & Bashkansky (2018) · [Quality Engineering](https://doi.org/10.1080/08982112.2017.1343480)")
    st.info("The maximum AD difference is a descriptive detection score, not a calibrated p-value. The original nonstandard formulas are retained. Use non-sensitive data only.")
    with st.sidebar:
        source = st.selectbox("Data source",list(EXAMPLES)+["Upload TXT file"])
        if source=="Upload TXT file":
            f=st.file_uploader("One numeric observation per line",type=["txt"])
            data=f.getvalue() if f is not None and f.size<=MAX_BYTES else None
            if f is not None and f.size>MAX_BYTES: st.error("File must be at most 250 KB.")
        else: data=(ROOT/"examples"/EXAMPLES[source]).read_bytes()
        mode=MODES.index(st.selectbox("Distribution",MODES))
        if source in EXAMPLES:
            st.caption("Reference example: Normal for precision change; Uniform for Normal-to-Uniform.")
        if data is None:
            st.session_state.pop("saved",None)
            st.stop()
        try:
            raw=parse_data(data)
            # The desktop formats automatically estimated parameters to 15 significant figures.
            a,b=default_parameters(raw,mode)
            a=float(f"{a:.15g}")
            b=float(f"{b:.15g}") if b is not None else None
            if not math.isfinite(a) or (b is not None and not math.isfinite(b)): raise ValueError("Nonfinite estimated parameters.")
        except (ValueError,ArithmeticError) as exc:
            st.error(str(exc));st.session_state.pop("saved",None);st.stop()
        sig0=(hashlib.sha256(data).hexdigest(),mode)
        st.caption(f"{len(raw):,} observations · mean {np.mean(raw):.6g} · sample SD {np.std(raw,ddof=1):.6g}")
        manual=st.checkbox("Edit estimated parameters")
        if manual:
            # Reset parameter widgets when the dataset or distribution changes.
            if st.session_state.get("param_context")!=sig0:
                st.session_state["p1"]=a
                st.session_state["p2"]=b if b is not None else 0.
                st.session_state["param_context"]=sig0
            a=st.number_input(["Mean (μ)","Lower bound (a)","Scale / mean"][mode],key="p1",format="%.15g")
            if mode!=2: b=st.number_input(["SD (σ)","Upper bound (b)"][mode],key="p2",format="%.15g")
        else:
            st.session_state.pop("param_context",None)
            st.write(f"{['Mean','Lower bound','Scale'][mode]}: {a:.8g}")
            if b is not None: st.write(f"{['SD','Upper bound'][mode]}: {b:.8g}")
        minimum=st.number_input("Minimum observations per side",1,len(raw)//2,min(20,len(raw)//2),key=f"min_{sig0[0]}")
        run=st.button("Run analysis",type="primary")
    signature=(sig0,a,b,minimum)
    if st.session_state.get("saved") and st.session_state.saved[0]!=signature: st.session_state.pop("saved")
    st.subheader("Observation sequence")
    st.line_chart(pd.DataFrame({"Observation":raw},index=pd.RangeIndex(1,len(raw)+1,name="Index")))
    if run:
        try:
            with st.spinner("Computing legacy scores…"):
                df,best,score=run_analysis(raw,mode,a,b,minimum)
            st.session_state.saved=(signature,df,best,score)
        except (ValueError,ArithmeticError) as exc:
            st.session_state.pop("saved",None);st.error(str(exc))
    if st.session_state.get("saved"):
        _,df,best,score=st.session_state.saved
        c1,c2=st.columns(2)
        c1.metric("Peak valid checkpoint",best)
        c2.metric("Maximum AD difference",f"{score:.6f}")
        st.caption(f"Valid checkpoints: {minimum}–{len(raw)-minimum}. The final empty-right checkpoint is not eligible.")
        line=alt.Chart(df).transform_fold(["AD Left","AD Right","AD difference"],as_=["Metric","Score"]).mark_line().encode(x="Checkpoint:Q",y=alt.Y("Score:Q",title="Legacy AD score"),color="Metric:N",tooltip=["Checkpoint:Q","Metric:N",alt.Tooltip("Score:Q",format=".6g")])
        rule=alt.Chart(pd.DataFrame({"Checkpoint":[best]})).mark_rule(strokeDash=[5,4],color="black").encode(x="Checkpoint:Q",tooltip=["Checkpoint:Q"])
        # Plot all original scores, including ineligible endpoints; mark the valid maximum.
        st.altair_chart((line+rule).properties(height=350).interactive(),width="stretch")
        a1,a2=st.columns(2)
        a1.download_button("Export CSV",df.to_csv(index=False).encode("utf-8-sig"),"ADD_results.csv","text/csv")
        a2.download_button("Download graph (PNG)",png(df,best,minimum),"ADD_graph.png","image/png")
        with st.expander("Checkpoint scores"): st.dataframe(df,hide_index=True)
    with st.expander("Method and limitations"):
        st.markdown("Original legacy core and parameter transforms are unchanged. The right-hand Normal formula and handling of extreme CDF values are nonstandard; full workbook validation remains pending. This tool does not provide a significance test. Cloud limits: 2,000 observations and 250 KB per upload. Negative inputs are rejected for Exponential mode. [Original Windows app and source](https://github.com/YarivMarmor/ADDT-Anderson-Darling-Detection).")

if __name__=="__main__": main()
