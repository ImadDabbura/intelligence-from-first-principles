#!/usr/bin/env python3
"""Build one offline research report from all registered source collections."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlparse

import build_mlst

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = {'core', 'worthwhile', 'selected_passages', 'drop'}
RELATIONS = {'ROOT', 'ORIGINATOR', 'TEACHING', 'EXTENSION'}
# What kind of thing an item is, shown as a symbol in the Library. Written items are papers unless their screening says otherwise.
FORMS = {'lecture', 'podcast', 'paper', 'notes', 'article'}
FORM_OF_FORMAT = {'lecture': 'lecture', 'tutorial': 'lecture', 'podcast': 'podcast', 'writing': 'paper', 'reading': 'paper'}
REVIEW_FIELDS = {'id', 'title', 'decision', 'coverage', 'confidence', 'thesis', 'contributions', 'mathematical_anatomy', 'evidence_and_limits', 'first_principles_value', 'watch_guidance', 'counterarguments', 'exercise', 'connections'}


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def local(root, relative):
    path = (root / relative).resolve()
    assert path.is_relative_to(root.resolve()), f'Path outside repository: {relative}'
    assert path.exists(), f'Missing source record: {relative}'
    return path


def web(url):
    assert urlparse(url).scheme in {'http', 'https'} and urlparse(url).netloc, f'Invalid public URL: {url}'


def publication_range(entries):
    dates = []
    for item in entries:
        value = str(item.get('published_at') or '')[:10]
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
            date.fromisoformat(value)
            dates.append(value)
    return {'first': min(dates) if dates else None, 'last': max(dates) if dates else None}


def long_date(value):
    d = date.fromisoformat(value)
    return f'{d.day} {d.strftime("%B")} {d.year}'


def date_range(r):
    return f"{long_date(r['first'])} – {long_date(r['last'])}" if r.get('first') else 'Publication dates not recorded'


def sources_page(collections, backlog):
    """SOURCES.md: each source's snapshot, screening and coverage, linked from the Library page."""
    in_library = Counter(item['source_id'] for item in backlog)
    lines = ['# Sources and coverage', '',
             'Each source has its own inventory boundaries. These dates describe the material included here; '
             'adding a source does not refresh the others.', '',
             f'{len(collections)} sources, {sum(c["screened"] for c in collections)} entries screened, '
             f'{len(backlog)} items in the [Library](https://imaddabbura.github.io/intelligence-from-first-principles/).', '']
    for c in collections:
        lines += [f"## [{c['name']}]({c['url']}) · {c['format']}", '',
                  f"**Snapshot:** {long_date(c['snapshot_date'])} · **Screened:** {c['screened']} entries · "
                  f"{date_range(c['inventory_range'])} · **In the Library:** {in_library.get(c['id'], 0)} · "
                  f"[Source folder]({c['path']}/)", '',
                  c['coverage_note'], '']
    return '\n'.join(lines)


def build_shared(root=ROOT):
    registry = load(root / 'collections.json')
    assert registry and len({c['id'] for c in registry}) == len(registry), 'Missing or duplicate sources'
    episodes, collections, screened, backlog, left_out = [], [], [], [], []
    for collection in registry:
        cid = collection['id']
        assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', cid), cid
        for key in ['name', 'short_name', 'url', 'format', 'path', 'snapshot_date', 'coverage_note']:
            assert collection.get(key), f'{cid}: missing {key}'
        web(collection['url'])
        date.fromisoformat(collection['snapshot_date'])
        base = local(root, collection['path'])
        metadata = load(base / 'episodes.json')
        screen = load(base / 'screening.json')['episodes']
        ledger = load(base / 'sources.json')
        reviews = {p.stem: load(p) for p in (base / 'reviews').glob('*.json')}
        ids = {e['id'] for e in metadata}
        sources = {s['id']: s for s in ledger}
        assert len(ids) == len(metadata), f'{cid}: duplicate episode IDs'
        assert len(sources) == len(ledger), f'{cid}: duplicate source records'
        assert ids == set(reviews) == set(sources), f'{cid}: metadata, reviews and source records disagree'
        screen_ids = {e['id'] for e in screen}
        assert len(screen_ids) == len(screen), f'{cid}: duplicate screening IDs'
        assert ids <= screen_ids, f'{cid}: reviewed item missing from first filter'
        publisher = {k: collection[k] for k in ['id', 'name', 'short_name', 'url', 'format']}
        for e in metadata:
            i = e['id']
            assert re.fullmatch(r'[A-Za-z0-9_-]+', i), f'Unsafe episode ID: {i}'
            web(e['url'])
            r, s = reviews[i], sources[i]
            assert REVIEW_FIELDS <= r.keys() and r['id'] == i, f'{cid}:{i}: incomplete review'
            assert r['decision'] in DECISIONS, f'{cid}:{i}: unknown decision'
            assert re.fullmatch('[a-f0-9]{64}', s['sha256']), f'{cid}:{i}: missing source hash'
            assert s['words_in_selected_file'] > 0
            for resource in e.get('publisher_resources', []):
                web(resource['url'])
            episodes.append(dict(e, key=f'{cid}:{i}', publisher=publisher, review=r, source=s,
                                 decision=r['decision'], review_link=f"{collection['path']}/reviews/{i}.json"))
        for key in ['screening_link', 'scope_link']:
            if collection.get(key):
                local(root, collection[key])
        collections.append(dict(collection, screened=len(screen), reviewed=len(metadata),
                                inventory_range=publication_range(screen), reviewed_range=publication_range(metadata)))
        screened.extend(screen)
        # The Library lists every high-priority screened item from every source in the same form,
        # except items a later full reading left out (they keep their screening record and the reason).
        for item in screen:
            sc = item.get('screening') or {}
            if sc.get('priority') != 'high':
                continue
            web(item['url'])
            fmt = sc.get('format') or collection['format']
            form = sc.get('form') or FORM_OF_FORMAT.get(fmt.lower())
            assert form in FORMS, f"{cid}:{item['id']}: unknown form for format {fmt!r}"
            if sc.get('in_library') is False:
                assert sc.get('library_note'), f"{cid}:{item['id']}: left out without a reason"
                # Read in full and left out: not a Library item, but the page says that it exists and why it is not here.
                left_out.append({
                    'key': f"{cid}:{item['id']}", 'title': item.get('title') or '', 'url': item['url'],
                    'published_at': item.get('published_at'), 'duration_seconds': item.get('duration_seconds'),
                    'source': collection['name'], 'source_id': cid, 'form': form,
                    'speaker': sc.get('speaker') or sc.get('person') or '', 'rating': sc.get('full_reading') or '',
                    'note': sc['library_note'], 'about': sc.get('publisher_promise') or '',
                    'core': list(sc.get('core_ideas') or [])})
                continue
            backlog.append({
                'key': f"{cid}:{item['id']}", 'title': item.get('title') or '', 'url': item['url'],
                'published_at': item.get('published_at'), 'duration_seconds': item.get('duration_seconds'),
                'source': collection['name'], 'source_id': cid, 'format': fmt, 'form': form,
                'speaker': sc.get('speaker') or sc.get('person') or '', 'school': sc.get('school') or '',
                'pillars': sc.get('pillars') or [], 'track': sc.get('track') or 'main',
                'question': sc.get('transcript_question') or '', 'reason': sc.get('screening_reason') or '',
                'caveat': sc.get('caveat') or ''})

    by_key = {e['key']: e for e in episodes}
    assert len(by_key) == len(episodes), 'Duplicate global episode keys'
    # The core ideas and the links from library items to them (optional: a repository without core/ still builds).
    core, links = [], {}
    if (root / 'core/core.json').exists():
        core = [{k: c.get(k) for k in ['id', 'kind', 'tier', 'name', 'statement', 'requires', 'root', 'teaching', 'status_source', 'order']}
                for c in load(root / 'core/core.json')]
        core_ids = {c['id'] for c in core}
        assert len(core_ids) == len(core), 'Duplicate core ids'
        links = load(root / 'core/links.json') if (root / 'core/links.json').exists() else {}
        for key, maps in links.items():
            for m in maps:
                assert m['id'] in core_ids, f'{key}: unknown core id {m["id"]}'
                assert m['relation'] in RELATIONS, f'{key}: unknown relation {m["relation"]}'
    for item in backlog:
        item['core'] = links.get(item['key'], [])
    for item in left_out:
        assert not core or set(item['core']) <= core_ids, f"{item['key']}: unknown core id in core_ideas"
    assert not {i['key'] for i in left_out} & {b['key'] for b in backlog}, 'An item is both in the Library and left out'
    assert set(links) <= {b['key'] for b in backlog}, 'core/links.json names items that are not in the Library'
    payload = {
        'schema_version': 1,
        'collections': collections,
        'summary': {'screened': len(screened), 'reviewed': len(episodes),
                    'decisions': dict(Counter(e['decision'] for e in episodes)),
                    'inventory_range': publication_range(screened), 'reviewed_range': publication_range(episodes)},
        'episodes': episodes, 'backlog': backlog, 'left_out': left_out, 'core': core,
    }
    template = (root / 'scripts/report-template.html').read_text(encoding='utf-8')
    assert template.count('__PAYLOAD__') == 1
    # The page shows the Library, and beside it what was read in full and left out.
    page = {k: payload[k] for k in ['schema_version', 'collections', 'summary', 'backlog', 'left_out', 'core']}
    outputs = {
        root / 'report.json': dump(payload),
        root / 'SOURCES.md': sources_page(collections, backlog),
        root / 'index.html': template.replace('__PAYLOAD__', json.dumps(page, ensure_ascii=False).replace('</', '<\\/')),
    }

    for filename, text in outputs.items():
        assert not re.search(r'/Users/|/private/(?:tmp|var)/|file://', text), f'Local path in {filename}'
    return outputs, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate records and generated files without writing.')
    args = parser.parse_args()
    outputs, payload = build_shared()
    # MLST also has Markdown views of its first filter.
    if any(c['id'] == 'mlst' and c['path'] == 'collections/mlst' for c in payload['collections']):
        archived, _ = build_mlst.build()
        outputs.update(archived)
    stale = [str(p.relative_to(ROOT)) for p, content in outputs.items() if not p.exists() or p.read_text(encoding='utf-8') != content]
    if args.check and stale:
        raise SystemExit('Generated files need rebuilding:\n' + '\n'.join(stale))
    if not args.check:
        for p, content in outputs.items():
            p.write_text(content, encoding='utf-8')
    print(f"{'Checked' if args.check else 'Built'} one Library: {len(payload['collections'])} sources, {len(payload['backlog'])} items, {len(payload['core'])} core ideas.")


if __name__ == '__main__':
    main()
