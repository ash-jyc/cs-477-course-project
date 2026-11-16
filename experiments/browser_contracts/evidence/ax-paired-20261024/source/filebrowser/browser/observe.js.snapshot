// Install after login and before the file-opening UI actions. Do not capture headers.
// This only observes fetch responses for /api/resources; it is not backend coverage.
window.__researchResourceEvents = [];
const originalFetch = window.fetch;
window.fetch = async function (...args) {
  const response = await originalFetch.apply(this, args);
  const url = new URL(typeof args[0] === 'string' ? args[0] : args[0].url, location.href);
  if (url.origin === location.origin && url.pathname === '/api/resources') {
    const event = {url: url.pathname + url.search, method: args[1]?.method || 'GET', status: response.status};
    window.__researchResourceEvents.push(event);
    event.body = await response.clone().json().catch(() => null);
  }
  return response;
};
