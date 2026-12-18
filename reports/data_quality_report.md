# Data Quality Report

## Scope and source files

Read-only source files: `Data/raw/matches.csv` and `Data/raw/deliveries.csv`.
The original CSV files were not edited. This report and the cleaned copies are
written outside `Data/raw/`.

| Dataset | Rows before | Columns before | Rows after | Columns after |
|---|---:|---:|---:|---:|
| Matches | 636 | 18 | 636 | 17 |
| Deliveries | 150460 | 21 | 150459 | 21 |

## Cleaning decisions and row-count impact

1. **Exact duplicate deliveries:** One exact duplicate was confirmed. The duplicate delivery is `match_id=221`, `inning=1`, `over=4`, `ball=1`, `batsman=SR Tendulkar`, `total_runs=1`. Only the repeated copy was excluded from the processed output.
   The source contained 1 duplicated delivery row(s)
   beyond the first; cleaned delivery row count changed from
   150460 to 150459.
2. **Exact duplicate matches:** 0 duplicate match
   row(s) were found; no match rows were removed.
3. **`umpire3`:** The column was entirely null and is excluded from the cleaned analytical matches output; no values were invented.
4. **Other missing values:** no values were filled. Missing `winner` values
   correspond to no-result matches; missing city, player-of-match/umpire, and delivery
   dismissal/fielder fields are retained as unknown or not applicable rather
   than guessed.
5. **Formats:** column names were normalized to lowercase snake_case;
   text values were trimmed; match dates were parsed as dates; identifier,
   count, and score fields were stored as integers. Team labels were not
   remapped: `Rising Pune Supergiant` and `Rising Pune Supergiants` are
   preserved as source-provided, season-specific names.
6. Wides, no-balls, and all dismissal categories remain in the delivery output.
   A legal delivery is counted only where both `wide_runs` and `noball_runs`
   are zero.

### Confirmed duplicate delivery row

| Field | Value |
| --- | --- |
| match_id | 221 |
| inning | 1 |
| batting_team | Mumbai Indians |
| bowling_team | Delhi Daredevils |
| over | 4 |
| ball | 1 |
| batsman | SR Tendulkar |
| non_striker | C Madan |
| bowler | PJ Sangwan |
| is_super_over | 0 |
| wide_runs | 0 |
| bye_runs | 0 |
| legbye_runs | 0 |
| noball_runs | 0 |
| penalty_runs | 0 |
| batsman_runs | 1 |
| extra_runs | 0 |
| total_runs | 1 |
| player_dismissed | nan |
| dismissal_kind | nan |
| fielder | nan |

### Raw column inventory

#### matches.csv

| Column | Pandas dtype before cleaning | Missing values |
| --- | --- | --- |
| id | int64 | 0 |
| season | int64 | 0 |
| city | str | 7 |
| date | str | 0 |
| team1 | str | 0 |
| team2 | str | 0 |
| toss_winner | str | 0 |
| toss_decision | str | 0 |
| result | str | 0 |
| dl_applied | int64 | 0 |
| winner | str | 3 |
| win_by_runs | int64 | 0 |
| win_by_wickets | int64 | 0 |
| player_of_match | str | 3 |
| venue | str | 0 |
| umpire1 | str | 1 |
| umpire2 | str | 1 |
| umpire3 | float64 | 636 |

#### deliveries.csv

| Column | Pandas dtype before cleaning | Missing values |
| --- | --- | --- |
| match_id | int64 | 0 |
| inning | int64 | 0 |
| batting_team | str | 0 |
| bowling_team | str | 0 |
| over | int64 | 0 |
| ball | int64 | 0 |
| batsman | str | 0 |
| non_striker | str | 0 |
| bowler | str | 0 |
| is_super_over | int64 | 0 |
| wide_runs | int64 | 0 |
| bye_runs | int64 | 0 |
| legbye_runs | int64 | 0 |
| noball_runs | int64 | 0 |
| penalty_runs | int64 | 0 |
| batsman_runs | int64 | 0 |
| extra_runs | int64 | 0 |
| total_runs | int64 | 0 |
| player_dismissed | str | 143022 |
| dismissal_kind | str | 143022 |
| fielder | str | 145091 |

## Coverage and cricket-specific totals

- Seasons: 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017
- Match rows: 636
- Delivery rows after exact-deduplication: 150459
- Team labels in matches: Chennai Super Kings, Deccan Chargers, Delhi Daredevils, Gujarat Lions, Kings XI Punjab, Kochi Tuskers Kerala, Kolkata Knight Riders, Mumbai Indians, Pune Warriors, Rajasthan Royals, Rising Pune Supergiant, Rising Pune Supergiants, Royal Challengers Bangalore, Sunrisers Hyderabad
- Dismissal records including `retired hurt`: 7438
- Wicket events excluding `retired hurt`:
  7429
- Total runs before duplicate removal: 194314
- Total runs in cleaned deliveries: 194313
- Batter runs in cleaned deliveries: 183928
- Extras in cleaned deliveries: 10385
- `total_runs == batsman_runs + extra_runs` mismatches:
  0
- Extras component formula mismatches: 0
- Dismissal records by type:

| Dismissal kind | Records |
| --- | --- |
| bowled | 1382 |
| caught | 4373 |
| caught and bowled | 211 |
| hit wicket | 9 |
| lbw | 455 |
| obstructing the field | 1 |
| retired hurt | 9 |
| run out | 755 |
| stumped | 243 |

- Legal delivery rows (wide and no-ball rows excluded): 145266
- Wide delivery rows: 4575
- No-ball delivery rows: 618
- Negative score-component counts: `batsman_runs`: 0, `extra_runs`: 0, `total_runs`: 0, `wide_runs`: 0, `bye_runs`: 0, `legbye_runs`: 0, `noball_runs`: 0, `penalty_runs`: 0
- Wicket/dismissal counts are detailed in the EDA report; `retired hurt` is
  retained as a dismissal record but is not counted as a wicket in innings
  wicket distributions.

## Referential and consistency checks

| Check | Finding |
| --- | --- |
| Null match IDs | 0 |
| Duplicate match IDs | 0 |
| Null seasons | 0 |
| Null parsed dates | 0 |
| Null delivery match references | 0 |
| Delivery references absent from matches | 0 |
| Matches without delivery rows | 0 |
| Delivery team-pair mismatches | 0 |
| Matches listing the same team twice | 0 |
| Deliveries with identical batting/bowling teams | 0 |
| Winners not listed as match participants | 0 |
| Toss winners not listed as match participants | 0 |
| Total runs formula mismatches | 0 |
| Extras formula mismatches | 0 |
| Rows with inconsistent dismissal fields | 0 |
| Date parse failures | 0 |
| Invalid innings numbers (<= 0) | 0 |
| Invalid over numbers (< 0) | 0 |
| Invalid ball numbers (< 1) | 0 |
| Invalid super-over flags | 0 |
| Rows marked both wide and no-ball | 0 |

Match ID keys are `matches.id`; delivery foreign keys are `deliveries.match_id`.
The checks are computed from the cleaned outputs. Any non-zero finding remains
visible here; rows are not silently discarded to force a passing check.

### Team labels by season

Source team names are retained without alias merging. The two Rising Pune
labels occur in different seasons in the source:

| Season | Team labels |
| --- | --- |
| 2008 | Chennai Super Kings, Deccan Chargers, Delhi Daredevils, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Rajasthan Royals, Royal Challengers Bangalore |
| 2009 | Chennai Super Kings, Deccan Chargers, Delhi Daredevils, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Rajasthan Royals, Royal Challengers Bangalore |
| 2010 | Chennai Super Kings, Deccan Chargers, Delhi Daredevils, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Rajasthan Royals, Royal Challengers Bangalore |
| 2011 | Chennai Super Kings, Deccan Chargers, Delhi Daredevils, Kings XI Punjab, Kochi Tuskers Kerala, Kolkata Knight Riders, Mumbai Indians, Pune Warriors, Rajasthan Royals, Royal Challengers Bangalore |
| 2012 | Chennai Super Kings, Deccan Chargers, Delhi Daredevils, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Pune Warriors, Rajasthan Royals, Royal Challengers Bangalore |
| 2013 | Chennai Super Kings, Delhi Daredevils, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Pune Warriors, Rajasthan Royals, Royal Challengers Bangalore, Sunrisers Hyderabad |
| 2014 | Chennai Super Kings, Delhi Daredevils, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Rajasthan Royals, Royal Challengers Bangalore, Sunrisers Hyderabad |
| 2015 | Chennai Super Kings, Delhi Daredevils, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Rajasthan Royals, Royal Challengers Bangalore, Sunrisers Hyderabad |
| 2016 | Delhi Daredevils, Gujarat Lions, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Rising Pune Supergiants, Royal Challengers Bangalore, Sunrisers Hyderabad |
| 2017 | Delhi Daredevils, Gujarat Lions, Kings XI Punjab, Kolkata Knight Riders, Mumbai Indians, Rising Pune Supergiant, Royal Challengers Bangalore, Sunrisers Hyderabad |

## Missing values in cleaned outputs

### cleaned_matches.csv

| Column | Pandas dtype before cleaning | Missing values |
| --- | --- | --- |
| id | int64 | 0 |
| season | int64 | 0 |
| city | str | 7 |
| date | datetime64[us] | 0 |
| team1 | str | 0 |
| team2 | str | 0 |
| toss_winner | str | 0 |
| toss_decision | str | 0 |
| result | str | 0 |
| dl_applied | int64 | 0 |
| winner | str | 3 |
| win_by_runs | int64 | 0 |
| win_by_wickets | int64 | 0 |
| player_of_match | str | 3 |
| venue | str | 0 |
| umpire1 | str | 1 |
| umpire2 | str | 1 |

### cleaned_deliveries.csv

| Column | Pandas dtype before cleaning | Missing values |
| --- | --- | --- |
| match_id | int64 | 0 |
| inning | int64 | 0 |
| batting_team | str | 0 |
| bowling_team | str | 0 |
| over | int64 | 0 |
| ball | int64 | 0 |
| batsman | str | 0 |
| non_striker | str | 0 |
| bowler | str | 0 |
| is_super_over | int64 | 0 |
| wide_runs | int64 | 0 |
| bye_runs | int64 | 0 |
| legbye_runs | int64 | 0 |
| noball_runs | int64 | 0 |
| penalty_runs | int64 | 0 |
| batsman_runs | int64 | 0 |
| extra_runs | int64 | 0 |
| total_runs | int64 | 0 |
| player_dismissed | str | 143021 |
| dismissal_kind | str | 143021 |
| fielder | str | 145090 |

Important match and delivery keys and core batting/scoring fields have no
missing values. Missing match winners for no-result games and conditional
dismissal details are retained.

## Raw-file integrity

| File | SHA-256 before processing | SHA-256 after processing | Unchanged |
|---|---|---|---|
| matches.csv | 813b61f95c07978918ed4d0ed2ddf4887ec99a5df89037d54723884df9e18e10 | 813b61f95c07978918ed4d0ed2ddf4887ec99a5df89037d54723884df9e18e10 | True |
| deliveries.csv | 6c9d6848abb145e5158a6d2cc647f4a9729cd364a24f5729c00cc75df8042996 | 6c9d6848abb145e5158a6d2cc647f4a9729cd364a24f5729c00cc75df8042996 | True |
