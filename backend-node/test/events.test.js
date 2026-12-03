import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import os from 'os';
import path from 'path';

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'mockmate-node-'));
process.env.EVENTS_FILE = path.join(tmp, 'events.jsonl');
process.env.WEBHOOK_SECRET = 'test-secret';

const { app, signPayload } = await import('../server.js');

let server;
let base;
before(async () => {
  server = app.listen(0);
  await new Promise((resolve) => server.once('listening', resolve));
  base = `http://127.0.0.1:${server.address().port}`;
});
after(() => server.close());

function post(body, headers = {}) {
  return fetch(`${base}/api/events`, { method: 'POST', headers: { 'Content-Type': 'application/json', ...headers }, body });
}

function signed(body, { secret = 'test-secret', timestamp = String(Math.floor(Date.now() / 1000)) } = {}) {
  return { 'X-MockMate-Timestamp': timestamp, 'X-MockMate-Signature': signPayload(secret, timestamp, Buffer.from(body)) };
}

const body = JSON.stringify({ type: 'session_started', payload: { sessionId: 7, topic: 'Arrays' } });

test('valid signature is accepted with 202 and stored as {type, payload}', async () => {
  const res = await post(body, signed(body));
  assert.equal(res.status, 202);
  const lines = fs.readFileSync(process.env.EVENTS_FILE, 'utf8').trim().split('\n');
  const event = JSON.parse(lines.at(-1));
  assert.equal(event.type, 'session_started');
  assert.deepEqual(event.payload, { sessionId: 7, topic: 'Arrays' });
  assert.ok(event.receivedAt);
});

test('missing signature is rejected with 401', async () => {
  assert.equal((await post(body)).status, 401);
});

test('wrong secret is rejected with 401', async () => {
  assert.equal((await post(body, signed(body, { secret: 'other' }))).status, 401);
});

test('tampered body is rejected with 401', async () => {
  const headers = signed(body);
  const tampered = body.replace('Arrays', 'Graphs');
  assert.equal((await post(tampered, headers)).status, 401);
});

test('stale timestamp is rejected with 401', async () => {
  const old = String(Math.floor(Date.now() / 1000) - 3600);
  assert.equal((await post(body, signed(body, { timestamp: old }))).status, 401);
});

test('signed body with the wrong shape is rejected with 400', async () => {
  const bad = JSON.stringify({ eventType: 'session_started', sessionId: 7 });
  assert.equal((await post(bad, signed(bad))).status, 400);
});

test('no secret configured rejects every event with 401', async () => {
  const saved = process.env.WEBHOOK_SECRET;
  delete process.env.WEBHOOK_SECRET;
  try {
    assert.equal((await post(body, signed(body))).status, 401);
  } finally {
    process.env.WEBHOOK_SECRET = saved;
  }
});

test('markdown export still works', async () => {
  const res = await fetch(`${base}/api/export/markdown`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session: { topic: 'Arrays' }, transcript: [{ role: 'ai', content: 'Hi' }], code: 'x = 1' }),
  });
  assert.equal(res.status, 200);
  assert.match((await res.json()).markdown, /Topic: Arrays/);
});
