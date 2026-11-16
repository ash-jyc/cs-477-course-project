// Scoped resource fetch observer: retain operation body, never authentication headers.
window.__deleteEvents = [];
const original = window.fetch;
window.fetch = async function (...args) {
  const request = args[0];
  const raw = typeof request === 'string' ? request : request.url;
  const url = new URL(raw, location.href);
  const method = args[1]?.method || request.method || 'GET';
  const response = await original.apply(this, args);
  if (url.origin === location.origin && ['/api/resources','/api/resources/bulk'].includes(url.pathname)) {
    window.__deleteEvents.push({method, url:url.pathname+url.search,
      request_body:args[1]?.body ?? null, status:response.status,
      body:await response.clone().text()});
  }
  return response;
};
