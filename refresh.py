"""Scheduled ingestion: nflverse final games, player stats, ESPN headline RSS.
Network failure never replaces validated data; news and stats are independent.
"""
import argparse, csv, datetime as dt, json, re, shutil, tempfile, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from prepare_data import prepare
from prepare_players import transform
from analytics import build_db, analyze
ROOT=Path(__file__).resolve().parent
GAMES='https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv'
PLAYERS='https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{}.csv.gz'
NEWS='https://www.espn.com/espn/rss/nfl/news'
NEWS_ALT='https://sports.espn.go.com/espn/rss/nfl/news'
STAMP=lambda:dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'SNAPLINE portfolio research feed/1.0','Accept':'*/*'})
    with urllib.request.urlopen(req,timeout=45) as r:return r.read()
def js(path, variable, value):
    path.write_text('const '+variable+' = '+json.dumps(value,ensure_ascii=True,separators=(',',':'))+';\n',encoding='utf-8')
def readjs(path):
    return json.loads(path.read_text().split(' = ',1)[1].strip().rstrip(';'))
def stats_update():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); source=d/'source.csv'; source.write_bytes(fetch(GAMES));prepare(source,d)
        with (d/'games.csv').open() as f: games=list(csv.DictReader(f))
        latest=max(int(r['season']) for r in games)
        with (ROOT/'games.csv').open() as f: previous=list(csv.DictReader(f))
        if latest<max(int(r['season']) for r in previous) or not {r['game_id'] for r in previous}.issubset({r['game_id'] for r in games}):raise ValueError('Source lost previously completed games')
        source=d/'players.gz';source.write_bytes(fetch(PLAYERS.format(latest)));transform(source,latest,d)
        for file in ['schema.sql','teams.csv','analysis.sql']:shutil.copy(ROOT/file,d/file)
        with (d/'players.csv').open() as f: players=list(csv.DictReader(f))
        if not players:raise ValueError('No player rows')
        # Guard against upstream revision temporarily dropping a week; permit legitimate corrections.
        with (ROOT/'players.csv').open() as f: old_players=list(csv.DictReader(f))
        if old_players and old_players[0]['game_id'].startswith(str(latest)) and (max(int(r['week']) for r in players)<max(int(r['week']) for r in old_players) or len(players)<len(old_players)*.95):raise ValueError('Player feed regressed')
        with build_db(d) as db:
            if db.execute('SELECT count(*) FROM players p JOIN games g USING(game_id) WHERE g.season<>? OR g.week<>p.week OR p.team NOT IN (g.away_team,g.home_team)',(latest,)).fetchone()[0]:raise ValueError('Invalid game/player join')
        (d/'report.json').write_text(json.dumps(analyze(d),indent=2))
        for file in ['games.csv','games.js','players.csv','players.js','report.json']:shutil.copy(d/file,ROOT/file)
        js(ROOT/'data_status.js','DATA_STATUS',{'stats_retrieved':STAMP(),'source':'nflverse','latest_season':latest})
def category(title):
    if re.search(r'\b(injur\w*|questionable|doubtful|out for|ruled out|inactive|concussion|surgery|hamstring|ankle|knee|return to practice|IR)\b',title,re.I):return 'injury / status'
    if re.search(r'\b(fantasy|waiver|start or sit|lineup|rankings)\b',title,re.I):return 'fantasy'
    if re.search(r'\b(playoff\w*|outlook|preview|standings|clinches|eliminat\w*|power rankings|trade|coach|depth chart)\b',title,re.I):return 'team outlook'
    return 'league news'
def news_update(data=None):
    if data is None:
        errors=[]
        for url in (NEWS,NEWS_ALT):
            try:
                candidate=fetch(url);ET.fromstring(candidate);data=candidate;break
            except Exception as e:errors.append(str(e))
        if data is None:raise ValueError('ESPN RSS unavailable: '+', '.join(errors))
    root=ET.fromstring(data); items=[]; seen=set()
    for node in root.findall('./channel/item'):
        title=(node.findtext('title') or '').strip();url=(node.findtext('link') or '').strip().replace('http://','https://',1)
        if not title or urllib.parse.urlparse(url).hostname not in ('www.espn.com','espn.com','www.espn.in','www.espn.co.uk') or urllib.parse.urlparse(url).scheme!='https' or url in seen:continue
        seen.add(url);items.append({'title':title,'url':url,'date':(node.findtext('pubDate') or 'Date unavailable').strip(),'category':category(title)})
    if not items:raise ValueError('No ESPN feed items; preserving previous headlines')
    js(ROOT/'news.js','NEWS_DATA',{'retrieved':STAMP(),'source':'ESPN NFL RSS','items':items[:25]})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--news-only',action='store_true');p.add_argument('--stats-only',action='store_true');p.add_argument('--news-file',type=Path);args=p.parse_args()
    errors=[]
    if not args.news_only:
        try:stats_update()
        except Exception as e:errors.append('Stats: '+str(e))
    if not args.stats_only:
        try:news_update(args.news_file.read_bytes() if args.news_file else None)
        except Exception as e:errors.append('News: '+str(e))
    for error in errors: print('::warning::'+error)
    if (args.news_only or args.stats_only) and errors:raise SystemExit(1)
    if len(errors)==2:raise SystemExit(1)
