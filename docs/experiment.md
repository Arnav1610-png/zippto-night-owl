# The free-delivery experiment

Written by `analysis/experiment.py`. Do not edit by hand. Money is in rupees. Everyone assigned is counted, including people who never ordered at night.

## Was the split fair?

- Group sizes: 21,098 free delivery, 20,902 control. A 50/50 split would give a gap this big or bigger often (p = 0.34).
- City mix: no real difference (p = 0.49).
- Orders before launch: 3.408 vs 3.414 (p = 0.83).
- GMV before launch: 1,962 vs 1,973 (p = 0.53).

## Main results

| Result | Free delivery | Control | Difference | 95% interval | p | p, adjusted for 4 tests |
|---|---:|---:|---:|---:|---:|---:|
| Placed any night order, % | 21.53 | 21.18 | 0.35 | -0.43 to 1.14 | 0.377 | 0.755 |
| Night orders per person | 0.7467 | 0.6501 | 0.0966 | 0.0670 to 0.1262 | < 0.001 | < 0.001 |
| Night order value | 475.54 | 474.54 | 0.99 | -4.21 to 6.19 | 0.708 | 0.755 |
| Night margin per person, before store cost | 27.82 | 40.30 | -12.48 | -14.16 to -10.80 | < 0.001 | < 0.001 |

## Where the extra orders come from

- All night orders per person: +14.9% (10.1% to 19.8%).
- More buyers: +1.7% (-2.0% to 5.5%).
- More orders per buyer: +13.0% (10.6% to 15.4%), from 3.07 to 3.47.

## Does the effect fade?

| Week | Free delivery | Control | Lift, % | 95% interval |
|---:|---:|---:|---:|---:|
| 1 | 0.1084 | 0.0794 | 36.6 | 27.0 to 46.9 |
| 2 | 0.1003 | 0.0789 | 27.2 | 18.2 to 36.8 |
| 3 | 0.0954 | 0.0851 | 12.0 | 4.1 to 20.6 |
| 4 | 0.0904 | 0.0790 | 14.4 | 6.2 to 23.2 |
| 5 | 0.0883 | 0.0801 | 10.2 | 2.2 to 18.8 |
| 6 | 0.0917 | 0.0815 | 12.5 | 4.5 to 21.1 |
| 7 | 0.0880 | 0.0819 | 7.5 | -0.4 to 15.9 |
| 8 | 0.0842 | 0.0843 | -0.0 | -7.2 to 7.7 |

Trend test: each week, the gap between the groups shrinks by 0.00337 night orders per person (p: < 0.001). Without launch week, the shrinkage is 0.00264 (p: < 0.001).

## Did free nights change day orders?

| Result | Free delivery | Control | Difference | 95% interval | p |
|---|---:|---:|---:|---:|---:|
| Day orders per person | 3.454 | 3.421 | 0.033 | -0.026 to 0.091 | 0.275 |
| Day margin per person | 336.55 | 331.54 | 5.01 | -1.07 to 11.09 | 0.106 |

## Could this be wrong?

- **Eight weeks is short.** The lift was still falling in week 8, so the long-run effect is unknown.
- **We don't know who saw the offer.** The data shows who was assigned free delivery, not who noticed it. The result is the effect of offering it, which is what the decision needs.
- **Orders per buyer is a weaker comparison.** Free delivery may change who becomes a buyer, so buyers in the two groups need not be alike.
- **What a habit would look like:** take the free offer away and see whether that group keeps ordering more. Nobody lost the offer in these 8 weeks, so the data can't show this.
