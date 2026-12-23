# Comparing the options

Written by `analysis/decision.py`. Do not edit by hand. Money is in rupees, for the 56 nights since launch, after store cost. Brackets show the 95% range.

- **A:** keep as is
- **B:** keep 4 cities, everyone pays
- **C:** keep Bengaluru and Mumbai, everyone pays
- **D:** stop all nights

| Costs counted | A | B | C | D | Bengaluru only |
|---|---:|---:|---:|---:|---:|
| Official | -631,513 | -368,029 (-424,256 to -311,802) | 69,344 (24,197 to 114,492) | 0 | 75,430 (42,433 to 108,427) |
| Refunds cost 22% | -714,893 | -446,021 (-500,154 to -391,888) | 16,110 (-27,292 to 59,512) | 0 | 46,640 (14,919 to 78,362) |
| Refunds cost 100% | -1,010,512 | -722,540 (-778,838 to -666,242) | -172,630 (-217,381 to -127,879) | 0 | -55,433 (-88,679 to -22,186) |
| Zippto pays all discounts | -879,615 | -601,748 (-652,433 to -551,064) | -80,931 (-121,780 to -40,082) | 0 | -4,908 (-34,756 to 24,941) |
| All discounts, refunds cost 22% | -962,995 | -679,741 (-728,426 to -631,055) | -134,165 (-173,342 to -94,988) | 0 | -33,697 (-62,306 to -5,089) |
| All discounts, refunds cost 100% | -1,258,613 | -956,259 (-1,008,458 to -904,061) | -322,905 (-364,466 to -281,343) | 0 | -135,770 (-166,646 to -104,895) |

The cost sheet ("Official") leaves out refunds and counts only 22% of each discount as a cost. The other rows show what happens if Zippto carries more.

- **Refund limit:** Bengaluru alone stays above zero until refunds cost 58% of their value. With Mumbai, the limit is 29%.
- **Discount limit:** Bengaluru alone stays above zero until Zippto pays 95% of each discount. With Mumbai, the limit is 58%.

## Each city if everyone pays the Rs 25 fee

| City | As it is now | Everyone pays | 95% range | If refunds cost 22% | If refunds cost 100% | If Zippto pays all discounts |
|---|---:|---:|---:|---:|---:|---:|
| Bengaluru | -17,816 | 75,430 | 42,433 to 108,427 | 46,640 | -55,433 | -4,908 |
| Gurugram | -265,380 | -226,502 | -249,830 to -203,174 | -240,784 | -291,421 | -267,328 |
| Hyderabad | -263,896 | -210,871 | -234,934 to -186,808 | -221,347 | -258,490 | -253,490 |
| Mumbai | -84,422 | -6,086 | -36,899 to 24,728 | -30,530 | -117,197 | -76,023 |

| City | Margin per paid order | Orders per store-night expected | Needed | Fee needed if no orders are lost | Share of store cost that must be saved for a pause to pay | Orders that must follow if 2 of 4 stores open |
|---|---:|---:|---:|---:|---:|---:|
| Bengaluru | 61.83 | 42.6 | 37.2 | 17 | 115% | 44% |
| Gurugram | 61.08 | 21.1 | 37.7 | 73 | 56% | 89% |
| Hyderabad | 63.28 | 21.5 | 36.3 | 69 | 59% | 85% |
| Mumbai | 61.93 | 36.7 | 37.1 | 26 | 99% | 51% |

## The 4-week trial

Each city is paused if it averages fewer orders than its own break-even. On today's numbers, Mumbai has about a 36% chance of passing and Bengaluru is almost certain to pass (100%).

## Assumptions

- "Everyone pays" gives every person the average result of the control group in their city.
- Pausing a city saves the full Rs 2,300 per store per night. The cost sheet does not say how much is really saved, so the table shows the share needed.
- Day orders do not change when nights stop. They did not fall when nights began (see `experiment.md`), but no city has stopped nights, so this is untested.
