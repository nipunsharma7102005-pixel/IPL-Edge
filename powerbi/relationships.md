# Power BI Relationships

Use the exported integer keys for relationships. Set every relationship to
**one-to-many, active, and single-direction** unless noted below. No
many-to-many or bidirectional relationships are required.

```mermaid
flowchart LR
    DimSeason -->|1 to many| FactMatches
    DimVenue -->|1 to many| FactMatches
    FactMatches -->|1 to many| FactTeamMatch
    DimTeam -->|1 to many| FactTeamMatch
    FactMatches -->|1 to many| FactTeamInnings
    DimTeam -->|1 to many| FactTeamInnings
    DimSeason -->|1 to many| FactBatting
    DimPlayer -->|1 to many| FactBatting
    DimSeason -->|1 to many| FactBowling
    DimPlayer -->|1 to many| FactBowling
```

| One side | Many side | Cardinality | Cross-filter direction | Purpose |
|---|---|---|---|---|
| `DimSeason[SeasonKey]` | `FactMatches[SeasonKey]` | 1:* | Single, dimension to fact | Match and season filters |
| `DimSeason[SeasonKey]` | `FactBatting[SeasonKey]` | 1:* | Single, dimension to fact | Player batting by season |
| `DimSeason[SeasonKey]` | `FactBowling[SeasonKey]` | 1:* | Single, dimension to fact | Player bowling by season |
| `DimVenue[VenueKey]` | `FactMatches[VenueKey]` | 1:* | Single, dimension to fact | Venue match analysis |
| `DimTeam[TeamKey]` | `FactTeamMatch[TeamKey]` | 1:* | Single, dimension to fact | Team matches, wins, toss wins |
| `DimTeam[TeamKey]` | `FactTeamInnings[TeamKey]` | 1:* | Single, dimension to fact | Team scoring and innings |
| `DimPlayer[PlayerKey]` | `FactBatting[PlayerKey]` | 1:* | Single, dimension to fact | Batter filtering |
| `DimPlayer[PlayerKey]` | `FactBowling[PlayerKey]` | 1:* | Single, dimension to fact | Bowler filtering |
| `FactMatches[MatchID]` | `FactTeamMatch[MatchID]` | 1:* | Single, match fact to bridge | Season/venue match context for team-role rows |
| `FactMatches[MatchID]` | `FactTeamInnings[MatchID]` | 1:* | Single, match fact to innings fact | Season/venue context for innings scores |

The two `FactMatches` parent links are intentional: the team-role bridge and
innings fact retain their natural grains without repeating match-level
attributes on every row. There are no direct team-role foreign keys on
`FactMatches`; this avoids multiple active relationships from one `DimTeam`
table to Team 1, Team 2, toss winner, and match winner columns.

With single-direction relationships, a `DimTeam` selection filters
`FactTeamMatch` and `FactTeamInnings`, but does not flow backward to
`FactMatches`. The DAX measures for total matches and average first-innings
score use `TREATAS` on the selected team-match IDs where a team-filtered
match-grain result is required. This avoids bidirectional relationship
ambiguity.

`FactTeamMatch` has two rows for each match and a unique
`(MatchID, TeamKey)` pair. `FactTeamInnings` can have one or two rows per match
and has a unique `(MatchID, InningsNumber)` pair. `FactBatting` and
`FactBowling` each have at most one row per `(PlayerKey, SeasonKey)`.

All dimension labels preserve the original source spelling. No aliases are
merged. The player source provides names, not a stable player ID; the
generated `PlayerKey` therefore identifies an exact source player label within
this export snapshot.
