"""Extract completed regular season NFL games from nflverse/nfldata."""
from pathlib import Path
import argparse, csv, json
ROOT = Path(__file__).resolve().parent
COLUMNS = ('game_id','season','week','gameday','away_team','away_score','home_team','home_score','location','overtime','div_game')
def prepare(source, out_dir=ROOT):
    with Path(source).open(newline='',encoding='utf-8-sig') as f:
        rows = [dict((key,r[key]) for key in COLUMNS) for r in csv.DictReader(f)
                if r['game_type']=='REG' and r['season'] in {'2022','2023','2024','2025'}
                and r['home_score'] and r['away_score']]
    rows.sort(key=lambda r:(r['season'],int(r['week']),r['gameday'],r['game_id']))
    if len(rows)!=len({r['game_id'] for r in rows}): raise ValueError('Duplicate game IDs')
    if not rows: raise ValueError('No completed games')
    out_dir=Path(out_dir)
    with (out_dir/'games.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=COLUMNS);w.writeheader();w.writerows(rows)
    numbers={'season','week','away_score','home_score','overtime','div_game'}
    compact=[[int(r[k]) if k in numbers else r[k] for k in COLUMNS] for r in rows]
    (out_dir/'games.js').write_text('const GAME_COLUMNS = '+json.dumps(COLUMNS)+';\nconst GAME_ROWS = '+json.dumps(compact,separators=(',',':'))+';\n')
    return len(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args()
    print(f'Extracted {prepare(a.source):,} completed games.')
