# M6 startup layout PoC data pack

On Raspberry Pi 4, a release-matched orderfile reduced FFmpeg single-frame cold-start time by 13.666% in the AutoFDO family. A3’s release-matched temporal list was equivalent to that orderfile and faster than the cross-build temporal list. For EFL, patched LLD balanced partitioning was equivalent to the all-scene orderfile on both trained and held-out first-frame endpoints. These are within-session comparisons. [Report 12 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/12_l3_a_family.md) · [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)

## Methods

Each family freezes its release objects and changes the link. **List link** below means LLD `--symbol-ordering-file=<provider-list>`, with default call-graph ordering available for the remainder. **BP link** means `--irpgo-profile=<indexed-profile> --bp-startup-sort=function` on the actual input sections. Lists, temporal names, and build IDs belong to the DSO providing the code. [Report 00 · 3dcbad2d](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3dcbad2d2f39d9fac194ee1897d938a21278f89b/docs/workflow/m6/00_design_v0.2.2.md) · [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) · [Report 28 · 40b86133](https://github.com/lhmax2010/autofdo_bolt_agent/blob/40b8613353f6dc19f1a34d2dc99ad499e2ad0e79/docs/workflow/m6/28_a3_registration.md) · [Report 35 · 7dd7aabb](https://github.com/lhmax2010/autofdo_bolt_agent/blob/7dd7aabb22f8b9c2e692d1ef90244c2a30093d4d/docs/workflow/m6/35_efl_e2_registration.md) · [Report 41 · c020162a](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c020162af14c2ab0a1ccca581aff82827e285615/docs/workflow/m6/41_lld_bp_mapping_symbol.md)

| Method | Collection | Generation | Link | Source |
| --- | --- | --- | --- | --- |
| DEF / NOCG | Family release | No external order | Default / `--call-graph-profile-sort=none`; U has no embedded call graph | [Report 00 · 3dcbad2d](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3dcbad2d2f39d9fac194ee1897d938a21278f89b/docs/workflow/m6/00_design_v0.2.2.md) · [Report 12 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/12_l3_a_family.md) |
| OF | Post-inlining first entries from C_E for U, from AutoFDO-matched C_A for A and A3 | Median first rank across runs, ties by release address and name | List link | [Report 06 · fbb6ba6d](https://github.com/lhmax2010/autofdo_bolt_agent/blob/fbb6ba6d4332981f61d956283c52920d5a2a52b7/docs/workflow/m6/06_l1_parameter_seal.md) · [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) |
| OF-X | C_E first entries collected for U | Reuse the U orderfile on A | List link | [Report 06 · fbb6ba6d](https://github.com/lhmax2010/autofdo_bolt_agent/blob/fbb6ba6d4332981f61d956283c52920d5a2a52b7/docs/workflow/m6/06_l1_parameter_seal.md) · [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) |
| OFH | C_A entries and A compile-profile counts | Remove OF entries strictly above the ProfileSummary hot threshold (2); preserve remaining order. Removed 56/0/11 in codec/format/util | List link | [Report 16 · 1d784a7e](https://github.com/lhmax2010/autofdo_bolt_agent/blob/1d784a7e9ca8f0c82891de157022d60db7b60985/docs/workflow/m6/16_l3_addendum.md) · [Report 28 · 40b86133](https://github.com/lhmax2010/autofdo_bolt_agent/blob/40b8613353f6dc19f1a34d2dc99ad499e2ad0e79/docs/workflow/m6/28_a3_registration.md) |
| TL / TL-NOCG | Native temporal PGO traces from C_U for U and A, separate PGOGEN for P1 | Merge per DSO to indexed temporal data, then `llvm-profdata order` | List link / same list with call-graph sorting disabled | [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) · [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md) |
| TLM | Matched C_A first entries, ten runs | Encode one equally weighted temporal trace per run with release IRPGO names; index and run `llvm-profdata order` | List link | [Report 28 · 40b86133](https://github.com/lhmax2010/autofdo_bolt_agent/blob/40b8613353f6dc19f1a34d2dc99ad499e2ad0e79/docs/workflow/m6/28_a3_registration.md) |
| TF | C_U temporal PGO first executions | Rank first appearances across runs as for OF | List link | [Report 00 · 3dcbad2d](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3dcbad2d2f39d9fac194ee1897d938a21278f89b/docs/workflow/m6/00_design_v0.2.2.md) · [Report 07 · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/07_l2_u_family.md) |
| BP | Same native temporal input as TL in each family | LLD maps temporal names to input sections and partitions them with section sizes | BP link | [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) · [Report 07 · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/07_l2_u_family.md) · [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md) |
| BPM | Same matched C_A traces as TLM | Use the same indexed temporal profile in LLD | BP link | [Report 28 · 40b86133](https://github.com/lhmax2010/autofdo_bolt_agent/blob/40b8613353f6dc19f1a34d2dc99ad499e2ad0e79/docs/workflow/m6/28_a3_registration.md) · [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) |
| FT | First major/page-fault records on family DEF with read-ahead temporarily disabled | Map fault addresses to file pages, account for the ELF header, rank overlapping functions by earliest page and merge runs | List link | [Report 07 · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/07_l2_u_family.md) · [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) |
| SO | U-DEF hardware cycles sampled every 1,000,003 events | Verify mapped IP and build ID, take first sampled rank per function, then merge ranks | List link | [Report 07 · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/07_l2_u_family.md) · [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) |
| OF-1 | EFL C_E first entries from Button | Chromium sequence merge/clustering per provider | List link | [Report 35 · 7dd7aabb](https://github.com/lhmax2010/autofdo_bolt_agent/blob/7dd7aabb22f8b9c2e692d1ef90244c2a30093d4d/docs/workflow/m6/35_efl_e2_registration.md) |
| OF-ALL | EFL C_E first entries from six training scenarios | Same Chromium merger, with all six inputs | List link | [Report 35 · 7dd7aabb](https://github.com/lhmax2010/autofdo_bolt_agent/blob/7dd7aabb22f8b9c2e692d1ef90244c2a30093d4d/docs/workflow/m6/35_efl_e2_registration.md) |
| TLM-ALL | Same six EFL training scenarios | Preserve individual traces, encode indexed temporal data and run `llvm-profdata order`; E3 corrected local-name binding | List link | [Report 35 · 7dd7aabb](https://github.com/lhmax2010/autofdo_bolt_agent/blob/7dd7aabb22f8b9c2e692d1ef90244c2a30093d4d/docs/workflow/m6/35_efl_e2_registration.md) · [Report 37c · f1218388](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f12183884d7b79355d68d36a1bf31161e17d9fb9/docs/workflow/m6/37c_efl_e3_bpm_fix.md) |
| BPM-ALL | Same corrected EFL traces as TLM-ALL | Read the indexed temporal profiles directly in LLD; E4 uses corrected mapping-symbol handling | BP link | [Report 37c · f1218388](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f12183884d7b79355d68d36a1bf31161e17d9fb9/docs/workflow/m6/37c_efl_e3_bpm_fix.md) · [Report 41 · c020162a](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c020162af14c2ab0a1ccca581aff82827e285615/docs/workflow/m6/41_lld_bp_mapping_symbol.md) · [Report 42 · df53d361](https://github.com/lhmax2010/autofdo_bolt_agent/blob/df53d361c19a764e497c7a9ccb93058d745a7368/docs/workflow/m6/42_efl_e4_registration.md) |

## Endpoints and block counts

FFmpeg startup measures process launch through completion with cold target libraries and hot input media. ToS is Tears of Steel. EFL measures launch to the first Evas render-post for the target window. EFL training is the equal-weight geometric mean over Button, Entry, List, Image, Table and Progressbar. E2 held out Calendar and Slider. E3 and E4 also held out Flip and Panes. Time or event-count change is relative to the denominator; negative means less. Practical startup equivalence uses ±3%; steady-state noninferiority uses a +1% upper limit where registered. [Report 06 · fbb6ba6d](https://github.com/lhmax2010/autofdo_bolt_agent/blob/fbb6ba6d4332981f61d956283c52920d5a2a52b7/docs/workflow/m6/06_l1_parameter_seal.md) · [Report 35 · 7dd7aabb](https://github.com/lhmax2010/autofdo_bolt_agent/blob/7dd7aabb22f8b9c2e692d1ef90244c2a30093d4d/docs/workflow/m6/35_efl_e2_registration.md) · [Report 37 · 2d3c5f79](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2d3c5f79094bcfce27d7680facfb215977a8ddc4/docs/workflow/m6/37_efl_e3_registration.md) · [Report 42 · df53d361](https://github.com/lhmax2010/autofdo_bolt_agent/blob/df53d361c19a764e497c7a9ccb93058d745a7368/docs/workflow/m6/42_efl_e4_registration.md)

| Family | Release / formal scope | Blocks used | Decision source |
| --- | --- | --- | --- |
| U | FFmpeg, no compile profile | 56 | [Report 07 · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/07_l2_u_family.md) |
| A | FFmpeg, AutoFDO | 64 startup; 11 paired blocks for steady state | [Report 12 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/12_l3_a_family.md) |
| A3 | FFmpeg, matched AutoFDO conversion | 78 of 82 verified; 13 complete six-block cycles | [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) |
| P1 | FFmpeg, one PGO training campaign for compile counts and temporal ordering | 24; descriptive family | [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md) |
| E2 | EFL, four arms | 16; four cycles | [Report 36 · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/36_efl_e2_results.md) |
| E3 | EFL, three arms | 24; four cycles | [Report 38 · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/38_efl_e3_results.md) |
| E4 | EFL, four arms including patched BPM-ALL | 24; six cycles | [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md) |

## Formal comparisons

Each table gives the published interval for the stated endpoint and block count. Registered primary decisions retain their original gates. A descriptive interval carries no additional primary claim. An absent source estimate is marked unavailable. No timing observations were refitted.

### U · cold startup

56 blocks. Two-sided 99.1667% intervals. [Report 07 · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/07_l2_u_family.md) · [timing-analysis.json · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/evidence/l2-20261202/timing-analysis.json)

C1 tested whether cycle sampling retained 80% of the orderfile gain. Its prerequisite OF/DEF passed. The retained-gain log contrast was -0.122731 [-0.140648, -0.104814]. Sampling could not substitute for entry instrumentation at this budget. C2 and C3 compare OF/TL and TL/BP on ToS one frame, respectively.

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| ToS one frame | U-BP / U-DEF | -10.044 | [-12.791, -7.210] | faster |
| ToS one frame | U-FT / U-DEF | -13.047 | [-17.013, -8.891] | faster |
| ToS one frame | U-OF / U-DEF | -13.026 | [-15.431, -10.552] | faster |
| ToS one frame | U-SO / U-DEF | +1.115 | [-2.524, +4.889] | inconclusive |
| ToS one frame | U-TF / U-DEF | -4.444 | [-8.788, +0.107] | inconclusive |
| ToS one frame | U-TL / U-DEF | -12.695 | [-16.812, -8.374] | faster |
| ToS 60 frames | U-BP / U-DEF | -2.766 | [-3.275, -2.255] | inconclusive |
| ToS 60 frames | U-FT / U-DEF | -2.227 | [-3.512, -0.925] | inconclusive |
| ToS 60 frames | U-OF / U-DEF | -4.152 | [-4.546, -3.757] | faster |
| ToS 60 frames | U-SO / U-DEF | -1.027 | [-1.511, -0.540] | equivalent |
| ToS 60 frames | U-TF / U-DEF | -1.407 | [-1.795, -1.017] | equivalent |
| ToS 60 frames | U-TL / U-DEF | -3.348 | [-3.785, -2.909] | inconclusive |
| Sintel 60 packets | U-BP / U-DEF | -12.579 | [-13.217, -11.937] | faster |
| Sintel 60 packets | U-FT / U-DEF | -16.054 | [-17.323, -14.766] | faster |
| Sintel 60 packets | U-OF / U-DEF | -16.751 | [-17.523, -15.972] | faster |
| Sintel 60 packets | U-SO / U-DEF | +1.783 | [+0.917, +2.656] | equivalent |
| Sintel 60 packets | U-TF / U-DEF | -2.531 | [-3.226, -1.831] | inconclusive |
| Sintel 60 packets | U-TL / U-DEF | -13.901 | [-14.781, -13.012] | faster |
| ToS one frame · C2 | U-OF / U-TL | -0.379 | [-7.286, +7.043] | inconclusive |
| ToS one frame · C3 | U-TL / U-BP | -2.947 | [-10.110, +4.787] | inconclusive |
| ToS one frame | U-OF / U-TF | -8.981 | [-15.270, -2.224] | inconclusive |
| ToS one frame | U-TF / U-TL | +9.450 | [+8.215, +10.700] | slower |
| ToS one frame | U-OF / U-BP | -3.315 | [-4.243, -2.378] | inconclusive |

### A · FFmpeg

64 startup blocks. Two-sided 99.1667% intervals. [Report 12 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/12_l3_a_family.md) · [formal-analysis.json · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/evidence/l3-a-20261202/formal-analysis.json)

C4 required a startup gain and steady-state noninferiority for A-OF. The cold-start and held-out gains passed. The steady-state upper bound exceeded +1%, so C4 was not established.

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| ToS one frame | A-BP / A-DEF | -6.814 | [-10.803, -2.647] | inconclusive |
| ToS one frame | A-FT / A-DEF | -8.689 | [-12.598, -4.605] | faster |
| ToS one frame | A-NOCG / A-DEF | +1.289 | [-3.047, +5.818] | inconclusive |
| ToS one frame | A-OF / A-DEF | -13.666 | [-17.362, -9.805] | faster |
| ToS one frame | A-OF-X / A-DEF | -9.448 | [-13.325, -5.399] | faster |
| ToS one frame | A-TL / A-DEF | -9.820 | [-13.680, -5.787] | faster |
| ToS one frame | A-TL-NOCG / A-DEF | -7.172 | [-11.146, -3.021] | faster |
| ToS 60 frames | A-BP / A-DEF | -2.083 | [-2.533, -1.630] | equivalent |
| ToS 60 frames | A-FT / A-DEF | -2.275 | [-2.724, -1.823] | equivalent |
| ToS 60 frames | A-NOCG / A-DEF | +0.831 | [+0.367, +1.298] | equivalent |
| ToS 60 frames | A-OF / A-DEF | -3.271 | [-3.716, -2.823] | inconclusive |
| ToS 60 frames | A-OF-X / A-DEF | -2.736 | [-3.184, -2.286] | inconclusive |
| ToS 60 frames | A-TL / A-DEF | -2.382 | [-2.831, -1.930] | equivalent |
| ToS 60 frames | A-TL-NOCG / A-DEF | -2.160 | [-2.610, -1.707] | equivalent |
| Sintel held-out | A-BP / A-DEF | -13.155 | [-14.130, -12.170] | faster |
| Sintel held-out | A-FT / A-DEF | -15.778 | [-16.724, -14.822] | faster |
| Sintel held-out | A-NOCG / A-DEF | +0.207 | [-0.917, +1.345] | equivalent |
| Sintel held-out | A-OF / A-DEF | -17.783 | [-18.706, -16.850] | faster |
| Sintel held-out | A-OF-X / A-DEF | -15.051 | [-16.005, -14.087] | faster |
| Sintel held-out | A-TL / A-DEF | -14.203 | [-15.166, -13.229] | faster |
| Sintel held-out | A-TL-NOCG / A-DEF | -13.548 | [-14.518, -12.566] | faster |
| Steady · 11 pairs | A-OF / A-DEF | +0.512 | [-0.045, +1.073] | noninferiority unproven |

### P1 · FFmpeg

24 startup blocks. Two-sided 99.1667% intervals. [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md) · [formal-analysis.json · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/evidence/p1-complete-20261203/formal-analysis.json)

All P1 contrasts are descriptive. Its training and compile profile are distinct from P.

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| ToS one frame | P1-BP / P1-DEF | -11.700 | [-13.111, -10.265] | faster |
| ToS one frame | P1-TL / P1-DEF | -10.702 | [-12.130, -9.252] | faster |
| ToS 60 frames | P1-BP / P1-DEF | -2.430 | [-3.236, -1.618] | inconclusive |
| ToS 60 frames | P1-TL / P1-DEF | -2.320 | [-3.127, -1.507] | inconclusive |
| Sintel held-out | P1-BP / P1-DEF | -11.944 | [-13.721, -10.131] | faster |
| Sintel held-out | P1-TL / P1-DEF | -11.970 | [-13.747, -10.157] | faster |

### A3 · matched temporal conversion

78 complete-cycle blocks. Two-sided 99.1667% intervals. [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) · [analysis.json · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/evidence/a3-20261204/cutoff-final/analysis.json)

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| C1 · steady | A-OF / A-DEF | +0.018 | [-0.260, +0.298] | noninferior |
| C2 · steady | A-OFH / A-DEF | -0.383 | [-0.661, -0.105] | noninferior |
| C3 · ToS one frame | A-OFH / A-OF | +9.034 | [+7.783, +10.300] | inconclusive |
| C4 · ToS one frame | A-TLM / A-OF | -0.298 | [-1.442, +0.860] | equivalent |
| C5 · ToS one frame | A-TLM / A-TL | -7.192 | [-8.257, -6.115] | faster |
| C6 · steady | A-BPM / A-DEF | +0.724 | [+0.443, +1.005] | inconclusive |

The descriptive file stores DEF as numerator. The table expresses those same published ratios as arm/DEF. For source fractional change x the reciprocal change is 1/(1+x) − 1; interval endpoints swap on inversion. Steady OF, OFH and BPM primary decisions appear above.

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| ToS one frame | A-BPM / A-DEF | -19.633 | [-20.555, -18.700] | descriptive |
| ToS one frame | A-OF / A-DEF | -19.636 | [-20.559, -18.704] | descriptive |
| ToS one frame | A-OFH / A-DEF | -12.376 | [-13.382, -11.359] | descriptive |
| ToS one frame | A-TL / A-DEF | -13.666 | [-14.657, -12.664] | descriptive |
| ToS one frame | A-TLM / A-DEF | -19.876 | [-20.795, -18.946] | descriptive |
| Sintel 60 packets | A-BPM / A-DEF | -23.068 | [-24.741, -21.358] | descriptive |
| Sintel 60 packets | A-OF / A-DEF | -24.707 | [-26.344, -23.033] | descriptive |
| Sintel 60 packets | A-OFH / A-DEF | -15.360 | [-17.200, -13.478] | descriptive |
| Sintel 60 packets | A-TL / A-DEF | -17.426 | [-19.221, -15.590] | descriptive |
| Sintel 60 packets | A-TLM / A-DEF | -24.508 | [-26.150, -22.830] | descriptive |
| Steady wall time | A-BPM / A-DEF | +0.724 | [+0.443, +1.005] | descriptive |
| Steady wall time | A-OF / A-DEF | +0.018 | [-0.260, +0.298] | descriptive |
| Steady wall time | A-OFH / A-DEF | -0.383 | [-0.661, -0.105] | descriptive |
| Steady wall time | A-TL / A-DEF | -0.296 | [-0.574, -0.017] | descriptive |
| Steady wall time | A-TLM / A-DEF | -0.034 | [-0.313, +0.245] | descriptive |

### E2 · single- and multi-scenario lists

16 blocks. Two-sided 98.3333% intervals. [Report 36 · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/36_efl_e2_results.md) · [results.json · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/evidence/efl-e2-formal-20261204/results.json)

The three training-mean comparisons are primary. The formal results contain arm/DEF contrasts for steady wall time only. Startup estimates and intervals against DEF are unavailable for OF-1, OF-ALL and TLM-ALL, for both training and held-out scenarios.

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| Training mean | TLM-ALL / OF-1 | -2.386 | [-3.412, -1.349] | inconclusive |
| Training mean | TLM-ALL / OF-ALL | -0.025 | [-1.076, +1.037] | equivalent |
| Training mean | OF-ALL / OF-1 | -2.361 | [-3.388, -1.324] | inconclusive |
| Calendar | TLM-ALL / OF-1 | +1.336 | [-2.029, +4.818] | inconclusive |
| Calendar | TLM-ALL / OF-ALL | +1.113 | [-2.245, +4.587] | inconclusive |
| Calendar | OF-ALL / OF-1 | +0.220 | [-3.108, +3.664] | inconclusive |
| Slider | TLM-ALL / OF-1 | -1.622 | [-4.146, +0.969] | inconclusive |
| Slider | TLM-ALL / OF-ALL | -2.082 | [-4.594, +0.496] | inconclusive |
| Slider | OF-ALL / OF-1 | +0.470 | [-2.107, +3.116] | inconclusive |
| Steady wall time | OF-1 / DEF | +4.328 | [-1.247, +10.217] | noninferiority unproven |
| Steady wall time | OF-ALL / DEF | +4.859 | [-0.744, +10.778] | noninferiority unproven |
| Steady wall time | TLM-ALL / DEF | +2.063 | [-3.391, +7.824] | noninferiority unproven |

### E3 · trained and held-out scenarios

24 blocks. Two-sided 98.3333% intervals. [Report 38 · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/38_efl_e3_results.md) · [results.json · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/evidence/efl-e3-night-board/results.json)

The primary held-out TLM-ALL/OF-ALL contrast met equivalence. Steady OF-ALL/DEF and TLM-ALL/DEF each required both PMU counters to establish noninferiority. Instructions passed; cycles left both joint decisions inconclusive. The source gives individual held-out scenarios and the training mean.

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| Training mean | OF-ALL/DEF | -7.582 | [-8.332, -6.826] | faster |
| Training mean | TLM-ALL/DEF | -7.980 | [-8.726, -7.227] | faster |
| Training mean | TLM-ALL/OF-ALL | -0.430 | [-1.238, +0.384] | equivalent |
| Held-out mean | OF-ALL/DEF | -5.520 | [-6.676, -4.349] | faster |
| Held-out mean | TLM-ALL/DEF | -6.715 | [-7.857, -5.560] | faster |
| Held-out mean | TLM-ALL/OF-ALL | -1.265 | [-2.474, -0.042] | equivalent |
| Calendar | OF-ALL/DEF | -5.519 | [-7.417, -3.582] | faster |
| Calendar | TLM-ALL/DEF | -7.049 | [-8.916, -5.143] | faster |
| Calendar | TLM-ALL/OF-ALL | -1.619 | [-3.595, +0.398] | inconclusive |
| Slider | OF-ALL/DEF | -3.816 | [-6.050, -1.529] | inconclusive |
| Slider | TLM-ALL/DEF | -4.476 | [-6.694, -2.204] | inconclusive |
| Slider | TLM-ALL/OF-ALL | -0.686 | [-2.992, +1.676] | equivalent |
| Flip | OF-ALL/DEF | -5.439 | [-7.565, -3.264] | faster |
| Flip | TLM-ALL/DEF | -6.882 | [-8.976, -4.740] | faster |
| Flip | TLM-ALL/OF-ALL | -1.526 | [-3.740, +0.739] | inconclusive |
| Panes | OF-ALL/DEF | -7.274 | [-9.133, -5.376] | faster |
| Panes | TLM-ALL/DEF | -8.413 | [-10.249, -6.539] | faster |
| Panes | TLM-ALL/OF-ALL | -1.229 | [-3.209, +0.792] | inconclusive |
| Steady cycles | OF-ALL/DEF | -0.948 | [-3.935, +2.132] | noninferiority unproven |
| Steady cycles | TLM-ALL/DEF | +1.236 | [-1.817, +4.384] | noninferiority unproven |
| Steady cycles | TLM-ALL/OF-ALL | +2.205 | [-0.877, +5.383] | noninferiority unproven |
| Steady instructions | OF-ALL/DEF | +0.002 | [-0.000, +0.003] | noninferior |
| Steady instructions | TLM-ALL/DEF | +0.001 | [-0.000, +0.003] | noninferior |
| Steady instructions | TLM-ALL/OF-ALL | -0.000 | [-0.002, +0.001] | noninferior |
| Steady wall time | OF-ALL/DEF | -1.026 | [-3.709, +1.732] | noninferiority unproven |
| Steady wall time | TLM-ALL/DEF | +1.140 | [-1.602, +3.958] | noninferiority unproven |
| Steady wall time | TLM-ALL/OF-ALL | +2.188 | [-0.582, +5.035] | noninferiority unproven |

### E4 · trained and held-out scenarios

24 blocks. Two-sided 98.3333% intervals. [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md) · [results.json · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/evidence/efl-e4-board/results.json)

The three primary contrasts appear first. All three met equivalence. The remaining comparisons are descriptive; training and held-out means, individual scenes and steady-state measures are shown against DEF.

| Endpoint | Candidate / reference | Change (%) | Interval (%) | Reported decision |
| --- | --- | --- | --- | --- |
| Training mean | BPM-ALL/OF-ALL | -0.449 | [-1.360, +0.471] | equivalent |
| Held-out mean | BPM-ALL/OF-ALL | -0.538 | [-1.573, +0.508] | equivalent |
| Held-out mean | BPM-ALL/TLM-ALL | -0.247 | [-1.285, +0.802] | equivalent |
| Training mean | TLM-ALL/OF-ALL | -0.142 | [-1.056, +0.781] | descriptive (equivalent) |
| Training mean | OF-ALL/DEF | -7.761 | [-8.605, -6.908] | descriptive (faster) |
| Training mean | TLM-ALL/DEF | -7.891 | [-8.735, -7.040] | descriptive (faster) |
| Training mean | BPM-ALL/DEF | -8.174 | [-9.015, -7.326] | descriptive (faster) |
| Held-out mean | OF-ALL/DEF | -5.630 | [-6.612, -4.637] | descriptive (faster) |
| Held-out mean | TLM-ALL/DEF | -5.905 | [-6.884, -4.916] | descriptive (faster) |
| Held-out mean | BPM-ALL/DEF | -6.137 | [-7.114, -5.150] | descriptive (faster) |
| Button | OF-ALL/DEF | -7.774 | [-9.847, -5.652] | descriptive |
| Button | TLM-ALL/DEF | -8.219 | [-10.282, -6.107] | descriptive |
| Button | BPM-ALL/DEF | -9.519 | [-11.554, -7.438] | descriptive |
| Entry | OF-ALL/DEF | -7.072 | [-9.564, -4.511] | descriptive |
| Entry | TLM-ALL/DEF | -6.849 | [-9.347, -4.282] | descriptive |
| Entry | BPM-ALL/DEF | -7.814 | [-10.286, -5.274] | descriptive |
| List | OF-ALL/DEF | -7.787 | [-9.840, -5.687] | descriptive |
| List | TLM-ALL/DEF | -7.712 | [-9.766, -5.610] | descriptive |
| List | BPM-ALL/DEF | -7.502 | [-9.561, -5.396] | descriptive |
| Image | OF-ALL/DEF | -8.230 | [-10.332, -6.078] | descriptive |
| Image | TLM-ALL/DEF | -7.117 | [-9.245, -4.940] | descriptive |
| Image | BPM-ALL/DEF | -6.360 | [-8.505, -4.165] | descriptive |
| Table | OF-ALL/DEF | -7.383 | [-9.395, -5.326] | descriptive |
| Table | TLM-ALL/DEF | -9.402 | [-11.370, -7.390] | descriptive |
| Table | BPM-ALL/DEF | -9.565 | [-11.529, -7.556] | descriptive |
| Progressbar | OF-ALL/DEF | -8.312 | [-10.378, -6.198] | descriptive |
| Progressbar | TLM-ALL/DEF | -8.027 | [-10.099, -5.907] | descriptive |
| Progressbar | BPM-ALL/DEF | -8.244 | [-10.311, -6.129] | descriptive |
| Calendar | OF-ALL/DEF | -5.273 | [-7.097, -3.414] | descriptive |
| Calendar | TLM-ALL/DEF | -5.904 | [-7.715, -4.056] | descriptive |
| Calendar | BPM-ALL/DEF | -6.658 | [-8.455, -4.825] | descriptive |
| Slider | OF-ALL/DEF | -4.650 | [-7.036, -2.202] | descriptive |
| Slider | TLM-ALL/DEF | -3.918 | [-6.323, -1.452] | descriptive |
| Slider | BPM-ALL/DEF | -3.835 | [-6.242, -1.366] | descriptive |
| Flip | OF-ALL/DEF | -5.817 | [-7.823, -3.768] | descriptive |
| Flip | TLM-ALL/DEF | -6.242 | [-8.239, -4.203] | descriptive |
| Flip | BPM-ALL/DEF | -6.240 | [-8.236, -4.200] | descriptive |
| Panes | OF-ALL/DEF | -6.766 | [-8.953, -4.527] | descriptive |
| Panes | TLM-ALL/DEF | -7.521 | [-9.691, -5.300] | descriptive |
| Panes | BPM-ALL/DEF | -7.774 | [-9.937, -5.559] | descriptive |
| Steady instructions | OF-ALL/DEF | -0.000 | [-0.002, +0.001] | descriptive |
| Steady instructions | TLM-ALL/DEF | -0.000 | [-0.002, +0.001] | descriptive |
| Steady instructions | BPM-ALL/DEF | -0.017 | [-0.018, -0.015] | descriptive |
| Steady cycles | OF-ALL/DEF | -3.200 | [-6.123, -0.185] | descriptive |
| Steady cycles | TLM-ALL/DEF | +0.789 | [-2.254, +3.928] | descriptive |
| Steady cycles | BPM-ALL/DEF | -0.109 | [-3.125, +3.001] | descriptive |
| Steady wall time | OF-ALL/DEF | -3.161 | [-6.100, -0.130] | descriptive |
| Steady wall time | TLM-ALL/DEF | +0.809 | [-2.251, +3.964] | descriptive |
| Steady wall time | BPM-ALL/DEF | -0.016 | [-3.051, +3.113] | descriptive |

## Physical layout, residency and faults

EFL file and text sizes cover 76 ELF providers. Resident pages are the published sum of per-provider steady-state medians. Sizes are byte counts; page counts are descriptive and have no reported interval. [Report 36 · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/36_efl_e2_results.md) · [Report 38 · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/38_efl_e3_results.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)

| Family | Arm | ELF file bytes | Text bytes | Resident pages |
| --- | --- | --- | --- | --- |
| E2 | DEF | 76,576,756 | 7,882,516 | 1144.0 |
| E2 | OF-1 | 76,579,380 | 7,882,584 | 1110.0 |
| E2 | OF-ALL | 76,579,716 | 7,882,560 | 1129.0 |
| E2 | TLM-ALL | 76,579,828 | 7,882,624 | 1122.0 |
| E3 | DEF | 76,576,756 | 7,882,516 | 1144.0 |
| E3 | OF-ALL | 76,579,716 | 7,882,560 | 1129.0 |
| E3 | TLM-ALL | 76,579,828 | 7,882,608 | 1122.0 |
| E4 | DEF | 76,576,756 | 7,882,516 | 1144 |
| E4 | OF-ALL | 76,579,716 | 7,882,560 | 1129 |
| E4 | TLM-ALL | 76,579,828 | 7,882,608 | 1122 |
| E4 | BPM-ALL | 76,571,124 | 7,882,472 | 1132 |

A3 after steady decode. Each triple is in codec / format / util order. Runtime ELF sizes include non-text content. [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) · [analysis.json · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/evidence/a3-20261204/cutoff-final/analysis.json)

| Arm | Text bytes | Runtime ELF bytes | Median resident pages | ARM thunks |
| --- | --- | --- | --- | --- |
| A-BPM | 3,372,696 / 534,444 / 403,940 | 4,585,048 / 929,304 / 742,704 | 1120 / 227 / 182 | 22 / 15 / 11 |
| A-DEF | 3,372,792 / 534,476 / 403,940 | 4,585,080 / 929,384 / 742,656 | 1120 / 227 / 182 | 22 / 15 / 11 |
| A-OF | 3,372,760 / 534,428 / 403,924 | 4,585,176 / 929,256 / 742,704 | 1120 / 227 / 182 | 22 / 15 / 11 |
| A-OFH | 3,372,792 / 534,428 / 403,940 | 4,585,144 / 929,256 / 742,736 | 1120 / 227 / 182 | 22 / 15 / 11 |
| A-TL | 3,372,696 / 534,428 / 403,892 | 4,584,984 / 929,304 / 742,688 | 1120 / 227 / 182 | 22 / 15 / 11 |
| A-TLM | 3,372,760 / 534,444 / 403,940 | 4,585,176 / 929,288 / 742,720 | 1120 / 227 / 182 | 22 / 15 / 11 |

U runtime ELF file sizes in deployed position A (bytes). [place-layout-stdout.txt · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/evidence/l2-20261202/place-layout-stdout.txt)

| Arm | avcodec | avformat | avutil |
| --- | --- | --- | --- |
| U-BP | 4,521,668 | 925,576 | 731,916 |
| U-DEF | 4,003,116 | 739,172 | 570,656 |
| U-FT | 4,521,668 | 925,656 | 731,948 |
| U-OF | 4,521,620 | 925,528 | 731,900 |
| U-SO | 4,521,716 | 925,656 | 731,868 |
| U-TF | 4,521,620 | 925,656 | 731,916 |
| U-TL | 4,521,652 | 925,560 | 731,900 |

Measured executable file pages in separate fault-diagnostic runs. Triples give codec / format / util. U had three runs per endpoint and layout with identical counts within each cell. The one-frame static 4 KiB union model predicted 98/67/37 for DEF and 130/86/46 for OF, increasing in every library; the board observations decreased in all three. Report 08 retired that model as a predictor. [Report 07 · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/07_l2_u_family.md) · [Report 08 · 6172beef](https://github.com/lhmax2010/autofdo_bolt_agent/blob/6172beef4ab4ebf7ff7bfbca7955a6c8dd393416/docs/workflow/m6/08_l2_sensitivity_l3_seal.md) · [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md) · [page-model.json · c00d500f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c00d500fe81236072778e1e371a8d06aad5b1c26/docs/workflow/m6/evidence/l2-20261202/page-model.json)

| Endpoint | DEF | OF | BP | TL |
| --- | --- | --- | --- | --- |
| U ToS one frame | 98 / 67 / 37 | 64 / 28 / 13 | — | — |
| U ToS 60 frames | 102 / 67 / 37 | 67 / 28 / 13 | — | — |
| U Sintel 60 packets | 80 / 67 / 34 | 52 / 33 / 14 | — | — |
| P1 ToS one frame | — | — | 75 / 29 / 13 | 75 / 29 / 13 |

P1-DEF used BBB 60 frames for its ten fault runs, which prevents a same-workload comparison with P1-BP and P1-TL here. No A arm qualified for a post-selection fault diagnosis. The A and P1 outcome reports do not tabulate per-arm ELF sizes or steady resident-page counts. EFL reports steady resident pages, a different measurement from first-fault pages. [Report 12 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/12_l3_a_family.md) · [Report 15 · c670adae](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c670adae991148c7859fc52fabb3a53df140182b/docs/workflow/m6/15_l3_p1_timing_stop.md) · [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md) · [Report 36 · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/36_efl_e2_results.md) · [Report 38 · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/38_efl_e3_results.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)

## Known defects and verified mitigations

**CGProfile and ARM libcalls.** A hot call in FFmpeg timestamp code lowered from `llvm.log10.f64` to `log10`. The Thumb text relocation named the libcall, while call-graph metadata emitted an undefined intrinsic symbol. In P1, compiling just the timestamp unit with `-fno-builtin-log10` restored the ordinary symbol across all three arms. A separate scan found zero undefined `llvm.*` names across 586 retained objects and six archives. The proposed pass change filters intrinsic callees, sacrificing their edge weights while retaining ordinary edges. Report 14 recorded patch applicability; the P1 formal runs used the unit-level workaround. [Report 13 · c070c776](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c070c776c922ccf902e4deeb632d4ef9f2d42dbf/docs/workflow/m6/13_p1_arm_callgraph_diagnosis.md) · [Report 14 · 0da4e576](https://github.com/lhmax2010/autofdo_bolt_agent/blob/0da4e5765e886a7d661b7dd1ffdbf221f29624fa/docs/workflow/m6/14_llvm_cgprofile_intrinsic_patch.md) · [Report 15 · c670adae](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c670adae991148c7859fc52fabb3a53df140182b/docs/workflow/m6/15_l3_p1_timing_stop.md) · [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md)

**LLD BP and ELF mapping symbols.** In E3, 1,070 local functions occurred in the traces but their sections were indexed under `$t`. Correcting IRPGO names alone left BPM at 833,814 B. The ELF linker fix prefers the first function/object when the current representative is a local ARM or AArch64 mapping symbol. In the Thumb fixture it recovered the two-byte hot function. All six original patch-validation tests passed. E4 coverage reached 1,030,120 B against the 1,019,817 B threshold; 1,655 object memberships across 76 providers matched. E3’s 186,003 B threshold deficit and 196,306 B of omitted OF-ALL functions describe different quantities. [Report 37c · f1218388](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f12183884d7b79355d68d36a1bf31161e17d9fb9/docs/workflow/m6/37c_efl_e3_bpm_fix.md) · [Report 41 · c020162a](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c020162af14c2ab0a1ccca581aff82827e285615/docs/workflow/m6/41_lld_bp_mapping_symbol.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)

## Recommended workflow

1. Freeze the release compiler, linker, per-provider ET_REL and response files, archive order, and AutoFDO profile. Compile C_A with the release sample profile, function sections, stable internal linkage names and the bare entry hook. Collect a first-entry trace for each process/run. Preserve run and DSO boundaries, build ID, Thumb address normalization and symbol-binding evidence. [Asset index · f58bb869](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f58bb869a6024fca5d92a901462e51fe119f8e5c/docs/shared/orderfile_joint/ASSET_INDEX.md) · [Report 28 · 40b86133](https://github.com/lhmax2010/autofdo_bolt_agent/blob/40b8613353f6dc19f1a34d2dc99ad499e2ad0e79/docs/workflow/m6/28_a3_registration.md)

2. Resolve traces to release names per DSO. Keep unique linkage names and suffixes, use object-file identity for local IRPGO names, and count missing or ambiguous bindings. For TLM, encode one temporal trace per run, merge to indexed profdata and run `llvm-profdata order`. Link the resulting per-provider symbol list with call-graph fill. A matched median-rank OF is a measured alternative. [Report 28 · 40b86133](https://github.com/lhmax2010/autofdo_bolt_agent/blob/40b8613353f6dc19f1a34d2dc99ad499e2ad0e79/docs/workflow/m6/28_a3_registration.md) · [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) · [Report 37c · f1218388](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f12183884d7b79355d68d36a1bf31161e17d9fb9/docs/workflow/m6/37c_efl_e3_bpm_fix.md)

3. For multiple scenarios, train with distinct representative workloads and reserve separate held-out scenes. Feed the same per-run traces to the Chromium merger (OF-ALL), `llvm-profdata order` (TLM-ALL) or patched LLD BP (BPM-ALL). For BPM, pass the indexed profile directly to LLD. E4 supports practical equivalence for its three registered comparisons; method selection can use the available linker and the required profile/list format. [Report 35 · 7dd7aabb](https://github.com/lhmax2010/autofdo_bolt_agent/blob/7dd7aabb22f8b9c2e692d1ef90244c2a30093d4d/docs/workflow/m6/35_efl_e2_registration.md) · [Report 37c · f1218388](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f12183884d7b79355d68d36a1bf31161e17d9fb9/docs/workflow/m6/37c_efl_e3_bpm_fix.md) · [Report 41 · c020162a](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c020162af14c2ab0a1ccca581aff82827e285615/docs/workflow/m6/41_lld_bp_mapping_symbol.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)

4. Replay a default link and verify its identity. For every arm check ET_REL identity, executable prefix bytes in the link map, name resolution and coverage against the reference orderfile, plus per-scenario correctness and actual loaded DSOs. Record ELF/text size and thunks. Verify cold pages before startup and measure steady state separately with a predeclared margin. [Report 28 · 40b86133](https://github.com/lhmax2010/autofdo_bolt_agent/blob/40b8613353f6dc19f1a34d2dc99ad499e2ad0e79/docs/workflow/m6/28_a3_registration.md) · [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) · [Report 35 · 7dd7aabb](https://github.com/lhmax2010/autofdo_bolt_agent/blob/7dd7aabb22f8b9c2e692d1ef90244c2a30093d4d/docs/workflow/m6/35_efl_e2_registration.md) · [Report 41 · c020162a](https://github.com/lhmax2010/autofdo_bolt_agent/blob/c020162af14c2ab0a1ccca581aff82827e285615/docs/workflow/m6/41_lld_bp_mapping_symbol.md) · [Report 42 · df53d361](https://github.com/lhmax2010/autofdo_bolt_agent/blob/df53d361c19a764e497c7a9ccb93058d745a7368/docs/workflow/m6/42_efl_e4_registration.md)

## Scope and discrepancies in the record

- P expired without admission on 5 December 2026 at 05:20:32 PST, with 0/72 formal blocks. C5 and C6 have no P result. P1 has its own profile and descriptive endpoints. A2 had no formal blocks. [Report 18 · 979915bd](https://github.com/lhmax2010/autofdo_bolt_agent/blob/979915bdf6b53a3093d1bc17104232329d926c05/docs/workflow/m6/18_l3_a2_paused.md) · [Report 19 · 9ffd33f9](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9ffd33f9cae1b4663360feab26155e05091def54/docs/workflow/m6/19_l3_p1_completed.md) · [Report 27a · 0452cdd8](https://github.com/lhmax2010/autofdo_bolt_agent/blob/0452cdd87d30505db0141513c0df7ff63bae21ba/docs/workflow/m6/27a_l3_p_dc_results.md) · [Report 27b · e50324a8](https://github.com/lhmax2010/autofdo_bolt_agent/blob/e50324a8c78c8583b54ed35b063596011ea0bc49/docs/workflow/m6/27b_l3_p_expiry.md)

- Different sessions used different baselines, workloads and sometimes different release artifacts. E2 and E3 TLM-ALL have text sizes of 7,882,624 and 7,882,608 B following a documented name/order correction. For example, matched FFmpeg OF/DEF on ToS one frame was −13.666% in A and −19.636% in A3. Relative gains and steady-state point estimates belong to the family and endpoint where they were measured. [Report 12 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/12_l3_a_family.md) · [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) · [Report 36 · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/36_efl_e2_results.md) · [Report 37c · f1218388](https://github.com/lhmax2010/autofdo_bolt_agent/blob/f12183884d7b79355d68d36a1bf31161e17d9fb9/docs/workflow/m6/37c_efl_e3_bpm_fix.md) · [Report 38 · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/38_efl_e3_results.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)

- Report 12 calls the held-out Sintel endpoint “single frame.” Its sealed timing script selects 60 video packets and stream copy for Sintel (SHA-256 `55be25dcdd4713a82c0631f395a1f0f986d1a96b65cca5cdf271006919a163a7`). The A table identifies the input by name and retains the published estimate. [Report 12 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/12_l3_a_family.md) · [executors.sha256 · 90789198](https://github.com/lhmax2010/autofdo_bolt_agent/blob/9078919801760650836645395c97751dff9c1b2b/docs/workflow/m6/evidence/l3-a-20261202/executors.sha256)

- A3 report 32 retains the pre-recovery descriptive-only interpretation. Report 30 incorporates the subsequent final oracle and cleanup receipts and gives the simultaneous intervals for the same 78 complete-cycle blocks. E2, E3 and E4 also preserve earlier stop/status entries; their dated final outcome sections supply the results above. [Report 32 · 41441ef5](https://github.com/lhmax2010/autofdo_bolt_agent/blob/41441ef5fdf5cf45a660b87e710993f5bf0a9d18/docs/workflow/m6/32_a3_results_after_resume.md) · [Report 30 · 3ce6dc0f](https://github.com/lhmax2010/autofdo_bolt_agent/blob/3ce6dc0fa5266fd7826bc15a52a8a8686f649ee5/docs/workflow/m6/30_a3_results.md) · [Report 36 · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/36_efl_e2_results.md) · [Report 38 · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/38_efl_e3_results.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)

- E3 A/A simultaneous half-widths were 7.942% for cycles and 0.003225% for instructions. The prespecified steady-state decision required both counters. E2 wall-time intervals also crossed +1%. E4 steady-state contrasts are descriptive. No pooled steady-state or across-session absolute speed claim is supported. [Report 36 · 79746def](https://github.com/lhmax2010/autofdo_bolt_agent/blob/79746def19d38b618eb7077a4c3d822cac293125/docs/workflow/m6/36_efl_e2_results.md) · [Report 37 · 2d3c5f79](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2d3c5f79094bcfce27d7680facfb215977a8ddc4/docs/workflow/m6/37_efl_e3_registration.md) · [Report 38 · 2fcee546](https://github.com/lhmax2010/autofdo_bolt_agent/blob/2fcee54656253ce2f882eb53e7c2d3e2284dbd19/docs/workflow/m6/38_efl_e3_results.md) · [Report 42 · df53d361](https://github.com/lhmax2010/autofdo_bolt_agent/blob/df53d361c19a764e497c7a9ccb93058d745a7368/docs/workflow/m6/42_efl_e4_registration.md) · [Report 43 · a5adeaf4](https://github.com/lhmax2010/autofdo_bolt_agent/blob/a5adeaf4cebcf4bff5c51334ee25dc71c13b1d44/docs/workflow/m6/43_efl_e4_results.md)
