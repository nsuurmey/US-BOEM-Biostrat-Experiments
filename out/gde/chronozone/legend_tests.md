# Legend tests (rerun by build_gde.py)

Data tests of the BOEM bathymetric order for ECOZONE codes. Water depth is the header field as stored (assumed feet); chart zones are metres (0.3048 m/ft).

## Shallowest interval per report vs present-day header water depth (ft)

| wd        |   0 |   1 |   2 |   3 |   4 |   5 |   6 |   7 |
|:----------|----:|----:|----:|----:|----:|----:|----:|----:|
| <=50      |  18 | 121 | 288 | 272 | 167 |   7 |   4 |   0 |
| 50-100    |  27 | 225 | 360 | 273 | 116 |  20 |   8 |   0 |
| 100-200   |  13 | 144 | 464 | 594 | 273 |  51 |  13 |   1 |
| 200-500   |   3 |  99 | 303 | 879 | 549 | 166 |  33 |   1 |
| 500-1000  |   1 |   9 |  22 |  49 | 114 |  75 |  20 |   0 |
| 1000-2000 |   0 |   2 |  11 |  46 | 130 | 123 |  28 |   1 |
| 2000-4000 |   1 |   2 |  12 |  23 | 207 | 333 |  72 |   0 |
| >4000     |   2 |   1 |   3 |  16 | 207 | 380 | 125 |   5 |

Modal code per water-depth bin: <=50: 2, 50-100: 2, 100-200: 3, 200-500: 3, 500-1000: 4, 1000-2000: 4, 2000-4000: 5, >4000: 5

## Downhole transitions

- to a higher code: 13,288; to a lower code: 7,521; equal: 0; deepen share 63.9%

## ECOZONE EQ MMS group vs code (share of intervals)

| g     |   0 |    1 |    2 |    3 |    4 |    5 |   6 |   7 |
|:------|----:|-----:|-----:|-----:|-----:|-----:|----:|----:|
| N     | 4.3 | 30   | 28   | 25.1 |  7.7 |  3.4 | 1.4 | 0   |
| Y     | 0.7 |  6   | 15.1 | 23.5 | 27.6 | 20.2 | 6.7 | 0.3 |
| blank | 2.4 |  4.6 | 13.2 | 23.7 | 27.7 | 20.7 | 7.1 | 0.6 |

## Code 0 (Terrestrial, user-stated) profile

- intervals: 237 in 189 reports
- code above: 1 = 86, 4-6 = 64, none = 65; code below: 1 = 105, 4-6 = 59, none = 58
- median present-day water depth: code-0 intervals 114 ft vs all intervals 230 ft
- first interval in report: 65; last interval: 58
- code >= 4 directly above AND below (POSSIBLE_TRANSPORTED_TERRESTRIAL candidates): 53

## Pleistocene (and other slices) north-south check

| slice                     |   wells |   spearman_rho |   pct_agree |   n_tested |
|:--------------------------|--------:|---------------:|------------:|-----------:|
| PLM Middle Pleistocene    |    1495 |         -0.387 |        82.9 |       1476 |
| PLL Lower Pleistocene     |    2608 |         -0.448 |        83.6 |       2591 |
| PU Upper Pliocene         |    2554 |         -0.536 |        83.9 |       2540 |
| PL Lower Pliocene         |    2049 |         -0.541 |        82   |       2037 |
| MUU Upper Upper Miocene   |    1994 |         -0.508 |        78.7 |       1983 |
| MLU Lower Upper Miocene   |    1259 |         -0.342 |        75.6 |       1249 |
| MUM Upper Middle Miocene  |     999 |         -0.275 |        75.2 |        984 |
| MMM Middle Middle Miocene |    1013 |         -0.262 |        77   |       1000 |
| MLM Lower Middle Miocene  |     743 |         -0.336 |        75.9 |        725 |
| MUL Upper Lower Miocene   |     544 |         -0.304 |        70.7 |        526 |
| MML Middle Lower Miocene  |     603 |         -0.379 |        69.9 |        584 |
| MLL Lower Lower Miocene   |     390 |         -0.344 |        68.8 |        368 |
| OU Upper Oligocene        |     239 |         -0.287 |        77.5 |        213 |
| OL Lower Oligocene        |     154 |         -0.276 |        78.8 |        132 |
| EU Upper Eocene           |     133 |         -0.26  |        75.9 |        116 |
| EM Middle Eocene          |     158 |         -0.27  |        71.7 |        138 |
| EL Lower Eocene           |     134 |         -0.402 |        70.3 |        118 |

Expectation: negative Spearman rho (shallower codes toward the northern coast) and a high agreement share. Disagreeing wells are reported, not corrected.
