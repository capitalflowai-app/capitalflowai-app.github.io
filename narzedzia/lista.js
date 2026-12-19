/* v641: lista kontrolna przed zakupem inwestycji (strony /pl/lista-kontrolna-przed-inwestycja/, /en/investment-checklist/). Najgłębsze dawne spadki są w atrybucie data-p strony —
   tu tylko rachunek i licznik zaznaczonych pytań. Nic nie jest wysyłane ani zapisywane. Ten sam rachunek co lista_licz() w narzedzia/strony_seo.py; testy porównują oba. */
(function(){
'use strict';
function licz(kwota,dd,oszcz){   /* dd — spadek w % (liczba ujemna większa od −100) */
  const w=1+dd/100;return {zost:kwota*w,odr:(1/w-1)*100,cz:oszcz>0?kwota/oszcz*100:null};
}
if(typeof module==='object'&&module.exports){module.exports={licz};return;}
const $=id=>document.getElementById(id),pl=document.documentElement.lang==='pl';
const lb=(x,d)=>{const a=x.toFixed(d).split('.');return a[0].replace(/\B(?=(\d{3})+(?!\d))/g,pl?'\u00a0':',')+(a[1]?(pl?',':'.')+a[1]:'');};
const f=$('lista'),py=$('pytania');
if(f){
  let p=null;try{p=JSON.parse(f.getAttribute('data-p'));}catch(e){}
  const we=(id,pusty)=>{const e=$(id),t=String(e.value).replace(/[\s\u00a0]/g,'').replace(',','.'),x=Number(t),ok=t===''?pusty:Number.isFinite(x)&&x>=0;
    e.setAttribute('aria-invalid',ok?'false':'true');return ok?(t===''?0:Math.min(1e12,x)):null;};
  const rysuj=()=>{
    const k=we('l-kwota',false),o=we('l-oszcz',true),a=p&&p[$('l-co').value],zle=k===null||o===null;$('l-blad').hidden=!zle;if(zle||!a)return;
    const r=licz(k,a.dd,o);
    $('l-dd').textContent='−'+lb(-a.dd,1)+'%';$('l-okres').textContent=a.okres;$('l-zost').textContent=pl?lb(r.zost,0)+'\u00a0zł':'PLN\u00a0'+lb(r.zost,0);
    $('l-odr').textContent='+'+lb(r.odr,0)+'%';$('l-kiedy').textContent=a.kiedy;$('l-cz').textContent=r.cz===null?'—':lb(r.cz,0)+'%';};
  f.addEventListener('input',rysuj);f.addEventListener('change',rysuj);f.addEventListener('submit',e=>e.preventDefault());rysuj();
}
if(py){
  const L=[...py.querySelectorAll('input')],w=$('l-ile'),s=()=>{w.textContent=w.getAttribute('data-t').replace('{n}',L.filter(x=>x.checked).length).replace('{r}',L.length);};
  py.addEventListener('change',s);py.addEventListener('submit',e=>e.preventDefault());s();
}
})();
