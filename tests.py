import unittest,json
from pathlib import Path
from analytics import build_db,analyze
ROOT=Path(__file__).resolve().parent
class NFLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=build_db();cls.report=analyze()
    @classmethod
    def tearDownClass(cls): cls.db.close()
    def test_seasons(self):
        observed={r['season']:r['n'] for r in self.db.execute('SELECT season,count(*) n FROM games GROUP BY season')}
        self.assertEqual(observed,{2022:271,2023:272,2024:272,2025:272})
    def test_teams_and_game_ids(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM teams').fetchone()[0],32)
        self.assertEqual(self.db.execute('SELECT count(distinct game_id) FROM games').fetchone()[0],1087)
    def test_mirror_records(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM team_games').fetchone()[0],2174)
        self.assertEqual(self.db.execute('SELECT sum(margin) FROM team_results').fetchone()[0],0)
    def test_win_credits(self):
        self.assertEqual(self.db.execute('SELECT sum(win_credit) FROM team_results').fetchone()[0],1087)
        for r in self.report['team_seasons']: self.assertEqual(r['wins']+r['losses']+r['ties'],r['games'])
    def test_neutral_venue(self):
        neutral=self.db.execute("SELECT count(*) FROM games WHERE location='Neutral'").fetchone()[0]
        self.assertEqual(self.db.execute("SELECT count(*) FROM team_results WHERE venue='Neutral'").fetchone()[0],neutral*2)
    def test_window_reconciliation(self):
        targets={(r['season'],r['team']):r['point_diff'] for r in self.report['team_seasons']}
        last={}
        for r in self.report['running_margin']:last[(r['season'],r['team'])]=r['running_diff']
        self.assertEqual(last,targets)
    def test_browser_data_consistency(self):
        lines=(ROOT/'games.js').read_text().splitlines()
        values=json.loads(lines[1].split(' = ',1)[1].rstrip(';'))
        self.assertEqual(len(values),1087)
        self.assertEqual(sum(v[5]+v[7] for v in values),self.db.execute('SELECT sum(away_score+home_score) FROM games').fetchone()[0])
    def test_close_game_boundaries(self):
        self.assertEqual(sum(r['close_games'] for r in self.report['one_score']),
                         self.db.execute('SELECT count(*) FROM team_results WHERE abs(margin)<=8').fetchone()[0])
    def test_fantasy_record_integrity(self):
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM players').fetchone()[0],6041)
        self.assertEqual(self.db.execute('SELECT COUNT(DISTINCT player_id) FROM players').fetchone()[0],611)
        self.assertEqual(self.db.execute('SELECT count(*) FROM players p JOIN games g USING(game_id) WHERE g.season<>2025 OR g.week<>p.week OR p.team NOT IN (g.away_team,g.home_team)').fetchone()[0],0)
    def test_fantasy_scoring(self):
        # Aaron Rodgers week 1: 244 pass yards, 4 pass TDs, -1 rushing yard.
        row=self.db.execute("SELECT standard,receptions FROM fantasy_points WHERE player_display_name='Aaron Rodgers' AND week=1").fetchone()
        self.assertAlmostEqual(row['standard'],25.66)
        self.assertEqual(row['receptions'],0)
    def test_fantasy_ppr_reconciliation(self):
        for r in self.report['fantasy_leaders']:
            rec=self.db.execute("SELECT SUM(receptions) FROM players WHERE player_id=?",(r['player_id'],)).fetchone()[0]
            self.assertAlmostEqual(r['ppr_total']-r['standard_total'],rec,places=2)
if __name__=='__main__':unittest.main(verbosity=2)
