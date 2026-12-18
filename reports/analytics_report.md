# IPL Edge Player, Team, and Season Analytics

## Scope

This report is generated only from the verified cleaned CSVs. Source data
covers 2008–2017. The
150,378 regular delivery records are used for player and
team scoring statistics; 81 Super Over delivery
records are excluded from standard performance totals. No Oracle SQL, dashboard,
Power BI, or external data was used.

## Headline findings

- Matches in the supplied cleaned source: 636
- Regular-innings total runs: 194,140
- Players with batting appearances: 465
- Players who bowled in regular innings: 356
- Leading run scorer: **SK Raina** (4,540 runs)
- Leading wicket taker: **SL Malinga** (154 credited wickets)
- Most wins across the covered seasons: **Mumbai Indians** (92 recorded wins)

Rates with zero denominators are left blank in CSV outputs and displayed as
`N/A` here. They are not represented as zero.

## Batting leaders

| Player | Runs | Innings | Dismissals | Not outs | Average | Balls faced | Strike rate | Highest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SK Raina | 4540 | 157 | 133 | 24 | 34.14 | 3264 | 139.09 | 100 |
| V Kohli | 4418 | 141 | 118 | 23 | 37.44 | 3403 | 129.83 | 113 |
| RG Sharma | 4207 | 154 | 129 | 25 | 32.61 | 3214 | 130.90 | 109 |
| G Gambhir | 4132 | 147 | 131 | 16 | 31.54 | 3316 | 124.61 | 93 |
| DA Warner | 4014 | 114 | 99 | 15 | 40.55 | 2824 | 142.14 | 126 |
| RV Uthappa | 3778 | 143 | 128 | 15 | 29.52 | 2870 | 131.64 | 87 |
| CH Gayle | 3626 | 100 | 88 | 12 | 41.20 | 2398 | 151.21 | 175 |
| S Dhawan | 3561 | 126 | 109 | 17 | 32.67 | 2922 | 121.87 | 95 |
| MS Dhoni | 3560 | 143 | 94 | 49 | 37.87 | 2604 | 136.71 | 70 |
| AB de Villiers | 3473 | 118 | 91 | 27 | 38.16 | 2344 | 148.17 | 133 |

`innings_played` includes regular innings where the player appeared as batter,
non-striker, or dismissed player. This captures non-strikers dismissed before
facing a ball. Balls faced exclude wides but include no-balls.

## Bowling leaders

| Bowler | Wickets | Runs conceded | Overs | Economy | Average | Strike rate | Best | 4-wicket hauls | 5-wicket hauls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SL Malinga | 154 | 2927 | 426.2 | 6.87 | 19.01 | 16.61 | 5/13 | 4 | 1 |
| A Mishra | 134 | 3261 | 439.5 | 7.41 | 24.34 | 19.69 | 5/17 | 3 | 1 |
| Harbhajan Singh | 127 | 3385 | 486.3 | 6.96 | 26.65 | 22.98 | 5/18 | 1 | 1 |
| PP Chawla | 126 | 3261 | 427.1 | 7.63 | 25.88 | 20.34 | 4/17 | 2 | 0 |
| DJ Bravo | 122 | 2755 | 336.2 | 8.19 | 22.58 | 16.54 | 4/22 | 2 | 0 |
| B Kumar | 111 | 2339 | 330.1 | 7.08 | 21.07 | 17.85 | 5/19 | 2 | 1 |
| A Nehra | 106 | 2495 | 318.0 | 7.85 | 23.54 | 18.00 | 4/10 | 1 | 0 |
| R Vinay Kumar | 103 | 2901 | 349.4 | 8.30 | 28.17 | 20.37 | 4/40 | 1 | 0 |
| Z Khan | 102 | 2782 | 366.4 | 7.59 | 27.27 | 21.57 | 4/17 | 1 | 0 |
| R Ashwin | 100 | 2499 | 381.4 | 6.55 | 24.99 | 22.90 | 4/34 | 1 | 0 |

Credited wickets exclude run outs, retired hurt, and obstructing the field.
Runs conceded exclude byes, leg-byes, and penalty runs. Legal balls exclude
wides and no-balls. Overs use cricket notation; decimal overs are retained as
a separate numeric field for rate calculations.

## Team performance

Career rows use recorded winners; no-result matches count as matches played but
not as wins or losses. Win percentage uses decided matches (wins plus losses).
Average score is the average regular team innings total, not runs divided by
match appearances.

| Team | Matches | Wins | Losses | Decided | Win % | Runs | Avg innings score | Highest score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mumbai Indians | 157 | 92 | 65 | 157 | 58.60 | 24509 | 156.11 | 223 |
| Chennai Super Kings | 131 | 79 | 52 | 131 | 60.31 | 20890 | 159.47 | 246 |
| Kolkata Knight Riders | 148 | 77 | 71 | 148 | 52.03 | 21939 | 148.24 | 222 |
| Royal Challengers Bangalore | 152 | 73 | 77 | 150 | 48.67 | 23406 | 153.99 | 263 |
| Kings XI Punjab | 148 | 70 | 78 | 148 | 47.30 | 23043 | 155.70 | 232 |
| Rajasthan Royals | 118 | 63 | 54 | 117 | 53.85 | 17668 | 151.01 | 223 |
| Delhi Daredevils | 147 | 62 | 83 | 145 | 42.76 | 21942 | 149.27 | 231 |
| Sunrisers Hyderabad | 76 | 42 | 34 | 76 | 55.26 | 11632 | 153.05 | 209 |
| Deccan Chargers | 75 | 29 | 46 | 75 | 38.67 | 11463 | 152.84 | 214 |
| Gujarat Lions | 30 | 13 | 17 | 30 | 43.33 | 4856 | 161.87 | 208 |

`team_stats.csv` also includes season-by-season rows for every source team
label. Names are not merged across seasons.

## Season performance

Season total runs sum both teams' regular-innings deliveries. Average runs per
match divides that season total by the number of matches. Tied leaders are
listed together in the output.

| Season | Matches | Runs | Runs / match | Highest team score | Leading scorer | Runs | Leading wicket taker | Wickets | Most successful team | Wins |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2008 | 58 | 17937 | 309.26 | 240 | SE Marsh | 616 | Sohail Tanvir | 22 | Rajasthan Royals | 13 |
| 2009 | 57 | 16320 | 286.32 | 211 | ML Hayden | 572 | RP Singh | 23 | Delhi Daredevils | 10 |
| 2010 | 60 | 18863 | 314.38 | 246 | SR Tendulkar | 617 | PP Ojha | 21 | Mumbai Indians | 11 |
| 2011 | 73 | 21154 | 289.78 | 232 | CH Gayle | 608 | SL Malinga | 28 | Chennai Super Kings | 11 |
| 2012 | 74 | 22453 | 303.42 | 222 | CH Gayle | 733 | M Morkel | 25 | Kolkata Knight Riders | 12 |
| 2013 | 76 | 22541 | 296.59 | 263 | MEK Hussey | 733 | DJ Bravo | 32 | Mumbai Indians | 13 |
| 2014 | 60 | 18909 | 315.15 | 231 | RV Uthappa | 660 | MM Sharma | 23 | Kings XI Punjab | 12 |
| 2015 | 59 | 18332 | 310.71 | 235 | DA Warner | 562 | DJ Bravo | 26 | Chennai Super Kings \| Mumbai Indians | 10 |
| 2016 | 60 | 18862 | 314.37 | 248 | V Kohli | 973 | B Kumar | 23 | Sunrisers Hyderabad | 11 |
| 2017 | 59 | 18769 | 318.12 | 230 | DA Warner | 641 | B Kumar | 26 | Mumbai Indians | 12 |

## Player comparison

`Data/analytical/player_comparison.csv` provides career and season rows with
batting and bowling metrics side by side. Filter `period` to compare careers or
select `period = season` and compare the same player's performance across
seasons. One table can compare multiple batters, multiple bowlers, or
all-rounders without combining role-specific rates.

## Independent validation

Primary batting counts/rates and bowling counts/rates were recomputed directly
from the cleaned delivery rows using separate validation logic. Team scores,
match counts, and season runs were checked against their cleaned source tables.

| Check | Result |
| --- | --- |
| batting counts and rates match independent recalculation | PASS |
| bowling counts and rates match independent recalculation | PASS |
| bowling best figures and hauls match innings recalculation | PASS |
| team runs match regular delivery totals | PASS |
| team matches results scores and rates match source | PASS |
| season match counts match matches source | PASS |
| season run totals match regular delivery source | PASS |
| season highest scores match source innings | PASS |
| season average runs per match matches source | PASS |
| season leaders match independent recalculation | PASS |
| division by zero rates are null not infinite | PASS |
| not outs are innings minus actual dismissals | PASS |
| comparison rows cover career and season player keys | PASS |
| zero dismissal batters checked | PASS |
| zero wicket bowlers checked | PASS |

## Assumptions and limitations

- Standard player and team-score statistics exclude Super Overs; match
  participation and recorded winners include the source match rows.
- `retired hurt` is retained in source data but does not count as a batting
  dismissal or credited bowling wicket.
- Bowler-creditable dismissal types are limited to the dismissal types present
  in the cleaned source and listed in `reports/kpi_definitions.md`.
- The source-provided team labels are retained. The Rising Pune singular and
  plural labels are from different seasons and are not combined.
- Season boundaries, match results, and player names are taken from the
  cleaned files. No missing player or season statistic was fabricated.
