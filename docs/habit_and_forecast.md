# Do night users order more by day? And what comes next?

Written by `analysis/forecast.py`. Do not edit by hand.

## Night users against everyone else

The fair test is the experiment (see `experiment.md`): free nights did not change day orders. This second view compares people who chose to order at night with those who did not.

| Group | People | Day orders, 8 weeks before | Day orders, 8 weeks after | Change |
|---|---:|---:|---:|---:|
| Ordered at night | 8,968 | 3.454 | 3.439 | -0.015 |
| Never ordered at night | 33,032 | 3.399 | 3.437 | +0.038 |

Difference in change: -0.053 day orders per person (95% range -0.114 to +0.008).

It is weaker than the experiment because people picked their own group.

## Night orders for the next 4 weeks

Assumes nothing changes: four cities open, and the same half of customers get free delivery.

| Method | Average miss on held-out weeks |
|---|---:|
| Same as last week | 3.1% |
| Fading offer | 4.1% |
| Average of last 4 weeks | 4.1% |
| Straight line | 7.2% |

Best method: **Same as last week**.

| Week | Bengaluru | Mumbai | Gurugram | Hyderabad | All cities |
|---|---:|---:|---:|---:|---:|
| 23-29 Nov | 1,223 (1,110 to 1,320) | 1,111 (1,010 to 1,200) | 619 (540 to 680) | 585 (510 to 650) | 3,538 (3,330 to 3,680) |
| 30 Nov-6 Dec | 1,223 (1,110 to 1,320) | 1,111 (1,010 to 1,200) | 619 (540 to 680) | 585 (510 to 650) | 3,538 (3,330 to 3,680) |
| 7-13 Dec | 1,223 (1,110 to 1,320) | 1,111 (1,010 to 1,200) | 619 (540 to 680) | 585 (510 to 650) | 3,538 (3,330 to 3,680) |
| 14-20 Dec | 1,223 (1,110 to 1,320) | 1,111 (1,010 to 1,200) | 619 (540 to 680) | 585 (510 to 650) | 3,538 (3,330 to 3,680) |
| **4 weeks** | **4,892** | **4,444** | **2,476** | **2,340** | **14,152** |

Four-week total from each method: Same as last week 14,152; Average of last 4 weeks 14,280; Straight line 13,433; Fading offer 13,785.

Eight weeks can support a guess about the next four. They cannot show holidays, festivals, weather or new competitors, because none can be separated out in so short a time.
