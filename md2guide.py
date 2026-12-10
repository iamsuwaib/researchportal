#!/usr/bin/env python3
"""Turn a Markdown guide into a site guide: python md2guide.py file.md slug "Title" "Description" Topic"""
import re, html, json, sys, datetime as dt

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![\w*])\*(.+?)\*(?!\w)', r'<em>\1</em>', t)
    t = re.sub(r'(https?://[^\s<]+)', lambda m: f'<a href="{m.group(1)}" rel="noopener" target="_blank">{m.group(1).replace("https://", "").rstrip("/")}</a>', t)
    return t.replace(' — ', ', ').replace('—', ', ')

def convert(lines):
    lines = [l for l in lines if not re.match(r'^\*(Last reviewed|Published by)', l) and l.strip() != '---']
    if lines and lines[0].startswith('# '):
        lines = lines[1:]
    out, i, first = [], 0, True
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1; continue
        if l.startswith('### '): out.append(f'<h3>{inline(l[4:])}</h3>')
        elif l.startswith('## '): out.append(f'<h2>{inline(re.sub(r"^\d+\. ", "", l[3:]))}</h2>')
        elif l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                if not re.match(r'^\|[-:| ]+\|$', lines[i]): rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            h = ''.join(f'<th>{inline(c)}</th>' for c in rows[0])
            b = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in rows[1:])
            out.append(f'<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'); continue
        elif l.startswith('- '):
            items, chk = [], '[ ]' in l
            while i < len(lines) and lines[i].startswith('- '):
                items.append(inline(re.sub(r'^- (\[ \] )?', '', lines[i]))); i += 1
            out.append(f'<ul{" class=\"checklist\"" if chk else ""}>' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>'); continue
        elif re.match(r'^\d+\. ', l):
            items = []
            while i < len(lines) and re.match(r'^\d+\. ', lines[i]):
                items.append(inline(re.sub(r'^\d+\. ', '', lines[i]))); i += 1
            out.append('<ol>' + ''.join(f'<li>{x}</li>' for x in items) + '</ol>'); continue
        else:
            cls = ' class="lead-p"' if first else (' class="note"' if l.startswith('*Editorial') else '')
            out.append(f'<p{cls}>{inline(l)}</p>'); first = False
        i += 1
    return '\n'.join(out)

if __name__ == "__main__":
    src, slug, title, desc, topic = sys.argv[1:6]
    open(f'guides/{slug}.html', 'w').write(convert(open(src, encoding='utf-8').read().splitlines()))
    g = json.load(open('guides/guides.json'))
    g = [x for x in g if x['slug'] != slug] + [{"slug": slug, "title": title, "desc": desc, "updated": dt.date.today().isoformat(), "topic": topic}]
    json.dump(g, open('guides/guides.json', 'w'), indent=1, ensure_ascii=False)
    print("added", slug)
