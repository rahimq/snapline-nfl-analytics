"""Local Python/SQLite pipeline: validate and analyze the historical game subset."""
import csv, sqlite3, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def build_db(root=ROOT):
    root=Path(root)
    conn=sqlite3.connect(':memory:');conn.row_factory=sqlite3.Row
    conn.executescript((root/'schema.sql').read_text())
    for table in ('teams','games','players'):
        cols=[r['name'] for r in conn.execute(f'PRAGMA table_info({table})')]
        with (root/f'{table}.csv').open(newline='',encoding='utf-8') as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=cols: raise ValueError(f'Unexpected columns for {table}')
            conn.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in cols)})",([row[c] for c in cols] for row in reader))
    conn.commit();return conn
def analyze(root=ROOT):
    names=['team_seasons','one_score','venue_splits','running_margin','opponent_context','league_home','fantasy_leaders']
    with build_db(root) as db:
        pending=''; queries=[]
        for line in (Path(root)/'analysis.sql').read_text().splitlines(keepends=True):
            pending+=line
            if sqlite3.complete_statement(pending):
                queries.append(pending); pending=''
        assert len(names)==len(queries)
        return {name:[dict(r) for r in db.execute(query)] for name,query in zip(names,queries)}
if __name__=='__main__':
    report=analyze()
    with (ROOT/'report.json').open('w') as f:json.dump(report,f,indent=2)
    print('Completed seven analyses for 32 teams and the available regular seasons.')
