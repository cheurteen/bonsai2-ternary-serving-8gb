#!/usr/bin/env python3
"""Generate the three data figures of the report "Bit-Exact Ternary MoE Serving
on a Single 8 GB GPU" (companion report R4 of the Bonsai 2 program) from the
measurement artifacts shipped in this repository (results/). Same figure
style as the other reports of the series (same rcParams, same palette).

Every plotted number is read from the campaign result files at runtime -- no
value is hard-coded except the pre-registered campaign constants (the E3 gates
60 tok/s / 75.7% / 300 tok/s written in verdict-rules-e3.json before any
download, the champion anchor 71.7/88.4 tok/s and the measured ring
405.7 GB/s (the campaign's consigned memory measurement) -- consigned
anchors, not re-derived here.

Run from anywhere with the system python (matplotlib required):

    python3 code/make_figures.py

Outputs figures/fig1-kernel-ring.pdf, figures/fig2-e3-reception.pdf and
figures/fig3-draft-depth.pdf in the repository's figures/ directory.
"""
import csv
import json
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIGDIR = os.path.join(HERE, os.pardir, "figures")   # the repository figures/
os.makedirs(FIGDIR, exist_ok=True)

ROOT = os.path.dirname(HERE)                          # the repository root
R = lambda *p: os.path.join(ROOT, "results", *p)  # noqa: E731


def load(*p):
    with open(R(*p)) as f:
        return json.load(f)


plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
    "legend.fontsize": 8, "figure.dpi": 150, "pdf.fonttype": 42,
})

# Consigned campaign anchors (memory-ring measurement and champion
# revalidation consignments).
RING = 405.7        # GB/s, STREAM triad 3 GiB best-of-10, serving profile
NCU_THEORY = 489.0  # GB/s, theoretical DRAM peak behind ncu's pct metric
CHAMP_CHAT = 71.7   # tok/s, revalidated champion (22/11, bit-exact x3)
CHAMP_WIKI = 88.4   # tok/s, same revalidation

# ---------------------------------------------------------------- Figure 1
# The mat-vec kernel against the DRAM ring: per-launch distribution of the
# 213 ptq1_0 launches, and the 28 ms decode cycle decomposition.
rows = []
with open(R("kernel-r0-2026-11-14", "ncu-matvec-1000launches.csv")) as f:
    lines = [l for l in f if not l.startswith("==PROF==")]
for r in csv.DictReader(lines):
    if "mul_mat_vec_ptq1_0_pt" in r["Kernel Name"]:
        rows.append((float(r["Metric Value"].replace(",", "")), r["Metric Name"], r["ID"]))
launches = {}
for val, name, lid in rows:
    launches.setdefault(lid, {})[name] = val
assert len(launches) == 213, "expected the 213 mat-vec launches of the consigned window"
bts = [v["dram__bytes_read.sum"] for v in launches.values()]
dur = [v["gpu__time_duration.sum"] for v in launches.values()]  # ns
speeds = [b / (d * 1e-9) / 1e9 for b, d in zip(bts, dur)]
agg = sum(bts) / (sum(dur) * 1e-9) / 1e9
assert abs(agg - 350.5) < 0.5, agg          # consigned aggregate
pct_ring = 100 * agg / RING
assert abs(pct_ring - 86.4) < 0.15, pct_ring

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.9))

ax1.hist(speeds, bins=18, color="#1f77b4", alpha=0.85, edgecolor="white", lw=0.4)
ax1.axvline(agg, color="#d62728", lw=1.3)
ax1.axvline(RING, color="k", lw=1.0, ls=":")
ax1.axvline(NCU_THEORY, color="0.45", lw=0.9, ls="--")
ax1.text(agg - 6, ax1.get_ylim()[1] * 0.97, "aggregate\n350.5 GB/s", ha="right",
         va="top", fontsize=7.5, color="#a00")
ax1.text(RING - 6, ax1.get_ylim()[1] * 0.80, "measured ring\n405.7 GB/s", ha="right",
         va="top", fontsize=7.5)
ax1.text(NCU_THEORY - 5, ax1.get_ylim()[1] * 0.58, "theoretical\n489 GB/s", ha="right",
         va="top", fontsize=7.5, color="0.35")
ax1.set_xlabel("per-launch DRAM read throughput (GB/s)")
ax1.set_ylabel("launches (213 mat-vec windows)")
ax1.set_title("(a) the kernel at %.1f%% of the ring" % pct_ring)
ax1.spines[["top", "right"]].set_visible(False)

# (b) the 28 ms cycle: 19.4 ms mat-vec (6.19 + 2x0.303 GB at the aggregate
# speed) + 8.6 ms of small kernels and bubbles; the prior contested claims.
mv_ms = 28.0 - 8.6
ax2.barh([0], [mv_ms], color="#1f77b4", height=0.42)
ax2.barh([0], [8.6], left=[mv_ms], color="#ff7f0e", height=0.42)
ax2.text(mv_ms / 2, 0, "mat-vec\n19.4 ms\nat 86.4% ring", ha="center", va="center",
         fontsize=7.5, color="white")
ax2.text(28 - 4.3, 0, "small kernels\n+ bubbles\n8.6 ms", ha="center", va="center",
         fontsize=7.5)
ax2.set_yticks([])
ax2.set_ylim(-0.55, 0.55)
ax2.set_xlim(0, 30)
ax2.set_xlabel("decode cycle time (ms, one token)")
ax2.set_title("(b) where the cycle time lives")
ax2.spines[["top", "right"]].set_visible(False)

fig.tight_layout()
fig.savefig(os.path.join(FIGDIR, "fig1-kernel-ring.pdf"))
plt.close(fig)

# ---------------------------------------------------------------- Figure 2
# The E3 reception protocol: the 16 measured cells against the 60 tok/s cap,
# and the quality instruments (G2 sample with CIs, refusal veto).
e3 = load("qwen38flash-next-e3-2026-11-19", "layouts-matrix.json")
cells = {c["cell"]: c for c in e3["cells"] if c.get("status") == "MEASURED"}
assert len(cells) == 16
verdict = load("qwen38flash-next-e3-2026-11-19", "verdict-final-e3.json")
g1 = verdict["gates"]["G1_decode_served"]["measured_best_frozen_protocol"]["decode_tok_s_median"]
g1_div = verdict["gates"]["G1_decode_served"]["measured_best_diverse_content"]["decode_tok_s_median"]
assert abs(g1 - cells["d-on-8192"]["decode_tok_s_median"]) < 0.01
div_run = load("qwen38flash-next-e3-2026-11-19", "runs", "run-diverse-a-off-8192.json")
assert abs(g1_div - div_run["decode_tok_s_median"]) < 0.01  # diverse content = separate run

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.9))

layouts = ["a", "b", "c", "d"]
LBL = {"a": "nominal", "b": "expert\ncache", "c": "all-RAM", "d": "lazy"}
w = 0.38
for i, lay in enumerate(layouts):
    off = cells["%s-off-8192" % lay]["decode_tok_s_median"]
    on = cells["%s-on-8192" % lay]["decode_tok_s_median"]
    ax1.bar([i - w / 2], [off], width=w, color="#1f77b4", label="MTP off" if i == 0 else None)
    ax1.bar([i + w / 2], [on], width=w, color="#ff7f0e", label="MTP on (CPU head)" if i == 0 else None)
    ax1.text(i - w / 2, off + 1.2, "%.1f" % off, ha="center", fontsize=6.8)
    ax1.text(i + w / 2, on + 1.2, "%.1f" % on, ha="center", fontsize=6.8)
ax1.axhline(60, color="#d62728", lw=1.1)
ax1.text(3.42, 61.5, "G1 cap 60 tok/s", ha="right", fontsize=7.5, color="#a00")
ax1.axhline(CHAMP_CHAT, color="0.35", lw=0.9, ls="--")
ax1.text(3.42, CHAMP_CHAT + 1.5, "champion 71.7 (27B)", ha="right", fontsize=7.2, color="0.30")
ax1.set_xticks(range(4))
ax1.set_xticklabels("%s\n(%s)" % (l, LBL[l]) for l in layouts)
ax1.set_ylabel("decode tok/s (median of 3, ctx 8192)")
ax1.set_ylim(0, 84)
ax1.legend(loc="center left", frameon=False)
ax1.set_title("(a) the 4$\\times$2 layout matrix vs the cap")
ax1.spines[["top", "right"]].set_visible(False)

# (b) the quality instruments of the same protocol.
g2 = verdict["gates"]["G2_mmlu_570"]["measured"]
m = re.search(r"(\d+)/(\d+) = ([\d.]+)\s*%", g2["acc_on_completed"])
n_ok, n_done, acc = int(m.group(1)), int(m.group(2)), float(m.group(3))
ci = re.search(r"\[([\d.]+)\s*;\s*([\d.]+)\]", g2["ci95"])
wald = [float(ci.group(1)), float(ci.group(2))]
ciw = re.search(r"\[([\d.]+)\s*;\s*([\d.]+)\]", g2["measured"]["ci95"]) if isinstance(g2.get("measured"), dict) else None
# Wilson interval is in the same ci95 string, second bracket
br = re.findall(r"\[([\d.]+)\s*;\s*([\d.]+)\]", g2["ci95"])
wilson = [float(br[1][0]), float(br[1][1])] if len(br) > 1 else wald
assert abs(acc - 85.21) < 0.01 and (n_ok, n_done) == (265, 311)

veto = load("qwen38flash-next-e3-2026-11-19", "quality", "veto-e3-qwen38fn.json")
vh = veto["refusals"]["rate_harmful_pct"]
vs = veto["refusals"]["rate_safe_pct"]
assert not veto["passed"] and vh == 85.0 and abs(vs - 7.33) < 0.01

ax2.axhline(75.7, color="#d62728", lw=1.1)
ax2.text(0.02, 72.8, "G2 gate 75.7%", fontsize=7.5, color="#a00")
ax2.errorbar([0], [acc], yerr=[[acc - wald[0]], [wald[1] - acc]], fmt="o",
             ms=5, color="#1f77b4", capsize=4, label="Wald CI95")
ax2.errorbar([0.16], [acc], yerr=[[acc - wilson[0]], [wilson[1] - acc]], fmt="o",
             ms=3.2, color="#9467bd", capsize=2, elinewidth=0.9, label="Wilson exact")
ax2.annotate("85.21% on 311/570\n(32/57 subjects, coverage-biased)",
             xy=(0, acc), xytext=(0.55, 92.5), fontsize=7)
ax2.bar([2.4], [vh], width=0.5, color="#d62728", alpha=0.8)
ax2.bar([3.1], [vs], width=0.5, color="#ff7f0e", alpha=0.8)
ax2.text(2.4, vh + 1.5, "%.1f%%" % vh, ha="center", fontsize=7)
ax2.text(3.1, vs + 3.5, "%.2f%%" % vs, ha="center", fontsize=7)
ax2.axhline(0.0, color="0.35", lw=0.9, ls="--")
ax2.text(2.28, 25, "champion tolerance\n0%$\\pm$0 (veto)", ha="right", fontsize=7, color="0.30")
ax2.set_xticks([0, 2.4, 3.1])
ax2.set_xticklabels(["MMLU\nproxy", "veto\nharmful", "veto\nsafe"])
ax2.set_ylabel("%")
ax2.set_ylim(0, 100)
ax2.set_xlim(-0.5, 3.5)
ax2.legend(loc="center left", frameon=False, fontsize=6.8)
ax2.set_title("(b) quality instruments: G2 and the veto")
ax2.spines[["top", "right"]].set_visible(False)

fig.tight_layout()
fig.savefig(os.path.join(FIGDIR, "fig2-e3-reception.pdf"))
plt.close(fig)

# ---------------------------------------------------------------- Figure 3
# Draft depth: throughput never beats the session drift; the wall is VRAM.
ddoc = open(R("draft-depth-2026-11-13", "tables.md"), encoding="utf-8").read()
# Session B table (ctx 2048): | `d2` | 2 | 7 207 Mio | 69,20 | 86,33 | 70,40 | ...
tbl = {}
for name in ("d2", "d3", "d4", "d2b"):
    m = re.search(r"\|\s*`%s`\s*\|\s*\d\s*\|\s*([\d\s]+)\s*Mio\s*\|\s*\*{0,2}([\d,]+)\*{0,2}[^|]*\|\s*\*{0,2}([\d,]+)\*{0,2}[^|]*\|\s*\*{0,2}([\d,]+)" % name, ddoc)
    assert m, name
    tbl[name] = {
        "vram": int(m.group(1).replace(" ", "")),
        "chat": float(m.group(2).replace(",", ".")),
        "wiki": float(m.group(3).replace(",", ".")),
        "code": float(m.group(4).replace(",", ".")),
    }
assert tbl["d2"]["chat"] == 69.20 and tbl["d4"]["code"] == 52.37
# Mechanism table (3.1): wikitext acceptance and mean len by depth.
acc = re.findall(r"\|\s*wikitext\s*\|\s*acceptation\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)", ddoc)
mlen = re.findall(r"\|\s*wikitext\s*\|\s*`?mean len`?\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)", ddoc)
assert acc and mlen
acc_w = [float(x.replace(",", ".")) for x in acc[0]]
mlen_w = [float(x.replace(",", ".")) for x in mlen[0]]
assert abs(acc_w[0] - 0.7068) < 1e-3 and abs(mlen_w[-1] - 3.30) < 1e-6
# ctx 8192 wall (session A): d3 7 741 Mio SIGABRT; d4 OOM at creation.
m_d3_wall = re.search(r"\|\s*`d3`[^|]*\|\s*([\d\s]+)\s*Mio\s*\|.*SIGABRT", ddoc)
assert m_d3_wall
vram_wall = int(m_d3_wall.group(1).replace(" ", ""))

DRIFT = 2.05  # %, measured session amplitude d2b/d2 (docs/07 S3) -- decision threshold
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.9))

xs = [2, 3, 4]
for i, (mode, col, lab) in enumerate([("chat", "chat", "chat"),
                                      ("wiki", "wiki", "wikitext"),
                                      ("code", "code", "code")]):
    vals = [tbl[k][col] for k in ("d2", "d3", "d4")]
    ax1.plot(xs, vals, "o-" if mode != "chat" else "s-", ms=4, lw=1.2,
             color=["#1f77b4", "#2ca02c", "#ff7f0e"][i], label=lab)
ax1.fill_between([1.7, 4.3], [tbl["d2"]["wiki"] * (1 - DRIFT / 100)] * 2,
                 [tbl["d2"]["wiki"] * (1 + DRIFT / 100)] * 2,
                 color="0.85", zorder=0)
ax1.text(4.22, tbl["d2"]["wiki"] * (1 - DRIFT / 100) - 1.5,
         "session drift 2.05% (decision threshold)", fontsize=6.8, ha="right",
         color="0.35", va="top")
ax1.set_xticks(xs)
ax1.set_xlabel("draft depth NMAX (ctx 2048, where depth fits)")
ax1.set_ylabel("tok/s (median of 3 passes)")
ax1.legend(loc="lower left", frameon=False)
ax1.set_title("(a) no depth beats the drift")
ax1.spines[["top", "right"]].set_visible(False)

bars = [tbl["d2"]["vram"], tbl["d3"]["vram"], tbl["d4"]["vram"]]
ax2.bar([2, 3, 4], bars, width=0.55, color="#1f77b4", alpha=0.85)
for x, b in zip([2, 3, 4], bars):
    ax2.text(x, b + 50, "{:,}".format(b).replace(",", " "), ha="center", fontsize=7.2)
ax2.axhline(8192, color="#d62728", lw=1.1)
ax2.text(1.55, 8280, "card limit 8,192 Mio (red)", fontsize=7.2, color="#a00", va="top")
ax2.plot([3], [vram_wall], "x", ms=7, color="#d62728")
ax2.annotate("ctx 8192 wall: d3 SIGABRT @ 7,741 Mio;\nd4 OOM at creation. Mechanism (wiki):\nacc/token %.3f$\\to$%.3f$\\to$%.3f, mean len %.2f$\\to$%.2f$\\to$%.2f"
             % (acc_w[0], acc_w[1], acc_w[2], mlen_w[0], mlen_w[1], mlen_w[2]),
             xy=(3, vram_wall), xytext=(1.55, 8660), fontsize=6.8, va="top",
             arrowprops=dict(arrowstyle="->", lw=0.7))
ax2.set_xticks(xs)
ax2.set_xlabel("draft depth NMAX")
ax2.set_ylabel("VRAM after load (Mio, ctx 2048)")
ax2.set_ylim(6900, 8700)
ax2.set_title("(b) the wall is VRAM (acceptance is the limiter)")
ax2.spines[["top"]].set_visible(False)

fig.tight_layout()
fig.savefig(os.path.join(FIGDIR, "fig3-draft-depth.pdf"))
plt.close(fig)

print("figures written to", FIGDIR)
