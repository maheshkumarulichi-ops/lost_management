 const icons={Bottle:'🧴','ID card':'🪪',Wallet:'👛',Book:'📘',Keys:'🔑',Phone:'📱',Other:'🎒'};
let items=[],claims=[],matches=[],user=null,view='Home',q='',filter='All',note='';
const $=s=>document.querySelector(s);
const esc=s=>String(s||'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
function card(i){
 const status=i.claim?'Claim '+i.claim.toLowerCase():i.type;
 return `<div class="card"><div class="pic">${i.img?`<img src="/uploads/${i.img}" alt="">`:icons[i.cat]||icons.Other}</div><span class="tag">${esc(status)}</span><h3>${esc(i.name)}</h3><small>${esc([i.colour,i.brand,i.place].filter(Boolean).join(', '))}</small><small>${esc(i.descr)}</small>${i.type==='Found'&&!i.mine&&!i.claim&&user==='student'?`<button class="p" data-claim="${i.id}">Claim this item</button>`:''}</div>`;
}
const grid=(a,empty)=>a.length?`<div class="grid">${a.map(card).join('')}</div>`:`<p><small>${empty}</small></p>`;
function field(n,l,req=true){return `<label>${l}<input name="${n}" maxlength="80" ${req?'required':''}></label>`}
function page(){
 if(view==='Home'){
  const m=matches.map(x=>({l:{name:x.lost},f:items.find(i=>i.id===x.found),h:x.hits}));
  return `<div class="hero"><h1>Lost something?<br>Find it smarter.</h1><p>Report it once. Search the whole campus.</p><div class="row"><button data-go="Report lost">Report lost item</button><button data-go="Report found">Report found item</button></div></div><h2>Possible matches</h2>${m.map(x=>`<div class="card"><h3>Your “${esc(x.l.name)}” may match a found item</h3><div class="row">${['Category','Colour','Description','Brand','Location'].map(k=>`<span class="${x.h.includes(k)?'tag':''}">${x.h.includes(k)?'✓':'–'} ${k}</span>`).join('')}</div><small>A suggestion only. Ownership still has to be verified.</small>${card(x.f)}</div>`).join('')||'<p><small>No matches yet. Report a lost item to start.</small></p>'}`;
 }
 if(view.startsWith('Report')){
  return `<h2>${view} item</h2><form id="report"><label>Category<select name="cat">${Object.keys(icons).map(k=>`<option>${k}</option>`).join('')}</select></label>${field('name','Item name')}${field('colour','Colour')}${field('brand','Brand (optional)',false)}${field('place','Location')}<label>Description<textarea name="descr" maxlength="200" required></textarea></label><label>Photo (optional)<input type="file" name="photo" accept="image/*"></label><button class="p">Submit report</button></form>`;
 }
 if(view==='Browse'){
  return `<h2>Browse items</h2><div class="row"><input id="q" type="search" placeholder="Search item, colour or place" value="${esc(q)}" aria-label="Search">${['All','Lost','Found'].map(f=>`<button data-filter="${f}" class="${f===filter?'p':''}">${f}</button>`).join('')}</div><br><div id="results">${results()}</div>`;
 }
 if(view==='My reports')return `<h2>My reports</h2>${grid(items.filter(i=>i.mine),'No reports yet.')}<h2>My claims</h2>${grid(items.filter(i=>claims.some(c=>c.item===i.id)),'No claims yet.')}`;
 return `<h2>Claim requests</h2>${claims.map(c=>{const i=items.find(i=>i.id===c.item);return `<div class="card"><h3>${esc(i.name)}</h3><small>Claimant’s proof: ${esc(c.proof)}</small><span class="tag">${c.status}</span>${c.status==='Pending'?`<div class="row"><button class="p" data-set="Approved" data-n="${c.id}">Approve claim</button><button data-set="Rejected" data-n="${c.id}">Reject claim</button></div>`:c.status==='Approved'?`<button class="p" data-set="Returned" data-n="${c.id}">Mark as returned</button>`:''}</div>`}).join('')||'<p><small>No claims yet. Sign in as a student and claim a found item.</small></p>'}<h2>All reports</h2><div class="grid">${items.map(i=>`<div>${card(i)}<button data-del="${i.id}">Remove report</button></div>`).join('')}</div>`;
}
function results(){return grid(items.filter(i=>(filter==='All'||i.type===filter)&&[i.name,i.cat,i.colour,i.brand,i.place,i.descr].join(' ').toLowerCase().includes(q.toLowerCase())),'Nothing found. Try another word.')}
function render(){
 if(!user){$('#app').innerHTML=`<div class="hero"><h1>Smart Campus<br>Lost &amp; Found</h1><p>Lost something? Find it smarter.</p></div><form id="auth">${note?`<p class="tag" role="alert">${esc(note)}</p>`:''}${field('roll','Roll number')}<label>Password<input name="password" type="password" required></label><div class="row"><button class="p" value="login">Log in</button><button value="register">Register</button></div></form>`;note='';return}
 const tabs=user==='admin'?['Admin']:['Home','Report lost','Report found','Browse','My reports'];
 $('#app').innerHTML=`<nav>${tabs.map(t=>`<button data-go="${t}" aria-current="${t===view}">${t}</button>`).join('')}<button data-out>Log out</button></nav>${note?`<p class="tag" role="status">${esc(note)}</p>`:''}<div id="claimbox"></div>${page()}`;
 note='';
}
async function api(url,body,method){
 const opt={method:method||(body?'POST':'GET')};
 if(body instanceof FormData)opt.body=body;
 else if(body){opt.body=JSON.stringify(body);opt.headers={'Content-Type':'application/json'}}
 const r=await fetch(url,opt),d=await r.json().catch(()=>({error:'Request failed. Photos must be under 3 MB.'}));
 if(!r.ok){if(r.status===401)user=null;note=d.error;throw new Error(d.error)}
 return d;
}
async function load(){const d=await api('/api/data');({items,claims,matches}=d);if(user!==d.role)view=d.role==='admin'?'Admin':'Home';user=d.role}
document.addEventListener('click',async e=>{
 const b=e.target.closest('button');if(!b)return;const d=b.dataset;
 try{
  if(d.go){view=d.go;await load()}
  else if('out' in d){await api('/api/logout',{});user=null}
  else if(d.filter)filter=d.filter;
  else if(d.set){await api('/api/claims/'+d.n,{status:d.set});await load()}
  else if(d.del){if(b.textContent!=='Confirm removal'){b.textContent='Confirm removal';return}await api('/api/items/'+d.del,null,'DELETE');await load()}
  else if(d.claim){$('#claimbox').innerHTML=`<form id="claim" class="card" data-id="${d.claim}">${field('proof','Describe a detail only the owner would know')}<button class="p">Send claim request</button></form>`;$('#claim input').focus();$('#claimbox').scrollIntoView();return}
  else return;
 }catch(err){note=note||err.message}
 render();
});
document.addEventListener('input',e=>{if(e.target.id==='q'){q=e.target.value;$('#results').innerHTML=results()}});
document.addEventListener('submit',async e=>{
 e.preventDefault();const f=e.target,fd=new FormData(f);
 try{
  if(f.id==='auth'){await api('/api/'+e.submitter.value,Object.fromEntries(fd));await load()}
  else if(f.id==='claim'){await api('/api/claims',{item:+f.dataset.id,proof:fd.get('proof')});await load();note='Claim sent. An admin will check it.'}
  else{const type=view==='Report lost'?'Lost':'Found';fd.set('type',type);await api('/api/items',fd);view=type==='Lost'?'Home':'My reports';await load();note='Report submitted.'}
 }catch(err){note=note||err.message}
 render();
});
load().catch(()=>{note=''}).then(render);
