import io, time
import pandas as pd
import streamlit as st
from openpyxl.styles import Font, PatternFill, Alignment
from engine import *

st.set_page_config(page_title='NadirKitap Akademik Tarayıcı',layout='wide')
st.title('NadirKitap | Akademik kitap tarayıcısı')
st.caption('Kampanyalı satıcılar • Türkçe ve İngilizce • Koşullu fiyat ve sepet analizi')
with st.sidebar:
 st.header('Tarama ayarları')
 y0,y1=st.slider('Basım yılı',1900,2030,(2024,2026))
 discount=st.slider('Minimum indirim (%)',0,50,20,5)
 maxprice=st.number_input('Azami koşullu kitap fiyatı (TL)',min_value=1,value=500)
 shipping=st.selectbox('Kargo tercihi',['Ücretsiz kargo öncelikli','Ücretsiz kargo zorunlu (kampanya)','Fark etmez'])
 pages=st.number_input('Satıcı başına azami liste sayfası',1,500,3)
 delay=st.number_input('İstek arası bekleme (saniye)',2.0,30.0,2.5,0.5)
 chosen=st.multiselect('Konular',list(TOPICS),default=list(TOPICS))
 terms={k:st.text_area(k,TOPICS[k],height=85,help='Anahtar kelimeleri | ile ayırın.') for k in chosen}
 st.caption('Başlık eşleşmesi akademik nitelik garantisi değildir. Yıl, dil ve satıcı ürün sayfasından doğrulanır.')

st.info('İlk kullanımda 3–5 satıcı ve 3 sayfa ile başlayın. Tarama site izinlerine bağlıdır; 403/429 veya doğrulama ekranında durur. Alışveriş veya giriş işlemi yapmaz.')
if st.button('Güncel kampanyaları getir',type='primary'):
 try:
  c=Client(delay); a=campaigns(c.fetch(urljoin(BASE,'firsat-gunleri.html'))); b=campaigns(c.fetch(urljoin(BASE,'kargo-kampanyalari.html')),True)
  if not a or not b:raise ValueError('Kampanya sayfalarından veri ayrıştırılamadı; sayfa yapısını kontrol edin.')
  st.session_state['campaigns']=[{**v,'Kargo limiti':b.get(k,{}).get('Kargo limiti')} for k,v in a.items()];st.session_state['campaign_time']=time.strftime('%Y-%m-%d %H:%M:%S');st.session_state.pop('result',None)
 except Exception as e:st.error(str(e))
if 'campaigns' not in st.session_state:st.stop()
prefer=shipping!='Fark etmez'
filtered=[r for r in st.session_state.campaigns if r['İndirim %']>=discount and (shipping!='Ücretsiz kargo zorunlu (kampanya)' or r['Kargo limiti'] is not None)]
filtered.sort(key=lambda r:((r['Kargo limiti'] is None) if prefer else False,-r['İndirim %'],r['İndirim limiti'],r['Kargo limiti'] or 0))
st.subheader('1. Kampanyalı satıcılar')
st.caption('Kampanya verisi alınma zamanı: '+st.session_state.campaign_time)
st.dataframe(pd.DataFrame(filtered),hide_index=True,use_container_width=True,column_config={'Mağaza':st.column_config.LinkColumn('Mağaza')})
byid={r['Satıcı ID']:r for r in filtered}
selection=st.multiselect('Taranacak satıcılar',list(byid),default=list(byid)[:5],format_func=lambda x:f"{byid[x]['Satıcı']} — %{byid[x]['İndirim %']:g}")
all_sellers=st.checkbox('Filtreye uyan tüm satıcıları tara (uzun sürebilir)')
if all_sellers:selection=list(byid)
if st.button('Kitap taramasını başlat',type='primary',disabled=not selection or not terms):
 c=Client(delay);rows=[];logs=[];coverage=[];progress=st.progress(0);status=st.empty()
 for i,sid in enumerate(selection):
  s=byid[sid];status.write('Taranıyor: '+s['Satıcı'])
  try:
   found,n,seen,done,stats=scan_seller(c,s,terms,y0,y1,maxprice,pages,lambda x:logs.append(s['Satıcı']+': '+x));rows.extend(found)
   coverage.append({'Satıcı':s['Satıcı'],'Liste sayfası':n,'Görülen ilan':seen,'Uygun':len(found),'Durum':'Sonraki sayfa bulunamadı' if done else 'Kısmi tarama','Ayrıntı':str(stats)})
  except Exception as e:logs.append(s['Satıcı']+': '+str(e));coverage.append({'Satıcı':s['Satıcı'],'Durum':'Hata','Ayrıntı':str(e)})
  progress.progress((i+1)/len(selection))
  if c.blocked:break
 for sid in selection[len(coverage):]:coverage.append({'Satıcı':byid[sid]['Satıcı'],'Durum':'Taranmadı (erişim durdu)'})
 st.session_state.result={'rows':rows,'coverage':coverage,'logs':logs,'baskets':baskets(rows,prefer),'settings':{'Basım yılı':f'{y0}–{y1}','Minimum indirim':discount,'Azami koşullu fiyat':maxprice,'Kargo tercihi':shipping,'Sayfa sınırı':pages,'Konular':'; '.join(terms),'Tarama zamanı':time.strftime('%Y-%m-%d %H:%M:%S')}}
 status.write('Tarama tamamlandı veya erişim nedeniyle durduruldu.')
if 'result' not in st.session_state:st.stop()
r=st.session_state.result
st.subheader('2. Kitap sonuçları')
st.caption('Son tarama ayarları: '+str(r['settings']))
books=pd.DataFrame(r['rows']);bs=pd.DataFrame(r['baskets']);cov=pd.DataFrame(r['coverage']);errs=pd.DataFrame({'Mesaj':r['logs']})
if not books.empty:
 books=books.sort_values(['Koşullu net fiyat','Yıl'],ascending=[True,False]);st.dataframe(books,hide_index=True,use_container_width=True,column_config={'Bağlantı':st.column_config.LinkColumn('Kitap ilanı'),'Mağaza':st.column_config.LinkColumn('Mağaza')})
else:st.warning('Doğrulanmış uygun kitap bulunmadı. Bu, tüm mağazada kitap olmadığı anlamına gelmez; kapsam ve hata kayıtlarına bakın.')
st.subheader('3. Satıcı bazlı sepetler')
st.caption('Öneriler yaklaşık ve alternatif senaryolardır; aynı satıcı için iki senaryoyu birlikte satın almayın. Ücretsiz kargo için indirim sonrası eşik varsayılır. Kargo ücreti bilinmiyorsa net toplam kargo hariçtir. Sepette doğrulayın.')
if not bs.empty:st.dataframe(bs,hide_index=True,use_container_width=True)
else:st.write('Sepet oluşturacak uygun kitap yok.')
st.subheader('4. Tarama kapsamı ve hatalar')
st.dataframe(cov,hide_index=True,use_container_width=True)
if not errs.empty:st.dataframe(errs,hide_index=True)
# Export cached results, not current unsaved controls.
buf=io.BytesIO()
with pd.ExcelWriter(buf,engine='openpyxl') as writer:
 for name,df in [('Kitaplar',books),('Sepetler',bs),('Tarama kapsamı',cov),('Hatalar',errs),('Ayarlar',pd.DataFrame(list(r['settings'].items()),columns=['Ayar','Değer']))]:
  df.to_excel(writer,sheet_name=name,index=False);ws=writer.sheets[name];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
  for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='20475A')
  for col in ws.columns:
   letter=col[0].column_letter;ws.column_dimensions[letter].width=min(65,max(14,max(len(str(c.value or '')) for c in col)+2))
   for cell in col[1:]:
    if isinstance(cell.value,str):
     cell.data_type='s' # prevent spreadsheet formula injection from external titles
     if cell.value.startswith('https://www.nadirkitap.com/') and '\n' not in cell.value:cell.hyperlink=cell.value;cell.style='Hyperlink'
    cell.alignment=Alignment(vertical='top',wrap_text=True)
st.download_button('Excel raporunu indir',buf.getvalue(),'nadirkitap_akademik_tarama.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
