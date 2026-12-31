(()=>{const $=i=>document.getElementById(i),e=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const h=location.hostname,u=/^([\w-]+)\.github\.io$/.exec(h),repo=location.pathname.split('/')[1];
const URLW=u?`https://raw.githubusercontent.com/${u[1]}/${repo||h}/data/wire.json`:'wire.json';
const N={gold:'Gold',us100:'US100',us30:'US30',dxy:'DXY',us10y:'US10Y',wti:'WTI oil'};let W=null,f='',bad=0;
const ago=t=>{const s=Math.max(0,(Date.now()-new Date(t))/1e3);return s<90?Math.round(s)+' s ago':s<5400?Math.round(s/60)+' min ago':s<129600?Math.round(s/3600)+' h ago':Math.round(s/86400)+' days ago'};
const row=x=>`<article class="lr"><div class="lm">${x.co?.length?`<b>${e(x.co.join(' · '))}</b>`:''}<span>${e(x.src)} · ${ago(x.t)}</span>${x.level=='High'?'<i class="lh">High impact</i>':x.level=='Medium'?'<i class="lh md">Medium</i>':''}</div><h3>${/^https?:\/\//.test(x.url)?`<a href="${e(x.url)}" target="_blank" rel="noopener">${e(x.text)}</a>`:e(x.text)}</h3>${Object.keys(x.dir||{}).length?`<div class="lc">${Object.keys(N).filter(k=>x.dir[k]).map(k=>`<span class="tag ${/Bull|Up/.test(x.dir[k])?'up':'dn'}">${N[k]} ${e(x.dir[k].toLowerCase())}</span>`).join('')}</div>`:''}<p>${e(x.why)}</p></article>`;
const head=()=>{if(!W){$('lw-s').textContent=bad?'The feed did not answer. Trying again.':'Loading…';return}const late=Date.now()-new Date(W.checked)>12e5;$('lw-b').textContent=late?'Delayed':'Live';$('lw-b').className=late?'lb late':'lb';$('lw-s').textContent=`${W.ok}/${W.of} sources · checked ${ago(W.checked)}`};
const draw=()=>{head();if(!W)return;const I=W.items;document.querySelectorAll('#lw-f button').forEach(b=>{b.setAttribute('aria-pressed',b.dataset.f==f);const k=b.dataset.f;b.querySelector('i').textContent=k=='h'?' '+I.filter(x=>x.level=='High').length:k=='g'?' '+I.filter(x=>x.dir?.gold).length:''});
const L=I.filter(x=>!f||(f=='h'?x.level=='High':x.dir?.gold));const el=$('lw-l'),y=el.scrollTop;el.innerHTML=L.map(row).join('')||'<p style="padding:14px 0">No headline matches this filter in the last 48 hours.</p>';el.scrollTop=y;
const o=$('lw-o');if(o)o.innerHTML=I.filter(x=>x.level!='Low').slice(0,4).map(row).join('')};
const load=()=>fetch(URLW,{cache:'no-cache'}).then(r=>r.ok?r.json():Promise.reject()).then(j=>{if(!Array.isArray(j.items))throw 0;W=j;bad=0;draw()}).catch(()=>{bad=1;head()});
{const a=$('wa'),r=$('lw-r');if(a&&r)r.after(a)}
$('lw-f').onclick=v=>{const b=v.target.closest('button');if(b){f=b.dataset.f;$('lw-l').scrollTop=0;draw()}};
let n=0;setInterval(()=>{if(document.hidden)return;head();if(++n%6==0)load();else if(n%3==0)draw()},1e4);document.addEventListener('visibilitychange',()=>document.hidden||load());
new MutationObserver(()=>{const o=$('lw-o');if(o&&!o.firstChild&&W)draw()}).observe(document.querySelector('main')||document.body,{childList:true,subtree:true});
const fr=()=>{if(location.hash=='#wire')document.querySelectorAll('#v-wire iframe[data-src]').forEach(i=>{if(!i.src)i.src=i.dataset.src})};addEventListener('hashchange',fr);fr();load()})();
