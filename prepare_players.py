"""Transform nflverse 2025 weekly player CSV (gzip or plain) into our compact data."""
import csv, gzip, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
fields=['player_id','player_display_name','position','game_id','team','week','passing_yards','passing_tds','passing_interceptions','rushing_yards','rushing_tds','receiving_yards','receiving_tds','receptions','sack_fumbles_lost','rushing_fumbles_lost','receiving_fumbles_lost','passing_2pt_conversions','rushing_2pt_conversions','receiving_2pt_conversions','special_teams_tds']
def transform(path):
    # Compressed release; use the gzip magic bytes instead of relying on extension.
    with open(path,'rb') as f: compressed=f.read(2)==b'\x1f\x8b'
    opener=gzip.open if compressed else open
    with (ROOT/'games.csv').open() as f: games={r['game_id'] for r in csv.DictReader(f)}
    rows=[]
    with opener(path,'rt',encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            if r['season']!='2025' or r['season_type']!='REG' or r['position'] not in ('QB','RB','WR','TE') or r['game_id'] not in games: continue
            rows.append([r[k] if i<5 else int(float(r[k] or 0)) for i,k in enumerate(fields)])
    assert len({(r[0],r[3]) for r in rows})==len(rows)
    with (ROOT/'players.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)
    (ROOT/'players.js').write_text('const PLAYER_COLUMNS = '+json.dumps(fields)+';\nconst PLAYER_ROWS = '+json.dumps(rows,separators=(',',':'),ensure_ascii=False)+';\n',encoding='utf-8')
    print(len(rows),'player-game rows;',len({r[0] for r in rows}),'players')
if __name__=='__main__': transform(sys.argv[1])
