// Passive page-side boundary observer. Normal UI handlers still dispatch all requests.
(() => {
  if (window.contractObservation) throw new Error('Observer already installed');
  const observation = {requests: [], actions: [], responses: [], user_agent: navigator.userAgent};
  window.contractObservation = observation;
  document.addEventListener('click', event => {
    const target = event.target.closest('button,input');
    if (target) observation.actions.push({type: 'click', text: target.textContent.trim(),
      id: target.id, trusted: event.isTrusted});
  }, true);
  const original = window.fetch.bind(window);
  window.fetch = async (...args) => {
    const [url, options = {}] = args;
    const path = new URL(url, location.href).pathname;
    const method = options.method || 'GET';
    observation.requests.push({method, path, body: options.body ? JSON.parse(options.body) : null});
    const response = await original(...args);
    if (method === 'POST' && path === '/api/convert') {
      const body = await response.clone().json();
      observation.responses.push({status: response.status, body});
      observation.conversion_response = body;
    }
    return response;
  };
  return 'observer installed';
})()
