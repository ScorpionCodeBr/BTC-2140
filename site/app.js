
const fmt=(x,d=2)=>Number(x).toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
const GA=20543581, C0=500000, F0=3.701e8/500000;
function v(id){return parseFloat(document.getElementById(id).value)}
// Calculadora 1: trilema
function calcTri(){
 const p=v('t_p'), C=v('t_c'), era=document.getElementById('t_era').value;
 const S=era==='2040'?0.1953125*144:0, MB=era==='2040'?475.7:477.5;
 const a=Math.max(0,(GA-S*p)/C), b=p*Math.max(0,MB-S)/C, bs=Math.max(0,MB-S)/C*1e8;
 const cheap=v('t_u');
 let txt=`Meta A (manter gasto de hoje, US$ 20,5 mi/dia): <b>US$ ${fmt(a)}</b> por transação<br>`+
 `Meta B (gasto proporcional ao valor da rede): <b>US$ ${fmt(b)}</b> por transação (≈ ${fmt(bs,0)} sats)<br>`+
 `Taxa média de 22/12/2026: ≈ US$ 0,33.<br>`;
 const okA=a<=cheap, okB=b<=cheap;
 txt+=`Com teto de “transação barata” de US$ ${fmt(cheap)}: meta A ${okA?'<span class=good>compatível</span>':'<span class=badc>incompatível</span>'}, meta B ${okB?'<span class=good>compatível</span>':'<span class=badc>incompatível</span>'}.`;
 if(okA&&okB&&era==='2140') txt+=' (Só ocorre se o teto for maior que o piso da meta A.)';
 document.getElementById('t_out').innerHTML=txt;
}
// Calculadora 2: custo de reescrita
function calcAtk(){
 const k=v('a_k'), F=v('a_f'), S=v('a_s'), p=v('a_p'), e=v('a_e');
 const c=(1+e)*k*(S+F);
 document.getElementById('a_out').innerHTML=`Custo de fluxo para reescrever ${k} blocos: <b>${fmt(c,4)} BTC</b> ≈ <b>US$ ${fmt(c*p,0)}</b>.<br>`+
 `Ataque lucrativo se o prêmio superar esse valor (Prop. 2). Com S = 0 e prêmio em BTC, o preço não altera o limiar.`;
}
// Calculadora 3: demanda L1 com camadas 2 e 3
function qbar(){
 const s1=v('l_s1')/100,s2=v('l_s2')/100,s3=v('l_s3')/100,m=v('l_m'),T=v('l_T'),r=v('l_r'),b=v('l_b'),k=v('l_k');
 const inv=(isFinite(T)&&T>0)?2/T:0;
 return s1*m+s2*(inv+r)/b+s3*k;
}
function buildQ(){document.getElementById('l_q').value=qbar().toFixed(4);calcLoop()}
function preset(q){document.getElementById('l_q').value=q;calcLoop()}
function calcLoop(){
 const N=v('l_N')*1e6, q=v('l_q'), eps=v('l_eps'), era=document.getElementById('l_era').value, Bi=v('l_B');
 const Q=Bi+N*q/365, u=Q/C0; let f,inc;
 if(u<=1){f=14+(F0-14)*u**3;inc=Q}else{f=F0*Math.pow(u,1/eps);inc=C0}
 const rev=f*inc/1e8, S=era==='2040'?0.1953125*144:0, MB=era==='2040'?475.7:477.5, pct=(rev+S)/MB*100;
 const fstar=(MB-S)/C0*1e8, Qs=C0*Math.pow(fstar/F0,eps), Nst=(Qs-Bi)*365/q/1e9;
 document.getElementById('l_out').innerHTML=
 `Transações desejadas na L1: ${fmt(Q,0)}/dia · ocupação <b>${fmt(u*100,0)}%</b><br>`+
 `Taxa por transação: <b>${fmt(f,0)} sats</b> · taxas: <b>${fmt(rev,2)} BTC/dia</b>${S?` + subsídio ${fmt(S,2)} BTC/dia`:''}<br>`+
 `Meta B (${fmt(MB,1)} BTC/dia) atingida: <b class="${pct>=100?'good':'badc'}">${fmt(pct,pct<1?3:1)}%</b><br>`+
 `Usuários necessários para a meta B com este perfil: <b>${q>0?fmt(Nst,2)+' bilhões':'—'}</b> (população mundial projetada ≈ 9 bilhões).`;
}
document.addEventListener('DOMContentLoaded',()=>{
 document.querySelectorAll('.calc input,.calc select').forEach(el=>el.addEventListener('input',()=>{calcTri();calcAtk();calcLoop()}));
 calcTri();calcAtk();calcLoop();
 const links=[...document.querySelectorAll('aside.toc a')];
 const obs=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){links.forEach(l=>l.classList.toggle('on',l.getAttribute('href')==='#'+e.target.id))}}),{rootMargin:'-20% 0px -70% 0px'});
 document.querySelectorAll('main section[id]').forEach(s=>obs.observe(s));
});
