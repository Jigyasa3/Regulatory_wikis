"""End-to-end content and navigation checks using only the standard library."""
from collections import Counter
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('converter', ROOT / 'scripts/docx_to_wiki.py')
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids, self.links, self.text = [], [], []
        self.tables = 0
        self.in_main = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'a':
            self.links.append(attrs.get('href', ''))
        if tag == 'table':
            self.tables += 1
        if tag == 'main':
            self.in_main = True

    def handle_endtag(self, tag):
        if tag == 'main':
            self.in_main = False

    def handle_data(self, data):
        if self.in_main:
            self.text.append(data)


class ConverterTest(unittest.TestCase):
    def test_gems_content_and_navigation(self):
        with tempfile.TemporaryDirectory() as temp:
            out = converter.convert(ROOT / 'sources/GEMs wiki.docx', Path(temp) / 'index.html', ROOT / 'config/gems-headings.json')
            page = Page(out.read_text())
            self.assertEqual(page.tables, 2)
            self.assertEqual(len(page.ids), len(set(page.ids)))
            for link in page.links:
                if link.startswith('#'):
                    self.assertIn(link[1:], page.ids)
            ast = json.loads(converter.run_pandoc([str(ROOT / 'sources/GEMs wiki.docx'), '-t', 'json']))
            visible = ''.join(''.join(page.text).split())
            # Check every source text run, including all table cells.
            def check(node):
                if isinstance(node, dict):
                    if node.get('t') == 'Str':
                        self.assertIn(''.join(node['c'].split()), visible)
                    if node.get('t') == 'Link':
                        self.assertIn(node['c'][2][0], page.links)
                    check(node.get('c', []))
                elif isinstance(node, list):
                    for child in node:
                        check(child)
            check(ast['blocks'])

    def test_standard_headings_title_and_duplicate_sections(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'sample.docx'
            subprocess.run(['pandoc', '-f', 'markdown', '-o', str(source)],
                           input='---\ntitle: Example\n---\n\n# Repeated\n\nFirst body.\n\n# Repeated\n\nSecond body.\n', text=True, check=True)
            out = converter.convert(source, Path(temp) / 'sample.html')
            html = out.read_text()
            self.assertIn('<h1>Example</h1>', html)
            self.assertIn('<h2 id="repeated">', html)
            self.assertIn('<h2 id="repeated-2">', html)
            self.assertIn('First body.', html)
            self.assertIn('Second body.', html)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            converter.convert(ROOT / 'missing.docx', ROOT / 'docs/index.html')


if __name__ == '__main__':
    unittest.main()
