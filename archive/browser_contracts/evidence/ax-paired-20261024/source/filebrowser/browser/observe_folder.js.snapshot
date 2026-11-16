// Resource-response telemetry only. Never collect cookies or authorization headers.
// Install once after login; UI actions still invoke all application operations.
window.__folderEvents = [];
const record = (method, raw, status, body) => {
  const url = new URL(raw, location.href);
  if (url.origin === location.origin && url.pathname === '/api/resources') {
    window.__folderEvents.push({method, url: url.pathname + url.search, status, body});
  }
};
const originalFetch = window.fetch;
window.fetch = async function (...args) {
  const response = await originalFetch.apply(this, args);
  const request = args[0];
  const raw = typeof request === 'string' ? request : request.url;
  const url = new URL(raw, location.href);
  if (url.origin === location.origin && url.pathname === '/api/resources') {
    record(args[1]?.method || request.method || 'GET', raw, response.status, await response.clone().text());
  }
  return response;
};
const open = XMLHttpRequest.prototype.open;
XMLHttpRequest.prototype.open = function (method, url, ...rest) {
  this.addEventListener('loadend', () => record(method, url, this.status, this.responseText), {once:true});
  return open.call(this, method, url, ...rest);
};
