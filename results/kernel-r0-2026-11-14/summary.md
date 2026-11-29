# R0 — le profil Nsight Compute du noyau mat-vec : 86 % de l'anneau (14/11/2026, ZCode)

**But.** Trancher l'audit C4 : trois efficacités contradictoires coexistaient (67 % de
l'anneau — README/S1 ; 78,7 % du pic — journal §5 ; ~90 % — le scénario §12), avec deux
décompositions opposées du même cycle de 28 ms. La mesure décisive = les compteurs DRAM
réels du noyau `mul_mat_vec_ptq1_0_pt` en service.

## Protocole

| Paramètre | Valeur |
|---|---|
| Modèle | le fichier servi (PTQ1_0-MTP-Q5_0, 5,81 Gio) |
| Profileur | Nsight Compute (`ncu`, root via l'askpass zenity — les compteurs exigent `ERR_NVGPUCTRPERM` sans root), le mode graph-node par défaut, `GGML_CUDA_DISABLE_GRAPHS=1` |
| Captures | **1 000 lancements** sans filtre (les 1 000 premiers noyaux du process), dont **213 = `mul_mat_vec_ptq1_0_pt<2, 4, 0, 0, 0, 0, 0>`** (la fenêtre 2 colonnes : le premier round de décodage) |
| Métriques | `gpu__time_duration.sum` (ns), `dram__bytes_read.sum`, `dram__throughput.avg.pct_of_peak_sustained_elapsed` |
| Requête | chat greedy 20 tokens, chat_template enable_thinking=false |

Les pièges du profil, tous rencontrés : les compteurs exigent **root** (l'askpass zenity =
la voie propre) ; **ncu ne flush le CSV qu'à la sortie du process** (arrêter le serveur
pour lire) ; **le CSV = écrasé par chaque run** (un chemin par run) ; **les serveurs root
sont unkillables par un pkill utilisateur** (les conflits de port silencieux des
premières tentatives) ; le filtre `--kernel-name` exige le nom **complet** (sans filtre =
plus sûr) ; l'app hôte ne doit rien exécuter de lourd en parallèle (les crashes).

## Résultats

| Mesure | Valeur |
|---|---|
| 213 lancements mat-vec (fenêtre ncols=2) | **2,87 GB lus en 8,19 ms** |
| **DÉBIT AGRÉGÉ** | **350,5 GB/s = 86,4 % de l'anneau 405,7 GB/s** |
| La médiane ncu du pic soutenu | 73,2 % → ×489 GB/s (le pic théorique) ≈ 358 GB/s — cohérent |
| µs/lancement (médiane) | 37 |

## Le verdict C4

**Le noyau mat-vec tourne à ~86 % de l'anneau en service réel.** Les trois chiffres de
l'audit s'expliquent : 67 % = le mauvais modèle (les poids/22,8 ms rapportés à l'anneau
déjà estimerait l'anneau faux) ; 78,7 % = le profil antérieur au levier 2a ; **86 % = la
vérité mesurée, entre les deux, plus proche du scénario §12 (~90 %)**.

**Les conséquences pour la feuille de route** :
1. **Le levier noyau est petit** : de 86 % à un plafond pratique ~95 % = ~+10 % du noyau
   ≈ −2 ms de cycle ≈ +7 % de débit — et TOUTES les tentatives structurelles (cp.async,
   tuiles, pair/uint64) ont déjà échoué (§14-§31). La fusion des petits noyaux reste
   mesurable mais le gros du récupérable est AILLEURS.
2. **Le reste du cycle ≈ 8-9 ms** (28 − 19,4 de mat-vec réel) = les petits noyaux + les
   bulles inter-segments — c'est la part récupérable dominante : **la fusion et M4-a-2**
   (les K-rounds in-graphe, fermé à la porte §122-adjacent) = les leviers confirmés.
3. La vérité = **une troisième décomposition** : mat-vec réel **19,4 ms** (86 % de
   l'anneau) + le reste **8,6 ms** (les petits noyaux + les bulles). 19,4 est équidistant
   de (i) 16,2 et (ii) 22,8 — aucune des deux n'est « plus proche » (audit W6/N3, docs/17).

## Fichiers

| Fichier | Contenu |
|---|---|
| `ncu-matvec-1000launches.csv` | les 1 000 lancements bruts (3 métriques chacun) |

Outils : `/tmp/r0_ncu.sh` (le lancement root du serveur sous ncu) + l'askpass zenity
(`/tmp/askpass_gui.sh`) — le mot de passe tapé dans le dialogue, jamais visible de
l'agent. À réutiliser pour tout profil futur.
