# Decisions

Choices that change a published number: the options, what was picked, and the effect.

## 1. Which date does a refund belong to?

Refund rows are stamped 6 hours after the order, so some refunds fall after launch for orders placed before it. `questions.md` does not say which date to use.

- **Option A:** the date of the original order.
- **Option B:** the date on the refund row.
- **Picked:** A, set in the project brief. The refund undoes that sale, so it belongs with it. The same rule keeps night refunds in the night band.
- **Effect:** net GMV since launch is Rs 95,121,024.41 under A and Rs 95,107,808.25 under B, a gap of Rs 13,216.16 (row 8 of `data_quality.md`). The city ranking is the same.

## 2. How to estimate "everyone pays the fee"

- **Option A:** add Rs 25 to every free order. This assumes nobody orders less when they start paying.
- **Option B:** give everyone the average result of the control group, who paid all along.
- **Picked:** B, set in the project brief. The groups were split at random, so the control group shows how people behave when they pay.
- **Effect:** four cities with everyone paying would have lost Rs 368,029 over 8 weeks, with a 95% range of Rs 311,802 to Rs 424,256 (`decision.md`).

## 3. Which forecast method to use

- **Options:** same as last week, average of the last 4 weeks, a straight line, or a fading-offer model.
- **Picked:** same as last week, because it missed by the least (3.1% on average) on weeks it had not seen. The free-delivery lift had reached zero by week 8, so the latest week already includes the fade.
- **Effect:** 14,152 night orders over 4 weeks. The other methods give 13,433 to 14,280 (`habit_and_forecast.md`).

## 4. What to recommend

- **Options:** keep as is; keep 4 cities and charge everyone; keep only cities that can break even and charge everyone; stop all nights; keep Bengaluru alone.
- **Picked:** charge everyone, keep Bengaluru, pause Gurugram and Hyderabad, and give Mumbai a 4-week trial with a stop rule.
- **Who decided:** Claude proposed it. Arnav approved it on 22 December 2026.
- **Effect:** about Rs 69,344 made over the same 8 weeks, instead of Rs 631,513 lost, before counting refunds (`decision.md`).

## 5. When to stop the 4-week trial

- **Option A:** 38 orders per store-night for both cities. This was the first version: Mumbai's break-even, 37.1, rounded up.
- **Option B:** each city's own break-even, 37.1 in Mumbai and 37.2 in Bengaluru.
- **Picked:** B, chosen by Arnav on 23 December 2026. Under A, a Mumbai that covered its costs could still be shut down.
- **Effect:** Mumbai's chance of passing is about 36% under B. Under A it was about 14%.

## 6. How much of refunds and discounts to count

- **Option A:** follow the cost sheet, which leaves out refunds and counts only 22% of each discount.
- **Option B:** count refunds and discounts in full.
- **Picked:** A for every headline number, because `questions.md` says to use the cost sheet. B is shown beside it, because it can change the answer.
- **Effect:** if Zippto pays its discounts in full, Bengaluru and Mumbai together go from Rs 69,344 made to Rs 80,931 lost, and Bengaluru alone from Rs 75,430 made to Rs 4,908 lost (`decision.md`).

