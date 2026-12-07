# Validation vs out/ref/explorer_stats.json (G)

| check | expected | actual | result |
|---|---|---|---|
| reports (header records) | 14732 | 14732 | PASS |
| rows (paleo records) | 197059 | 197059 | PASS |
| distinct_ages | 906 | 906 | PASS |
| placeholder age "- - - - -" | 21038 | 21038 | PASS |
| eco_blank_rows | 58172 | 58172 | PASS |
| sidetrack_nonzero | 2937 | 2937 | PASS |
| lo_gt_md (low_sample>borehole_md) | 420 | 420 | PASS |
| hi_gt_lo | 4 | 4 | PASS |
| tot_mis (total_reports != reports per api) | 105 | 105 | PASS |
| rel_lt_eff (release<effective date) | 822 | 822 | PASS |
| ecoeq_blank | 7218 | 7218 | PASS |
| rem_blank | 8502 | 8502 | PASS |
| lease_n (distinct non-blank) | 5240 | 5240 | PASS |
| blocks_n (distinct non-blank) | 4052 | 1316 | FAIL |
| api10 (distinct) | 10620 | 10620 | PASS |
| apis (distinct api12) | 12371 | 12371 | PASS |
| dups (dup report keys) | 0 | 0 | PASS |
| paleo orphans vs header (not in ref) | 0 | 0 | PASS |

Note: blocks_n FAIL as literally defined (distinct block text = 1316); explorer counts distinct (area, block) pairs, which gives 4052 = expected (hypothesis confirmed, not counted as pass).
