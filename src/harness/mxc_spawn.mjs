// Trusted launcher for a long-lived contained process whose stdio is the caller's (e.g. an MCP server over stdio).
// usage: node src/harness/mxc_spawn.mjs <policy.json> <receipt.json>
import fs from 'node:fs';
import { getPlatformSupport, spawnWithExtendedOptions } from '@microsoft/mxc-sdk/v1';
import metadata from '@microsoft/mxc-sdk/package.json' with { type: 'json' };

if (metadata.version !== '1.1.0' || process.platform !== 'darwin') {
  throw new Error('requires MXC 1.1.0 on macOS; no backend fallback');
}
const support = getPlatformSupport();
if (!support.isSupported || !support.availableMethods.includes('seatbelt')) {
  throw new Error(`Seatbelt unavailable: ${JSON.stringify(support)}`);
}
const request = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const receipt = { sdkVersion: metadata.version, nodeVersion: process.version, startedAt: new Date().toISOString() };
const writeReceipt = () => {
  receipt.endedAt = new Date().toISOString();
  fs.writeFileSync(process.argv[3], JSON.stringify(receipt, null, 2));
};
try {
  const proc = await spawnWithExtendedOptions(request, { stdio: 'inherit' });
  // The MCP client (Codex) stops its server with a signal; stop the contained process and still leave a receipt.
  for (const signal of ['SIGTERM', 'SIGINT', 'SIGHUP']) {
    process.on(signal, () => { receipt.stoppedBy = signal; proc.kill(); });
  }
  receipt.result = await proc.wait();
  receipt.warnings = proc.warnings;
  process.exitCode = typeof receipt.result?.exitCode === 'number' && receipt.result.exitCode >= 0 ? receipt.result.exitCode : 1;
} catch (error) {
  receipt.launchError = { name: error.name, message: error.message };
  process.exitCode = 1;
}
writeReceipt();
