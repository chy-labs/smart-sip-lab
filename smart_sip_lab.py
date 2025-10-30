# smart_sip_lab.py
# DSP Prime | Smart SIP Lab (3-strategy prototype, fixed)
# Run: streamlit run smart_sip_lab.py

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from math import floor

# ------------------ PAGE SETUP ------------------
st.set_page_config(page_title="DSP Prime | Smart SIP Lab", page_icon="💠", layout="centered")

PRIMARY = "#1b4cd3"  # DSP blue accent

def money(x): return f"₹{x:,.0f}"

st.markdown(
    f"<h2 style='text-align:center;margin-bottom:0'>💠 DSP Prime | Smart SIP Lab</h2>"
    f"<p style='text-align:center;color:#666'>SAP using SIP — Systematic Allocation Philosophy</p>",
    unsafe_allow_html=True
)
st.write("---")

# ------------------ HELPERS ------------------
def monthly_rate(annual):
    return (1 + annual/100.0) ** (1/12.0) - 1.0

def fv_series(contribs, rm):
    M = len(contribs)
    fv = 0.0
    for m, A in enumerate(contribs, start=1):
        fv += A * ((1 + rm) ** (M - m + 1))
    return fv

def build_line_chart(x, series, names, title, ytitle="Value (₹)"):
    fig = go.Figure()
    for s, n in zip(series, names):
        fig.add_trace(go.Scatter(x=list(x), y=s, mode='lines', name=n))
    fig.update_layout(template="plotly_white", title=title,
                      xaxis_title="Month", yaxis_title=ytitle, height=420)
    return fig

# ------------------ STATE MANAGEMENT ------------------
if "section" not in st.session_state:
    st.session_state.section = "home"

home_col1, home_col2, home_col3 = st.columns(3)
with home_col1:
    st.markdown("#### 1) Goal-Linked Step-Up SIP")
    st.caption("Tie SIP to a goal & auto-increase yearly to stay on track.")
    if st.button("Open", key="btn_gl"): st.session_state.section = "gl"
with home_col2:
    st.markdown("#### 2) Volatility-Linked SIP")
    st.caption("Invest more when volatility is high; taper when calm.")
    if st.button("Open", key="btn_vs"): st.session_state.section = "vs"
with home_col3:
    st.markdown("#### 3) Barbell SIP")
    st.caption("Split SIP into stable core + aggressive satellite.")
    if st.button("Open", key="btn_bb"): st.session_state.section = "bb"

section = st.session_state.section

# ================== 1) GOAL-LINKED STEP-UP SIP ==================
if section == "gl":
    st.write("### Goal-Linked Step-Up SIP (GL-SSIP)")
    st.markdown("""
**What it is**  
A SIP tied to a **target corpus & date** that **steps up** annually by a chosen % to reflect income growth and inflation.

**Why it helps**  
Keeps you **on track** for a fixed goal with a rising discipline that mirrors real life.

**Mechanics (math)**  
- Monthly rate: \( r_m = (1+r)^{1/12}-1 \)  
- Yearly step-up \( g \): month m belongs to year \( y=⌊(m-1)/12⌋ \).  
- \( A_m = A_0 (1+g)^y \)  
- \( FV = \sum A_m (1+r_m)^{(M-m+1)} \)

**Downside**  
Bigger debits later; rigidity if assumptions change.
    """)
    st.write("---")
    st.subheader("Calculator")

    c1, c2 = st.columns(2)
    with c1:
        mode = st.radio("Mode", ["Project Corpus from Base SIP", "Solve Base SIP for Target"], index=0)
        years = st.slider("Years to Goal", 1, 30, 10)
        base_sip = st.number_input("Base Monthly SIP (₹)", 1000, 1000000, 50000, 5000,
                                   disabled=(mode == "Solve Base SIP for Target"))
        step_up = st.slider("Annual Step-Up (%)", 0, 30, 10)
    with c2:
        exp_return = st.slider("Expected Annual Return (%)", 4, 20, 12)
        target = st.number_input("Target Corpus (₹)", 100000, 1000000000, 30000000, 1000000)

    M = years * 12
    rm = monthly_rate(exp_return)

    def project_gl(base):
        contribs = [base * ((1 + step_up/100) ** floor((m-1)/12)) for m in range(1, M+1)]
        fv = fv_series(contribs, rm)
        cum = np.cumsum(contribs)
        return fv, contribs, cum

    if mode == "Project Corpus from Base SIP":
        fv, contribs, cum = project_gl(base_sip)
        st.metric("Projected Corpus", money(fv))
        st.metric("Total Invested", money(cum[-1]))
        fig = build_line_chart(list(range(1, M+1)),
                               [cum, np.full(M, target)],
                               ["Total Invested", "Target"], "Path to Target (Invested vs Target)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        lo, hi = 100.0, 2_000_000.0
        for _ in range(40):
            mid = (lo + hi) / 2
            fv_mid, _, _ = project_gl(mid)
            if fv_mid < target: lo = mid
            else: hi = mid
        solved = hi
        fv, contribs, cum = project_gl(solved)
        st.metric("Required Base SIP", money(solved))
        st.metric("Projected Corpus", money(fv))
        fig = build_line_chart(list(range(1, M+1)),
                               [cum, np.full(M, target)],
                               ["Total Invested (with step-up)", "Target"], "Track to Goal")
        st.plotly_chart(fig, use_container_width=True)

    st.caption("Ideal for objective-driven investors who plan for annual increases.")

# ================== 2) VOLATILITY-LINKED SIP ==================
elif section == "vs":
    st.write("### Volatility-Linked SIP (VSIP)")
    st.markdown("""
**What it is**  
A SIP where **monthly contribution rises with market volatility** and tapers when calm.

**Why it helps**  
Systematically buys **more during fear**, improving average cost.

**Mechanics (math)**  
- Normalize vol series \\( \\hat v_m∈[0,1] \\)  
- \\( A_m=A_0(1+s\\hat v_m) \\)  
- FV uses monthly compounding.

**Downside**  
Higher debits in stressed markets — plan liquidity.
    """)
    st.write("---")
    st.subheader("Calculator")

    c1, c2 = st.columns(2)
    with c1:
        base = st.number_input("Base Monthly SIP (₹)", 1000, 500000, 50000, 5000)
        years = st.slider("Horizon (Years)", 1, 30, 10)
    with c2:
        exp_return = st.slider("Expected Annual Return (%)", 4, 20, 12)
        sensitivity = st.slider("Sensitivity to Volatility (%)", 0, 50, 20)

    M = years * 12
    rm = monthly_rate(exp_return)
    np.random.seed(42)
    raw_vol = 20 + 10*np.sin(np.linspace(0, 6*np.pi, M)) + np.random.normal(0, 2, M)
    raw_vol = np.clip(raw_vol, 10, 45)
    vhat = (raw_vol - raw_vol.min()) / (raw_vol.max() - raw_vol.min() + 1e-9)

    contribs_vs = base * (1 + (sensitivity/100)*vhat)
    contribs_fixed = np.full(M, base)
    fv_vs = fv_series(contribs_vs, rm)
    fv_fx = fv_series(contribs_fixed, rm)
    cum_vs, cum_fx = np.cumsum(contribs_vs), np.cumsum(contribs_fixed)

    c3, c4 = st.columns(2)
    with c3:
        st.metric("Vol-Linked Corpus", money(fv_vs))
        st.metric("Total Invested", money(cum_vs[-1]))
    with c4:
        st.metric("Fixed SIP Corpus", money(fv_fx))
        st.metric("Total Invested", money(cum_fx[-1]))

    st.plotly_chart(build_line_chart(list(range(1, M+1)),
                                     [cum_fx, cum_vs],
                                     ["Invested (Fixed)", "Invested (Vol-Linked)"],
                                     "Cumulative Contributions"),
                    use_container_width=True)
    st.plotly_chart(build_line_chart(list(range(1, M+1)),
                                     [raw_vol],
                                     ["Volatility Index"],
                                     "Synthetic Volatility (for demo)",
                                     ytitle="Index"),
                    use_container_width=True)
    st.caption("Ideal for market-savvy investors seeking a rules-based contrarian approach.")

# ================== 3) BARBELL SIP ==================
elif section == "bb":
    st.write("### Barbell SIP (BSIP)")
    st.markdown("""
**What it is**  
Split monthly SIP into **stable core** and **aggressive satellite** allocations.

**Why it helps**  
Balances **capital preservation** with **asymmetric upside**.

**Mechanics (math)**  
- Weight \(w\) to core, \(1-w\) to satellite.  
- Separate monthly compounding at returns \(r_c,r_a\).  
- Optional annual rebalance.

**Downside**  
Tracking error vs pure equity in bull runs; some complexity.
    """)
    st.write("---")
    st.subheader("Calculator")

    c1, c2 = st.columns(2)
    with c1:
        base = st.number_input("Monthly SIP (₹)", 1000, 1000000, 100000, 10000)
        years = st.slider("Horizon (Years)", 1, 30, 10)
        core_weight = st.slider("Core Weight (%)", 0, 100, 60)
    with c2:
        core_ret = st.slider("Core Expected Annual Return (%)", 2, 12, 7)
        sat_ret = st.slider("Satellite Expected Annual Return (%)", 6, 25, 15)
        rebalance = st.checkbox("(Advanced) Annual rebalance corpus", False)

    M = years * 12
    rc_m = monthly_rate(core_ret)
    ra_m = monthly_rate(sat_ret)

    core_contrib = base * (core_weight/100)
    sat_contrib  = base - core_contrib
    core_corpus = sat_corpus = 0.0
    cum, fv = [], []

    for m in range(1, M+1):
        core_corpus = (core_corpus + core_contrib) * (1 + rc_m)
        sat_corpus  = (sat_corpus  + sat_contrib)  * (1 + ra_m)
        if rebalance and (m % 12 == 0):
            total = core_corpus + sat_corpus
            core_corpus = total * (core_weight/100)
            sat_corpus  = total - core_corpus
        cum.append(base * m)
        fv.append(core_corpus + sat_corpus)

    st.metric("Projected Corpus", money(fv[-1]))
    st.metric("Total Invested", money(cum[-1]))
    st.plotly_chart(build_line_chart(list(range(1, M+1)),
                                     [cum, fv],
                                     ["Total Invested", "Projected Corpus"],
                                     "Barbell Projection"),
                    use_container_width=True)
    st.caption("Ideal for investors seeking stability plus selective aggression.")

# ================== HOME FALLBACK ==================
else:
    st.info("Select a strategy to open its explainer and calculator.")
    st.caption("This prototype runs offline (no market data). Synthetic series used for demo only.")
