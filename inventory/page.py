PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MedStock</title><style>
body{font-family:system-ui,sans-serif;max-width:760px;margin:22px auto;padding:0 14px;background:#f5f8fb;color:#16232e}
h1{margin:0 0 2px;font-size:22px}h2{font-size:17px;margin:0}small{color:#506475}
.card{background:#fff;border-radius:12px;padding:14px;margin:12px 0;box-shadow:0 1px 4px #0001;overflow-wrap:anywhere}
input{padding:7px;border:1px solid #9aacb8;border-radius:7px;box-sizing:border-box;margin:3px 0;width:100%;font:inherit}
.row{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(min(135px,100%),1fr));margin:12px 0}
button,input{min-height:44px;font:inherit}
button{padding:8px 12px;border:0;border-radius:7px;background:#1f6fb2;color:#fff;cursor:pointer}
button.alt{background:#dbe4ec;color:#16232e}button:disabled{opacity:.55;cursor:default}
.low{color:#b3261e;font-weight:600}#msg{min-height:1.2em;overflow-wrap:anywhere}
header,article,.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
header,article{justify-content:space-between}article{padding:12px 0;border-top:1px solid #dee6ed;margin-top:10px}
article>div:first-child{min-width:0;flex:1 1 210px}article small{display:block}
</style></head><body>
<h1>MedStock</h1><small>Inventory demo with temporary storage. Use fictional entries only.</small>
<form class="card" id="entry" aria-labelledby="form-title">
<h2 id="form-title">Add medicine</h2>
<div class="row">
<label>Name<input id="name" required maxlength="80"></label>
<label>Batch<input id="batch" maxlength="40"></label>
<label>Quantity<input id="qty" type="number" min="0" max="9007199254740991" placeholder="0"></label>
<label>Reorder level<input id="lvl" type="number" min="0" max="9007199254740991" placeholder="10"></label>
<label>Expiry<input id="exp" type="date"></label>
</div><button id="add">Add</button></form>
<div id="msg" role="status"></div>
<section class="card"><header><h2>Stock</h2><button id="refresh" class="alt">Refresh</button></header>
<div id="list"></div></section>
<section class="card" id="history" hidden aria-live="polite"></section>
<script>
const byId = id => document.getElementById(id);
const form = byId('entry'), list = byId('list'), recent = byId('history');
const message = text => { byId('msg').textContent = text; };
const itemURL = name => '/api/medicines/' + encodeURIComponent(name);
let busy = false;
function element(tag, text, style = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = style;
  return node;
}
async function api(url, body) {
  const response = await fetch(url, body ? {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
  } : {cache:'no-store'});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed.');
  return data;
}
async function run(action) {
  if (busy) return;
  busy = true;
  const controls = document.querySelectorAll('button:enabled');
  controls.forEach(button => button.disabled = true);
  message('Working…');
  try { await action(); }
  catch (error) {
    message(error instanceof TypeError || error instanceof SyntaxError
      ? 'Could not confirm the request. Refresh stock before retrying.' : error.message);
  } finally {
    controls.forEach(button => button.disabled = false);
    busy = false;
  }
}
async function load() {
  const data = await api('/api/medicines');
  const expired = new Set(data.expired);
  recent.hidden = true;
  list.replaceChildren();
  if (!data.medicines.length) list.append(element('p', 'Stock is empty. Add an item above.'));
  for (const row of data.medicines) {
    const article = element('article', '');
    const details = element('div', '');
    details.append(element('strong', row.name));
    const status = row.quantity + ' in stock · Reorder at ' + row.reorder_level;
    details.append(element('div', status + (row.low_stock ? ' · Low stock' : ''), row.low_stock ? 'low' : ''));
    if (row.batch) details.append(element('small', 'Batch ' + row.batch));
    if (row.expiry) details.append(element('small', (expired.has(row.name) ? 'Expired ' : 'Expires ') + row.expiry,
                                           expired.has(row.name) ? 'low' : ''));
    const actions = element('div', '', 'actions');
    const take = element('button', 'Dispense 1');
    take.dataset.d = row.name;
    take.disabled = row.quantity === 0;
    take.setAttribute('aria-label', 'Dispense 1 from ' + row.name);
    const show = element('button', 'History', 'alt');
    show.dataset.history = row.name;
    show.setAttribute('aria-label', 'History for ' + row.name);
    actions.append(take, show);
    article.append(details, actions);
    list.append(article);
  }
}
async function reload(success = '') {
  try {
    await load();
    message(success);
  } catch {
    list.replaceChildren();
    recent.hidden = true;
    message((success ? success + ' ' : '') + 'Stock list unavailable. Use Refresh to check it.');
  }
}
function draft() {
  return {name:byId('name').value.trim(), batch:byId('batch').value,
          quantity:Number(byId('qty').value), reorder_level:Number(byId('lvl').value || 10),
          expiry:byId('exp').value || null};
}
form.onsubmit = event => {
  event.preventDefault();
  run(async () => {
    const submitted = draft();
    await api('/api/medicines', submitted);
    if (JSON.stringify(draft()) === JSON.stringify(submitted)) form.reset();
    await reload('Added ' + submitted.name + '.');
  });
};
list.onclick = event => {
  const {d, history} = event.target.dataset;
  if (d) run(async () => {
    const result = await api(itemURL(d) + '/dispense', {units:1});
    await reload('Dispensed 1 from ' + d + '. ' + result.medicine.quantity + ' left.');
  });
  if (history) run(async () => {
    recent.hidden = true;
    const data = await api(itemURL(history) + '/history');
    recent.replaceChildren(element('h2', 'Latest dispenses for ' + history));
    if (!data.dispenses.length) recent.append(element('p', 'No dispenses recorded.'));
    for (const row of data.dispenses) {
      recent.append(element('p', new Date(row.at).toLocaleString() + ' · ' + row.units +
                            ' dispensed' + (row.note ? ' · ' + row.note : '')));
    }
    recent.hidden = false;
    message('Showing the latest ' + data.dispenses.length + ' dispenses for ' + history + '.');
  });
};
byId('refresh').onclick = () => run(() => reload());
run(() => reload());
</script></body></html>"""
