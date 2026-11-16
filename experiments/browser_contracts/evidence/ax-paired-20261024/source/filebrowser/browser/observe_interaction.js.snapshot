// Scoped post-login instrumentation. No headers, cookies, or authentication bodies.
(() => {
  if (window.__fileTaskTrace) throw new Error('Interaction observer already installed');
  const trace = window.__fileTaskTrace = {
    schema_version: 1, run_id: 'filebrowser-ui-20261023',
    installed_at: new Date().toISOString(), action_id: null,
    events: [], clicks: [], errors: [], dropped: 0,
    coverage: 'Selected same-origin resource fetches and capture-phase click events in this document only.'
  };
  const stamp = () => ({at: new Date().toISOString(), monotonic_ms: performance.now()});
  const push = (list, value) => { if (list.length < 100) list.push(value); else trace.dropped++; };
  document.addEventListener('click', event => {
    const node = event.target instanceof Element ? event.target.closest('button,a,[role="button"],input') : null;
    push(trace.clicks, {...stamp(), action_id: trace.action_id, trusted: event.isTrusted,
      target: node ? {tag: node.tagName.toLowerCase(), id: node.id,
        role: node.getAttribute('role'), aria_label: node.getAttribute('aria-label'),
        title: node.getAttribute('title'), text: (node.innerText || '').trim().slice(0,160)} : null});
  }, true);
  const original = window.fetch;
  let next = 0;
  window.fetch = async function(input, init) {
    const url = new URL(typeof input === 'string' ? input : input.url, location.href);
    if (url.origin !== location.origin || !['/api/resources','/api/resources/bulk'].includes(url.pathname)) {
      return original.apply(this, arguments);
    }
    const record = {request_id: ++next, action_id_at_start: trace.action_id,
      started: stamp(), method: init?.method || input.method || 'GET',
      url: url.pathname + url.search,
      request_body: typeof init?.body === 'string' ? init.body : null,
      body_capture: init?.body == null || typeof init.body === 'string' ? 'supported' : 'unsupported'};
    if (input instanceof Request && !init?.body && !['GET','HEAD'].includes(record.method)) {
      record.body_capture = 'unsupported-request-object';
    }
    push(trace.events, record);
    let response;
    try { response = await original.apply(this, arguments); }
    catch (error) { record.failure = String(error); record.finished = stamp(); throw error; }
    record.status = response.status;
    try {
      const body = await response.clone().text();
      record.body = body.slice(0, 32768);
      record.truncated = body.length > 32768;
    } catch (error) { push(trace.errors, {request_id: record.request_id, error: String(error)}); }
    record.finished = stamp();
    return response;
  };
  return {installed: true, run_id: trace.run_id, coverage: trace.coverage};
})()
