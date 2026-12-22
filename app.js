'use strict';
const $=id=>document.getElementById(id);
const sum=(rows,f)=>rows.reduce((s,r)=>s+f(r),0);
const mean=(r,f)=>r.length?sum(r,f)/r.length:0;
const fmt=(n,d=1)=>Number(n).toFixed(d);
const pct=n=>n==null?'—':fmt(n*100,1)+'%';
const signed=n=>(n>0?'+':'')+fmt(n,0);
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const byCode=Object.fromEntries(TEAMS.map(t=>[t.code,t]));
const rawGames=GAME_ROWS.map(r=>Object.fromEntries(GAME_COLUMNS.map((c,i)=>[c,r[i]])));
const playerRows=PLAYER_ROWS.map(r=>Object.fromEntries(PLAYER_COLUMNS.map((c,i)=>[c,r[i]])));
const seasons=[...new Set(rawGames.map(g=>g.season))].sort((a,b)=>b-a);
const fantasySeason=Number(playerRows[0].game_id.split('_')[0]);
const fantasyWeek=Math.max(...playerRows.map(p=>p.week));
$('season').innerHTML=seasons.map(y=>'<option>'+y+'</option>').join('');
$('seasonsLabel').textContent=seasons.at(-1)+' — '+seasons[0]+' REGULAR SEASONS';
$('totalGames').textContent=TEAMS.length+' TEAMS / '+rawGames.length.toLocaleString()+' GAMES';
$('fantasyLabel').textContent=fantasySeason+' REGULAR SEASON · '+new Set(playerRows.map(p=>p.player_id)).size+' PLAYERS';
$('fantasyFile').textContent=fantasySeason+' / REG';
$('dataAsOf').textContent='RESULTS THROUGH '+rawGames.map(g=>g.gameday).sort().at(-1);
$('fantasyAsOf').textContent='Fantasy data through week '+fantasyWeek+' · Completed games only';
$('snapshotNote').textContent='Data retrieved '+DATA_STATUS.stats_retrieved+' UTC. Latest completed game: '+rawGames.map(g=>g.gameday).sort().at(-1)+'.';
const result=m=>m>0?'W':m<0?'L':'T';
const color=r=>({W:'win',L:'loss',T:'tie'}[r]);
const opts=TEAMS.map(t=>'<option value="'+t.code+'">'+escape(t.team)+'</option>').join('');
['teamA','teamB'].forEach(id=>$(id).innerHTML=opts);
$('teamA').value='MIN';$('teamB').value='DET';
let tape='A',pickedWeek=18,selectedPlayer=null,leagueRanks=[],fantasyRanks=[],filteredLog=[];
function csv(name,headers,rows){
 const quote=x=>'"'+String(x??'').replaceAll('"','""')+'"';
 const blob=new Blob([[headers,...rows].map(r=>r.map(quote).join(',')).join('\n')],{type:'text/csv;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function summarize(season){
 let out={};
 for(const t of TEAMS){
   let games=rawGames.filter(g=>g.season===season&&(g.home_team===t.code||g.away_team===t.code)).map(g=>{
    const h=g.home_team===t.code,pf=h?g.home_score:g.away_score,pa=h?g.away_score:g.home_score;
    return {...g,opp:h?g.away_team:g.home_team,pf,pa,margin:pf-pa,result:result(pf-pa),venue:g.location==='Neutral'?'Neutral':h?'Home':'Away'};
   }).sort((a,b)=>a.week-b.week||a.gameday.localeCompare(b.gameday));
   let running=0;games=games.map(g=>({...g,running:running+=g.margin}));
   const wins=games.filter(g=>g.result==='W').length,losses=games.filter(g=>g.result==='L').length,ties=games.length-wins-losses,close=games.filter(g=>Math.abs(g.margin)<=8);
   out[t.code]={...t,games,wins,losses,ties,record:[wins,losses,ties].join('–'),winPct:(wins+ties*.5)/games.length,ppg:mean(games,g=>g.pf),papg:mean(games,g=>g.pa),margin:sum(games,g=>g.margin),close:close.length?mean(close,g=>g.result==='W'?1:g.result==='T'?.5:0):null};
 }
 for(const t of Object.values(out))t.sos=mean(t.games,g=>out[g.opp].winPct);
 return out;
}
let stats=summarize(seasons[0]);
function renderTeam(){
 const season=+$('season').value;stats=summarize(season);
 const A=stats[$('teamA').value],B=stats[$('teamB').value];
 for(const [s,t] of [['A',A],['B',B]]){
   $('name'+s).textContent=t.team;$('code'+s).textContent=t.code;$('record'+s).textContent=t.record;
   $('form'+s).innerHTML=t.games.slice(-5).map(g=>'<span class="'+color(g.result)+'" title="Week '+g.week+'">'+g.result+'</span>').join('');
   $('compare'+s).textContent=t.code;$('tape'+s).textContent=t.team;
 }
 const gs=rawGames.filter(g=>g.season===season);$('leagueGames').textContent=gs.length;$('leagueScoring').textContent=fmt(mean(gs,g=>g.home_score+g.away_score))+' points / game';
 const lead=A.winPct===B.winPct?null:A.winPct>B.winPct?A:B;
 $('comparisonText').textContent=lead?lead.team+' hold the higher winning percentage in '+season+'. Compare scoring and opponent context to see what separates the two teams.':'Both teams has the same winning percentage in '+season+'. Scoring and close-game results provide more context.';
 $('headlineStat').innerHTML='<strong>'+fmt(Math.abs(A.winPct-B.winPct)*100)+' pp</strong><span>Difference in winning percentage</span>';
 const metrics=[['Win percentage','winPct',pct],['Points scored / game','ppg',fmt],['Points allowed / game','papg',fmt],['Point differential','margin',signed],['Close game win %','close',pct],['Opponent win %','sos',pct]];
 $('compareRows').innerHTML=metrics.map(([title,k,f])=>{
   const a=A[k],b=B[k],mx=Math.max(Math.abs(a||0),Math.abs(b||0),.01);
   const side=(v,team)=>'<div class="compare-side '+team+'"><span class="num">'+(v==null?'—':f(v))+'</span><div class="barfield"><i style="width:'+Math.min(100,Math.abs(v||0)/mx*100)+'%"></i></div></div>';
   return '<div class="compare-row">'+side(a,'left')+'<span class="metric-label">'+title+'</span>'+side(b,'right')+'</div>';
 }).join('');
 renderTape();renderLeague();
}
function activeTeam(){return stats[$('team'+tape).value]}
function renderTape(){
 const t=activeTeam();$('tapeA').setAttribute('aria-pressed',tape==='A');$('tapeB').setAttribute('aria-pressed',tape==='B');$('chartTeam').textContent=t.code+' / '+$('season').value;
 if(!t.games.some(g=>g.week===pickedWeek))pickedWeek=t.games.at(-1).week;
 $('weekStrip').innerHTML=Array.from({length:Math.max(...rawGames.filter(g=>g.season===+$('season').value).map(g=>g.week))},(_,i)=>{const g=t.games.find(g=>g.week===i+1);return '<button data-week="'+(i+1)+'" '+(!g?'disabled':'')+' class="'+(g?color(g.result):'bye')+(pickedWeek===i+1?' selected':'')+'" aria-label="Week '+(i+1)+' '+(g?g.result:'no game')+'"><small>'+String(i+1).padStart(2,'0')+'</small><b>'+(g?g.result:'—')+'</b></button>'}).join('');
 $('weekStrip').querySelectorAll('button:not(:disabled)').forEach(b=>b.onclick=()=>{pickedWeek=+b.dataset.week;renderTape()});
 const g=t.games.find(g=>g.week===pickedWeek);$('detailWeek').textContent='WEEK '+g.week;
 $('detailBody').innerHTML='<div class="detail-date">'+g.gameday+' / '+g.venue+'</div><div class="detail-score"><div><span>'+t.code+'</span><strong>'+g.pf+'</strong></div><div><span>'+g.opp+'</span><strong>'+g.pa+'</strong></div></div><div class="detail-highlight">'+(g.result==='W'?'WIN':g.result==='L'?'LOSS':'TIE')+' · '+signed(g.margin)+' point margin</div><div class="detail-meta">'+escape(byCode[g.opp].team)+'<br>'+ (g.overtime?'Overtime · ':'')+(g.div_game?'Divisional opponent':'Non-divisional opponent')+'</div>';
 filteredLog=t.games.filter(g=>!$('resultFilter').value||g.result===$('resultFilter').value);
 $('gameLog').innerHTML=filteredLog.map(g=>'<tr><td>'+g.week+'</td><td>'+escape(byCode[g.opp].team)+'</td><td>'+g.venue+'</td><td><span class="result-tag '+color(g.result)+'">'+g.result+'</span></td><td>'+g.pf+' – '+g.pa+'</td><td>'+signed(g.margin)+'</td><td>'+signed(g.running)+'</td></tr>').join('')||'<tr><td colspan="7">No matching games</td></tr>';
 drawTrend(t.games);
}
function drawTrend(games){
 const c=$('trendChart'),rect=c.getBoundingClientRect(),w=rect.width||450,h=rect.height||210,dpr=window.devicePixelRatio||1;
 c.width=w*dpr;c.height=h*dpr;const x=c.getContext('2d');x.scale(dpr,dpr);
 const min=Math.min(0,...games.map(g=>g.running)),max=Math.max(0,...games.map(g=>g.running)),lo=Math.floor(min/25)*25-10,hi=Math.ceil(max/25)*25+10;
 const px=n=>42+(w-58)*(n-1)/17,py=n=>15+(h-40)*(hi-n)/(hi-lo);
 x.font='10px monospace';x.textAlign='right';for(let i=0;i<=4;i++){const n=lo+(hi-lo)*i/4,y=py(n);x.strokeStyle='#435448';x.beginPath();x.moveTo(42,y);x.lineTo(w-13,y);x.stroke();x.fillStyle='#aebbaa';x.fillText(Math.round(n),36,y+3)}
 x.strokeStyle='#c5cbb4';x.setLineDash([4,4]);x.beginPath();x.moveTo(42,py(0));x.lineTo(w-13,py(0));x.stroke();x.setLineDash([]);
 x.strokeStyle='#d6ef59';x.lineWidth=2.5;x.beginPath();games.forEach((g,i)=>i?x.lineTo(px(g.week),py(g.running)):x.moveTo(px(g.week),py(g.running)));x.stroke();
 games.forEach(g=>{x.fillStyle=g.week===pickedWeek?'#fff':'#d6ef59';x.beginPath();x.arc(px(g.week),py(g.running),g.week===pickedWeek?5:2.7,0,Math.PI*2);x.fill()});
 x.fillStyle='#aebbaa';x.textAlign='center';[1,4,8,12,16,18].forEach(i=>x.fillText(i,px(i),h-5));
}
function renderLeague(){
 const metric=$('rankMetric').value,conf=$('conference').value;$('leagueSeason').textContent=$('season').value+' REGULAR SEASON';
 leagueRanks=Object.values(stats).filter(t=>!conf||t.conference===conf).sort((a,b)=>(metric==='papg'?a[metric]-b[metric]:b[metric]-a[metric])||a.team.localeCompare(b.team));
 $('leagueTable').innerHTML=leagueRanks.map((t,i)=>'<tr><td>'+String(i+1).padStart(2,'0')+'</td><td><button class="team-picker" data-team="'+t.code+'">'+escape(t.team)+'</button></td><td>'+t.conference+' '+t.division+'</td><td>'+t.record+'</td><td>'+pct(t.winPct)+'</td><td>'+fmt(t.ppg)+'</td><td>'+fmt(t.papg)+'</td><td>'+signed(t.margin)+'</td><td>'+pct(t.close)+'</td><td>'+pct(t.sos)+'</td></tr>').join('');
 $('leagueTable').querySelectorAll('button').forEach(b=>b.onclick=()=>{$('teamA').value=b.dataset.team;renderTeam();$('matchup').scrollIntoView({behavior:'smooth'})});
}
function standard(r){return Math.round((r.passing_yards/25+4*r.passing_tds-2*r.passing_interceptions+(r.rushing_yards+r.receiving_yards)/10+6*(r.rushing_tds+r.receiving_tds+r.special_teams_tds)-2*(r.sack_fumbles_lost+r.rushing_fumbles_lost+r.receiving_fumbles_lost)+2*(r.passing_2pt_conversions+r.rushing_2pt_conversions+r.receiving_2pt_conversions))*100)/100}
const grouped={};
for(const r of playerRows){(grouped[r.player_id]??=[]).push(r)}
function renderFantasy(){
 const ppr=+$('scoring').value,pos=$('position').value,q=$('playerSearch').value.toLowerCase().trim(),min=+$('minGames').value,k=$('fantasyRank').value;
 fantasyRanks=Object.entries(grouped).map(([id,games])=>{
 const scored=games.map(r=>({...r,points:standard(r)+ppr*r.receptions})).sort((a,b)=>a.week-b.week);
 const last=scored.at(-1),total=sum(scored,g=>g.points),avg=total/scored.length,sd=Math.sqrt(mean(scored,g=>(g.points-avg)**2)),boom=mean(scored,g=>g.points>=20?1:0);
 return {id,name:last.player_display_name,pos:last.position,team:[...new Set(scored.map(g=>g.team))].join('/'),games:scored,total,avg,sd,boom};
 }).filter(p=>(!pos||p.pos===pos)&&p.games.length>=min&&(!q||(p.name+' '+p.team).toLowerCase().includes(q))).sort((a,b)=>b[k]-a[k]||b.total-a.total||a.name.localeCompare(b.name));
 if(!fantasyRanks.some(p=>p.id===selectedPlayer))selectedPlayer=fantasyRanks[0]?.id;
 $('fantasyCount').textContent=fantasyRanks.length+' players · first '+Math.min(fantasyRanks.length,100)+' displayed';
 $('fantasyTable').innerHTML=fantasyRanks.slice(0,100).map((p,i)=>'<tr class="'+(p.id===selectedPlayer?'selected':'')+'"><td>'+String(i+1).padStart(2,'0')+'</td><td><button data-player="'+escape(p.id)+'">'+escape(p.name)+'</button><small>'+escape(p.team)+'</small></td><td>'+p.pos+'</td><td>'+p.games.length+'</td><td>'+fmt(p.total)+'</td><td>'+fmt(p.avg)+'</td><td>'+pct(p.boom)+'</td></tr>').join('')||'<tr><td colspan="7">No players match your filters.</td></tr>';
 $('fantasyTable').querySelectorAll('button').forEach(b=>b.onclick=()=>{selectedPlayer=b.dataset.player;renderFantasy()});
 const p=fantasyRanks.find(p=>p.id===selectedPlayer);
 if(!p){$('playerDetail').innerHTML='<p class="empty-results">Choose different filters to inspect a player.</p>';return}
 const max=Math.max(...p.games.map(g=>Math.abs(g.points)),1);
 const weeks=Array.from({length:fantasyWeek},(_,i)=>{const g=p.games.find(g=>g.week===i+1);return '<div class="fantasy-week"><span>W'+String(i+1).padStart(2,'0')+'</span>'+(g?'<div title="'+escape(g.team)+' · '+fmt(g.points,2)+' pts"><i class="'+(g.points<0?'negative':'')+'" style="width:'+Math.abs(g.points)/max*100+'%"></i></div><b>'+fmt(g.points)+'</b>':'<span class="absent">—</span><b>—</b>')+'</div>'}).join('');
 $('playerDetail').innerHTML='<div class="player-body"><div class="player-meta">'+escape(p.team)+' / '+p.pos+'</div><h3>'+escape(p.name)+'</h3><div class="fantasy-stats"><div><strong>'+fmt(p.total)+'</strong><span>TOTAL POINTS</span></div><div><strong>'+fmt(p.avg)+'</strong><span>PTS / GAME*</span></div><div><strong>'+fmt(p.sd)+'</strong><span>WEEKLY STD DEV</span></div><div><strong>'+pct(p.boom)+'</strong><span>20+ POINT RATE</span></div></div><div class="weekly-title"><span>WEEKLY FANTASY POINTS</span><span>PTS</span></div>'+weeks+'</div>';
}
['season','teamA','teamB'].forEach(id=>$(id).onchange=renderTeam);
$('swap').onclick=()=>{const a=$('teamA').value;$('teamA').value=$('teamB').value;$('teamB').value=a;renderTeam()};
$('tapeA').onclick=()=>{tape='A';renderTape()};$('tapeB').onclick=()=>{tape='B';renderTape()};
$('resultFilter').onchange=renderTape;['conference','rankMetric'].forEach(id=>$(id).onchange=renderLeague);
['scoring','position','fantasyRank','minGames'].forEach(id=>$(id).onchange=renderFantasy);$('playerSearch').oninput=renderFantasy;
$('exportGames').onclick=()=>csv('snapline-game-log.csv',['season','team','week','opponent','venue','result','points_for','points_against','margin','running_diff'],filteredLog.map(g=>[g.season,activeTeam().code,g.week,g.opp,g.venue,g.result,g.pf,g.pa,g.margin,g.running]));
$('exportLeague').onclick=()=>csv('snapline-team-rankings.csv',['season','team','record','win_pct','points_per_game','points_allowed_per_game','point_diff','close_win_pct','opponent_win_pct'],leagueRanks.map(t=>[$('season').value,t.team,t.record,t.winPct,t.ppg,t.papg,t.margin,t.close,t.sos]));
$('exportFantasy').onclick=()=>csv('snapline-fantasy-rankings.csv',['season','reception_points','player','position','teams','recorded_games','total','points_per_game','weekly_std_dev','rate_20_plus'],fantasyRanks.map(p=>[fantasySeason,$('scoring').value,p.name,p.pos,p.team,p.games.length,fmt(p.total,2),fmt(p.avg,2),fmt(p.sd,2),fmt(p.boom,4)]));
window.addEventListener('resize',()=>drawTrend(activeTeam().games));
renderTeam();renderFantasy();

function renderNews(){
 const n=NEWS_DATA, filters=$('newsFilter'), current=filters.value;
 $('newsStatus').textContent=n.retrieved?'NEWS CHECKED '+n.retrieved+' UTC' + (n.sources_refreshed?.length?' · '+n.sources_refreshed.join(', '):' · source-linked snapshot'):'Feed awaiting first successful refresh';
 const articles=n.items.filter(a=>(current==='all'||a.category===current)&&!(/\b(betmgm|draftkings|fanduel|sportsbook|betting|bonus bets?|bonus code|promo code|parlay|odds|against the spread)\b/i.test(a.title))); 
 const hostOK=url=>{try{return ['www.espn.com','espn.com','www.espn.in','www.espn.co.uk','www.cbssports.com','cbssports.com','www.nfl.com','nfl.com','amp.nfl.com','fantasy-www.nfl.com'].includes(new URL(url).hostname)&&new URL(url).protocol==='https:'}catch{return false}};
 $('newsList').innerHTML=articles.filter(a=>hostOK(a.url)).map(a=>'<article class="news-story"><div class="news-meta"><span>'+escape(a.category.toUpperCase())+'</span><span>'+escape(a.source||'ESPN')+' · '+escape(a.date)+'</span></div><h3><a href="'+escape(a.url)+'" target="_blank" rel="noopener noreferrer">'+escape(a.title)+' ↗</a></h3></article>').join('')||'<p class="section-copy">No matching headlines in this snapshot. Visit the original publishers below for current coverage.</p>';
}
$('newsFilter').onchange=renderNews;renderNews();
