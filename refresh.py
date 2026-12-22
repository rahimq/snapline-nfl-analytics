"""Scheduled ingestion: nflverse final games, player stats, ESPN headline RSS.
Network failure never replaces validated data; news and stats are independent.
"""
import argparse, csv, datetime as dt, json, re, shutil, tempfile, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from prepare_data import prepare
from prepare_players import transform
from analytics import build_db, analyze
ROOT=Path(__file__).resolve().parent
GAMES='https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv'
PLAYERS='https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{}.csv.gz'
NEWS='https://www.espn.com/espn/rss/nfl/news'
CBS='https://www.cbssports.com/rss/headlines/nfl'
NFL='https://www.nfl.com/news/series/all-news'
SOURCES={'ESPN': {'www.espn.com','espn.com','www.espn.in','www.espn.co.uk'}, 'CBS Sports': {'www.cbssports.com','cbssports.com'}, 'NFL.com': {'www.nfl.com','nfl.com','amp.nfl.com','fantasy-www.nfl.com'}}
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
    if re.search(r'\b(fantasy|waiver|start or sit|lineup)\b',title,re.I):return 'fantasy'
    if re.search(r'\b(playoff\w*|outlook|preview|standings|clinch\w*|eliminat\w*|power rankings|trade|coach|depth chart|seed|race|picks and score predictions)\b',title,re.I):return 'team outlook'
    return 'league news'
def article(title,url,date,source):
    url=urllib.parse.urljoin('https://www.nfl.com/',url) if source=='NFL.com' else url.replace('http://','https://',1)
    parsed=urllib.parse.urlparse(url)
    if re.search(r'\b(betmgm|draftkings|fanduel|sportsbook|betting|bonus bet[s]?|bonus code|promo code|parlay|odds|against the spread)\b',title,re.I):return None
    if not title or parsed.hostname not in SOURCES[source] or parsed.scheme!='https':return None
    return {'title':title,'url':url,'date':date,'category':category(title),'source':source}

def parse_rss(data,source):
    root=ET.fromstring(data);items=[]
    for node in root.findall('./channel/item'):
        item=article((node.findtext('title') or '').strip(),(node.findtext('link') or '').strip(),(node.findtext('pubDate') or 'Date unavailable').strip(),source)
        if item:items.append(item)
    return items

class NFLNewsParser(HTMLParser):
    """Read only article-link labels from the public NFL news index, never article text."""
    def __init__(self):super().__init__();self.current=None;self.items=[];self.heading=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='a':
            u=urllib.parse.urljoin('https://www.nfl.com/',attrs.get('href',''));p=urllib.parse.urlparse(u)
            self.current={'url':u,'text':[],'head':[],'label':attrs.get('aria-label','')} if p.hostname in SOURCES['NFL.com'] and re.fullmatch(r'/news/[a-z0-9][a-z0-9-]{15,}/?',p.path) else None
            self.heading=0
        elif self.current and tag in ('h2','h3','h4'):self.heading+=1
    def handle_data(self,data):
        if self.current:
            self.current['text'].append(data)
            if self.heading:self.current['head'].append(data)
    def handle_endtag(self,tag):
        if tag in ('h2','h3','h4') and self.heading:self.heading-=1
        if tag=='a' and self.current:
            c=self.current;title=' '.join(' '.join(c['head'] or ([c['label']] if c['label'] else c['text'])).split());self.current=None
            published=re.search(r'\b(?:JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER) \d{1,2}, \d{4}\b',title,re.I)
            date=published.group(0).title() if published else 'Publication date not supplied'
            if published:title=title[:published.start()].strip(' .')
            title=re.sub(r'^(NEWS|ANALYSIS|FANTASY|VIDEO)\.\s*','',title,flags=re.I)
            # Index labels may concatenate a headline and teaser; only retain headline.
            if '. ' in title:title=title.split('. ',1)[0].strip()
            if 20<=len(title)<=200 and not title.lower().startswith(('read more','watch','image:')):
                item=article(title,c['url'],date,'NFL.com')
                if item:self.items.append(item)

def news_update(data=None):
    items=[];errors=[]
    if data is not None:items=parse_rss(data,'ESPN')
    else:
        for source,url in [('ESPN',NEWS),('CBS Sports',CBS)]:
            try:
                found=parse_rss(fetch(url),source)
                if not found:raise ValueError('No headline items')
                items.extend(found[:15])
            except Exception as e:errors.append(source+': '+str(e))
        try:
            parser=NFLNewsParser();parser.feed(fetch(NFL).decode('utf-8',errors='replace'))
            if not parser.items:raise ValueError('No article links')
            items.extend(parser.items[:20])
        except Exception as e:errors.append('NFL.com: '+str(e))
    if not items:raise ValueError('All news sources unavailable: '+', '.join(errors))
    for error in errors:print('::warning::News source unavailable: '+error)
    # Maintain per-provider recent items if a provider temporarily fails.
    previous=readjs(ROOT/'news.js');successful={i['source'] for i in items}
    items.extend(i for i in previous.get('items',[]) if i.get('source') in SOURCES and i['source'] not in successful and article(i.get('title',''),i.get('url',''),i.get('date',''),i['source']))
    seen=set();unique=[]
    for i in items:
        if i['url'] not in seen:seen.add(i['url']);unique.append(i)
    js(ROOT/'news.js','NEWS_DATA',{'retrieved':STAMP(),'source':'Publisher headline feeds / public index','items':unique[:40],'sources_refreshed':sorted(successful)})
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
