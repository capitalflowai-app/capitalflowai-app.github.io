/* v639: kalkulator inflacji (strony /pl/kalkulator-inflacji/, /en/poland-inflation-calculator/). Wskaźnik cen jest w atrybucie data-p strony (od stycznia 1999, miesiąc po miesiącu) — tu tylko
   rachunek i rysowanie. Nic nie jest wysyłane ani zapisywane. Ten sam rachunek co inf_licz() w narzedzia/strony_seo.py; testy porównują oba. */
(function(){
'use strict';
function licz(v,i,kwota,belka){   /* i — numer miesiąca od początku szeregu; null = brak danych dla tego miesiąca */
  const n=v.length-1;if(!(Number.isInteger(i)&&i>=0&&i<=n))return null;
  const w=v[n]/v[i],lat=(n-i)/12,sr=lat>=1?(Math.pow(w,1/lat)-1)*100:null;
  return {dzis:kwota*w,sila:kwota/w,zm:(1/w-1)*100,sr,zysk:sr!==null&&sr>0?sr/(1-belka/100):null};
}
if(typeof module==='object'&&module.exports){module.exports={licz};return;}
const el=document.getElementById('infl');if(!el)return;
let p;try{p=JSON.parse(el.getAttribute('data-p'));}catch(e){return;}
const $=id=>document.getElementById(id),pl=document.documentElement.lang==='pl';
const lb=(x,d)=>{const a=Math.abs(x).toFixed(d).split('.'),m=x<0&&Number(Math.abs(x).toFixed(d))!==0?'−':'',c=a[0].replace(/\B(?=(\d{3})+(?!\d))/g,pl?'\u00a0':',');return m+c+(a[1]?(pl?',':'.')+a[1]:'');};
const kw=x=>pl?lb(x,2)+'\u00a0zł':'PLN\u00a0'+lb(x,2),pr=x=>x===null?'—':lb(x,1)+'%';
function rysuj(){
  const e=$('i-kwota'),t=String(e.value).replace(/[\s\u00a0]/g,'').replace(',','.'),x=Number(t),ok=t!==''&&Number.isFinite(x)&&x>=0;
  e.setAttribute('aria-invalid',ok?'false':'true');
  const o=ok?licz(p.v,(Number($('i-rok').value)-p.od)*12+Number($('i-mc').value)-1,Math.min(x,1e12),p.belka):null;
  $('i-blad').hidden=ok;$('i-brak').hidden=!ok||o!==null;if(!o)return;
  $('i-dzis').textContent=kw(o.dzis);$('i-sila').textContent=kw(o.sila);$('i-zm').textContent=pr(o.zm);$('i-sr').textContent=pr(o.sr);$('i-zysk').textContent=pr(o.zysk);
}
el.addEventListener('input',rysuj);el.addEventListener('change',rysuj);
el.addEventListener('submit',e=>e.preventDefault());
rysuj();
})();
