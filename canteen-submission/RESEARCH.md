# Research note: forecasting the canteen's demand

## 1. What I noticed in the data

8 weeks of orders (9 July to 2 September 2026): 3,385 clean orders, 5,411 items sold.

- **The weekday matters a lot.** Wednesday is busiest (about 144 items a day), Monday and Tuesday about 122,
  Thursday and Friday about 98, Saturday 66, and Sunday only 27.
- **Demand is going up.** The first 4 weeks averaged 641 items a week, the last 4 averaged 712 (11% more).
- **Each item is noisy.** 14 items share about 100 items a day, so one item on one day is a small, jumpy number.

## 2. The methods I compared

I hid my last 7 days (from 27 August to 2 September), forecast them from the weeks before, and measured the error
with `mae()`. One week can be lucky, so I also repeated this for each of the last 5 weeks and averaged the errors.
MAE is in items per item per day; lower is better. `python research.py` reproduces the table.

| Method | How it works, in one line | MAE on the hidden week | Average of 5 weeks |
| --- | --- | --- | --- |
| Simple guess: last week's same day | Next Monday = last Monday | 3.91 | 3.72 |
| Same-weekday average | Next Monday = average of all past Mondays | 2.93 | 3.06 |
| 14-day average x weekday | Item's recent daily average, scaled by how busy the weekday is | 2.92 | 2.94 |
| Regression per item | Straight-line trend plus a level per weekday, for each item | 3.02 | 3.22 |
| Regression on total x share | The same line for the whole canteen, split by each item's share | 2.85 | 2.90 |
| **28-day average x weekday** | Like the 14-day one, with 4 weeks of history | **2.62** | **2.86** |

## 3. What I chose and why

**28-day average x weekday.** It had the lowest error on the hidden week and on the 5-week average. It did not win
every single week, and its lead over "regression on total x share" is small on average (2.86 against 2.90).

It is also easy to explain to the manager: *"Take how many samosas you sold per day over the last four weeks. Cook
more on days that are usually busy, like Wednesday, and much less on Sunday."*

Why the others did worse, most likely: copying last week repeats all of its random ups and downs; the same-weekday
average over all weeks includes old, quieter weeks; and fitting a separate trend line to each item follows noise.

A limit: I picked the 28 days after seeing these test weeks, so the real error may be a little higher than 2.62.
The method also has no explicit trend, so it can run slightly low while demand keeps rising.

## 4. One number that shows it works

My method's error is **33% lower** than the simple guess on the hidden week (2.62 against 3.91), and **23% lower**
on the 5-week average (2.86 against 3.72).

## 5. What I would try next

- Mark holidays, exam weeks and college events, which this data does not record.
- Add a gentle trend to the 28-day level and test whether it helps once there are more weeks.
- Add weather (cold coffee and lemon soda on hot days, for example).
- Record what was thrown away and what ran out. Sales stop when food runs out, so sales can understate demand.
- Cook a small safety margin for items where running out is worse than wasting.
