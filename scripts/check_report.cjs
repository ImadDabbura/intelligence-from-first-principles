// Exercise the real inline report code with a small DOM substitute; no packages required.
const fs = require('node:fs'), path = require('node:path');
const vm = require('node:vm'), assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const scripts = [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)];
const payload = JSON.parse(scripts.find(s => s[1].includes('application/json'))[2]);
const code = scripts.filter(s => !s[1].includes('application/json')).map(s => s[2]).join('\n');
function setup(data, hash = '') {
  const nodes = {};
  // Like a real select, an unset control reads as ''; the page treats that as "all".
  const make = id => nodes[id] ??= { id, innerHTML: '', textContent: '', value: '', dataset: {},
    classList: { toggle() {} }, addEventListener() {} };
  make('data').textContent = JSON.stringify(data);
  const ctx = vm.createContext({ document: { getElementById: make, querySelectorAll: () => [], addEventListener() {} },
    location: { hash }, history: { replaceState() {} }, console });
  vm.runInContext(code, ctx);
  return {nodes, run: code => vm.runInContext(code, ctx)};
}
const {nodes, run} = setup(payload);
const items = payload.backlog, total = items.length;
const count = () => Number(nodes.resultcount.textContent.split(' of ')[0]);

// One Library: a single view; every item has the same form, whatever its source.
assert(!html.includes('data-view='), 'no tabs: the Library is the only view');
assert(!/<nav\b/.test(html.split('<script')[0]), 'no navigation bar');
assert(!('episodes' in payload) && !('roadmap' in payload), 'the page carries no review notes or study path');
assert(!/transcript|<h3>Mathematical anatomy|not yet reviewed|\breviewed\b|viewing plan/i.test(html.split('<script id="data"')[0] + code), 'no review wording in the page');
assert.equal(run('items.length'), total);
assert(nodes.resultcount.textContent.startsWith(`${total} of ${total} items shown`));
assert(nodes.stats.innerHTML.includes(`<strong>${total}</strong><span>items in the library</span>`));
const sources = new Set(items.map(i => i.source_id));
assert(sources.has('mlst') && sources.size > 1, 'MLST and the other sources share the list');
assert.equal(new Set(items.map(i => i.key)).size, total, 'unique keys');

// Every item opens the same kind of entry: why it is here and what to settle.
for (const b of items) {
  run(`pick(${JSON.stringify(b.key)})`);
  const h = nodes.detail.innerHTML;
  assert(h.includes('Why it is here') && h.includes('Open original'), b.key);
  assert(!h.includes('[object Object]') && !h.includes('undefined'), b.key);
  // Videos show their thumbnail; other items show none.
  const v = (b.url.match(/[?&]v=([A-Za-z0-9_-]{11})/) || [])[1];
  assert.equal(h.includes('class="thumb"'), !!v, b.key);
  if (v) assert(h.includes(`https://i.ytimg.com/vi/${v}/hqdefault.jpg`), b.key);
}
assert(items.filter(i => /youtube\.com\/watch/.test(i.url)).length > 300, 'most items are videos with thumbnails');
// Every item carries one of five forms, shown as a symbol in its list row and named in its panel.
const forms = {lecture: 'Lecture', podcast: 'Podcast', paper: 'Paper', notes: 'Lecture notes', article: 'Article'};
assert(items.every(i => i.form in forms), 'every item has a known form');
assert.deepEqual(new Set(items.map(i => i.form)), new Set(Object.keys(forms)), 'all five forms are used');
assert(items.filter(i => i.form === 'lecture').every(i => !/arxiv\.org|\.pdf$/.test(i.url)), 'lectures are not documents');
assert(items.filter(i => ['paper', 'notes', 'article'].includes(i.form)).every(i => !/youtube\.com/.test(i.url)), 'written items are not videos');
run("pickIdea('all')");
const rows = nodes.list.innerHTML.split('<button class="entry').slice(1);
assert.equal(rows.length, total);
for (const r of rows) assert(/^[^>]*>\s*<span class="form" title="(Lecture|Podcast|Paper|Lecture notes|Article)" role="img" aria-label="\1"><svg /.test(r), 'each row starts with its symbol');
nodes.search.value = 'lecture notes'; run('drawList()'); assert(count() >= items.filter(i => i.form === 'notes').length, 'search finds a form by name');
nodes.search.value = ''; run('drawList()');
for (const b of items.slice(0, 50)) { run(`pick(${JSON.stringify(b.key)})`); assert(nodes.detail.innerHTML.includes(`<svg viewBox="0 0 24 24" aria-hidden="true">`) && nodes.detail.innerHTML.includes(forms[b.form] + '</span>'), b.key); }

// Source filter.
for (const id of ['mlst', [...sources].find(s => s !== 'mlst')]) {
  nodes.source.value = id; run('drawList()');
  assert.equal(count(), items.filter(i => i.source_id === id).length, id);
}
nodes.source.value = 'all'; run('drawList()');

// Core ideas: every item carries its links; picking an idea shows its sources and narrows the list.
assert.equal(payload.core.length, 67);
assert(items.every(i => Array.isArray(i.core)));
const ids = new Set(payload.core.map(c => c.id));
assert(items.every(i => i.core.every(c => ids.has(c.id))));
assert(items.some(i => i.source_id === 'mlst' && i.core.length) && items.some(i => i.source_id !== 'mlst' && i.core.length), 'both are tied to core ideas');
for (const c of payload.core) {
  run(`pickIdea(${JSON.stringify(c.id)})`);
  assert.equal(count(), items.filter(i => i.core.some(x => x.id === c.id)).length, c.id);
  assert(nodes.ideabox.innerHTML.includes(`${c.id} · `) && nodes.ideabox.innerHTML.includes('Root text:'), c.id);
  assert(!nodes.ideabox.innerHTML.includes('undefined') && !nodes.ideabox.innerHTML.includes('[object Object]'), c.id);
}
// Within an idea, root and teaching sources come before material that goes deeper.
const busy = payload.core.map(c => c.id).find(id => new Set(items.flatMap(i => i.core.filter(x => x.id === id).map(x => x.relation))).size > 1);
if (busy) {
  run(`pickIdea(${JSON.stringify(busy)})`);
  const order = [...nodes.list.innerHTML.matchAll(/data-id="([^"]+)"/g)].map(m => m[1].replaceAll('&amp;', '&'));
  const rank = {ROOT: 0, ORIGINATOR: 1, TEACHING: 2, EXTENSION: 3};
  const ranks = order.map(k => rank[items.find(i => i.key === k).core.find(x => x.id === busy).relation]);
  assert.deepEqual(ranks, [...ranks].sort((a, b) => a - b), 'best sources first');
}
nodes.idea.value = 'none'; run('drawIdea();drawList()');
assert.equal(count(), items.filter(i => !i.core.length).length);
assert.equal(nodes.ideabox.innerHTML, '');
run("pickIdea('all')"); assert.equal(count(), total);
// An item outside the current filters is still reachable: the filters reset.
const other = items.find(i => i.source_id !== 'mlst'), mlst = items.find(i => i.source_id === 'mlst');
nodes.source.value = other.source_id; run('drawList()'); run(`pick(${JSON.stringify(mlst.key)})`);
assert.equal(nodes.source.value, 'all'); assert.equal(run('selected'), mlst.key);

// Read in full and left out: listed under the results with a reason, never counted as Library items.
const left = payload.left_out;
assert(left.length && left.every(l => l.note && l.url && Array.isArray(l.core)), 'every left-out item has a link and a reason');
assert(!left.some(l => items.some(i => i.key === l.key)), 'a left-out item is not a Library item');
const loCount = () => (nodes.list.innerHTML.match(/<a class="lo"/g) || []).length;
nodes.source.value = 'all'; nodes.search.value = ''; run("pickIdea('all')");
assert.equal(count(), total, 'left-out items do not change the Library count');
assert.equal(loCount(), left.length);
assert(nodes.list.innerHTML.includes(`<summary>Read in full and left out (${left.length})</summary>`), 'the group is collapsed under the results');
assert(nodes.resultcount.textContent.includes(`${left.length} more read in full and left out`));
// A search finds them by title or by the reason they were left out.
const probe = left.find(l => l.core.length);
nodes.search.value = probe.title.toLowerCase(); run('drawList()');
assert(loCount() >= 1 && nodes.list.innerHTML.includes(run(`esc(${JSON.stringify(probe.title)})`)), 'search finds a left-out item by title');
assert(nodes.list.innerHTML.includes(run(`esc(${JSON.stringify(probe.note)})`)), 'its reason is shown');
nodes.search.value = '';
// A core idea lists the left-out items recorded for it; a source lists its own.
run(`pickIdea(${JSON.stringify(probe.core[0])})`);
assert.equal(loCount(), left.filter(l => l.core.includes(probe.core[0])).length, 'left-out items follow the core idea');
run("pickIdea('all')"); nodes.source.value = probe.source_id; run('drawList()');
assert.equal(loCount(), left.filter(l => l.source_id === probe.source_id).length, 'left-out items follow the source filter');
nodes.source.value = 'all';
nodes.search.value = 'sentinel-no-such-item'; run('drawList()');
assert(loCount() === 0 && !nodes.list.innerHTML.includes('class="leftout"'), 'no group when nothing was left out for the search');
nodes.search.value = ''; run('drawList()');

// Search and sort work across the whole library.
nodes.search.value = 'sentinel-no-such-item'; run('drawList()');
assert(nodes.list.innerHTML.includes('No matching items'));
assert.equal(nodes.detail.innerHTML, '');
nodes.search.value = ''; nodes.order.value = 'newest'; run('drawList()'); assert.equal(count(), total);
// Title order ignores episode numbers and leading quotes, so numbered episodes do not crowd the top.
nodes.order.value = 'title'; run('drawList()');
const firstTitles = [...nodes.list.innerHTML.matchAll(/<b>([^<]*)<\/b>/g)].slice(0, 20).map(m => m[1]);
assert(firstTitles.every(t => !/^\s*(#\d|&quot;)/.test(t)), 'no numbered or quoted title jumps the queue');
const numbered = run(`items.filter(i => /^#\\d/.test(i.title)).map(i => [i.title, i.sortTitle])`);
assert(numbered.length && numbered.every(([t, s]) => !s.startsWith('#') && t.endsWith(s)), 'episode numbers are dropped from the sort key');
nodes.order.value = 'relevance'; run('drawList()');
assert.equal(run("esc('<script>bad()</script>')"), '&lt;script&gt;bad()&lt;/script&gt;');
// The sources and their coverage live in SOURCES.md, linked from the page.
assert(!html.includes('id="coverage"') && !html.includes('id="status-line"'), 'no source list on the page');
assert(html.includes('blob/main/SOURCES.md">Sources and coverage</a>'), 'the page links to SOURCES.md');
assert(fs.existsSync(path.join(root, 'SOURCES.md')), 'SOURCES.md is generated');

// Deep links: an item key, the old unqualified MLST id, and a core idea.
assert.equal(setup(payload, '#' + mlst.key.split(':')[1]).run('selected'), mlst.key);
assert.equal(setup(payload, '#' + encodeURIComponent(other.key)).run('selected'), other.key);
const deep = setup(payload, '#idea=l1'); assert.equal(deep.nodes.idea.value, 'L1'); assert(deep.nodes.ideabox.innerHTML.includes('L1 · '));
// Two sources can reuse an item ID; keys and deep links stay distinct.
const multi = structuredClone(payload), extra = structuredClone(mlst);
extra.key = 'test-lectures:' + mlst.key.split(':')[1]; extra.source_id = 'test-lectures'; extra.source = 'Test lecture series';
multi.backlog.push(extra);
multi.collections.push({...multi.collections[0], id: 'test-lectures', name: 'Test lecture series'});
const second = setup(multi);
second.nodes.source.value = 'test-lectures'; second.run('drawList()');
assert(second.nodes.resultcount.textContent.startsWith('1 of '));
assert(second.nodes.list.innerHTML.includes('Test lecture series'));
assert.equal(second.run('selected'), extra.key);
assert.equal(setup(multi, '#' + encodeURIComponent(extra.key)).run('selected'), extra.key);
assert.equal(setup(multi, '#' + mlst.key.split(':')[1]).run('initial'), null, 'an ambiguous bare id preselects nothing');
console.log(`Passed: one Library of ${total} items from ${sources.size} sources in one form, source filter, ${payload.core.length} core ideas with sources and ordering, ${left.length} items read in full and left out listed beside it, deep links, cross-source ID collisions and text escaping.`);
