-- 1. Regular-season team performance, including half-credit for ties.
SELECT season,team,COUNT(*) AS games,SUM(result='W') AS wins,SUM(result='L') AS losses,SUM(result='T') AS ties,
 ROUND(AVG(win_credit)*100,2) AS win_pct, ROUND(AVG(points_for),2) AS ppg,
 ROUND(AVG(points_against),2) AS papg, SUM(margin) AS point_diff,
 ROUND(AVG(margin),2) AS margin_per_game
FROM team_results GROUP BY season,team ORDER BY season,win_pct DESC,point_diff DESC;

-- 2. One-score games (absolute margin <= 8), ties included explicitly.
SELECT season,team,COUNT(*) AS close_games,SUM(result='W') AS wins,SUM(result='L') AS losses,SUM(result='T') AS ties,
 ROUND(AVG(win_credit)*100,2) AS close_win_pct
FROM team_results WHERE ABS(margin)<=8 GROUP BY season,team ORDER BY season,close_games DESC;

-- 3. Venue splits. Neutral-site games remain in their own category.
SELECT season,team,venue,COUNT(*) AS games,
 SUM(result='W') AS wins,SUM(result='L') AS losses,SUM(result='T') AS ties,
 ROUND(AVG(win_credit)*100,2) AS win_pct,ROUND(AVG(margin),2) AS margin_per_game
FROM team_results GROUP BY season,team,venue ORDER BY season,team,venue;

-- 4. Window-function analysis: cumulative point differential by week.
SELECT season,team,week,opponent,result,margin,
 SUM(margin) OVER(PARTITION BY season,team ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_diff
FROM team_results ORDER BY season,team,week;

-- 5. Retrospective schedule context using opponents' full-season winning percentages.
WITH standings AS (
 SELECT season,team,AVG(win_credit) AS win_rate FROM team_results GROUP BY season,team
)
SELECT t.season,t.team,ROUND(AVG(s.win_rate)*100,2) AS avg_opponent_win_pct
FROM team_results t JOIN standings s ON t.season=s.season AND t.opponent=s.team
GROUP BY t.season,t.team ORDER BY t.season,avg_opponent_win_pct DESC;

-- 6. League-wide scoring and true home-site advantage.
SELECT season,COUNT(*) AS games,ROUND(AVG(home_score+away_score),2) AS avg_total_points,
 ROUND(100.0 * AVG(CASE WHEN home_score>away_score THEN 1.0 WHEN home_score=away_score THEN 0.5 ELSE 0 END),2) AS home_win_pct,
 ROUND(AVG(home_score-away_score),2) AS home_margin
FROM games WHERE location='Home' GROUP BY season ORDER BY season;

-- Fantasy season leaderboards, using an explicitly defined scoring system.
SELECT player_id, MAX(player_display_name) AS player, MAX(position) AS position,
 COUNT(*) AS recorded_games, ROUND(SUM(standard),2) AS standard_total,
 ROUND(SUM(standard+0.5*receptions),2) AS half_ppr_total,
 ROUND(SUM(standard+receptions),2) AS ppr_total,
 ROUND(AVG(standard+receptions),2) AS ppr_per_game
FROM fantasy_points GROUP BY player_id ORDER BY ppr_total DESC;
