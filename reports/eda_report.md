# Exploratory Data Analysis Report

## Scope

Analysis uses `Data/processed/cleaned_matches.csv` and
`Data/processed/cleaned_deliveries.csv`. It does not alter source or processed
data. Super-over delivery rows are excluded from innings-score, run-per-delivery,
wicket-distribution, and innings-scoring comparisons so those charts describe
regular innings. Match-winner summaries exclude matches with a missing winner.
Team labels are kept exactly as supplied in the source files.

## Overview

- Matches: 636
- Cleaned delivery records: 150459
- Regular-innings delivery records analyzed: 150378
- Seasons: 2008–2017
- Distinct team labels participating: 14
- Matches without a recorded winner: 3
- Total runs in cleaned delivery records: 194313
- Regular innings analyzed: 1270
- Wide delivery records in regular innings: 4573
- No-ball delivery records in regular innings: 614
- Legal delivery records (excluding wides and no-balls): 145191
- Wicket events in regular innings, excluding `retired hurt`:
  7415
- Zero-run regular delivery share: 35.44%

## 1. Season-wise match distribution

| Season | Matches |
| --- | --- |
| 2008 | 58 |
| 2009 | 57 |
| 2010 | 60 |
| 2011 | 73 |
| 2012 | 74 |
| 2013 | 76 |
| 2014 | 60 |
| 2015 | 59 |
| 2016 | 60 |
| 2017 | 59 |

![Season-wise match distribution](figures/season_match_distribution.png)

## 2. Team-wise match participation

Participation counts each match for both participating teams. Source-provided
team labels remain separate; this avoids silently merging names.

| Team label | Matches |
| --- | --- |
| Mumbai Indians | 157 |
| Royal Challengers Bangalore | 152 |
| Kings XI Punjab | 148 |
| Kolkata Knight Riders | 148 |
| Delhi Daredevils | 147 |
| Chennai Super Kings | 131 |
| Rajasthan Royals | 118 |
| Sunrisers Hyderabad | 76 |
| Deccan Chargers | 75 |
| Pune Warriors | 46 |
| Gujarat Lions | 30 |
| Rising Pune Supergiant | 16 |
| Kochi Tuskers Kerala | 14 |
| Rising Pune Supergiants | 14 |

![Team match participation](figures/team_match_participation.png)

## 3. Most successful teams

Wins use the recorded `winner` field. Three no-result matches have no winner
and are excluded. This is a raw label-based count; it does not merge aliases.

| Team label | Recorded wins |
| --- | --- |
| Mumbai Indians | 92 |
| Chennai Super Kings | 79 |
| Kolkata Knight Riders | 77 |
| Royal Challengers Bangalore | 73 |
| Kings XI Punjab | 70 |
| Rajasthan Royals | 63 |
| Delhi Daredevils | 62 |
| Sunrisers Hyderabad | 42 |
| Deccan Chargers | 29 |
| Gujarat Lions | 13 |

## 4–5. Toss decision and toss winner versus match winner

The toss-decision win percentage uses only matches with a recorded winner as
the denominator; no-result matches are reported separately and excluded from
that percentage.

| Decision | Matches | With winner | Toss winner also won | Rate |
| --- | --- | --- | --- | --- |
| bat | 273 | 272 | 124 | 45.6% |
| field | 363 | 361 | 201 | 55.7% |

Across matches with a recorded winner, the toss-winning team also appears as
the recorded match winner in 325 of 633
matches (51.34%).

- Toss outcome categories: Toss winner also won: 325, Toss winner lost: 308, No result: 3

Interactive charts:

- [Toss decision analysis](figures/toss_decision_analysis.html)
- [Toss winner versus match winner](figures/toss_winner_vs_match_winner.html)

## 6. Venue-wise match distribution

Top venues are shown below; the interactive chart contains the same top-15
venue selection.

| Venue | Matches |
| --- | --- |
| M Chinnaswamy Stadium | 66 |
| Eden Gardens | 61 |
| Feroz Shah Kotla | 60 |
| Wankhede Stadium | 57 |
| Rajiv Gandhi International Stadium, Uppal | 49 |
| MA Chidambaram Stadium, Chepauk | 48 |
| Punjab Cricket Association Stadium, Mohali | 35 |
| Sawai Mansingh Stadium | 33 |
| Dr DY Patil Sports Academy | 17 |
| Subrata Roy Sahara Stadium | 17 |

[Interactive venue chart](figures/venue_match_distribution.html)

## 7. Highest team scores

Team innings totals sum `total_runs` by match, innings, and batting team.
Regular innings only are included; super overs are excluded.

| Team | Match ID | Innings | Runs | Venue |
| --- | --- | --- | --- | --- |
| Royal Challengers Bangalore | 411 | 1 | 263 | M Chinnaswamy Stadium |
| Royal Challengers Bangalore | 620 | 1 | 248 | M Chinnaswamy Stadium |
| Chennai Super Kings | 206 | 1 | 246 | MA Chidambaram Stadium, Chepauk |
| Chennai Super Kings | 61 | 1 | 240 | Punjab Cricket Association Stadium, Mohali |
| Royal Challengers Bangalore | 562 | 1 | 235 | Wankhede Stadium |
| Kings XI Punjab | 296 | 1 | 232 | Himachal Pradesh Cricket Association Stadium |
| Delhi Daredevils | 259 | 1 | 231 | Feroz Shah Kotla |
| Kings XI Punjab | 486 | 1 | 231 | Barabati Stadium |
| Kings XI Punjab | 50 | 1 | 230 | Wankhede Stadium |
| Royal Challengers Bangalore | 580 | 1 | 227 | M Chinnaswamy Stadium |

Highest observed regular-innings total: **263**
runs by **Royal Challengers Bangalore** in match
**411**, innings **1**
(M Chinnaswamy Stadium).

[Interactive highest-scores chart](figures/highest_team_scores.html)

## 8. Run distribution

The distribution counts runs per recorded regular-innings delivery, including
runs recorded as extras. Wides and no-balls are retained as delivery records
and are not counted as legal balls.

- Runs: 0 to 7 per record
- Zero-run share: 35.44%

| Runs on delivery | Delivery records |
| --- | --- |
| 0 | 53288 |
| 1 | 62173 |
| 2 | 10245 |
| 3 | 597 |
| 4 | 17239 |
| 5 | 324 |
| 6 | 6474 |
| 7 | 38 |

[Interactive run distribution](figures/run_distribution.html)

## 9. Wicket distribution and dismissal types

Wicket totals are counted from dismissal records, excluding `retired hurt`,
which is present as a player-dismissed record in this source but is not a
bowler/team wicket. Other dismissal categories are preserved.

- Highest wicket count in a regular innings: 10
  (Royal Challengers Bangalore, match
  1, innings
  2)
- Regular-innings wicket events excluding `retired hurt`: 7415

| Wickets in innings | Number of innings |
| --- | --- |
| 0 | 12 |
| 1 | 40 |
| 2 | 62 |
| 3 | 129 |
| 4 | 171 |
| 5 | 171 |
| 6 | 168 |
| 7 | 155 |
| 8 | 137 |
| 9 | 114 |
| 10 | 111 |

| Dismissal kind | Records |
| --- | --- |
| caught | 4367 |
| bowled | 1379 |
| run out | 751 |
| lbw | 454 |
| stumped | 243 |
| caught and bowled | 211 |
| retired hurt | 9 |
| hit wicket | 9 |
| obstructing the field | 1 |

[Interactive wicket distribution](figures/wicket_distribution.html)

## 10. Scoring trends across innings

| Innings | Innings count | Mean runs | Median runs |
| --- | --- | --- | --- |
| 1 | 636 | 159.66 | 161.0 |
| 2 | 634 | 146.05 | 148.0 |

[Interactive innings scoring trends](figures/innings_scoring_trends.html)

## Generated charts

- [Season-wise match distribution](figures/season_match_distribution.png)
- [Team-wise match participation](figures/team_match_participation.png)
- [Toss decision analysis (interactive)](figures/toss_decision_analysis.html)
- [Toss winner versus match winner (interactive)](figures/toss_winner_vs_match_winner.html)
- [Venue-wise match distribution (interactive)](figures/venue_match_distribution.html)
- [Most successful teams by recorded wins (interactive)](figures/team_match_wins.html)
- [Highest team scores (interactive)](figures/highest_team_scores.html)
- [Run distribution (interactive)](figures/run_distribution.html)
- [Wicket distribution (interactive)](figures/wicket_distribution.html)
- [Scoring trends across innings (interactive)](figures/innings_scoring_trends.html)

## Interpretation limits

These are descriptive statistics for the supplied historical files, not causal
claims. Team-name variants are retained as distinct labels. No player-ranking,
predictive-model, or dashboard work is included in this phase.
