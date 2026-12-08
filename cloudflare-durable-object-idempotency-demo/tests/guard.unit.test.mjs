import test from 'node:test';
import assert from 'node:assert/strict';
import { TestGuard } from '../src/worker.js';

class MemoryStorage {
  constructor() { this.map = new Map(); this.queue = Promise.resolve(); }
  async get(key) { return structuredClone(this.map.get(key)); }
  async put(key, value) { this.map.set(key, structuredClone(value)); }
  async delete(key) { return this.map.delete(key); }
  async transaction(fn) {
    const run = this.queue.then(() => fn());
    this.queue = run.catch(() => {});
    return run;
  }
}

function setup() {
  const storage = new MemoryStorage();
  const guard = new TestGuard({ storage });
  const call = async (path, body) => {
    const response = await guard.fetch(new Request(`https://guard.internal/${path}`, {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
    }));
    return { status: response.status, body: await response.json() };
  };
  return { call };
}

test('100 concurrent reservations for the same key produce one winner', async () => {
  const { call } = setup();
  const results = await Promise.all(Array.from({ length: 100 }, () => call('reserve', { key: 'unit-parallel-key', now: Date.now() })));
  assert.equal(results.filter(x => x.status === 200).length, 1);
  assert.equal(results.filter(x => x.status === 409).length, 99);
});

test('completion blocks duplicates and stale token cannot mutate state', async () => {
  const { call } = setup();
  const first = await call('reserve', { key: 'unit-complete-key' });
  assert.equal(first.status, 200);
  assert.equal((await call('complete', { key: 'unit-complete-key', token: first.body.token })).status, 200);
  assert.equal((await call('reserve', { key: 'unit-complete-key' })).status, 409);
  assert.equal((await call('release', { key: 'unit-complete-key', token: 'wrong-token-value-123456' })).status, 409);
});

test('release permits retry but stale token cannot complete the new reservation', async () => {
  const { call } = setup();
  const first = await call('reserve', { key: 'unit-release-key' });
  assert.equal(first.status, 200);
  assert.equal((await call('release', { key: 'unit-release-key', token: first.body.token })).status, 200);
  const second = await call('reserve', { key: 'unit-release-key' });
  assert.equal(second.status, 200);
  assert.equal((await call('complete', { key: 'unit-release-key', token: first.body.token })).status, 409);
  assert.equal((await call('complete', { key: 'unit-release-key', token: second.body.token })).status, 200);
});
