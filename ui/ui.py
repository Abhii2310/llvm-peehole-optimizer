"""
ui/ui.py - Polished, presentation-ready Streamlit UI for LLVM Peephole Optimizer
- Removes CLI block
- Adds side-by-side view, metrics, colored diff, download & copy buttons
- Robust local package import
"""

import os
import sys
from pathlib import Path
import difflib
import time
import html
import streamlit.components.v1 as components

# Ensure project root (one level above ui/) is on sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import streamlit as st
from peephole.transform import apply_simple_rules

# ---------------------------
# Small helpers
# ---------------------------
def safe_read_bytes(uploaded):
    try:
        return uploaded.getvalue().decode()
    except Exception:
        return uploaded.getvalue().decode("utf-8", errors="replace")

def count_ops(ir: str):
    ops = {"mul": 0, "add": 0, "shl": 0, "ret": 0}
    for line in ir.splitlines():
        s = line.strip()
        if s.startswith("%") or s.startswith(";") or s == "":
            # simple token find
            if " mul " in s or s.startswith("%") and " mul " in s:
                ops["mul"] += 1
            if " add " in s:
                ops["add"] += 1
            if " shl " in s:
                ops["shl"] += 1
            if s.startswith("ret ") or " ret " in s:
                ops["ret"] += 1
    return ops

def format_ops(ops):
    return " • ".join([f"{k}: {v}" for k, v in ops.items()])

def make_copy_button(id_name: str, text: str, label: str = "Copy"):
    """Return an HTML button that copies `text` to clipboard (via JS)."""
    safe = html.escape(text)
    html_button = f"""
    <div style="display:flex; gap:6px;">
      <button id="{id_name}" style="
        background:#0b5cff; color:#fff; border-radius:6px; padding:6px 10px; border:none;
        font-weight:600; cursor:pointer;">
        {label}
      </button>
      <span id="{id_name}-msg" style="margin-left:8px;color:#9aa0a6;font-size:13px;"></span>
    </div>
    <script>
      const btn = document.getElementById("{id_name}");
      btn.addEventListener("click", async () => {{
        try {{
          await navigator.clipboard.writeText(`{safe}`);
          document.getElementById("{id_name}-msg").innerText = "copied!";
          setTimeout(()=>{{document.getElementById("{id_name}-msg").innerText = "";}},1200);
        }} catch (e) {{
          document.getElementById("{id_name}-msg").innerText = "copy failed";
        }}
      }});
    </script>
    """
    return html_button

def unified_diff_html(orig: str, opt: str):
    """Return HTML for a colored unified diff (green/red)."""
    diff = list(difflib.unified_diff(orig.splitlines(), opt.splitlines(),
                                     fromfile="original.ll", tofile="optimized.ll", lineterm=""))
    if not diff:
        return "<div style='color:#9aa0a6'>No differences — IR already optimized.</div>"
    # Build lines with color
    html_lines = []
    for line in diff:
        esc = html.escape(line)
        cls = ""
        if line.startswith("+") and not line.startswith("+++"):
            cls = "background:#163b1d; color:#b7f0c2;"  # greenish
        elif line.startswith("-") and not line.startswith("---"):
            cls = "background:#3b1414; color:#f5b3b3;"  # reddish
        elif line.startswith("@@"):
            cls = "color:#9ad7ff; font-weight:700;"  # blue region header
        else:
            cls = "color:#cbd5e1;"
        html_lines.append(f"<div style='padding:2px 6px; font-family:monospace; {cls}'>{esc}</div>")
    return "<div style='border-radius:8px; padding:6px; background:#0f1720;'>" + "\n".join(html_lines) + "</div>"

# ---------------------------
# Page config and header
# ---------------------------
st.set_page_config(page_title="LLVM Peephole Optimizer — Demo", layout="wide")
st.markdown(
    """
    <style>
    .big-title {font-size:34px; font-weight:800; color: #e6eef8; margin-bottom:6px;}
    .subtitle {color:#b6c2d1; margin-bottom:18px;}
    .card {background:#0d1116; border-radius:10px; padding:14px; box-shadow: 0 6px 18px rgba(0,0,0,0.6);}
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown('<div class="big-title">LLVM Peephole Optimizer <></div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Smart LLVM IR Optimizer — automatically detects tiny inefficiencies and transforms them into fast, optimized code in real time.</div>', unsafe_allow_html=True)

# ---------------------------
# Top controls area (left controls + right metrics)
# ---------------------------
col_left, col_right = st.columns([1.2, 0.8])

with col_left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Controls")
    c1, c2 = st.columns([1,1])
    with c1:
        load_sample = st.button("Load sample (tests/sample.ll)", key="load_sample", help="Load the provided sample IR")
    with c2:
        uploaded_file = st.file_uploader("Upload a .ll file", type=["ll"], help="Drag & drop or browse a LLVM IR (.ll) file")

    st.markdown("**Run / Export**")
    run = st.button("Run Peephole Optimization", key="run_opt", help="Apply transformations and show before/after")
    st.markdown("</div>", unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Quick Metrics")
    sample_path = Path(PROJECT_ROOT) / "tests" / "sample.ll"
    if sample_path.exists():
        st.write("Sample: found")
    else:
        st.write("Sample: not found")
    # placeholders for dynamic metrics
    metric_placeholder = st.empty()
    download_placeholder = st.empty()
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------
# Load / Determine IR content
# ---------------------------
original_ir = "; No IR loaded. Use 'Load sample' or upload a file.\n"
if uploaded_file is not None:
    original_ir = safe_read_bytes(uploaded_file)
elif load_sample:
    if sample_path.exists():
        original_ir = sample_path.read_text()
    else:
        original_ir = "; sample.ll not found in tests/ — please add it or upload a file\n"
else:
    # initial auto-load sample if available
    if sample_path.exists():
        original_ir = sample_path.read_text()

# nice card for original
st.write("")
st.markdown('<div class="card">', unsafe_allow_html=True)
st.subheader("Original IR")
st.code(original_ir, language="text")
st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------
# Run transformation & show results
# ---------------------------
optimized_ir = ""
edits = 0
start = None
end = None
if run:
    start = time.time()
    try:
        optimized_ir, edits = apply_simple_rules(original_ir)
    except Exception as e:
        st.error(f"Error running transforms: {e}")
        optimized_ir = original_ir
        edits = 0
    end = time.time()

    # Save optimized to tests/ (safe)
    out_path = Path(PROJECT_ROOT) / "tests" / "optimized_from_ui.ll"
    try:
        out_path.write_text(optimized_ir)
        save_msg = f"Saved to: {out_path}"
    except Exception as e:
        save_msg = f"Could not save: {e}"

    # update metrics
    orig_ops = count_ops(original_ir)
    opt_ops = count_ops(optimized_ir)
    metric_placeholder.metric("Edits made", edits)
    metric_placeholder.write(f"Time: {end - start:.3f}s")
    metric_placeholder.write(f"Original ops — {format_ops(orig_ops)}")
    metric_placeholder.write(f"Optimized ops — {format_ops(opt_ops)}")
    # download button
    download_placeholder.download_button("Download optimized .ll", data=optimized_ir, file_name="optimized.ll", mime="text/plain")

# ---------------------------
# Side-by-side Original / Optimized IR
# ---------------------------
st.write("")
st.markdown('<div class="card">', unsafe_allow_html=True)
st.subheader("Before → After (side-by-side)")
left_col, right_col = st.columns([1,1])

with left_col:
    st.markdown("**Original**")
    st.code(original_ir, language="text")
    # copy button for original
    components.html(make_copy_button("copy-orig", original_ir, label="Copy Original"), height=40)

with right_col:
    st.markdown("**Optimized**")
    if optimized_ir:
        st.code(optimized_ir, language="text")
        components.html(make_copy_button("copy-opt", optimized_ir, label="Copy Optimized"), height=40)
    else:
        st.info("No optimized result yet. Click 'Run Peephole Optimization'.")

st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------
# Colored unified diff
# ---------------------------
if optimized_ir:
    st.write("")
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Unified Diff (Original → Optimized)")
    diff_html = unified_diff_html(original_ir, optimized_ir)
    components.html(diff_html, height=320, scrolling=True)
    st.markdown(f"<div style='color:#9aa0a6; margin-top:8px'>{html.escape(save_msg)}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------
# Final tips (removed CLI block as requested)
# ---------------------------
st.write("")
st.markdown(
    "<div style='padding:10px; border-radius:8px; background:#071824; color:#bcd6e6'>"
    "<strong>Presentation tip:</strong> click <em>Load sample</em>, then <em>Run Peephole Optimization</em>. "
    
    "</div>",
    unsafe_allow_html=True
)

# End of UI
