# Regulatory Wikis

Wikipedia-style reference articles converted from Word documents.

**[Read the GEMs regulation article](https://Jigyasa3.github.io/Regulatory_wikis/)**

The link becomes available after GitHub Pages is enabled and its first deployment finishes.

## Convert a Word document

Install Python 3.9 or newer and [Pandoc](https://pandoc.org/installing.html) 3 or newer. No Python packages are required. On macOS with Homebrew, use `brew install pandoc`.

From the repository directory, run:

```sh
python3 scripts/docx_to_wiki.py "sources/GEMs wiki.docx" \
  --headings config/gems-headings.json \
  --output docs/index.html
```

Open `docs/index.html` in your browser to preview. Conversion is manual: editing a Word file does not change the published article until you run the script and commit the generated HTML.

For another document:

```sh
python3 scripts/docx_to_wiki.py "sources/Another document.docx" \
  --output docs/another-article.html
```

Add a link to that article from this README. Its published address will be `https://Jigyasa3.github.io/Regulatory_wikis/another-article.html`.

## Prepare documents

- Use Word's Title style for the article title. Otherwise the first paragraph becomes the title. `--title "My title"` overrides it while keeping a different first paragraph in the article.
- Use Word Heading 1, Heading 2, etc. for sections. These become HTML levels 2, 3, etc., with an automatically linked contents list.
- For existing documents with unstyled headings, supply `--headings` with a JSON object mapping exact heading text to HTML levels 2–6. The supplied GEMs mapping also recognizes single-item lists used as headings.
- Existing wording, tables, hyperlinks, inline formatting, lists, footnotes, and supported embedded images pass through Pandoc. Word page layout, text boxes, fields, and complex drawings may not translate exactly; review each result before publishing. Conversion does not research or verify claims.
- Duplicate section labels receive distinct navigation anchors. Images are embedded in the HTML, so it can be previewed offline.

## Publish with GitHub Pages

1. Commit and push this repository's files to `main`.
2. Open **Settings → Pages → Build and deployment**.
3. Choose **Deploy from a branch**, branch **main**, folder **/docs**, then Save.
4. Wait for GitHub's Pages deployment to finish, then open the article link above.

To update the article, rerun the converter, review `docs/index.html`, then commit and push the changed source and HTML. GitHub deploys committed HTML; it does not run the converter.

## Files

| Path | Purpose |
| --- | --- |
| `sources/GEMs wiki.docx` | Original source document |
| `scripts/docx_to_wiki.py` | Reusable manual conversion command |
| `config/gems-headings.json` | Heading rules for the GEMs document |
| `templates/wiki.html` | Responsive article design and contents navigation |
| `docs/index.html` | Generated GitHub Pages article |

Run converter checks with `python3 -m unittest discover -s tests` (requires Pandoc).
