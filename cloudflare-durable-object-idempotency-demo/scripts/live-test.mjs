import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';

const base = process.env.TEST_BASE_URL?.replace(/\/$/, '');
const token = process.env.TEST_TOKEN;
assert.ok(base && /^https:\/\//.test(base), 'Set TEST_BASE_URL to the deployed HTTPS workers.dev URL.');
assert.ok(token && token.length >= 32, 'Set TEST_TOKEN to the 32+ character secret used by the Worker.');

const headers = { authorization: `Bearer ${token}`, 'content-type': 'application/json' };
async function call(path, body) {
  const response = await fetch(`${base}${path}`, { method: 'POST', headers, body: JSON.stringify(body) });
  let data;
  try { data = await response.json(); } catch { throw new Error(`${path} returned non-JSON HTTP ${response.status}`); }
  return { status: response.status, data };
}

const health = await fetch(`${base}/health`);
assert.equal(health.status, 200, 'Health endpoint must return HTTP 200.');
assert.equal((await health.json()).status, 'ok');

const concurrentKey = `parallel-${randomUUID()}`;
const concurrent = await Promise.all(Array.from({ length: 100 }, () => call('/__test/reserve', { key: concurrentKey })));
const winners = concurrent.filter(x => x.status === 200);
const duplicates = concurrent.filter(x => x.status === 409);
assert.equal(winners.length, 1, `Expected 1 reservation winner, got ${winners.length}.`);
assert.equal(duplicates.length, 99, `Expected 99 duplicate conflicts, got ${duplicates.length}.`);
assert.equal(typeof winners[0].data.token, 'string');
console.log('PASS: 100 concurrent same-key reservations => 1 accepted, 99 duplicate conflicts.');

const completed = await call('/__test/complete', { key: concurrentKey, token: winners[0].data.token });
assert.equal(completed.status, 200);
assert.equal(completed.data.state, 'sent');
const afterComplete = await call('/__test/reserve', { key: concurrentKey });
assert.equal(afterComplete.status, 409);
console.log('PASS: completed reservation remains duplicate-protected.');

const releaseKey = `release-${randomUUID()}`;
const first = await call('/__test/reserve', { key: releaseKey });
assert.equal(first.status, 200);
const released = await call('/__test/release', { key: releaseKey, token: first.data.token });
assert.equal(released.status, 200);
assert.equal(released.data.state, 'released');
const second = await call('/__test/reserve', { key: releaseKey });
assert.equal(second.status, 200, 'Released reservation should be retryable.');
console.log('PASS: released reservation can be retried.');

const stale = await call('/__test/complete', { key: releaseKey, token: first.data.token });
assert.equal(stale.status, 409, 'Stale token must not complete a newer reservation.');
const finalComplete = await call('/__test/complete', { key: releaseKey, token: second.data.token });
assert.equal(finalComplete.status, 200);
console.log('PASS: stale token rejected; current reservation can complete.');

const unauthorized = await fetch(`${base}/__test/reserve`, {
  method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ key: `unauth-${randomUUID()}` }),
});
assert.equal(unauthorized.status, 401);
console.log('PASS: unauthenticated test endpoint rejected.');
console.log('ALL LIVE TESTS PASSED. This verifies the isolated Cloudflare SQLite Durable Object only.');
