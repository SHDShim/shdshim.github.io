# Dan Shim Lab Website

This repository hosts the GitHub Pages version of the lab website at
`https://shdshim.github.io/`, with content migration underway from
`https://www.danshimlab.info/`.

## Current structure

This site is now configured for Jekyll so page content can be managed with
Markdown front matter and shared layouts.

- `_config.yml`: Jekyll site configuration
- `_layouts/`: shared page layouts (`default.html`, `home.html`)
- `_includes/`: reusable head and primary navigation includes
- `index.md`, `dan-shim.md`, `people.md`, `research.md`, `publications.md`, `resources.md`: page templates (Liquid + layout structure)
- `_data/home.yml`: homepage text/content data
- `_data/dan_shim.yml`: PI overview/CV/teaching/talks content data
- `_data/people.yml`: people page content data
- `_data/research.yml`: research page content data
- `_data/publications.yml`: publication periods and entries
- `_data/resources.yml`: resources page content data
- `styles.css`: shared site styling

## Local development (Jekyll)

1. Install dependencies:
   - `bundle install`
2. Serve the site locally:
   - `bundle exec jekyll serve`
3. Open:
   - `http://127.0.0.1:4000`

## Content maintenance

- For routine content updates, edit `_data/*.yml` instead of page templates.
- `index.md` reads from `_data/home.yml`.
- `dan-shim*.md` pages read from `_data/dan_shim.yml`.
- `people.md` reads from `_data/people.yml`.
- `research.md` reads from `_data/research.yml`.
- `publications.md` reads from `_data/publications_generated.yml`.
- `resources.md` reads from `_data/resources.yml`.

### CV PDF

The canonical CV is built in the separate LaTeX repository at:

```text
links/my-cv/build/cv-shim.pdf
```

Synchronize it to the website's stable public URL after rebuilding the CV:

```zsh
python scripts/update_cv.py
```

To detect an outdated website copy without changing it, run:

```zsh
python scripts/update_cv.py --check
```

The local `links/my-cv` symlink points to
`/Users/danshim/Git-Workspace/documents-latex/CV`. Treat the linked repository as
read-only; build the CV separately before synchronizing its PDF here.

### Publication generation

The full journal-article list in `links/my-cv` is the primary source. The scripts
follow publication inputs from `cv-shim-publist.tex`, select the full CV branch,
and exclude book chapters and non-peer-reviewed sections. Zotero exports under
`knowledge/` optionally supply missing DOI metadata; they may be incomplete.
Existing website-only citations and supplementary links are retained by default.

```zsh
python scripts/generate_publications.py
python scripts/check_publications.py
python -m unittest discover -s tests
```

The checker checks the active generated YAML by default and exits unsuccessfully
for missing CV articles, duplicate CV articles, incorrect periods, or year order
issues. Zotero omissions are informational. Generation fails before writing when
the CV source is missing or uses unsupported citation macros. To inspect output
without replacing the active website data, use `--output /tmp/publications.yml`
and check it with `python scripts/check_publications.py --website /tmp/publications.yml`.
Review the generated-data diff before publishing. No script builds or edits the CV.

## Preserved old site

The earlier site histories were preserved locally before the reset:

- `archive-dev-2026-03-28`
- `archive-master-2026-03-28`

## Migration approach

The current implementation is a migration from the Google Site into a
maintainable multi-page structure. The next upgrades should be:

- migrate the full people roster
- migrate publication entries with DOI links
- migrate public resources and teaching materials
- add real images, figures, and profile photos
- leave members-only material in authenticated systems
