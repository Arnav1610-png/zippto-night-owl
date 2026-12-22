# Unit economics since launch

Written by `analysis/margin.py`. Do not edit by hand. All money is in rupees.

## What one order earns

| Per order | Night | Day |
|---|---:|---:|
| GMV | 475.08 | 575.30 |
| Discount | 10.84 | 11.73 |
| Delivery fee | 11.58 | 15.00 |
| Net revenue | 113.71 | 138.99 |
| Rider | 58.00 | 34.81 |
| Packaging | 7.00 | 7.00 |
| Night store | 70.23 | 0.00 |
| **Margin** | -21.52 | 97.17 |
| Orders | 29,343 | 144,383 |

Net revenue = 22% x (GMV - discount) + delivery fee. Margin = net revenue - rider - packaging - night store.

## Margin per order by city and hour (orders in brackets)

| City | 00-04 | 04-06 | 06-12 | 12-17 | 17-22 | 22-24 |
|---|---:|---:|---:|---:|---:|---:|
| Hyderabad | -52.14 (5,061) | no orders | 96.94 (5,523) | 98.11 (7,035) | 97.99 (10,467) | 91.37 (2,556) |
| Gurugram | -50.65 (5,239) | no orders | 98.12 (5,413) | 99.33 (7,121) | 98.04 (10,625) | 90.26 (2,611) |
| Mumbai | -9.41 (8,973) | no orders | 97.62 (9,342) | 98.39 (12,097) | 97.74 (18,382) | 90.41 (4,532) |
| Bengaluru | -1.77 (10,070) | no orders | 97.70 (10,267) | 99.50 (13,182) | 96.97 (20,273) | 88.85 (4,957) |

## Orders each store needs per night to break even

| City | Orders per store-night | Margin before store cost | Orders needed | Gap | Total night margin |
|---|---:|---:|---:|---:|---:|
| Hyderabad | 22.6 | 49.65 | 46.3 | +23.7 | -263,896 |
| Gurugram | 23.4 | 47.68 | 48.2 | +24.8 | -265,380 |
| Mumbai | 40.1 | 48.01 | 47.9 | +7.9 | -84,422 |
| Bengaluru | 45.0 | 49.39 | 46.6 | +1.6 | -17,816 |
| All cities | 32.7 | 48.71 | 47.2 | +14.5 | -631,513 |

Store-nights with no orders: 0 of 896.

## If refunds are counted as a cost (night orders)

| View | City | Margin before store cost | Margin per order | Orders needed | Orders per store-night |
|---|---:|---:|---:|---:|---:|
| Official (refunds ignored) | Hyderabad | 49.65 | -52.14 | 46.3 | 22.6 |
| Official (refunds ignored) | Gurugram | 47.68 | -50.65 | 48.2 | 23.4 |
| Official (refunds ignored) | Mumbai | 48.01 | -9.41 | 47.9 | 40.1 |
| Official (refunds ignored) | Bengaluru | 49.39 | -1.77 | 46.6 | 45.0 |
| Official (refunds ignored) | All cities | 48.71 | -21.52 | 47.2 | 32.7 |
| Refunds cost 22% of their value | Hyderabad | 47.12 | -54.67 | 48.8 | 22.6 |
| Refunds cost 22% of their value | Gurugram | 44.85 | -53.49 | 51.3 | 23.4 |
| Refunds cost 22% of their value | Mumbai | 45.08 | -12.34 | 51.0 | 40.1 |
| Refunds cost 22% of their value | Bengaluru | 46.47 | -4.69 | 49.5 | 45.0 |
| Refunds cost 22% of their value | All cities | 45.87 | -24.36 | 50.1 | 32.7 |
| Refunds cost their full value | Hyderabad | 38.16 | -63.64 | 60.3 | 22.6 |
| Refunds cost their full value | Gurugram | 34.81 | -63.53 | 66.1 | 23.4 |
| Refunds cost their full value | Mumbai | 34.69 | -22.73 | 66.3 | 40.1 |
| Refunds cost their full value | Bengaluru | 36.11 | -15.06 | 63.7 | 45.0 |
| Refunds cost their full value | All cities | 35.79 | -34.44 | 64.3 | 32.7 |

Day margin per order under the same three views: 97.17, 94.88 and 86.76.

## If Zippto pays the whole discount

The cost sheet formula counts only 22% of each discount as a cost. If Zippto funds discounts in full, margin per order is -29.98 at night and 88.03 by day.
