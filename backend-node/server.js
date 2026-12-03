import express from 'express';
import cors from 'cors';
import crypto from 'crypto';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DATA_DIR = path.join(__dirname, 'data');
const EVENTS_FILE = process.env.EVENTS_FILE || path.join(DATA_DIR, 'events.jsonl');
const MAX_SIGNATURE_AGE_SECONDS = 300;

fs.mkdirSync(path.dirname(EVENTS_FILE), { recursive: true });

export const app = express();
app.use(cors());
// Keep the raw bytes: the webhook signature is computed over them.
app.use(express.json({ limit: '1mb', verify: (req, _res, buf) => { req.rawBody = buf; } }));

export function signPayload(secret, timestamp, rawBody) {
  return 'sha256=' + crypto.createHmac('sha256', secret).update(`${timestamp}.`).update(rawBody).digest('hex');
}

// Checks X-MockMate-Signature: sha256=HMAC_SHA256(WEBHOOK_SECRET, `${timestamp}.${rawBody}`),
// with X-MockMate-Timestamp no more than 5 minutes from now (limits replays).
function verifyWebhook(req) {
  const secret = process.env.WEBHOOK_SECRET;
  if (!secret) return 'webhook secret not configured';
  const timestamp = req.get('X-MockMate-Timestamp') || '';
  const signature = req.get('X-MockMate-Signature') || '';
  if (!/^\d+$/.test(timestamp) || !signature) return 'missing signature';
  if (Math.abs(Date.now() / 1000 - Number(timestamp)) > MAX_SIGNATURE_AGE_SECONDS) return 'stale timestamp';
  const expected = Buffer.from(signPayload(secret, timestamp, req.rawBody || Buffer.alloc(0)));
  const given = Buffer.from(signature);
  if (given.length !== expected.length || !crypto.timingSafeEqual(given, expected)) return 'bad signature';
  return null;
}

const starterTemplates = {
  Python: `def solve(nums, target):
    # TODO: implement
    return []
`,
  Java: `import java.util.*;

class Solution {
    public int[] solve(int[] nums, int target) {
        // TODO: implement
        return new int[]{};
    }
}
`,
  JavaScript: `function solve(nums, target) {
  // TODO: implement
  return [];
}
`,
  TypeScript: `function solve(nums: number[], target: number): number[] {
  // TODO: implement
  return [];
}
`,
};

app.get('/api/health', (_req, res) => {
  res.json({ service: 'mockmate-node-service', ok: true, timestamp: new Date().toISOString() });
});

app.get('/api/templates/:language', (req, res) => {
  const language = req.params.language;
  res.json({ language, template: starterTemplates[language] || starterTemplates.Python });
});

app.post('/api/events', (req, res) => {
  const failure = verifyWebhook(req);
  if (failure) {
    return res.status(401).json({ error: 'Unauthorized', reason: failure });
  }
  const { type, payload } = req.body || {};
  if (typeof type !== 'string' || !type || typeof payload !== 'object' || payload === null || Array.isArray(payload)) {
    return res.status(400).json({ error: 'Body must be {"type": string, "payload": object}' });
  }
  const event = { type, payload, receivedAt: new Date().toISOString() };
  fs.appendFileSync(EVENTS_FILE, JSON.stringify(event) + '\n');
  return res.status(202).json({ accepted: true });
});

app.post('/api/export/markdown', (req, res) => {
  const { session = {}, transcript = [], code = '' } = req.body || {};
  const lines = [];
  lines.push(`# MockMate Session Export`);
  lines.push('');
  lines.push(`- Topic: ${session.topic || 'Unknown'}`);
  lines.push(`- Difficulty: ${session.difficulty || 'Unknown'}`);
  lines.push(`- Style: ${session.style || 'Unknown'}`);
  lines.push(`- Mode: ${session.mode || 'Unknown'}`);
  lines.push(`- Exported At: ${new Date().toISOString()}`);
  lines.push('');
  lines.push('## Transcript');
  lines.push('');
  for (const item of transcript) {
    lines.push(`**${item.role === 'ai' ? 'Interviewer' : 'Candidate'}:** ${item.content}`);
    lines.push('');
  }
  lines.push('## Latest Code Draft');
  lines.push('');
  lines.push('```');
  lines.push(code || '// No code submitted');
  lines.push('```');
  res.json({ markdown: lines.join('\n') });
});

if (process.argv[1] && path.resolve(process.argv[1]) === __filename) {
  if (!process.env.WEBHOOK_SECRET) {
    console.warn('WEBHOOK_SECRET is not set: POST /api/events will reject every event with 401.');
  }
  const port = process.env.PORT || 5001;
  app.listen(port, () => {
    console.log(`MockMate Node service listening on port ${port}`);
  });
}
