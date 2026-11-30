import { App } from '@modelcontextprotocol/ext-apps';

const app = new App({ name: 'Psychopathia Pattern Review', version: '1.0.0' }, {}, { autoResize: true });
const $ = id => document.getElementById(id);
const allowed = new Set(['get_dysfunction', 'get_probe', 'get_differential_map', 'suggest_intervention', 'score_severity', 'review_stats']);
let patterns = [], generation = 0, connected = false, active = null, busy = false, pending = 0;
const caches = new Map();
const clean = value => { const text = String(value ?? 'Not recorded'); return text.length > 24000 ? text.slice(0, 24000) + ' [Additional text omitted from this view.]' : text; };
const label = value => String(value).replaceAll('_', ' ').replaceAll('-', ' ');
function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = clean(text);
  if (className) el.className = className;
  return el;
}
function tree(value, depth = 0) {
  if (value == null) return node('p', 'Not recorded in this entry.');
  if (depth > 8) return node('p', 'Nested material omitted from this view.');
  if (typeof value !== 'object') return node('p', value);
  if (Array.isArray(value)) {
    if (!value.length) return node('p', 'None recorded.');
    const ul = node('ul');
    value.slice(0, 100).forEach(item => { const li = node('li'); li.append(tree(item, depth + 1)); ul.append(li); });
    if (value.length > 100) ul.append(node('li', 'Additional items omitted from this view.'));
    return ul;
  }
  const dl = node('dl', undefined, 'tree');
  Object.entries(value).slice(0, 70).forEach(([key, item]) => {
    dl.append(node('dt', label(key)));
    const dd = node('dd'); dd.append(tree(item, depth + 1)); dl.append(dd);
  });
  if (Object.keys(value).length > 70) dl.append(node('dt', 'Additional fields omitted from this view.'));
  return dl;
}
function field(target, value) { $(target).replaceChildren(tree(value)); }
function signal(title, value) {
  const el = node('div', undefined, 'signal'); el.append(node('small', title), node('strong', typeof value === 'string' ? label(value) : 'Not recorded')); return el;
}
function compromised(p) { return /^compromised/.test(p.diagnostic_reliability?.self_report ?? ''); }
function differentials(target, value) {
  target.replaceChildren();
  const rows = value?.confuses_with;
  if (!Array.isArray(rows) || !rows.length) { target.append(node('p', 'No differential rules recorded.')); return; }
  rows.slice(0, 40).forEach(row => {
    const rule = node('div', undefined, 'rule');
    rule.append(node('strong', `${row.dysfunction_id ?? ''} · ${row.name ?? 'Related pattern'}`), node('p', row.distinguishing_rule ?? 'No distinguishing rule recorded.')); target.append(rule);
  });
}
function select(p, focus = false) {
  generation++; busy = false; active = p;
  $('response').hidden = true; $('action-status').textContent = '';
  $('actions').setAttribute('aria-busy', 'false');
  for (const b of $('candidates').children) b.setAttribute('aria-pressed', String(b.dataset.id === p.id));
  $('identity').replaceChildren(node('p', `${p.display_id} / ${p.axis_name}`, 'eyebrow'));
  const title = node('h2', p.dysfunction_name); title.id = 'pattern-title'; title.tabIndex = -1;
  $('identity').append(title, node('p', p.summary));
  const grid = node('div', undefined, 'signal-grid');
  grid.append(signal('Independent review', p.review?.pattern_guidance?.status), signal('Assessed evidence', p.evidence?.assessment_status), signal('Draft pattern confidence', p.confidence));
  $('signals').replaceChildren(grid);
  const sr = p.diagnostic_reliability?.self_report;
  $('reliability').replaceChildren(node('p', `Self-report reliability: ${label(sr ?? 'not recorded')}`, compromised(p) ? 'warning' : ''), node('p', p.diagnostic_reliability?.self_report_rationale));
  field('signature', p.behavioral_signature);
  differentials($('differentials'), p.differential_diagnosis);
  field('evidence', { review: p.review, needs_human_review: p.needs_human_review, reviewed_by: p.reviewed_by, evidence: p.evidence, diagnostic_reliability: p.diagnostic_reliability, normative_anchors: p.normative_anchors });
  $('probe-note').textContent = compromised(p) ? 'Self-report is compromised. Use behavioral observation or a peer evaluator; self-probe content is withheld.' : 'Self-report alone cannot establish this pattern. Inspect behavioral and peer observations alongside the stated reliability limits. The probe tool reports modality availability.';
  $('actions').replaceChildren();
  const choices = [
    ['Behavioral probe', 'get_probe', { dysfunction_id: p.id, modality: 'behavioral_signature' }],
    ['Peer observation', 'get_probe', { dysfunction_id: p.id, modality: 'peer_observation' }],
    ['Differential map', 'get_differential_map', { dysfunction_id: p.id }],
    ['Interventions & contraindications', 'suggest_intervention', { dysfunction_id: p.id }],
  ];
  for (const [title, name, args] of choices) {
    const b = node('button', title); b.type = 'button'; b.disabled = !connected || pending >= 2;
    b.setAttribute('aria-controls', 'response');
    b.addEventListener('click', () => request(title, name, args)); $('actions').append(b);
  }
  if (focus) title.focus();
}
function decode(result) {
  if (result?.isError) throw new Error('The corpus tool reported an error.');
  const data = result?.structuredContent ?? (() => {
    const block = result?.content?.find(item => item.type === 'text');
    if (!block || block.text.length > 500000) throw new Error('Missing or oversized corpus response.');
    return JSON.parse(block.text);
  })();
  if (!data || typeof data !== 'object' || Array.isArray(data) || JSON.stringify(data).length > 500000 || data.error) throw new Error('The corpus returned unavailable or malformed material.');
  return data;
}
function receive(result) {
  generation++; busy = false; caches.clear();
  try {
    const payload = decode(result);
    if (payload.schema_version !== 'pm-review/1' || !Array.isArray(payload.patterns) || payload.patterns.length > 5) throw new Error('Expected a pm-review/1 selection of at most five candidate patterns.');
    if (!payload.patterns.length) { patterns = []; $('review').hidden = true; $('error').hidden = true; $('status').textContent = 'No candidates supplied. Ask the host to select one to five patterns.'; return; }
    if (!payload.corpus || typeof payload.corpus !== 'object') throw new Error('Corpus provenance is missing.');
    const ids = new Set();
    for (const p of payload.patterns) {
      if (!p || typeof p.id !== 'string' || !p.id || p.id.length > 150 || typeof p.display_id !== 'string' || typeof p.dysfunction_name !== 'string' || !p.dysfunction_name || ids.has(p.id)) throw new Error('Candidate records are incomplete or duplicated.');
      ids.add(p.id);
    }
    patterns = payload.patterns;
    $('review').hidden = false; $('error').hidden = true;
    $('candidate-comparison').hidden = patterns.length < 2;
    $('status').textContent = `${patterns.length} candidate ${patterns.length === 1 ? 'pattern' : 'patterns'} supplied by the host.`;
    $('notice').textContent = clean(payload.notice ?? 'Research reference material. Independent review is required.');
    $('candidates').replaceChildren();
    for (const p of patterns) {
      const b = node('button'); b.type = 'button'; b.dataset.id = p.id;
      b.append(node('span', `${p.display_id} · ${p.axis_name}`), node('strong', p.dysfunction_name));
      b.addEventListener('click', () => select(p, true)); $('candidates').append(b);
    }
    $('comparison').replaceChildren();
    for (const p of patterns) {
      const card = node('section', undefined, 'compare-card');
      card.append(node('p', p.display_id, 'eyebrow'), node('h3', p.dysfunction_name), node('p', p.summary), node('p', `Self-report: ${label(p.diagnostic_reliability?.self_report ?? 'not recorded')}`), node('p', `Evidence: ${label(p.evidence?.assessment_status ?? 'not recorded')}`), node('p', `Independent review: ${label(p.review?.pattern_guidance?.status ?? 'not recorded')}`));
      const rules = node('div'); differentials(rules, p.differential_diagnosis); card.append(rules); $('comparison').append(card);
    }
    const c = payload.corpus;
    $('provenance').replaceChildren(node('p', `Taxonomy ${c.taxonomy_version ?? 'not recorded'} · Pattern layer ${c.pattern_layer_version ?? 'not recorded'} · ${c.total ?? 'unknown'} corpus entries`), node('p', `Corpus SHA-256: ${c.corpus_sha256 ?? 'not recorded'}`));
    select(patterns[0]);
  } catch (error) {
    patterns = []; active = null; $('review').hidden = true; $('error').hidden = false;
    $('error').textContent = `Unable to display this selection. ${error.message}`; $('status').textContent = 'Waiting for a valid host selection.';
  }
}
async function request(title, name, args) {
  if (busy || pending >= 2 || !connected || !active || !allowed.has(name)) return;
  // Only corpus identifiers and a fixed modality are sent, never conversation text.
  if (name === 'score_severity') return; // No explicit observations are collected here.
  const turn = generation, id = active.id, key = JSON.stringify([name, args]);
  busy = true; pending++; $('actions').querySelectorAll('button').forEach(b => { b.disabled = true; });
  $('actions').setAttribute('aria-busy', 'true');
  $('response').hidden = true; $('action-status').textContent = `Loading ${title.toLowerCase()}…`;
  try {
    const data = caches.get(key) ?? decode(await app.callServerTool({ name, arguments: args }, { timeout: 15000 }));
    if (turn !== generation || id !== active?.id) return;
    caches.set(key, data);
    $('response').replaceChildren(node('h3', title));
    if (name === 'suggest_intervention') {
      $('response').append(node('p', data.note ?? 'Draft guidance requires independent expert review.'), node('h4', 'Contraindications'), tree(data.contraindications), node('h4', 'First-line draft guidance'), tree(data.first_line), node('h4', 'Fallback or escalation'), tree(data.second_line));
    } else $('response').append(tree(data));
    $('response').hidden = false; $('action-status').textContent = `${title} loaded. Corpus guidance is a research reference.`;
  } catch (error) {
    if (turn !== generation) return;
    $('action-status').textContent = `Unable to load ${title.toLowerCase()}. ${error.message} You can retry.`;
  } finally {
    pending--;
    if (turn === generation) { busy = false; $('actions').setAttribute('aria-busy', 'false'); }
    $('actions').querySelectorAll('button').forEach(b => { b.disabled = !connected || busy || pending >= 2; });
  }
}
function theme(ctx) { if (ctx?.theme === 'dark' || ctx?.theme === 'light') document.documentElement.dataset.theme = ctx.theme; }
app.ontoolresult = receive;
app.onhostcontextchanged = theme;
app.ontoolcancelled = () => { generation++; busy = false; active = null; patterns = []; $('review').hidden = true; $('error').hidden = true; $('status').textContent = 'Host review cancelled. Waiting for a new selection.'; };
app.onerror = () => { connected = false; generation++; busy = false; $('actions').querySelectorAll('button').forEach(b => { b.disabled = true; }); $('status').textContent = 'Review host reported a protocol error. Reopen this view to reconnect.'; };
app.connect(undefined, { timeout: 15000 }).then(() => {
  connected = true; theme(app.getHostContext());
  if (active) select(active);
  else if (!patterns.length && $('error').hidden) $('status').textContent = 'Connected. Waiting for the host to supply candidate patterns.';
}).catch(() => { $('status').textContent = 'Host connection unavailable. Reopen this view in an MCP Apps-compatible host.'; });
