/* v644: odkładanie co miesiąc na prawdziwych cenach (strony /pl/odkladanie-co-miesiac-kalkulator/, /en/monthly-investing-calculator/). Ceny w złotych (średnie miesięczne) są w atrybucie data-p strony —
   tu tylko rachunek i rysowanie. Nic nie jest wysyłane ani zapisywane. Ten sam rachunek co reg_licz() w narzedzia/strony_seo.py; testy porównują oba. */
(function(){
'use strict';
function licz(v,i,kwota){   /* v — cena w zł miesiąc po miesiącu, i — pierwszy miesiąc wpłaty; null = za krótko */
  const n=v.length-1;if(!(Number.isInteger(i)&&i>=0&&i<n))return null;
  let j=0,m=0,mi=i,lm=0,lmi=i;   /* j — jednostki za 1 zł co miesiąc; m, lm — najgłębiej poniżej wpłat */
  for(let k=i;k<=n;k++){j+=1/v[k];const a=j*v[k]/(k-i+1)-1,b=v[k]/v[i]-1;if(a<m-1e-12){m=a;mi=k;}if(b<lm-1e-12){lm=b;lmi=k;}}
  const N=n-i+1,w=j*v[n]/N,l=v[n]/v[i];
  return {razem:kwota*N,dzis:kwota*N*w,proc:(w-1)*100,min:m*100,mi,ldzis:kwota*N*l,lproc:(l-1)*100,lmin:lm*100,lmi};
}
if(typeof module==='object'&&module.exports){module.exports={licz};return;}
const el=document.getElementById('regk');if(!el)return;
let p;try{p=JSON.parse(el.getAttribute('data-p'));}catch(e){return;}
const $=id=>document.getElementById(id),pl=document.documentElement.lang==='pl';
const lb=(x,d,zn)=>{const s=Math.abs(x).toFixed(d),a=s.split('.'),z=Number(s)===0?'':x<0?'−':zn?'+':'';return z+a[0].replace(/\B(?=(\d{3})+(?!\d))/g,pl?'\u00a0':',')+(a[1]?(pl?',':'.')+a[1]:'');};
const zl=x=>pl?lb(x,0)+'\u00a0zł':'PLN\u00a0'+lb(x,0),pr=x=>lb(x,0,true)+'%';
const mc=k=>{const m=String(k%12+1).padStart(2,'0'),r=p.od+Math.floor(k/12);return pl?m+'.'+r:m+'/'+r;};
const naj=(x,k)=>x<-0.5?pr(x)+' ('+mc(k)+')':p.nie;
function rysuj(){
  const e=$('r-kwota'),t=String(e.value).replace(/[\s\u00a0]/g,'').replace(',','.'),q=Number(t),ok=t!==''&&Number.isFinite(q)&&q>=0,v=p.v[$('r-co').value];
  e.setAttribute('aria-invalid',ok?'false':'true');const o=ok?licz(v,(Number($('r-rok').value)-p.od)*12+Number($('r-mc').value)-1,Math.min(1e9,q)):null;
  $('r-blad').hidden=ok;$('r-brak').hidden=!ok||o!==null;
  if(o){$('r-razem').textContent=zl(o.razem);$('r-dzis').textContent=zl(o.dzis)+' ('+pr(o.proc)+')';$('r-min').textContent=naj(o.min,o.mi);$('r-ldzis').textContent=zl(o.ldzis)+' ('+pr(o.lproc)+')';$('r-lmin').textContent=naj(o.lmin,o.lmi);}
  for(const w of document.querySelectorAll('#r-tab tr')){const a=licz(v,(Number(w.getAttribute('data-r'))-p.od)*12,1);if(a){w.cells[1].textContent=pr(a.proc);w.cells[2].textContent=pr(a.lproc);}}
}
el.addEventListener('input',rysuj);el.addEventListener('change',rysuj);el.addEventListener('submit',e=>e.preventDefault());
rysuj();
})();
