import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const code = await readFile(new URL('../assets/workshop/workshop.js', import.meta.url), 'utf8');
const {assetURL, visibleRepo, validRepo} = await import(`data:text/javascript;base64,${Buffer.from(code).toString('base64')}`);
const manifest = {schema:1,repository:'crnchwrpsupreem/Board',snapshot:'a'.repeat(40)};
test('asset URLs are scoped to the public repository and immutable source snapshot', () => {
 assert.equal(assetURL('Board',manifest,'boards/my board/schematic.svg'),`https://raw.githubusercontent.com/crnchwrpsupreem/Board/project-assets/${'a'.repeat(40)}/boards/my%20board/schematic.svg`);
 for(const file of ['../secret','/file','https://evil.test/x','boards/../file','x\\file','x//y',null]) assert.equal(assetURL('Board',manifest,file),null);
 assert.equal(assetURL('Other',manifest,'a.png'),null);
 assert.equal(assetURL('Board',{...manifest,snapshot:'main'},'a.png'),null);
 assert.equal(assetURL('Board',{...manifest,schema:2},'a.png'),null);
});
test('only owned public non-template projects appear', () => {
 const repo={name:'Board',private:false,owner:{login:'crnchwrpsupreem'}};
 assert.equal(visibleRepo(repo),true);
 for(const changes of [{private:true},{private:undefined},{archived:true},{fork:true},{is_template:true},{owner:{login:'other'}},{name:'ServoShield'},{name:'crnchwrpsupreem.github.io'}]) assert.equal(visibleRepo({...repo,...changes}),false);
 for(const name of ['../x','https://x','.git',null]) assert.equal(validRepo(name),false);
});
