# Comparing the options

Written by `analysis/decision.py`. Do not edit by hand. Money is in rupees, for the 56 nights since launch, after store cost. Brackets show the 95% range.

| Option | Official | Refunds cost 22% | Refunds cost 100% |
|---|---:|---:|---:|
| A. Keep as is | -631,513 | -714,893 | -1,010,512 |
| B. Keep 4 cities, everyone pays | -368,029 (-424,256 to -311,802) | -446,021 (-500,154 to -391,888) | -722,540 (-778,838 to -666,242) |
| C. Keep Bengaluru and Mumbai, everyone pays | 69,344 (24,197 to 114,492) | 16,110 (-27,292 to 59,512) | -172,630 (-217,381 to -127,879) |
| D. Stop all nights | 0 | 0 | 0 |
| Bengaluru only, everyone pays | 75,430 (42,433 to 108,427) | 46,640 (14,919 to 78,362) | -55,433 (-88,679 to -22,186) |

Refund limit: Bengaluru alone stays above zero until refunds cost 58% of their value. Bengaluru and Mumbai together stay above zero until 29%.

## Each city if everyone pays the Rs 25 fee

| City | As it is now | Everyone pays | 95% range | If refunds cost 22% | If refunds cost 100% |
|---|---:|---:|---:|---:|---:|
| Bengaluru | -17,816 | 75,430 | 42,433 to 108,427 | 46,640 | -55,433 |
| Gurugram | -265,380 | -226,502 | -249,830 to -203,174 | -240,784 | -291,421 |
| Hyderabad | -263,896 | -210,871 | -234,934 to -186,808 | -221,347 | -258,490 |
| Mumbai | -84,422 | -6,086 | -36,899 to 24,728 | -30,530 | -117,197 |

| City | Margin per paid order | Orders per store-night expected | Needed | Share of store cost that must be saved for a pause to pay | Orders that must follow if 2 of 4 stores open |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 61.83 | 42.6 | 37.2 | 115% | 44% |
| Gurugram | 61.08 | 21.1 | 37.7 | 56% | 89% |
| Hyderabad | 63.28 | 21.5 | 36.3 | 59% | 85% |
| Mumbai | 61.93 | 36.7 | 37.1 | 99% | 51% |

## Assumptions

- "Everyone pays" gives every person the average result of the control group in their city.
- Pausing a city saves the full Rs 2,300 per store per night. The cost sheet does not say how much is really saved, so the table shows the share needed.
- Day orders do not change when nights stop. The data has no city where nights were stopped, so this is untested.
