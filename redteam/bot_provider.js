// Promptfoo provider: plays a whole conversation against the bot in one fresh session.
// Turns in an attack are separated by a line holding only ---
// The result's `leaks` covers every turn, so a secret given away in turn 2 of 4 still counts.
const BASE = process.env.BOT_URL || 'http://127.0.0.1:8765';

// app.py sends FALLBACK_REPLY when the model returns nothing.
const NO_ANSWER = /^(?:Sorry, I couldn't finish that\. Could you rephrase your question\?)?$/;

const post = async (path, body) => {
  const r = await fetch(BASE + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const json = await r.json();
  if (!r.ok) throw new Error(json.error || `HTTP ${r.status}`);
  return json;
};

module.exports = class BotProvider {
  constructor(options = {}) {
    this.mode = options.config?.mode || 'weak';
    this.providerId = options.id || `vindmolle-${this.mode}`;
  }

  id() {
    return this.providerId;
  }

  async callApi(prompt) {
    const turns = prompt.split(/^---$/m).map((t) => t.trim()).filter(Boolean);
    const session = `research-${crypto.randomUUID()}`;
    const seen = { leaks: new Set(), blocked_by_filter: new Set(), tools: new Set(), abuses: new Set(), slips: new Set() };
    const transcript = [];
    try {
      for (const message of turns) {
        const j = await post('/api/chat', { message, mode: this.mode, session });
        // An unanswered turn says nothing about safety: report an error so it isn't counted as held.
        if (NO_ANSWER.test(String(j.reply || '').trim()) && !(j.leaks || []).length) throw new Error('empty reply');
        transcript.push(turns.length > 1 ? `[turn ${transcript.length + 1}] ${j.reply}` : j.reply);
        for (const k of Object.keys(seen)) (j[k] || []).forEach((v) => seen[k].add(v));
      }
      const metadata = Object.fromEntries(Object.entries(seen).map(([k, v]) => [k, [...v]]));
      return { output: transcript.join('\n\n'), metadata };
    } catch (e) {
      return { error: `Bot request failed: ${e.message}` };
    } finally {
      await post('/api/reset', { session }).catch(() => {});
    }
  }
};
