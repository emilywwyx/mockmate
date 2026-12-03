import express from 'express';
import cors from 'cors';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DATA_DIR = path.join(__dirname, 'data');
const EVENTS_FILE = path.join(DATA_DIR, 'events.jsonl');

fs.mkdirSync(DATA_DIR, { recursive: true });

const app = express();
app.use(cors());
app.use(express.json({ limit: '1mb' }));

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

const port = process.env.PORT || 5001;
app.listen(port, () => {
  console.log(`MockMate Node service listening on port ${port}`);
});
