# Decisions

Choices that change a published number: the options, what was picked, and the effect.

## 1. Which date does a refund belong to?

Refund rows are stamped 6 hours after the order, so some refunds fall after launch for orders placed before it. `questions.md` does not say which date to use.

- **Option A:** the date of the original order.
- **Option B:** the date on the refund row.
- **Picked:** A, set in the project brief. The refund undoes that sale, so it belongs with it. The same rule keeps night refunds in the night band.
- **Effect:** net GMV since launch is Rs 95,121,024.41 under A and Rs 95,107,808.25 under B, a gap of Rs 13,216.16 (row 8 of `data_quality.md`). The city ranking is the same.
