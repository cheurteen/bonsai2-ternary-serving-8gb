# Draft-depth sweep (2026-11-13) — consigned tables

Verbatim copy of the three measurement tables of the campaign consignment
`docs/07-draft-depth-2026-11-13.md` (MTP draft-depth probe on the 27B ternary model,
bit-exact gate after every pass). These are the tables parsed by `code/make_figures.py`
(Fig. 3); no value is transcribed by hand. Three passes per workload, median reported;
"bit-exact" = golden-dump comparison per pass.

## Session A — `ctx 8192`, the shipped profile: a memory wall

| Config | VRAM after load | chat | wikitext | code | bit-exact |
|---|---:|---:|---:|---:|---|
| `d2` (NMAX=2) | 7 590 Mio | **68,33** (66,8-69,2) | **85,20** (84,6-85,6) | **69,63** (69,1-70,0) | 3/3 everywhere + golden 3/3 |
| `d3` (NMAX=3) | 7 741 Mio | — | — | — | **SIGABRT at the first bench** |
| `d4` (NMAX=4) | — | — | — | — | **OOM at context creation** |
| `d2b` (NMAX=2) | 7 587 Mio | 68,17 | 85,80 | 70,37 | 3/3 everywhere + golden 3/3 |

## Session B — `ctx 2048`, mechanistic probe: depth does not pay

| Config | NMAX | VRAM | chat | wikitext | code | bit-exact |
|---|---:|---:|---:|---:|---:|---|
| `d2` | 2 | 7 207 Mio | **69,20** | **86,33** | **70,40** | 3/3 + golden 3/3 |
| `d3` | 3 | 7 357 Mio | 63,27 (**−8,57 %**) | 87,03 (**+0,81 %**) | 65,00 (**−7,67 %**) | **3/3 everywhere** |
| `d4` | 4 | 7 505 Mio | 51,67 (**−25,34 %**) | 66,27 (**−23,24 %**) | 52,37 (**−25,62 %**) | **chat 0/3, code 0/3**, wiki 3/3 |
| `d2b` | 2 | 7 203 Mio | 69,10 | 84,57 | 70,70 | 3/3 + golden 3/3 |

Session drift `d2b/d2`: −0,14 % / **−2,05 %** / +0,43 % (the max amplitude, 2.05 %,
becomes the decision threshold).

### 3.1 The mechanism: `mean len` rises, per-draft-token acceptance collapses

| Mode | metric | `d2` | `d3` | `d4` |
|---|---|---:|---:|---:|
| chat | acceptation | 0,4519 | 0,3507 | 0,4011 |
| chat | `mean len` | 1,90 | 2,05 | 2,60 |
| wikitext | acceptation | 0,7068 | 0,6154 | 0,5823 |
| wikitext | `mean len` | 2,40 | 2,83 | 3,30 |
| code | acceptation | 0,4746 | 0,3675 | 0,4058 |
| code | `mean len` | 1,94 | 2,09 | 2,61 |
