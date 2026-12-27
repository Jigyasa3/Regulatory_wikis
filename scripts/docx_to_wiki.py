#!/usr/bin/env python3
"""Convert a Word document into a self-contained Wikipedia-style HTML article."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parent.parent


def plain(node):
    if isinstance(node, list):
        return ''.join(plain(item) for item in node)
    if isinstance(node, dict):
        if node.get('t') == 'Str':
            return node['c']
        if node.get('t') in ('Space', 'SoftBreak', 'LineBreak'):
            return ' '
        if node.get('t') in ('Link', 'Image'):
            return plain(node['c'][1])
        if node.get('t') in ('Code', 'Math'):
            return node['c'][-1]
        return plain(node.get('c', []))
    return ''


def run_pandoc(args, **kwargs):
    return subprocess.run(['pandoc', *args], check=True, text=True,
                          capture_output=True, **kwargs).stdout


def convert(source, output, heading_map=None, title=None):
    if not shutil.which('pandoc'):
        raise ValueError('Pandoc is required. See README.md for installation instructions.')
    source, output = Path(source).resolve(), Path(output).resolve()
    if source.suffix.lower() != '.docx' or not source.is_file():
        raise ValueError('Input must be an existing .docx file.')
    if output.suffix.lower() != '.html':
        raise ValueError('Output must end in .html.')
    headings = json.loads(Path(heading_map).read_text()) if heading_map else {}
    if not isinstance(headings, dict) or any(type(v) is not int or not 2 <= v <= 6 for v in headings.values()):
        raise ValueError('Heading map must map exact heading text to levels 2 through 6.')
    with tempfile.TemporaryDirectory(prefix='docx-wiki-') as temp:
        # Extract locally and embed media in the result. No image sidecar is needed.
        ast = json.loads(run_pandoc([str(source), '-f', 'docx', '-t', 'json',
                                    '--extract-media', temp]))
        title_nodes = None
        if ast.get('meta', {}).get('title'):
            document_title = plain(ast['meta']['title'])
        elif ast['blocks'] and ast['blocks'][0]['t'] in ('Para', 'Header'):
            first = ast['blocks'].pop(0)
            title_nodes = first['c'][2] if first['t'] == 'Header' else first['c']
            document_title = plain(title_nodes)
        else:
            document_title = source.stem
        # An explicit title keeps a different first paragraph in the article.
        if title and title_nodes and title != document_title:
            ast['blocks'].insert(0, {'t': 'Para', 'c': title_nodes})
        article_title = title or document_title
        ast['meta']['title'] = {'t': 'MetaString', 'c': article_title}
        seen = Counter()

        def promote(block):
            kind = block['t']
            inline = None
            if kind in ('Para', 'Plain'):
                inline = block['c']
            elif kind in ('OrderedList', 'BulletList'):
                items = block['c'][1] if kind == 'OrderedList' else block['c']
                if len(items) == 1 and len(items[0]) == 1 and items[0][0]['t'] in ('Para', 'Plain'):
                    inline = items[0][0]['c']
            if inline is not None and plain(inline).strip() in headings:
                block = {'t': 'Header', 'c': [headings[plain(inline).strip()], ['', [], []], inline]}
            elif kind == 'Header':
                # Reserve h1 for the article title; Word Heading 1 starts a section.
                block['c'][0] = min(6, block['c'][0] + 1)
            if block['t'] == 'Header':
                label = plain(block['c'][2])
                slug = re.sub(r'[^\w-]+', '-', unicodedata.normalize('NFKC', label).lower()).strip('-') or 'section'
                seen[slug] += 1
                block['c'][1][0] = slug + (f'-{seen[slug]}' if seen[slug] > 1 else '')
            return block

        ast['blocks'] = [promote(block) for block in ast['blocks']]
        html = run_pandoc(['-f', 'json', '-t', 'html5', '--standalone', '--toc',
                           '--toc-depth=6', '--embed-resources', '--wrap=none',
                           '--template', str(ROOT / 'templates/wiki.html'),
                           '--metadata', 'lang=en'], input=json.dumps(ast))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding='utf-8')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Word .docx file; first paragraph becomes the title unless Word has a Title style')
    parser.add_argument('--output', '-o', type=Path, default=ROOT / 'docs/index.html')
    parser.add_argument('--headings', type=Path, help='JSON mapping unstyled headings to HTML levels 2–6')
    parser.add_argument('--title', help='Override the article title')
    args = parser.parse_args()
    try:
        result = convert(args.input, args.output, args.headings, args.title)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f'Conversion failed: {getattr(exc, "stderr", None) or exc}', file=sys.stderr)
        return 1
    print(f'Created {result}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
