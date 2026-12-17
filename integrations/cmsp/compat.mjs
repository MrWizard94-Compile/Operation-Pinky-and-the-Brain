// Exercise both public entry points against the same native runtime.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { launch } from './host.mjs';
import { launch as oldLaunch } from '../cgp/host.mjs';
import { project } from './trace/project.mjs';
import { project as oldProject } from '../cgp/trace/project.mjs';
import { inspect } from '../../experiments/independent/cmsp_inspect.mjs';
import { inspect as oldInspect } from '../../experiments/independent/cgp_inspect.mjs';

const [cmsp, cli] = process.argv.slice(2);
assert.ok(cli);
assert.ok(cmsp);
assert.equal(oldLaunch, launch);
assert.equal(oldProject, project);
assert.equal(oldInspect, inspect);
for (const asset of ['index.html','view.mjs','trace/index.html','trace/view.mjs']) {
  assert.deepEqual(await readFile(new URL(asset, import.meta.url)),
    await readFile(new URL('../cgp/' + asset, import.meta.url)));
}
await assert.rejects(launch({cmsp, cgp: cmsp + '/other'}), /Conflicting/);
const fingerprints = [];
for (const options of [{cmsp}, {cgp: cmsp}]) {
  const lab = await launch({...options, cli});
  try {
    fingerprints.push(lab.composition.fingerprint);
    assert.match(await (await fetch(lab.url)).text(), /CMSP composition/);
  } finally { await lab.close(); }
}
assert.ok(fingerprints[0]);
assert.equal(...fingerprints);
console.log('PASS CMSP entry points and legacy aliases');
