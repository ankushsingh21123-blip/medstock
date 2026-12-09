PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MedStock</title><style>
body{font-family:system-ui,sans-serif;max-width:760px;margin:22px auto;padding:0 14px;background:#f5f8fb;color:#16232e}
h1{margin:0 0 2px;font-size:22px}small{color:#5d7080}.card{background:#fff;border-radius:12px;padding:14px;margin:12px 0;box-shadow:0 1px 4px #0001}
input{padding:7px;border:1px solid #cfdae2;border-radius:7px;box-sizing:border-box;margin:3px 0;font:inherit}
.row{display:flex;gap:6px;flex-wrap:wrap}.row>*{flex:1;min-width:90px}
button{padding:8px 12px;border:0;border-radius:7px;background:#1f6fb2;color:#fff;cursor:pointer}
button.alt{background:#dbe4ec;color:#16232e}table{width:100%;border-collapse:collapse;font-size:14px}
td,th{padding:5px 6px;border-bottom:1px solid #eef2f6;text-align:left}th{color:#5d7080;font-weight:500}
.low{color:#b3261e;font-weight:600}#msg{color:#b3261e;min-height:1.2em}
</style></head><body>
<h1>MedStock</h1><small>Medicine inventory with expiry and low-stock alerts. Django API, synthetic demo, AI-assisted project.</small>
<div class="card"><b>Add medicine</b>
<div class="row"><input id="name" placeholder="Name"><input id="batch" placeholder="Batch"><input id="qty" type="number" min="0" placeholder="Quantity"><input id="lvl" type="number" min="0" placeholder="Reorder level"><input id="exp" placeholder="Expiry YYYY-MM-DD"></div>
<button id="add">Add</button></div>
<div id="msg"></div>
<div class="card"><b>Stock</b><div id="list"></div></div>
<script>
const msg=t=>document.getElementById('msg').textContent=t||'';
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(u,m,b){const r=await fetch(u,{method:m||'GET',headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined});
const j=await r.json();if(!r.ok)throw new Error(j.error);return j}
async function load(){const d=await api('/api/medicines');
document.getElementById('list').innerHTML='<table><tr><th>Name</th><th>Qty</th><th>Reorder</th><th>Expiry</th><th></th></tr>'+
d.medicines.map(m=>'<tr class="'+(m.low_stock?'low':'')+'"><td>'+esc(m.name)+'</td><td>'+m.quantity+'</td><td>'+m.reorder_level+'</td><td>'+(m.expiry||'-')+'</td>'+
'<td><button class="alt" data-d="'+esc(m.name)+'">-1</button></td></tr>').join('')+'</table>'+
(d.low_stock.length?'<p class="low">Low stock: '+d.low_stock.map(esc).join(', ')+'</p>':'')+
(d.expired.length?'<p class="low">Expired: '+d.expired.map(esc).join(', ')+'</p>':'')}
document.getElementById('add').onclick=async()=>{try{msg();await api('/api/medicines','POST',{name:name.value,batch:batch.value,quantity:+qty.value||0,reorder_level:+lvl.value||0,expiry:exp.value||null});name.value=batch.value=qty.value=lvl.value=exp.value='';load()}catch(e){msg(e.message)}};
document.getElementById('list').onclick=async e=>{const n=e.target.dataset.d;if(!n)return;try{msg();await api('/api/medicines/'+encodeURIComponent(n)+'/dispense','POST',{units:1});load()}catch(x){msg(x.message)}};
load();
</script></body></html>"""
