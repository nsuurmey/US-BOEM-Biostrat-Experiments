# Sands reservoir environment crosstabs (chronozone slicing)

3,540 discovery-well sands have a converted MD; 2,037 have an ecozone at the sand top (`out/atlas/depth_rules.py`, one report per sand: the first report with an ecozone). The other sands have no MD (SS_BELOW_TD, NO_TVD_PAIRS, DEPTH_OUT_OF_RANGE) and are not in this table, by user ruling.

## Play class x ecozone (sands)

| play_class   |   0 |   1 |   2 |   3 |   4 |   5 |   6 |   7 |
|:-------------|----:|----:|----:|----:|----:|----:|----:|----:|
| A            |   1 |  49 | 183 | 472 | 272 |  27 |   1 |   0 |
| B            |   2 |  15 |  49 | 120 | 233 | 364 | 104 |   2 |
| C            |   0 |   0 |   0 |   1 |   0 |   0 |   0 |   0 |
| Other        |   1 |  26 |  34 |  52 |  25 |   4 |   0 |   0 |

## BOEM chronozone x ecozone (sands)

| chronozone   |   0 |   1 |   2 |   3 |   4 |   5 |   6 |   7 |
|:-------------|----:|----:|----:|----:|----:|----:|----:|----:|
| EL           |   0 |   0 |   0 |   0 |   1 |   2 |   2 |   2 |
| JU           |   1 |   1 |   2 |   0 |   0 |   0 |   0 |   0 |
| KLL          |   0 |   0 |   0 |   1 |   0 |   0 |   0 |   0 |
| LU           |   0 |   0 |   0 |   0 |   1 |   0 |   1 |   0 |
| MLL          |   2 |   6 |  14 |  32 |  14 |   0 |   1 |   0 |
| MLM          |   0 |   1 |  15 |   5 |  10 |   7 |  11 |   0 |
| MLU          |   0 |   7 |  19 |  26 |  49 |  45 |   6 |   0 |
| MML          |   0 |   4 |  11 |  31 |  15 |   1 |   2 |   0 |
| MMM          |   0 |   9 |  16 |  39 |  35 |  39 |  21 |   0 |
| MUL          |   0 |  14 |  34 |  69 |  18 |   1 |   4 |   0 |
| MUM          |   1 |   0 |   9 |  19 |  27 |  28 |  14 |   0 |
| MUU          |   0 |  17 |  58 | 104 | 109 |  44 |  23 |   0 |
| OL           |   0 |   0 |   0 |   0 |   0 |   2 |   0 |   0 |
| PL           |   0 |   4 |  12 |  52 |  65 |  75 |  13 |   0 |
| PLL          |   0 |  16 |  49 | 153 |  87 |  60 |   3 |   0 |
| PLM          |   0 |   8 |   4 |   6 |  13 |   4 |   0 |   0 |
| PU           |   0 |   3 |  23 | 108 |  86 |  87 |   4 |   0 |

## Original BOE (as reported, no unit) summed by ecozone

|   ecozone |   sands |   orig_boe_sum |
|----------:|--------:|---------------:|
|         0 |       4 |    4.06658e+07 |
|         1 |      90 |    2.48397e+08 |
|         2 |     266 |    1.26526e+09 |
|         3 |     645 |    2.35441e+09 |
|         4 |     530 |    5.12287e+09 |
|         5 |     395 |    5.70105e+09 |
|         6 |     105 |    3.28749e+09 |
|         7 |       2 |    7.52696e+07 |

## Position relative to the approximate shelf edge (sands in a mapped slice with a shelf-edge line)

3,515 sands; signed distance = km to the dashed line of the sand's own slice, positive basinward, negative landward (sign from the class of the nearest well with a call). Flags: {'none': 3475, 'BEYOND_MASK_NEAREST_WELL': 40, 'SLICE_NOT_MAPPED': 25}.

| play_class   |   basinward |   landward |   share_basinward |
|:-------------|------------:|-----------:|------------------:|
| A            |         574 |       1355 |             0.298 |
| B            |         992 |        245 |             0.802 |
| Other        |          73 |        276 |             0.209 |
