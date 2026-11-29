import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const code = await readFile(new URL('../assets/workshop/workshop.js', import.meta.url), 'utf8');
const source = `data:text/javascript;base64,${Buffer.from(code).toString('base64')}`;
const {selectedRepo, visibleRepo, validRepo} = await import(source);
const selection = new Set(['software-demo']);
const repo = {name:'Software-Demo',private:false,owner:{login:'crnchwrpsupreem'}};

test('the portfolio only shows explicitly selected public non-template projects', () => {
  assert.equal(selectedRepo('SOFTWARE-DEMO', selection), true);
  assert.equal(visibleRepo(repo, selection), true);
  assert.equal(visibleRepo(repo), false);
  assert.equal(visibleRepo({...repo,name:'unreviewed-project'}, selection), false);
  for (const changes of [{private:true},{private:undefined},{archived:true},{fork:true},{is_template:true},{owner:{login:'other'}}]) {
    assert.equal(visibleRepo({...repo,...changes}, selection),false);
  }
  for (const name of ['../x','https://x','.git',null]) assert.equal(validRepo(name),false);
});

test('a direct URL to an unselected project never fetches its repository or renders its name', async () => {
  const elements = new Map([
    ['#project', {dataset:{repository:''}}],
    ['#project-status', {}],
    ['#project-title', {}],
    ['#project-description', {}],
    ['#project-source', {removeAttribute(key){delete this[key]}}]
  ]);
  const previousFetch = globalThis.fetch;
  globalThis.document = {body:{dataset:{included:'["software-demo"]'}},querySelector:id=>elements.get(id)};
  globalThis.location = {search:'?repo=Unreviewed-Project'};
  let fetches = 0;
  globalThis.fetch = async () => { fetches++; throw new Error('Unexpected network access'); };
  try {
    await import(source + '#direct-route');
    assert.equal(fetches, 0);
    assert.equal(elements.get('#project-title').textContent, 'Project not found.');
    assert.equal(elements.get('#project-source').hidden, true);
  } finally {
    globalThis.fetch = previousFetch;
    delete globalThis.document;
    delete globalThis.location;
  }
});
