# Eryndor Atlas

Local, offline reference site generated from the canonical Markdown lore.

## View the atlas

Run `python build_atlas.py` from the project directory, then open
`output/index.html` in your browser. No server, internet access or third-party
Python packages are required.

## Update the content

- Edit or add Markdown files in `references/`.
- Add images to `images/`. Matching `emblem-<nation>.png`,
  `map-<nation>.png` and `character-<name>.jpg` filenames are discovered
  automatically (other common image formats work too).
- Adjust page associations, alternate image filenames and related articles
  in `atlas.json`.
- Run `python build_atlas.py` again, or use `python build_atlas.py --watch` to
  rebuild on source changes. Refresh the browser to see updates.

The generator discovers articles by filename prefix (such as `nation-`,
`character-`, `religion-`), extracts the first Markdown heading as the page
title, and generates navigation, contents links, map and article indexes, and
an offline search index. It does not interpret or rewrite lore. Unchanged
generated files are not rewritten.

## Layout

- `build_atlas.py`: page discovery and generation.
- `atlas_markdown.py`: lightweight Markdown renderer supporting the current
  lore's headings, paragraphs, inline formatting, links, lists and tables;
  not a complete CommonMark implementation.
- `templates/`: reusable HTML layouts.
- `assets/`: CSS and browser-side search/navigation.
- `atlas.json`: presentation configuration, not lore.
- `output/`: self-contained generated site, including copies of its images
  and assets. Do not edit generated pages directly.
