PRAGMA foreign_keys=ON;
CREATE TABLE teams (
 code TEXT PRIMARY KEY, team TEXT NOT NULL, conference TEXT NOT NULL CHECK(conference IN ('AFC','NFC')), division TEXT NOT NULL
);
CREATE TABLE games (
 game_id TEXT PRIMARY KEY, season INTEGER NOT NULL CHECK(season BETWEEN 2022 AND 2100),
 week INTEGER NOT NULL CHECK(week BETWEEN 1 AND 18), gameday TEXT NOT NULL,
 away_team TEXT NOT NULL REFERENCES teams(code), away_score INTEGER NOT NULL CHECK(away_score>=0),
 home_team TEXT NOT NULL REFERENCES teams(code), home_score INTEGER NOT NULL CHECK(home_score>=0),
 location TEXT NOT NULL CHECK(location IN ('Home','Neutral')), overtime INTEGER NOT NULL CHECK(overtime IN (0,1)),
 div_game INTEGER NOT NULL CHECK(div_game IN (0,1)), CHECK(home_team!=away_team)
);
CREATE INDEX season_week ON games(season,week);
CREATE INDEX season_home ON games(season,home_team);
CREATE INDEX season_away ON games(season,away_team);
CREATE VIEW team_games AS
 SELECT game_id,season,week,gameday,home_team AS team,away_team AS opponent,
 home_score AS points_for,away_score AS points_against,
 CASE WHEN location='Neutral' THEN 'Neutral' ELSE 'Home' END AS venue,overtime,div_game
 FROM games UNION ALL
 SELECT game_id,season,week,gameday,away_team,home_team,away_score,home_score,
 CASE WHEN location='Neutral' THEN 'Neutral' ELSE 'Away' END,overtime,div_game FROM games;
CREATE VIEW team_results AS
 SELECT *,points_for-points_against AS margin,
 CASE WHEN points_for>points_against THEN 1.0 WHEN points_for=points_against THEN 0.5 ELSE 0 END AS win_credit,
 CASE WHEN points_for>points_against THEN 'W' WHEN points_for=points_against THEN 'T' ELSE 'L' END AS result
 FROM team_games;
CREATE TABLE players (
 player_id TEXT NOT NULL, player_display_name TEXT NOT NULL, position TEXT NOT NULL CHECK(position IN ('QB','RB','WR','TE')),
 game_id TEXT NOT NULL REFERENCES games(game_id), team TEXT NOT NULL REFERENCES teams(code), week INTEGER NOT NULL,
 passing_yards INTEGER NOT NULL, passing_tds INTEGER NOT NULL, passing_interceptions INTEGER NOT NULL,
 rushing_yards INTEGER NOT NULL, rushing_tds INTEGER NOT NULL, receiving_yards INTEGER NOT NULL, receiving_tds INTEGER NOT NULL,
 receptions INTEGER NOT NULL, sack_fumbles_lost INTEGER NOT NULL, rushing_fumbles_lost INTEGER NOT NULL, receiving_fumbles_lost INTEGER NOT NULL,
 passing_2pt_conversions INTEGER NOT NULL, rushing_2pt_conversions INTEGER NOT NULL, receiving_2pt_conversions INTEGER NOT NULL,
 special_teams_tds INTEGER NOT NULL, PRIMARY KEY(player_id,game_id)
);
CREATE VIEW fantasy_points AS SELECT *,
 ROUND(passing_yards/25.0+4*passing_tds-2*passing_interceptions+(rushing_yards+receiving_yards)/10.0+
 6*(rushing_tds+receiving_tds+special_teams_tds)-2*(sack_fumbles_lost+rushing_fumbles_lost+receiving_fumbles_lost)+
 2*(passing_2pt_conversions+rushing_2pt_conversions+receiving_2pt_conversions),2) AS standard
 FROM players;
