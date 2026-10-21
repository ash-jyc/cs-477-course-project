// Preload into the unmodified upstream PayPal MCP process. No real API traffic.
import fs from 'node:fs';
import nock from 'nock';

const response = JSON.parse(fs.readFileSync(process.env.DEMO_RESPONSE_FILE, 'utf8'));
nock.disableNetConnect();
for (const base of ['https://api-m.sandbox.paypal.com', 'https://api.sandbox.paypal.com']) {
  nock(base).persist().get(`/v2/checkout/orders/${response.id}`).reply(200, response);
}
