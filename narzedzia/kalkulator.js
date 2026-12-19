/* v634: kalkulator „ile zostaje po podatku” (strony /pl/…, /en/…). Parametry podatkowe są w atrybucie data-p strony (narzedzia/strony_seo.py, KALK) — tu tylko rachunek i rysowanie.
   Nic nie jest wysyłane ani zapisywane. Ten sam rachunek co kalk() w strony_seo.py (przykład na stronie bez JavaScriptu); testy porównują oba. */
(function(){
'use strict';
function kalk(p,w){
  const n=w.lata*12,r=Math.pow(1+w.zysk/100,1/12)-1,B=p.belka/100;
  const konto=lim=>{   /* lim = roczny limit wpłat; to, co ponad limit, idzie na zwykłe konto */
    let a=0,z=0,wa=0,wz=0,rok=0;
    for(let m=0;m<n;m++){
      if(m%12===0)rok=0;
      const d=w.mies+(m===0?w.start:0),x=Math.min(d,Math.max(0,lim-rok));
      rok+=x;wa+=x;wz+=d-x;a=(a+x)*(1+r);z=(z+d-x)*(1+r);}
    const pz=Math.max(0,z-wz)*B;return {a,z:z-pz,pz,wa,wz};
  };
  const zw=konto(0),ike=konto(p.ike),iz=konto(w.dg?p.ikze_dg:p.ikze),zwrot=iz.wa*w.pit/100,pw=iz.a*p.ikze_pod/100;
  let v=0,pod=0,s=0;const wolne=p.oki_zw[w.rodz]||0;
  for(let m=0;m<n;m++){
    v+=w.mies+(m===0?w.start:0);s+=v;v*=1+r;s+=v;
    if(m%12===11){const x=Math.max(0,s/24-wolne)*p.oki_st/100;v-=x;pod+=x;s=0;}}
  return {wp:zw.wz,zw:{n:zw.z,p:zw.pz},ike:{n:ike.a+ike.z,p:ike.pz,nad:ike.wz},ikze:{n:iz.a-pw+iz.z+zwrot,p:pw+iz.pz,nad:iz.wz,zwrot},oki:{n:v,p:pod}};
}
if(typeof module==='object'&&module.exports){module.exports={kalk};return;}
const el=document.getElementById('kalk');if(!el)return;
let p,T;try{p=JSON.parse(el.getAttribute('data-p'));T=JSON.parse(el.getAttribute('data-t'));}catch(e){return;}
const $=id=>document.getElementById(id),pl=document.documentElement.lang==='pl';
const kw=x=>{const a=String(Math.round(Math.abs(x))),m=x<=-0.5?'−':'';return pl?m+a.replace(/\B(?=(\d{3})+(?!\d))/g,'\u00a0')+'\u00a0zł':m+'PLN\u00a0'+a.replace(/\B(?=(\d{3})+(?!\d))/g,',');};
const licz=(id,min,max)=>{   /* pusty albo zły wpis = null (pole oznaczone), poza zakresem = najbliższa granica */
  const e=$(id),x=Number(String(e.value).replace(/[\s\u00a0]/g,'').replace(',','.').replace('−','-')),ok=e.value.trim()!==''&&Number.isFinite(x);
  e.setAttribute('aria-invalid',ok?'false':'true');return ok?Math.min(max,Math.max(min,x)):null;};
function rysuj(){
  const w={start:licz('k-start',0,1e8),mies:licz('k-mies',0,1e6),lata:licz('k-lata',1,60),zysk:licz('k-zysk',-30,30),rodz:$('k-rodz').value,pit:Number($('k-pit').value),dg:$('k-dg').checked};
  const zle=[w.start,w.mies,w.lata,w.zysk].includes(null);
  $('k-blad').hidden=!zle;if(zle)return;
  w.lata=Math.round(w.lata);
  const o=kalk(p,w),mx=Math.max(1,o.zw.n,o.ike.n,o.ikze.n,o.oki.n);
  $('k-wp').textContent=kw(o.wp);
  for(const k of ['zw','ike','ikze','oki']){
    $('k-n-'+k).textContent=kw(o[k].n);$('k-b-'+k).style.width=Math.max(0,o[k].n/mx*100).toFixed(1)+'%';
    let s=T.pod.replace('{x}',kw(o[k].p));
    if(o[k].zwrot>0)s+=' '+T.zwrot.replace('{x}',kw(o[k].zwrot));
    if(o[k].nad>0.5)s+=' '+T.nad.replace('{x}',kw(o[k].nad));
    $('k-o-'+k).textContent=s;}
}
el.addEventListener('input',rysuj);el.addEventListener('change',rysuj);
el.addEventListener('submit',e=>e.preventDefault());
rysuj();
})();
