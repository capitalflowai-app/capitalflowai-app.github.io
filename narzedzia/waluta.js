/* v640: ile z wyniku zagranicznej inwestycji to cena, a ile kurs złotego (strony /pl/wplyw-kursu-zlotego-na-inwestycje/, /en/zloty-exchange-rate-impact-calculator/). Średnie miesięczne kursy są
   w atrybucie data-p strony (od stycznia 1999) — tu tylko rachunek i rysowanie. Nic nie jest wysyłane ani zapisywane. Ten sam rachunek co wal_licz() w narzedzia/strony_seo.py; testy porównują oba. */
(function(){
'use strict';
function licz(a,i,kwota,proc){   /* a — zł za jednostkę waluty miesiąc po miesiącu; i — miesiąc zakupu; null = brak danych */
  const n=a.length-1;if(!(Number.isInteger(i)&&i>=0&&i<=n))return null;
  const k=a[n]/a[i],c=1+proc/100;
  return {dzis:kwota*c*k,cena:kwota*proc/100,kurs:kwota*c*(k-1),k0:a[i],k1:a[n],zk:(k-1)*100,prog:(1/k-1)*100};
}
if(typeof module==='object'&&module.exports){module.exports={licz};return;}
const el=document.getElementById('walk');if(!el)return;
let p;try{p=JSON.parse(el.getAttribute('data-p'));}catch(e){return;}
const $=id=>document.getElementById(id),pl=document.documentElement.lang==='pl';
const lb=(x,d,zn)=>{const s=Math.abs(x).toFixed(d),a=s.split('.'),z=Number(s)===0?'':x<0?'−':zn?'+':'';return z+a[0].replace(/\B(?=(\d{3})+(?!\d))/g,pl?'\u00a0':',')+(a[1]?(pl?',':'.')+a[1]:'');};
const kw=(x,zn)=>{const s=lb(x,2,zn);return pl?s+'\u00a0zł':/^[−+]/.test(s)?s[0]+'PLN\u00a0'+s.slice(1):'PLN\u00a0'+s;};
const licb=(id,min,max)=>{const e=$(id),t=String(e.value).replace(/[\s\u00a0%+]/g,'').replace(',','.').replace('−','-'),x=Number(t),ok=t!==''&&Number.isFinite(x)&&x>=min;
  e.setAttribute('aria-invalid',ok?'false':'true');return ok?Math.min(max,x):null;};
function rysuj(){
  const k=licb('w-kwota',0,1e12),c=licb('w-proc',-100,1e6),zle=k===null||c===null;
  const o=zle?null:licz(p.w[$('w-wal').value],(Number($('w-rok').value)-p.od)*12+Number($('w-mc').value)-1,k,c);
  $('w-blad').hidden=!zle;$('w-brak').hidden=zle||o!==null;if(!o)return;
  $('w-dzis').textContent=kw(o.dzis);$('w-cena').textContent=kw(o.cena,true);$('w-kurs').textContent=kw(o.kurs,true);
  $('w-zk').textContent=lb(o.k0,2)+' → '+(pl?lb(o.k1,2)+'\u00a0zł':'PLN\u00a0'+lb(o.k1,2))+' ('+lb(o.zk,1,true)+'%)';$('w-prog').textContent=lb(o.prog,1,true)+'%';
}
el.addEventListener('input',rysuj);el.addEventListener('change',rysuj);
el.addEventListener('submit',e=>e.preventDefault());
rysuj();
})();
