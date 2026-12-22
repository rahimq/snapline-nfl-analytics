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
        self.assertEqual({k:observed[k] for k in range(2022,2026)},{2022:271,2023:272,2024:272,2025:272})
        self.assertTrue(all(0 < n <= 272 for k,n in observed.items() if k>=2026))
        self.assertGreaterEqual(max(observed),2026)
    def test_teams_and_game_ids(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM teams').fetchone()[0],32)
        self.assertEqual(self.db.execute('SELECT count(distinct game_id) FROM games').fetchone()[0],self.db.execute('SELECT count(*) FROM games').fetchone()[0])
    def test_mirror_records(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM team_games').fetchone()[0],2*self.db.execute('SELECT count(*) FROM games').fetchone()[0])
        self.assertEqual(self.db.execute('SELECT sum(margin) FROM team_results').fetchone()[0],0)
    def test_win_credits(self):
        self.assertEqual(self.db.execute('SELECT sum(win_credit) FROM team_results').fetchone()[0],self.db.execute('SELECT count(*) FROM games').fetchone()[0])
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
        self.assertEqual(len(values),self.db.execute('SELECT count(*) FROM games').fetchone()[0])
        self.assertEqual(sum(v[5]+v[7] for v in values),self.db.execute('SELECT sum(away_score+home_score) FROM games').fetchone()[0])
    def test_close_game_boundaries(self):
        self.assertEqual(sum(r['close_games'] for r in self.report['one_score']),
                         self.db.execute('SELECT count(*) FROM team_results WHERE abs(margin)<=8').fetchone()[0])
    def test_fantasy_record_integrity(self):
        self.assertGreater(self.db.execute('SELECT COUNT(*) FROM players').fetchone()[0],0)
        self.assertGreater(self.db.execute('SELECT COUNT(DISTINCT player_id) FROM players').fetchone()[0],0)
        rows=json.loads((ROOT/'players.js').read_text().splitlines()[1].split(' = ',1)[1].rstrip(';'))
        self.assertEqual(len(rows),self.db.execute('SELECT COUNT(*) FROM players').fetchone()[0])
        self.assertEqual(self.db.execute('SELECT count(*) FROM players p JOIN games g USING(game_id) WHERE g.season<>(SELECT max(season) FROM games) OR g.week<>p.week OR p.team NOT IN (g.away_team,g.home_team)').fetchone()[0],0)
    def test_fantasy_scoring(self):
        row=self.db.execute("SELECT * FROM fantasy_points WHERE passing_yards>0 AND passing_tds>0 LIMIT 1").fetchone()
        raw=self.db.execute("SELECT * FROM players WHERE player_id=? AND game_id=?",(row['player_id'],row['game_id'])).fetchone()
        expected=raw['passing_yards']/25+4*raw['passing_tds']-2*raw['passing_interceptions']+(raw['rushing_yards']+raw['receiving_yards'])/10+6*(raw['rushing_tds']+raw['receiving_tds']+raw['special_teams_tds'])-2*(raw['sack_fumbles_lost']+raw['rushing_fumbles_lost']+raw['receiving_fumbles_lost'])+2*(raw['passing_2pt_conversions']+raw['rushing_2pt_conversions']+raw['receiving_2pt_conversions'])
        self.assertAlmostEqual(row['standard'],expected,places=2)
    def test_fantasy_ppr_reconciliation(self):
        for r in self.report['fantasy_leaders']:
            rec=self.db.execute("SELECT SUM(receptions) FROM players WHERE player_id=?",(r['player_id'],)).fetchone()[0]
            self.assertAlmostEqual(r['ppr_total']-r['standard_total'],rec,places=2)
if __name__=='__main__':unittest.main(verbosity=2)
