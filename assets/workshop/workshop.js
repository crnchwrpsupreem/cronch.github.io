const OWNER = 'crnchwrpsupreem';
const included = new Set();
if (typeof document !== 'undefined') {
  try {
    const selection = JSON.parse(document.body.dataset.included || '[]');
    if (Array.isArray(selection) && selection.every(validRepo)) {
      for (const name of selection) included.add(name.toLowerCase());
    }
  } catch { /* A missing or invalid allowlist does not publish anything. */ }
}

export function validRepo(name) { return typeof name === 'string' && /^[A-Za-z0-9_.-]+$/.test(name) && !name.startsWith('.'); }
export function selectedRepo(name, selection = included) { return validRepo(name) && selection.has(name.toLowerCase()); }
export function visibleRepo(repo, selection = included) {
  return repo.private === false && !repo.archived && !repo.fork && !repo.is_template
    && repo.owner?.login?.toLowerCase() === OWNER && selectedRepo(repo.name, selection);
}
const title = name => name.replaceAll('_', ' ').replaceAll('-', ' ');
const sourceURL = name => `https://github.com/${OWNER}/${encodeURIComponent(name)}`;
async function json(url) {
  const response = await fetch(url, {signal: AbortSignal.timeout(15000)});
  if (!response.ok) throw Object.assign(new Error(`HTTP ${response.status}`), {status: response.status});
  return response.json();
}
function node(tag, text, className) { const e = document.createElement(tag); if (text) e.textContent = text; if (className) e.className = className; return e; }
function link(text, href, className) { const a = node('a', text, className); a.href = href; return a; }

async function home() {
  const grid = document.querySelector('#project-grid'); if (!grid) return;
  for (const card of grid.children) {
    if (!selectedRepo(card.dataset.repository)) card.hidden = true;
  }
  try {
    // Read only the approved projects; never enumerate the account's other repositories.
    const lookups = await Promise.allSettled([...included].map(repo => json(`https://api.github.com/repos/${OWNER}/${encodeURIComponent(repo)}`)));
    if (lookups.some(result => result.status === 'rejected' && result.reason?.status !== 404)) return;
    const repos = lookups.filter(result => result.status === 'fulfilled').map(result => result.value).filter(repo => visibleRepo(repo)).sort((a,b) => (b.created_at || '').localeCompare(a.created_at || ''));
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
      return card;
    });
    grid.replaceChildren(...cards);
  } catch { /* Keep the selected catalog generated at deployment when GitHub is unavailable. */ }
}

async function project() {
  const article = document.querySelector('#project'); if (!article) return;
  const repo = article.dataset.repository || new URLSearchParams(location.search).get('repo');
  const status = document.querySelector('#project-status');
  const name = document.querySelector('#project-title'), desc = document.querySelector('#project-description'), source = document.querySelector('#project-source');
  function notFound() {
    name.textContent = 'Project not found.'; document.title = 'Project not found · Cronch';
    desc.textContent = ''; desc.hidden = true; source.hidden = true; source.removeAttribute('href');
  }
  if (!selectedRepo(repo)) { notFound(); return; }
  try {
    const metadata = await json(`https://api.github.com/repos/${OWNER}/${encodeURIComponent(repo)}`);
    if (!visibleRepo(metadata)) { notFound(); return; }
    name.textContent = title(metadata.name); document.title = `${title(metadata.name)} · Cronch`;
    desc.textContent = metadata.description || ''; desc.hidden = !metadata.description;
    source.href = sourceURL(metadata.name); source.hidden = false;
  } catch (error) {
    if (error.status === 404) notFound();
    else if (!article.dataset.repository) status.textContent = 'Could not load this project. Try again shortly.';
  }
}
if (typeof document !== 'undefined') { home(); project(); }
