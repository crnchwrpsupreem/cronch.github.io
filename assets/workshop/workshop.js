const OWNER = 'crnchwrpsupreem';
const HARDWARE = new Set(['DCDC_Converter_EMC_DemoBoard', 'PCBCourse1', 'Octopi_Relay_shield', 'esp32_DevBoard', '8_Bit_CPU', '6502_Computer_V1.X']);
const EXCLUDED = new Set(['servoshield', `${OWNER}.github.io`]);
if (typeof document !== 'undefined') {
  try { for (const name of JSON.parse(document.body.dataset.excluded || '[]')) EXCLUDED.add(name.toLowerCase()); } catch { /* Use built-in exclusions if metadata is unavailable. */ }
}
export function validRepo(name) { return typeof name === 'string' && /^[A-Za-z0-9_.-]+$/.test(name) && !name.startsWith('.'); }
export function visibleRepo(repo) { return repo.private === false && !repo.archived && !repo.fork && !repo.is_template && repo.owner?.login?.toLowerCase() === OWNER && validRepo(repo.name) && !EXCLUDED.has(repo.name.toLowerCase()); }
export function assetURL(repo, manifest, file) {
  if (!validRepo(repo) || manifest.schema !== 1 || manifest.repository !== `${OWNER}/${repo}` || !/^[a-f0-9]{40}$/.test(manifest.snapshot) || typeof file !== 'string') return null;
  if (file.startsWith('/') || file.includes('\\') || file.split('/').some(p => !p || p === '.' || p === '..')) return null;
  return `https://raw.githubusercontent.com/${OWNER}/${repo}/project-assets/${manifest.snapshot}/${file.split('/').map(encodeURIComponent).join('/')}`;
}
const title = name => name.replaceAll('_', ' ').replaceAll('-', ' ');
const sourceURL = name => `https://github.com/${OWNER}/${encodeURIComponent(name)}`;
async function json(url) { const response = await fetch(url, {signal: AbortSignal.timeout(15000)}); if (!response.ok) throw new Error(`HTTP ${response.status}`); return response.json(); }
const manifests = new Map();
function manifestFor(repo) {
  if (!manifests.has(repo)) manifests.set(repo, json(`https://raw.githubusercontent.com/${OWNER}/${encodeURIComponent(repo)}/project-assets/project.json?render=models-v2`).then(m => {
    if (!assetURL(repo, m, 'project.json') || !Array.isArray(m.boards)) throw new Error('Invalid project assets');
    return m;
  }));
  return manifests.get(repo);
}
function node(tag, text, className) { const e = document.createElement(tag); if (text) e.textContent = text; if (className) e.className = className; return e; }
function link(text, href, className) { const a = node('a', text, className); a.href = href; return a; }
function image(src, alt) { const img = node('img'); img.src = src; img.alt = alt; img.loading = 'lazy'; return img; }
function downloadable(a, filename) {
  a.setAttribute('download', filename);
  a.addEventListener('click', async event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault(); if (a.dataset.busy) return; a.dataset.busy = 'true'; a.setAttribute('aria-busy', 'true');
    const original = a.textContent; a.textContent = 'Downloading…';
    try { const response = await fetch(a.href, {signal: AbortSignal.timeout(120000)}); if (!response.ok) throw new Error('Download unavailable'); const blob = URL.createObjectURL(await response.blob()); const save = link('', blob); save.download = filename; document.body.append(save); save.click(); save.remove(); setTimeout(() => URL.revokeObjectURL(blob), 60000); } catch { location.href = a.href; }
    finally { delete a.dataset.busy; a.removeAttribute('aria-busy'); a.textContent = original; }
  }); return a;
}
function press(text, callback, selected = false) { const b = node('button', text); b.type = 'button'; b.setAttribute('aria-pressed', String(selected)); b.addEventListener('click', callback); return b; }
async function decorateCard(card) {
  const repo = card.dataset.repository;
  card.dataset.kind = HARDWARE.has(repo) ? 'hardware' : 'software';
  try {
    const m = await manifestFor(repo); card.dataset.kind = 'hardware';
    const board = m.boards[0]; if (!board) return;
    const url = assetURL(repo, m, board.images?.board || board.images?.top); if (!url) return;
    if (card.querySelector('.card-art img')) return;
    const img = image(url, `${title(repo)} board`);
    img.addEventListener('load', () => card.querySelector('.card-monogram')?.remove(), {once:true});
    img.addEventListener('error', () => img.remove(), {once:true});
    card.querySelector('.card-art').append(img);
  } catch { /* A repository without exports still has a useful source page. */ }
}
async function home() {
  const grid = document.querySelector('#project-grid'); if (!grid) return;
  let filter = 'all';
  const applyFilter = () => { let count = 0; for (const card of grid.children) { card.hidden = filter !== 'all' && card.dataset.kind !== filter; if (!card.hidden) count++; } document.querySelector('#filter-empty').hidden = count > 0; };
  for (const b of document.querySelectorAll('[data-filter]')) b.addEventListener('click', () => { filter = b.dataset.filter; document.querySelectorAll('[data-filter]').forEach(e => e.setAttribute('aria-pressed', String(e === b))); applyFilter(); });
  const decorate = () => Promise.all([...grid.children].map(async c => { await decorateCard(c); applyFilter(); }));
  decorate();
  try {
    let repos = []; for (let page = 1; page <= 20; page++) { const batch = await json(`https://api.github.com/users/${OWNER}/repos?type=owner&per_page=100&page=${page}`); if (!Array.isArray(batch)) throw new Error('Invalid repository list'); repos.push(...batch); if (batch.length < 100) break; }
    repos = repos.filter(visibleRepo).sort((a,b) => (b.created_at || '').localeCompare(a.created_at || ''));
    const existing = new Map([...grid.children].map(c => [c.dataset.repository, c]));
    const cards = repos.map(repo => {
      let card = existing.get(repo.name);
      if (!card) { card = link('', `/project/?repo=${encodeURIComponent(repo.name)}`, 'project-card'); card.dataset.repository = repo.name; const art = node('div', '', 'card-art'); art.append(node('span', repo.name.slice(0,2).toUpperCase(), 'card-monogram')); const copy = node('div', '', 'card-copy'); copy.append(node('h3'), node('p')); card.append(art, copy); }
      let date = card.querySelector('.project-date');
      if (!date) { date = node('time', '', 'project-date'); card.querySelector('.card-copy').prepend(date); }
      const created = new Date(repo.created_at);
      date.hidden = Number.isNaN(created.getTime());
      if (!date.hidden) { date.dateTime = repo.created_at; date.textContent = new Intl.DateTimeFormat('en', {month:'short', year:'numeric', timeZone:'UTC'}).format(created); }
      const h = card.querySelector('h3'); h.replaceChildren(document.createTextNode(title(repo.name)), node('span','↗'));
      let p = card.querySelector('.card-copy p'); if (!p) { p = node('p'); card.querySelector('.card-copy').append(p); } p.textContent = repo.description || ''; p.hidden = !repo.description;
      card.dataset.kind = HARDWARE.has(repo.name) ? 'hardware' : 'software'; return card;
    });
    grid.replaceChildren(...cards); await decorate(); applyFilter();
  } catch { /* Keep the public catalog generated at deployment when GitHub is unavailable. */ }
}
let modelLibrary;
function loadModelViewer() { return modelLibrary ||= import('./model-viewer-4.3.1.min.js'); }
async function project() {
  const article = document.querySelector('#project'); if (!article) return;
  const repo = article.dataset.repository || new URLSearchParams(location.search).get('repo');
  const status = document.querySelector('#asset-status');
  if (!validRepo(repo) || EXCLUDED.has(repo.toLowerCase())) { status.textContent = 'Project not found.'; return; }
  const name = document.querySelector('#project-title'); const desc = document.querySelector('#project-description'); const source = document.querySelector('#project-source');
  name.textContent = title(repo); document.title = `${title(repo)} · Cronch`; source.href = sourceURL(repo);
  // Generic routes must verify that the requested repository is public and belongs here.
  try {
    const metadata = await json(`https://api.github.com/repos/${OWNER}/${encodeURIComponent(repo)}`);
    if (!visibleRepo(metadata)) { status.textContent = 'Project not found.'; source.hidden = true; return; }
    desc.textContent = metadata.description || ''; desc.hidden = !metadata.description;
  } catch { if (!article.dataset.repository) { status.textContent = 'Could not load this project. You can open it on GitHub or try again shortly.'; return; } }
  let manifest;
  try { manifest = await manifestFor(repo); } catch { status.textContent = ''; return; }
  if (!manifest.boards.length) return;
  document.querySelector('#hardware').hidden = false;
  const selector = document.querySelector('#board-select');
  manifest.boards.forEach((board, index) => { const option = node('option', board.name); option.value = index; selector.append(option); });
  document.querySelector('#board-label').hidden = manifest.boards.length < 2;
  const url = file => assetURL(repo, manifest, file);
  let view = '3D'; let renderId = 0;
  function boardChanged() {
    const board = manifest.boards[Number(selector.value)]; const downloads = document.querySelector('#downloads'); downloads.replaceChildren();
    for (const d of board.downloads || []) { const href = url(d.file); if (!href) continue; const a = link(`${d.label} ↓`, href); downloadable(a, d.file.split('/').pop()); downloads.append(a); }
    if (board.model && url(board.model)) { const a = link('3D model ↓', url(board.model)); downloadable(a, 'board.glb'); downloads.append(a); }
    const views = [...(board.model ? ['3D'] : []), ...(Object.keys(board.images || {}).length ? ['Board'] : []), ...(board.schematics?.length ? ['Schematic'] : [])];
    if (!views.includes(view)) view = views[0];
    const tabs = document.querySelector('#view-tabs');
    function render(retry = false) {
      const generation = ++renderId;
      tabs.replaceChildren(...views.map(v => press(v, () => { view = v; render(); }, v === view)));
      const content = document.querySelector('#view-content'); const controls = document.querySelector('#view-controls'); content.replaceChildren(); controls.replaceChildren(); content.classList.toggle('schematic', view === 'Schematic');
      function showImage(file, alt) { const href = url(file); content.replaceChildren(); if (!href) return; const a = link('', href); a.target = '_blank'; a.rel = 'noopener'; a.setAttribute('aria-label', `Open full-size ${alt}`); const img = image(href, alt); img.addEventListener('error', () => { content.replaceChildren(node('p','This view could not load. Try refreshing the page.','viewer-message')); }); a.append(img); content.append(a); const old = controls.querySelector('.expand'); old?.remove(); const full = link('Open full size ↗', href, 'expand'); full.target = '_blank'; full.rel = 'noopener'; controls.append(full); }
      if (view === '3D') {
        const poster = url(board.images?.board || board.images?.top); const fallback = poster ? image(poster, `${board.name} 3D view`) : node('p','Loading 3D…','viewer-message'); content.append(fallback);
        loadModelViewer().then(() => {
          if (generation !== renderId) return;
          const model = node('model-viewer'); model.setAttribute('src',url(board.model) + (retry ? `?retry=${Date.now()}` : '')); if (poster) model.setAttribute('poster',poster); model.setAttribute('alt',`${board.name}, rotatable 3D board with available component models`); model.setAttribute('camera-controls',''); model.setAttribute('touch-action','pan-y'); model.setAttribute('shadow-intensity','0.6'); model.setAttribute('exposure','1'); model.setAttribute('camera-orbit','35deg 50deg auto');
          model.addEventListener('error', () => { if (generation === renderId) { content.replaceChildren(fallback); controls.replaceChildren(node('span','The 3D model could not load.','muted'), press('Retry 3D', () => render(true))); } }); content.replaceChildren(model);
          controls.append(press('Reset view', () => { model.cameraOrbit = '35deg 50deg auto'; model.jumpCameraToGoal(); }));
        }).catch(() => { if (generation === renderId) controls.append(node('span','3D could not load.','muted')); });
      } else if (view === 'Board') {
        let side = board.images.top ? 'top' : Object.keys(board.images)[0];
        function sides() { controls.replaceChildren(...['top','bottom'].filter(s => board.images[s]).map(s => press(s === 'top' ? 'Front' : 'Back', () => { side = s; sides(); }, side === s))); showImage(board.images[side],`${board.name} ${side}`); } sides();
      } else if (view === 'Schematic') {
        const sheets = board.schematics; if (sheets.length > 1) { const s = node('select'); s.setAttribute('aria-label','Schematic sheet'); sheets.forEach((sheet,i) => { const option = node('option',sheet.name); option.value=i; s.append(option); }); s.addEventListener('change', () => showImage(sheets[Number(s.value)].file,sheets[Number(s.value)].name)); controls.append(s); } showImage(sheets[0].file,`${board.name} schematic`);
      }
    }
    render();
  }
  selector.addEventListener('change', boardChanged); boardChanged();
}
if (typeof document !== 'undefined') { home(); project(); }
