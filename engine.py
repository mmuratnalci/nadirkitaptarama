import re, time, unicodedata, urllib.robotparser
from urllib.parse import urljoin, urlsplit, parse_qs
from decimal import Decimal, ROUND_HALF_UP
import requests
from bs4 import BeautifulSoup

BASE='https://www.nadirkitap.com/'
TOPICS={
'Pazarlama ve tüketici davranışları':'pazarlama|marketing|tüketici davranış|consumer behavior|consumer behaviour|macromarketing|tüketim kültür|ethical consumption|buycott|boycott|müşteri deneyim|customer experience',
'Proje döngüsü, AB ve TÜBİTAK':'proje döngüsü|proje yönetim|proje hazırlama|proje yazım|bilimsel proje|araştırma projesi|tübitak|avrupa birliği|ab proje|ufuk avrupa|horizon europe|erasmus|project cycle|project management|grant writing|grant management|research proposal|research funding|logical framework|mantıksal çerçeve|izleme ve değerlendirme|monitoring and evaluation|etki değerlendirme|impact evaluation|theory of change|değişim teorisi|hibe|eu funding|results based management',
'Yeşil dönüşüm':'yeşil dönüşüm|green transition|yeşil ekonomi|green economy|sürdürülebilir|sustainab|döngüsel ekonomi|circular economy|yeşil mutabakat|green deal|yeşil finans|green finance|esg|adil geçiş|just transition|karbon yönetim|carbon management|iklim politik|climate policy',
'Dijital dönüşüm ve ikiz dönüşüm':'dijital dönüşüm|digital transformation|dijitalleş|digitalization|digitalisation|ikiz dönüşüm|twin transition|twin transformation|dijital ekonomi|digital economy|dijital inovasyon|digital innovation|dijital iş model|digital business model|teknoloji yönetim|technology management',
'Yerel kalkınma ve dirençlilik':'yerel kalkınma|bölgesel kalkınma|regional development|local development|dirençlilik|resilience|resilient|bölgesel ekonomi|regional economy|yerel ekonomi|local economy|kalkınma politika|development policy|akıllı şehir|smart cit|sistem düşüncesi|systems thinking|ekonomik sosyoloji|economic sociology',
'Araştırma yöntemleri ve yapay zekâ':'araştırma yöntem|research method|research design|araştırma tasarım|nitel araştırma|qualitative research|nicel araştırma|quantitative research|karma yöntem|mixed method|sistematik derleme|systematic review|bibliyometr|bibliometric|yapay zeka|artificial intelligence|generative ai|üretken yapay|metin madenciliği|text mining|veri analitiği|data analytics|yapısal eşitlik|structural equation|grounded theory|içerik analiz|content analysis',
'Markalaşma':'markalaş|branding|marka yönetim|brand management|marka değer|brand equity|destinasyon|destination|kent marka|place brand|city brand|turizm pazarlama|tourism marketing',
'Tarım ve kırsal kalkınma':'tarımsal pazarlama|agricultural marketing|tarım ekonomi|agricultural economics|kooperatif|cooperative|kırsal kalkınma|rural development|akıllı tarım|smart agriculture|sürdürülebilir tarım|sustainable agriculture|gıda sistem|food system|agri food|agrifood|yerel gıda|local food|tarım politika|agricultural policy'}

def norm(s):
 s=str(s).casefold().replace('ı','i');return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c))).strip()
def money(s):
 s=str(s).strip().replace(' ','').replace('\xa0','');return float(s.replace('.','').replace(',','.')) if ',' in s else float(s.replace('.','')) if re.fullmatch(r'\d{1,3}(\.\d{3})+',s) else float(s)
def cash(x): return float(Decimal(str(x)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
def soup(html): return BeautifulSoup(html,'html.parser')
def seller_id(url):
 m=re.search(r'-sahaf(\d+)\.html',url);return m.group(1) if m else parse_qs(urlsplit(url).query).get('satici',[''])[0]
def book_id(url):
 m=re.search(r'-kitap(\d+)\.html',url);return m.group(1) if m else ''
def safe(url):
 u=urlsplit(url);return u.scheme=='https' and u.hostname in ('www.nadirkitap.com','nadirkitap.com')
class Client:
 def __init__(self,delay=2):
  self.delay=max(2,delay);self.session=requests.Session();self.session.headers['User-Agent']='AcademicBookFinder/1.0 (personal research; low rate)';self.last=0;self.robot=None;self.blocked=False;self.cache={}
 def fetch(self,url):
  if not safe(url): raise ValueError('Site dışı bağlantı reddedildi')
  if self.blocked: raise RuntimeError('Erişim durduruldu; site izinlerini kontrol edin.')
  if url in self.cache:return self.cache[url]
  if self.robot is None:
   r=self.session.get(urljoin(BASE,'robots.txt'),timeout=20,allow_redirects=False);self.last=time.monotonic()
   if r.status_code==404: lines=[]
   elif r.status_code==200: lines=r.text.splitlines()
   else: self.blocked=True;raise RuntimeError(f'robots.txt doğrulanamadı: HTTP {r.status_code}')
   self.robot=urllib.robotparser.RobotFileParser();self.robot.parse(lines);self.delay=max(self.delay,self.robot.crawl_delay('AcademicBookFinder') or self.robot.crawl_delay('*') or 0)
  if not self.robot.can_fetch('AcademicBookFinder',url):raise RuntimeError('robots.txt bu sayfaya izin vermiyor')
  time.sleep(max(0,self.delay-(time.monotonic()-self.last)))
  r=self.session.get(url,timeout=25,allow_redirects=False);self.last=time.monotonic()
  if r.status_code in (401,403,429,503) or 300<=r.status_code<400:
   self.blocked=True;raise RuntimeError(f'Site erişimi kısıtladı: HTTP {r.status_code}. Tarama durduruldu.')
  r.raise_for_status();r.encoding=r.apparent_encoding if not r.encoding or r.encoding.lower()=='iso-8859-1' else r.encoding
  if re.search(r'<title[^>]*>[^<]*(captcha|just a moment|access denied|attention required)',r.text,re.I):self.blocked=True;raise RuntimeError('Erişim doğrulama ekranı; tarama durduruldu.')
  self.cache[url]=r.text;return r.text

def campaigns(html,shipping=False):
 doc=soup(html);out={};level=None
 for node in doc.descendants:
  if isinstance(node,str):
   t=' '.join(node.split());m=re.fullmatch(r'([\d.,]+)\s*TL\s+ve\s+üzerine\s+ücretsiz\s+kargo',t,re.I) if shipping else re.fullmatch(r'%\s*(\d+)\s*İndirim',t,re.I)
   if m:level=money(m.group(1))
  elif node.name=='a' and level is not None:
   url=urljoin(BASE,node.get('href',''));sid=seller_id(url)
   if not sid or not safe(url):continue
   t=node.get_text(' ',strip=True)
   if shipping:out[sid]={'Kargo limiti':level}
   else:
    m=re.search(r'\|\s*([\d.,]+)\s*TL',t,re.I)
    if not m:continue
    out[sid]={'Satıcı ID':sid,'Satıcı':t.split('|')[0].strip(),'Mağaza':url,'İndirim %':level,'İndirim limiti':money(m.group(1))}
 return out

def links(doc):
 out={}
 for a in doc.find_all('a',href=True):
  u=urljoin(BASE,a['href']);bid=book_id(u);t=a.get_text(' ',strip=True)
  if bid and safe(u) and t and not re.fullmatch(r'[\d.,]+\s*TL|Sepete Ekle',t,re.I):
   if bid not in out or len(t)>len(out[bid][1]):out[bid]=(u,t,a)
 return out

def match(title,terms):
 n=norm(title);return [k for k,v in terms.items() if any(re.search(r'(?<![a-z0-9])'+re.escape(norm(w)),n) for w in v.split('|') if norm(w))]
def field(doc,label):
 for el in doc.find_all(string=True):
  t=' '.join(el.split())
  if norm(t)==norm(label):
   p=el.parent
   if p and p.name in ('td','th','dt','div','span','label','strong','b'):
    for q in (p,p.parent):
     if q:
      sib=q.find_next_sibling()
      if sib:
       val=sib.get_text(' ',strip=True)
       if val and len(val)<250:return val
  if t.startswith(label+':'):return t.split(':',1)[1].strip()
 return ''
def price_from(doc):
 for selector,attr in [('meta[property="product:price:amount"]','content'),('[itemprop="price"]','content')]:
  e=doc.select_one(selector)
  if e and e.get(attr):
   try:return float(e[attr])
   except ValueError:pass
 # Standalone price near purchase button, excluding related items and shipping.
 for e in doc.find_all(string=True):
  t=e.strip()
  if re.fullmatch(r'[\d.,]+\s*TL',t):
   if e.parent.find_parent('a') or e.parent.name=='a':continue
   if 'kargo' in norm(e.parent.get_text(' ',strip=True)):continue
   return money(t.split()[0]) if ' ' in t else money(t[:-2])
 return None

def detail(html,url,seller,terms,y0,y1,maxprice):
 d=soup(html);h=d.find('h1');title=h.get_text(' ',strip=True) if h else ''
 topics=match(title,terms)
 if not topics:return None,'konu'
 # Verify seller on product page; related offers cannot establish identity alone.
 store=[a for a in d.find_all('a',href=True) if norm(a.get_text(' ',strip=True))=='magazaya git']
 if not any(seller_id(urljoin(BASE,a['href']))==seller['Satıcı ID'] for a in store):return None,'satıcı doğrulanamadı'
 yr=field(d,'Yayın Yılı') or field(d,'Yayınevi ve Yılı');m=re.search(r'\b(?:19|20)\d{2}\b',yr)
 if not m:return None,'yıl bilinmiyor'
 year=int(m.group());
 if not y0<=year<=y1:return None,'yıl'
 lang=field(d,'Dili');nl=norm(lang)
 if nl not in ('turkce','ingilizce','english','turkish'):return None,'dil bilinmiyor veya kapsam dışı'
 p=price_from(d)
 if p is None or p<=0:return None,'fiyat doğrulanamadı'
 net=cash(p*(1-seller['İndirim %']/100))
 if net>maxprice:return None,'fiyat'
 pub=field(d,'Yayınevi') or re.sub(r'[, ]*\b(?:19|20)\d{2}\b','',field(d,'Yayınevi ve Yılı')).strip()
 isbn=field(d,'ISBN');isbn=re.sub(r'[^0-9Xx]','',isbn);isbn=isbn if len(isbn) in (10,13) else ''
 author='';a=h.find_next('a') if h else None
 if a:author=a.get_text(' ',strip=True)
 return {**seller,'Kitap':title,'Yazar':author,'Yayınevi':pub,'Yıl':year,'Dil':lang,'ISBN':isbn,'Kondisyon':field(d,'Kondisyon'),'Konular':'; '.join(topics),'Liste fiyatı':p,'Koşullu net fiyat':net,'Tek başına indirim':p>=seller['İndirim limiti'],'Bağlantı':url},'uygun'

def scan_seller(client,s,terms,y0,y1,maxprice,pages,log):
 url=urljoin(BASE,'kitapara.php?ara=aramayap&satici='+s['Satıcı ID']);seen=set();visited=set();results=[];stats={};finished=False
 for i in range(pages):
  if url in visited:break
  visited.add(url);doc=soup(client.fetch(url))
  if i==0:
   newest=next((urljoin(BASE,a['href']) for a in doc.find_all('a',href=True) if norm(a.get_text(' ',strip=True))=='basim tarihi yeni' and seller_id(urljoin(BASE,a['href']))==s['Satıcı ID']),None)
   if newest and newest!=url:url=newest;visited.add(url);doc=soup(client.fetch(url))
  items=links(doc)
  if not items:log('Kitap bağlantısı bulunamadı; boş sonuç veya sayfa yapısı değişmiş olabilir.');break
  for bid,(u,t,a) in items.items():
   if bid in seen:continue
   seen.add(bid)
   if not match(t,terms):continue
   try:
    row,reason=detail(client.fetch(u),u,s,terms,y0,y1,maxprice);stats[reason]=stats.get(reason,0)+1
    if row:results.append(row)
   except Exception as e:
    log(f'{u}: {e}')
    if client.blocked:return results,len(visited),len(seen),False,stats
  candidates=[]
  for a in doc.find_all('a',href=True):
   u=urljoin(BASE,a['href']);t=norm(a.get_text(' ',strip=True));rel=a.get('rel',[])
   if not safe(u) or seller_id(u)!=s['Satıcı ID'] or u in visited:continue
   if 'next' in rel or t in ('sonraki','sonraki sayfa','ileri','next') or a.get_text(strip=True) in ('›','»','>'):candidates.insert(0,u)
   elif t.isdigit():candidates.append(u)
  if not candidates:finished=True;break
  url=candidates[0]
 return results,len(visited),len(seen),finished,stats

def baskets(rows,prefer=True):
 out=[]; groups={}
 for r in rows:groups.setdefault(r['Satıcı ID'],[]).append(r)
 for group in groups.values():
  unique={}
  for r in sorted(group,key=lambda r:r['Liste fiyatı']):unique.setdefault(r['ISBN'] or norm(r['Kitap']+' '+r['Yazar']),r)
  pool=list(unique.values());s=pool[0];d=s['İndirim %']/100;limit=s['İndirim limiti'];ship=s.get('Kargo limiti')
  # Greedy alternatives: conservative free shipping after discount, and discount only.
  for mode,target in [('İndirim',limit)]+([('İndirim + ücretsiz kargo',max(limit,ship/(1-d)))] if prefer and ship is not None and d<1 else []):
   picked=[];gross=0
   for r in sorted(pool,key=lambda r:(-len(r['Konular'].split('; ')),r['Liste fiyatı'])):
    picked.append(r);gross=cash(gross+r['Liste fiyatı'])
    if gross>=target:break
   valid=gross>=limit;net=cash(sum(cash(r['Liste fiyatı']*(1-d)) if valid else r['Liste fiyatı'] for r in picked));free=ship is not None and net>=ship
   out.append({'Satıcı':s['Satıcı'],'Senaryo':mode,'Kitap sayısı':len(picked),'Brüt toplam':gross,'İndirim uygulandı':valid,'Net toplam (kargo hariç)':net,'Tasarruf':cash(gross-net),'Ücretsiz kargo (net eşik varsayımı)':free,'Eksik brüt tutar':cash(max(0,target-gross)),'Durum':'Eşikler sağlandı' if gross>=target else 'Eşik eksik; satın alma önerisi değil','Kitaplar':' | '.join(r['Kitap'] for r in picked),'Bağlantılar':'\n'.join(r['Bağlantı'] for r in picked)})
 return sorted(out,key=lambda r:(r['Durum']!='Eşikler sağlandı',not r['Ücretsiz kargo (net eşik varsayımı)'],r['Net toplam (kargo hariç)']))
