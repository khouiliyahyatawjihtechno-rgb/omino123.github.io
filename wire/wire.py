# Reads free public RSS feeds and writes wire.json: headline, link, source, time, plus a rule-based impact reading. No AI, no keys.
import sys,re,json,html,hashlib,urllib.request,datetime as dt
import xml.etree.ElementTree as X
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
G={'Bloomberg','MarketWatch','WSJ','Financial Times','New York Times','Nikkei Asia','OilPrice','Mining.com','Yahoo Finance','Bank of Japan','CNBC','Al Jazeera','ABC News','Fox Business'}
F=[('Bloomberg', 'https://feeds.bloomberg.com/markets/news.rss'),
('Bloomberg', 'https://feeds.bloomberg.com/economics/news.rss'),
('Bloomberg', 'https://feeds.bloomberg.com/politics/news.rss'),
('MarketWatch', 'https://feeds.content.dowjones.io/public/rss/mw_realtimeheadlines'),
('MarketWatch', 'https://feeds.content.dowjones.io/public/rss/mw_bulletins'),
('MarketWatch', 'https://feeds.content.dowjones.io/public/rss/mw_topstories'),
('WSJ', 'https://feeds.content.dowjones.io/public/rss/RSSMarketsMain'),
('WSJ', 'https://feeds.content.dowjones.io/public/rss/RSSWorldNews'),
('WSJ', 'https://feeds.content.dowjones.io/public/rss/socialeconomyfeed'),
('Financial Times', 'https://www.ft.com/markets?format=rss'),
('New York Times', 'https://rss.nytimes.com/services/xml/rss/nyt/Economy.xml'),
('Nikkei Asia', 'https://asia.nikkei.com/rss/feed/nar'),
('OilPrice', 'https://oilprice.com/rss/main'),
('Mining.com', 'https://www.mining.com/feed/'),
('Yahoo Finance', 'https://finance.yahoo.com/news/rssindex'),
('Bank of Japan', 'https://www.boj.or.jp/en/rss/whatsnew.xml'),
('CNBC','https://www.cnbc.com/id/100003114/device/rss/rss.html'),('CNBC','https://www.cnbc.com/id/20910258/device/rss/rss.html'),('CNBC','https://www.cnbc.com/id/100727362/device/rss/rss.html'),('Al Jazeera','https://www.aljazeera.com/xml/rss/all.xml'),('ABC News','https://feeds.abcnews.com/abcnews/moneyheadlines'),('ABC News','https://feeds.abcnews.com/abcnews/internationalheadlines'),
('investingLive','https://investinglive.com/feed/news'),('FXStreet','https://www.fxstreet.com/rss/news'),
('Fox Business','https://moxie.foxbusiness.com/google-publisher/economy.xml'),('Fox Business','https://moxie.foxbusiness.com/google-publisher/markets.xml'),
('Federal Reserve','https://www.federalreserve.gov/feeds/press_all.xml'),('Fed speeches','https://www.federalreserve.gov/feeds/speeches.xml'),
('BLS','https://www.bls.gov/feed/bls_latest.rss'),('BEA','https://apps.bea.gov/rss/rss.xml'),('ECB','https://www.ecb.europa.eu/rss/press.html'),
('Bank of England','https://www.bankofengland.co.uk/rss/news'),('EIA','https://www.eia.gov/rss/press_rss.xml')]
W=lambda p,s:re.search(r'\b(?:'+p+r')\b',s,re.I)
C=[('US',r'(?-i:US)|American|U\.S\.|United States|(?-i:Fed)|FOMC|Federal Reserve|Trump|White House|Treasury|Treasuries|Dow|Nasdaq|S&P|Wall Street|Dallas Fed|Case-Shiller'),('Iran','Iran|Iranian|Tehran|Hormuz'),('Israel','Israel|Israeli|Gaza'),('Russia','Russia|Russian|Moscow|Putin'),('Ukraine','Ukraine|Kyiv'),('China','China|Chinese|PBOC|Beijing|Hong Kong|Yuan'),('Japan','Japan|Japanese|BOJ|Yen|Tokyo'),('Euro area','ECB|Eurozone|Euro area|Germany|German|France|French|Spain|Spanish|Italy|Italian|EU'),('UK',r'UK|U\.K\.|Britain|British|BOE|Bank of England'),('Canada','Canada|Canadian|BOC'),('Australia','Australia|Australian|RBA'),('India','India|Indian|RBI'),('Cuba','Cuba|Cuban'),('Venezuela','Venezuela'),('Taiwan','Taiwan|Taiwanese'),('South Korea','South Korea|Korean|BOK|Seoul|Kospi'),('Turkey','Turkey|Turkish'),('Mexico','Mexico|Mexican'),('Brazil','Brazil|Brazilian'),('Switzerland','Swiss|Switzerland|SNB'),('New Zealand','New Zealand|RBNZ'),('Argentina','Argentina'),('South Africa','South Africa'),('Indonesia','Indonesia|Indonesian'),('Nigeria','Nigeria'),('Saudi Arabia','Saudi|OPEC'),('Syria','Syria|Syrian'),('Lebanon','Lebanon'),('Iraq','Iraq|Iraqi')]
ACT=r"strikes|attacks|hits|launch\w*|fires|invades|seizes|kills?|killed|explodes?|catch fire|blockades?|steps up strikes|strike hit|under attack|declares war|more strikes|shoots down|bombs?|bombed|bombs"
POSS=r"['’]s? (?:\w+ )?(?:strikes?|attacks?|war)|after .*(?:strikes?|attacks?)|has made it|biggest news|decades|agenda|threatens the"
FED=r'(?-i:Fed)|FOMC|Federal Reserve|rate hikes?|rate cuts?|interest rates?|Powell|Warsh'
SOFT=r"^(?:how|why|what|will|who|where|can|is|inside)\b|could mean|raises? stakes|stakes|implications|judge|court|racism|spar|diplomats|neighbou?rhood|flights?|crypto|bitcoin|POWs?|swap|analysis|opinion|explain\w*|denies|condemns?|claims?|patience|opinion \||credit-card|anniversary|tested|newsletter"
PRE=r'clues|watch|insight|ahead of|awaits?|await|preview|eyes?|looms?|what to expect|week ahead'
MOVE=r'worst year|set for|market news|markets wrap|stocks (?:down|close|mixed|fell|rose)|down sharply|settles?|gold (?:dips|drops)|shrug off|shares (?:advance|fall|rise|slip|sink)|yields? (?:inch|move|rise|fall|slip|climb|edge|extend)\w*|stocks (?:slip|slide|rise|fall|climb|drop|gain)|Price Forecast|Price Analysis|price today|Forex Today|wrap|USD/[A-Z]{3}|[A-Z]{3}/USD|[A-Z]{3}/JPY'
ESC=r'strikes?|airstrikes?|attacks?|attacked|invasion|invades?|missiles?|war|blockade|explosions?|explodes?|seized?|escalat\w+|hit|hits|hitting|drones?'
PEACE=r'ceasefire|(?<!trade )truce|peace (?:deal|talks|agreement)|de-escalat\w+|nuclear deal'
GEO={'US','Iran','Israel','Russia','Ukraine','China','Taiwan','Cuba','Venezuela'};OILY={'Iran','Israel','Russia','Venezuela'}
def read(t,src):
    # returns level, per-asset direction, one-line reason
    co=[n for n,p in C if W(p,t)]
    if src in('Federal Reserve','Fed speeches','BLS','BEA','EIA') and 'US' not in co:co=['US']+co
    us='US' in co;pre=bool(W(PRE,t));move=bool(W(MOVE,t)) or bool(re.match(r'(Gold|Silver|WTI|Oil|Euro|US Dollar|Japanese Yen|\w+ stocks|Dow Jones futures)\b.*\b(falls?|rises?|slips?|drops?|slumps?|climbs?|gains?|declines?|struggles?|steady|steadies|holds?|jumps?|retreats?|extends?|languishes|stalls|sits|hovers|softens|slides?)\b',t,re.I))
    d={};lv='Low';why='No clear link to gold or US indices.'
    infl=W(r'CPI|PCE|PPI|inflation|consumer prices?',t);jobs=W(r'payrolls?|NFP|jobless claims|jobs report|unemployment|JOLTS|ADP|employment situation',t)
    data=W(r'GDP|gross domestic product|ISM|PMI|retail sales|durable goods|trade balance|consumer confidence|manufacturing index|home price\w*|housing starts|personal income',t)
    esc=W(ESC,t) and not W(r'drone show|hits? (?:a )?(?:record|high|low|\$?\d)|labou?r|workers|union|heart|star wars|cyber\w*',t) and set(co)&GEO and not W(r'price war|trade war|market|stocks? (?:hit|hits)',t);tar=W(r'tariffs?|trade war|sanctions?',t)
    fed=W(FED,re.sub(r'(?i)(Dallas|New York|NY|Philly|Philadelphia|Chicago|Richmond|Atlanta|Kansas City|St\.? Louis|Cleveland|Boston) Fed (?=.*(index|survey|GDPNow|manufacturing))','',t)) and not W(r'capital requirement\w*|enforcement|bank rules|merger|stress tests?',t);neg=bool(W(r"no|not|without|never|isn't|won't|doesn't|don't|unlikely|less|fewer|if|whether|despite|but",t)) or t.rstrip().endswith('?');foreign=[c for c in co if c!='US']
    up=W(r'hawkish|rate hikes?|raises? rates|higher for longer|hot(?:ter)?|above (?:forecast|expected|expectations)|tops|beats?|accelerat\w+|strong\w*',t);dn=W(r'dovish|rate cuts?|cuts? rates|cool(?:s|er|ed|ing)?|below (?:forecast|expected|expectations)|misses|weak\w*|soft\w*|slow\w*',t)
    if neg:up=dn=None
    hawk={'gold':'Bearish','us100':'Bearish','us30':'Bearish','dxy':'Bullish','us10y':'Up'};dove={'gold':'Bullish','us100':'Bullish','us30':'Bullish','dxy':'Bearish','us10y':'Down'}
    if move:
        lv='Medium' if fed or esc else 'Low';why='Describes a price move that already happened. Not a new event.'
    elif src=='Fed speeches':lv='Medium';why='A Fed official spoke. Read the text for the tone on rates.'
    elif src=='Federal Reserve':
        big=W(r'FOMC|minutes|discount rate|monetary policy|economic projections',t);lv='High' if big else 'Low';why='Official Fed release on rates. Read the text before taking a side.' if big else 'Fed release on bank rules, not on rates.'
    elif esc or (W(PEACE,t) and set(co)&GEO):
        soft=bool(re.search(SOFT,t,re.I)) or bool(esc and (not W(ACT,t) or re.search(POSS,t,re.I)));p=W(PEACE,t);both=(esc and p) or neg or soft;lv='High' if set(co)&{'US','Iran','Israel','Taiwan','Russia'} else 'Medium'
        if soft or (p and W(r'possible|hopes?|may|could',t)):lv='Medium'
        if both:why='About a conflict, but the headline is not a clear new event.'
        elif p:d={'gold':'Bearish','us100':'Bullish','us30':'Bullish'};why='Less war risk usually takes safe-haven demand off gold.'
        else:d={'gold':'Bullish','us100':'Bearish','us30':'Bearish'};why='War risk usually helps gold and hurts stocks. Higher yields can cancel it.'
        if set(co)&OILY and not both:d['wti']='Bearish' if p else 'Bullish'
    elif (infl or jobs) and (us or (not foreign and W(r'PCE|payrolls?|NFP|jobless claims|JOLTS|ADP',t))):
        lv='Medium' if pre else 'High'
        if not pre and up and not dn:d=dict(hawk) if infl else {'gold':'Bearish','dxy':'Bullish','us10y':'Up'};why='A stronger number usually lifts yields and the dollar, which weighs on gold.'
        elif not pre and dn and not up:d=dict(dove) if infl else {'gold':'Bullish','dxy':'Bearish','us10y':'Down'};why='A softer number usually lowers yields and the dollar, which helps gold.'
        else:why='Key US data for rates. Compare the number with the forecast.'
    elif fed and (us or not foreign):
        if re.search(SOFT,t,re.I):pre=True
        lv='Medium' if pre else 'High'
        if not pre and up and not dn:d=dict(hawk);why='Higher rate expectations usually lift the dollar and weigh on gold.'
        elif not pre and dn and not up:d=dict(dove);why='Lower rate expectations usually weigh on the dollar and help gold.'
        else:why='About Fed rates, but the headline gives no clear direction.'
    elif tar:lv='High' if us else 'Medium';why='Trade policy can move stocks and the dollar. Direction depends on the details.'
    elif W(r'intervention|intervenes?',t):lv='High';why='Currency intervention can move the dollar quickly.'
    elif data and (us or not foreign):lv='Medium';why='US data. Compare the number with the forecast.'
    elif (foreign or infl or jobs) and (infl or jobs or data or W(r'ECB|BOJ|BOE|PBOC|RBA|rates?',t)):lv='Low' if src in('ECB','Bank of England') and not W(r'monetary policy|decision|rate',t) else 'Medium';why='Data or policy outside the US, or the country is not named. The effect on gold is indirect.'
    elif W(r'gold|bullion',t):lv='Medium';why='About gold. The headline gives no clear direction.'
    elif W(r'oil|OPEC\+?|crude',t):lv='Medium';why='Oil feeds into inflation and yields.'
    return lv,d,why,co[:2]
def get(f):
    try:
        r=urllib.request.Request(f[1],headers={'User-Agent':'Mozilla/5.0 (compatible; rss-reader)','Accept':'application/rss+xml,application/xml,text/xml,*/*'})
        b=urllib.request.urlopen(r,timeout=20).read(3_000_000);return parse(f[0],b),None
    except Exception as x:return [],f'{type(x).__name__} {getattr(x,"code","")}'.strip()
def parse(src,b):
    if b'<!ENTITY' in b[:5000]:raise ValueError('entity')
    o=[]
    for i in X.fromstring(b.strip()).iter():
        if i.tag.split('}')[-1] not in('item','entry'):continue
        g={}
        for c in i:
            k=c.tag.split('}')[-1]
            if k not in g:g[k]=(c.text or '').strip() or c.get('href','')
        t=re.sub(r'\s+',' ',re.sub('<[^>]+>','',html.unescape(g.get('title','')))).strip()[:240];u=g.get('link','');z=g.get('pubDate') or g.get('date') or g.get('published') or g.get('updated') or ''
        try:w=parsedate_to_datetime(z)
        except Exception:
            try:w=dt.datetime.fromisoformat(z.replace('Z','+00:00'))
            except Exception:continue
        if w.tzinfo is None:w=w.replace(tzinfo=dt.timezone.utc)
        if t and re.match(r'https?://',u):o.append((w.astimezone(dt.timezone.utc),t,u,src))
    return o
def main(old,out):
    now=dt.datetime.now(dt.timezone.utc)
    with ThreadPoolExecutor(8) as p:R=list(p.map(get,F))
    raw=[x for r,_ in R for x in r]
    try:raw+=[(dt.datetime.fromisoformat(i['t'].replace('Z','+00:00')),i['text'],i['url'],i['src']) for i in json.load(open(old))['items']]
    except Exception:pass
    seen=set();I=[]
    for w,t,u,s in sorted(raw,key=lambda x:x[0],reverse=True):
        k=re.sub(r'\W+','',t.lower())
        if k in seen or not now-dt.timedelta(hours=48)<w<now+dt.timedelta(minutes=5):continue
        l,d,y,c=read(t,s)
        if s in G and l=='Low' and y.startswith('No clear'):continue
        seen.add(k);I.append({'t':w.strftime('%Y-%m-%dT%H:%MZ'),'text':t,'url':u,'src':s,'level':l,'dir':d,'why':y,'co':c})
    names={};
    for (n,_),(r,x) in zip(F,R):names.setdefault(n,[]).append(x is None)
    json.dump({'checked':now.strftime('%Y-%m-%dT%H:%M:%SZ'),'ok':sum(any(v) for v in names.values()),'of':len(names),'feeds':[[f[0],f[1].split('/')[2]+'/…/'+f[1].split('/')[-1],len(r),x or 'ok',max((i[0] for i in r),default=now).strftime('%m-%dT%H:%M') if r else ''] for f,(r,x) in zip(F,R)],'items':I[:250]},open(out,'w'),ensure_ascii=False,separators=(',',':'))
    for f,(r,x) in zip(F,R):print(f[0],len(r),x or 'ok')
    print(len(I),'items');return any(x is None for _,x in R)
if __name__=='__main__':sys.exit(0 if main(sys.argv[1],sys.argv[2]) else 1)
