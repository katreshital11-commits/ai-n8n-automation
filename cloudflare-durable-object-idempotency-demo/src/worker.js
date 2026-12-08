const json = (data, status = 200) => new Response(JSON.stringify(data), {
  status,
  headers: {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store',
    'x-content-type-options': 'nosniff',
    'x-frame-options': 'DENY',
  },
});

function authorized(request, env) {
  const expected = env.TEST_TOKEN;
  const supplied = request.headers.get('authorization') || '';
  return typeof expected === 'string' && expected.length >= 32 && supplied === `Bearer ${expected}`;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === '/health' && request.method === 'GET') {
      return json({ status: 'ok', service: 'isolated-contactguard-test' });
    }
    if (url.pathname !== '/__test/reserve' && url.pathname !== '/__test/complete' && url.pathname !== '/__test/release') {
      return json({ message: 'Not found.' }, 404);
    }
    if (request.method !== 'POST') return json({ message: 'Method not allowed.' }, 405);
    if (!authorized(request, env)) return json({ message: 'Unauthorized.' }, 401);

    const contentType = request.headers.get('content-type') || '';
    if (!contentType.toLowerCase().includes('application/json')) return json({ message: 'JSON required.' }, 415);
    const raw = await request.text();
    if (new TextEncoder().encode(raw).byteLength > 2048) return json({ message: 'Request too large.' }, 413);

    let body;
    try { body = JSON.parse(raw); } catch { return json({ message: 'Invalid JSON.' }, 400); }
    if (!body || typeof body !== 'object' || Array.isArray(body)) return json({ message: 'Invalid body.' }, 400);
    if (typeof body.key !== 'string' || !/^[a-zA-Z0-9_-]{8,100}$/.test(body.key)) {
      return json({ message: 'key must be 8-100 alphanumeric, underscore or hyphen characters.' }, 400);
    }
    if ((url.pathname === '/__test/complete' || url.pathname === '/__test/release') &&
        (typeof body.token !== 'string' || body.token.length < 20 || body.token.length > 100)) {
      return json({ message: 'A valid reservation token is required.' }, 400);
    }

    const id = env.TEST_GUARD.idFromName('isolated-test-suite');
    const stub = env.TEST_GUARD.get(id);
    return stub.fetch(`https://guard.internal${url.pathname.replace('/__test', '')}`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ key: body.key, token: body.token, now: Date.now() }),
    });
  },
};

export class TestGuard {
  constructor(ctx) { this.ctx = ctx; }

  async fetch(request) {
    const url = new URL(request.url);
    let body;
    try { body = await request.json(); } catch { return json({ message: 'Bad request.' }, 400); }
    const key = body.key;
    const now = Number(body.now) || Date.now();

    if (url.pathname === '/reserve') {
      const result = await this.ctx.storage.transaction(async () => {
        const rate = await this.ctx.storage.get('rate-window') || { start: now, count: 0 };
        if (now - rate.start >= 10 * 60 * 1000) {
          rate.start = now;
          rate.count = 0;
        }
        if (rate.count >= 1000) return { status: 429 };

        const existing = await this.ctx.storage.get(`submission:${key}`);
        const active = existing && (
          (existing.state === 'sent' && now - existing.createdAt < 24 * 60 * 60 * 1000) ||
          (existing.state === 'reserved' && now - existing.createdAt < 5 * 60 * 1000)
        );
        if (active) return { status: 409 };

        const token = crypto.randomUUID();
        await this.ctx.storage.put('rate-window', { start: rate.start, count: rate.count + 1 });
        await this.ctx.storage.put(`submission:${key}`, { state: 'reserved', token, createdAt: now });
        return { status: 200, token };
      });
      return json(result, result.status);
    }

    if (url.pathname === '/complete' || url.pathname === '/release') {
      const result = await this.ctx.storage.transaction(async () => {
        const existing = await this.ctx.storage.get(`submission:${key}`);
        if (!existing || existing.token !== body.token || existing.state !== 'reserved') return { status: 409 };
        if (url.pathname === '/complete') {
          await this.ctx.storage.put(`submission:${key}`, { state: 'sent', createdAt: now });
          return { status: 200, state: 'sent' };
        }
        await this.ctx.storage.delete(`submission:${key}`);
        return { status: 200, state: 'released' };
      });
      return json(result, result.status);
    }

    return json({ message: 'Not found.' }, 404);
  }
}
