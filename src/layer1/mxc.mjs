// Trusted launcher: the workload never supplies or edits this request.
import fs from 'node:fs';
import { getPlatformSupport, getAvailableBackends, run } from '@microsoft/mxc-sdk/v1';
import metadata from '@microsoft/mxc-sdk/package.json' with { type: 'json' };

if (metadata.version !== '1.1.0' || process.platform !== 'darwin') {
  throw new Error('This pilot requires MXC 1.1.0 on macOS; no backend fallback');
}
const request = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const support = getPlatformSupport();
if (!support.isSupported || !support.availableMethods.includes('seatbelt')) {
  throw new Error(`Seatbelt unavailable: ${JSON.stringify(support)}`);
}
const receipt = { sdkVersion: metadata.version, nodeVersion: process.version,
  support, backends: getAvailableBackends(), request };
try {
  receipt.result = await run(request);
} catch (error) {
  receipt.launchError = { name: error.name, message: error.message };
  process.exitCode = 1;
}
process.stdout.write(JSON.stringify(receipt));
