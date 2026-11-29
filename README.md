# Bit-Exact Ternary MoE Serving on a Single 8 GB GPU: Kernel Measurement, MTP Drafting, and a Reception Protocol for Frontier Models

**Cheurteen** · November 2026 · 22 pages · [**Read the report (PDF)**](report.pdf)

Official code and measurement data for report **R4** of the *Bonsai 2* companion-paper
series, an independent research program on extreme low-bit quantization and serving of
mixture-of-experts language models.

## Abstract

This report documents the serving science of a 27B ternary MoE-lineage model
(1.75-bit PTQ1_0 packing, 26.87 B weights exactly on the {−d, 0, +d} grid) on a
consumer RTX 3070 8 GB, at *bit-exact* determinism. The deterministic profile
delivers 68.5 tok/s chat / 86.9 tok/s wikitext (revalidated at 71.7/88.4 in the
fast-card state, bit-exact against both golden references, PPL anchor 8.2897
reproduced to the bit), with MMLU 75.72%±1.09, HumanEval 80.00%±8.16, and refusal
0/100+0/150. An Nsight Compute measurement of the mat-vec kernel (R0) closes a
three-way efficiency controversy: the kernel reads 350.5 GB/s in production, i.e.
**86.4% of the measured 405.7 GB/s memory ring** --- the card's practical ceiling
(Fig. 1), leaving ∼8.6 ms of the 28 ms cycle to small kernels and bubbles. The MTP
drafting axis is closed by measurement (Fig. 3): a target-side prefill K/V-only pass
(P0) closes the in-graph acceptance gap (59.9/47.1 → 68.4/58.8, fidelity 100.0/98.4,
bit-exact trunk) but remains a no-op on the shipped profile; a paired depth sweep
confirms NMAX=2 (depth 3 is a VRAM wall at ctx 8192 and noise at ctx 2048; depth 4
breaks bit-exactness); and a pre-registered MTP-Q4 evening re-measures the two
remaining serving levers --- both *slower* than the revalidated reference, whose
serving is thereby proven optimal for these weights. The same frozen gate protocol
(G1 speed, G2 quality, G3 prefill, G4 honesty card, plus the refusal veto) is then
applied *before adoption* to a frontier-class model (Qwen3.8-Flash-Next, 103.3 GiB
tested): the first complete vetting of a frontier model on 8 GB --- G1 FAIL
(×2.4–3.4), G2 PARTIAL_PROMISING (85.21% on the completed sample, +9.6 pp
same-runner over the 27B), G3 FAIL, veto fired (Fig. 2) --- with the capacity×speed
card anchored regardless of verdict. The E3-LAYOUT amendment extends the protocol
with five metadata-only keys that decide, before any run, whether a looped
architecture is *residual* (pre-registered speed veto) or *loop-KV*
(decode-neutral) --- the first reception protocol to distinguish the two subclasses
at vetting time. The machine truth is consigned as two measured lines: capacity
0.87–0.891 bit/parameter and speed 0.523 bit of expert weights read per token.

## Key results

| Measurement | Value | Gate / verdict |
|---|---|---|
| Deterministic profile (27B ternary, bit-exact ×3 golden dumps) | 68.5 chat / 86.9 wiki tok/s (revalidated 71.7 / 88.4), MMLU 75.72%±1.09, HumanEval 80.00%±8.16, refusal 0/100 + 0/150 | the shipped serving is **proven optimal** for these weights |
| Mat-vec kernel (R0, 213 launches, Nsight Compute) | 350.5 GB/s aggregate = **86.4% of the measured 405.7 GB/s memory ring**; 28 ms cycle = 19.4 ms mat-vec + 8.6 ms small kernels/bubbles | the three-way efficiency controversy **closed by measurement** |
| MTP drafting axis | P0 K/V-only prefill closes the acceptance gap (59.9/47.1 → 68.4/58.8) but is a no-op on the shipped profile; NMAX=2 optimal; depth 3 = VRAM wall (7,741 Mio SIGABRT at ctx 8192); depth 4 breaks bit-exactness; MTP-Q4 levers slower | **drafting axis closed by measurement** |
| E3 frontier vetting (Qwen3.8-Flash-Next, 103.3 GiB) | G1 FAIL (×2.4–3.4 under the 60 tok/s cap), G2 PARTIAL_PROMISING (85.21% on the completed sample, +9.6 pp), G3 FAIL, refusal veto fired (85.0% harmful / 7.33% safe) | **the first complete vetting of a frontier model on 8 GB** — rejected before adoption |
| E3-LAYOUT amendment | five metadata-only keys decide residual-looped vs loop-KV **before any download** | **the first reception protocol distinguishing the two loop subclasses** |

Pre-registered E3 gates (written before the download): G1 ≥ 60 tok/s decode ·
G2 ≥ 75.7% MMLU-proxy · G3 prefill budget · G4 honesty card · refusal veto
(champion tolerance 0%).

## Main figure

The mat-vec kernel against the memory ring: per-launch DRAM read throughput of the
213 consigned launches, the 350.5 GB/s aggregate, the 405.7 GB/s measured ring and
the 489 GB/s theoretical peak; and the 28 ms decode-cycle decomposition. Generated
by `code/make_figures.py` from `results/kernel-r0-2026-11-14/` — no hand-plotted
point.

![Fig. 1 — the kernel at 86.4% of the ring](figures/fig1-kernel-ring.png)

## Repository structure

| Path | Contents |
|---|---|
| `report.pdf` | The full report (22 pages, compiled). |
| `code/make_figures.py` | Regenerates the three data figures from `results/`. |
| `results/kernel-r0-2026-11-14/` | The raw Nsight Compute capture of the 1,000-launch measurement window (213 mat-vec launches) and its summary. |
| `results/qwen38flash-next-e3-2026-11-19/` | The E3 reception protocol: pre-registered rules, layout matrix, final verdict, the diverse-content run, and the refusal-veto quality file. |
| `results/draft-depth-2026-11-13/` | The consigned draft-depth tables (the paired depth sweep) parsed verbatim by the figure script. |
| `figures/` | The three vector figures (PDF) and the README rendering of Fig. 1 (PNG). |

## Reproducibility

The figures regenerate from the shipped artifacts, without GPU access:

```bash
python3 code/make_figures.py      # system python3, matplotlib
```

- **Fig. 1** (`figures/fig1-kernel-ring.pdf`) reads
  `results/kernel-r0-2026-11-14/ncu-matvec-1000launches.csv` and asserts the
  consigned 350.5 GB/s aggregate and the 86.4% ring fraction.
- **Fig. 2** (`figures/fig2-e3-reception.pdf`) reads
  `results/qwen38flash-next-e3-2026-11-19/layouts-matrix.json`,
  `verdict-final-e3.json`, `runs/run-diverse-a-off-8192.json` and
  `quality/veto-e3-qwen38fn.json`, asserting the 16 measured cells and the veto
  rates.
- **Fig. 3** (`figures/fig3-draft-depth.pdf`) parses
  `results/draft-depth-2026-11-13/tables.md` (the consigned depth-sweep tables,
  copied verbatim from the campaign consignment) and asserts the session-B
  anchors (69.20 chat at depth 2; the 7,741 Mio SIGABRT wall; acceptance
  0.7068 → 0.5823; mean len 2.40 → 3.30).

The script asserts the consigned anchors before plotting, so a transcription
error fails loudly rather than silently redrawing. The E3 pre-registration
(gates, design, decision branches) ships as
`results/qwen38flash-next-e3-2026-11-19/verdict-rules-e3.json` — written before
any download.

## Citation

If you use this work, please cite:

```bibtex
@misc{bonsai2serving,
  title  = {Bit-Exact Ternary MoE Serving on a Single 8~GB GPU: Kernel
            Measurement, MTP Drafting, and a Reception Protocol for
            Frontier Models},
  author = {Cheurteen},
  year   = {2026},
  note   = {arXiv preprint, ID to come. Report R4 of the Bonsai~2
            companion-paper series.}
}
```

## The companion-paper series

- Report R1 — *The Information Cliff of Expert Weights* (the PTQ falsification
  program): in preparation, arXiv ID to come.
- Report R2 — [Training to Survive Sub-1.58-Bit](https://github.com/Cheurteenyt/bonsai2-subbit-training-probe)
- Report R3 — [Direct Weight Editing of a Deployed Ternary LLM](https://github.com/Cheurteenyt/bonsai2-ternary-weight-editing)

## License

The code in this repository is released under the [MIT License](LICENSE) —
Copyright (c) 2026 Cheurteen. The report (`report.pdf`) is Copyright (c) 2026
Cheurteen; the measurement data in `results/` is released under the same MIT
license so the figures can be reproduced and rebuilt.

## Provenance

The report is an internal scientific report of an independent research program,
released as compiled. Every number in the text traces to the measurement files
in `results/` (the report's Appendix A maps claim → source file); verdicts are
the exact verdicts recorded by the artifacts, including requalifications applied
by the program's cross-audits. The full measurement archive (serving stack,
gate harnesses, golden references, sha256 manifests, per-run logs) is available
from the author upon request.
