// Offline observer tests; these are not additional browser trials.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(__dirname + '/observe_interaction.js', 'utf8');
function install(fetch) {
  const handlers = {};
  const window = {fetch};
  const context = {window, document:{addEventListener:(name, fn)=>handlers[name]=fn},
    URL, Request, Element:class Element {}, location:{href:'http://127.0.0.1:18762/files/',origin:'http://127.0.0.1:18762'},
    performance, Date};
  vm.runInNewContext(source, context);
  return window;
}
(async () => {
  const reply = new Response('{"succeeded":[],"failed":[]}', {status:200});
  const w = install(async () => reply);
  w.__fileTaskTrace.action_id = 'test-action';
  assert.equal(await w.fetch('/api/resources/bulk', {method:'DELETE',body:'[]'}), reply);
  assert.equal(w.__fileTaskTrace.events[0].action_id_at_start,'test-action');
  assert.equal(w.__fileTaskTrace.events[0].body,'{"succeeded":[],"failed":[]}');
  assert.equal(await reply.text(),'{"succeeded":[],"failed":[]}'); // Observer did not consume app response.
  const excluded=install(async()=>new Response('private auth body'));
  await excluded.fetch('/api/auth/login', {method:'POST',headers:{'X-Password':'synthetic-test'}});
  await excluded.fetch('https://example.invalid/api/resources', {});
  assert.equal(excluded.__fileTaskTrace.events.length,0);
  const failed=install(async()=>{throw new Error('synthetic network failure')});
  await assert.rejects(failed.fetch('/api/resources'), /synthetic network failure/);
  assert.match(failed.__fileTaskTrace.events[0].failure,/synthetic network failure/);
  assert.ok(failed.__fileTaskTrace.events[0].finished);
  const unsupported=install(async()=>new Response('{}'));
  await unsupported.fetch(new Request('http://127.0.0.1:18762/api/resources/bulk',{method:'DELETE',body:'[]'}));
  assert.equal(unsupported.__fileTaskTrace.events[0].body_capture,'unsupported-request-object');
  const truncated=install(async()=>new Response('x'.repeat(40000)));
  await truncated.fetch('/api/resources');
  assert.equal(truncated.__fileTaskTrace.events[0].truncated,true);
  assert.equal(truncated.__fileTaskTrace.events[0].body.length,32768);
  const bounded=install(async()=>new Response('{}'));
  for(let i=0;i<101;i++)await bounded.fetch('/api/resources');
  assert.equal(bounded.__fileTaskTrace.events.length,100);
  assert.equal(bounded.__fileTaskTrace.dropped,1);
  console.log('Observer checks passed: response preservation, auth/origin exclusion, failures, unsupported bodies, truncation, overflow.');
})().catch(error=>{console.error(error);process.exitCode=1});
