"""Regression checks for CV authority and lossless publication coverage."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from cv_publications import full_cv_branch, latex_html, load_cv_publications, matches
from generate_publications import generate_data
from publication_utils import extract_year, selected_zotero_items
from update_cv import DEFAULT_SOURCE, REPOSITORY_ROOT


class CVPublicationsTest(unittest.TestCase):
    def fixture(self, root):
        research = root / 'content/research'
        research.mkdir(parents=True)
        (root / 'cv-shim-publist.tex').write_text(
            r'\input{content/research/publications-generated-wrapper.tex}')
        (research / 'publications-generated-wrapper.tex').write_text(
            r'\ifdefined\shortcv\input{content/research/missing-short.tex}'
            r'\else\input{content/research/publications-generated.tex}\fi'
            r'\input{content/research/publications-other.tex}')
        (research / 'publications-generated.tex').write_text(
            r'\begin{etaremune}' '\n'
            r'\item \textbf{A. Author}\textsuperscript{\,PI}.'
            r'\newblock Water in {Fe$_2$O$_3$}.'
            r'\newblock Journal, \doi{10.1016/j.epsl.2020.12345}, 2021.'
            r'\mynoteA{0cm}{Ignored later note.}' '\n'
            r'\item B. Author. \newblock No DOI article.'
            r'\newblock Journal, 1994.'
            r'\end{etaremune}')
        return load_cv_publications(root)

    def test_active_full_inputs_and_citation_conversion(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = self.fixture(Path(directory))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['year'], 2021)  # Not the year in its DOI.
        self.assertIn('Fe<sub>2</sub>O<sub>3</sub>', rows[0]['entry_html'])
        self.assertIn('<sup>PI</sup>', rows[0]['entry_html'])
        self.assertNotIn('Ignored', rows[0]['entry_html'])
        self.assertEqual(rows[1]['doi'], '')

    def test_cv_only_records_survive_without_zotero(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = self.fixture(Path(directory))
        data = generate_data(rows, {}, [], {})
        self.assertEqual(sum(len(p['entries_html']) for p in data['periods']), 2)

    def test_cv_metadata_overrides_existing_and_zotero(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = self.fixture(Path(directory))
        old = {'periods': [{'label': '2020-present', 'entries_html': [
            'Wrong title. Journal, 2020. <a href="https://doi.org/10.1016/j.epsl.2020.12345">DOI</a>'
            ' <a href="https://example.org/news">Press coverage</a>'
        ]}]}
        zotero = [{"title_norm": rows[0]['title_norm'], "year": 2021,
                   "doi": "10.9999/conflicting-doi", "title": "Wrong metadata"}]
        data = generate_data(rows, old, zotero, {})
        text = data['periods'][0]['entries_html'][0]
        self.assertIn('Water in', text)
        self.assertNotIn('Wrong title', text)
        self.assertNotIn('conflicting-doi', text)
        self.assertIn('Press coverage', text)
        self.assertEqual(sum(len(p['entries_html']) for p in data['periods']), 2)

    def test_no_doi_matching_does_not_duplicate_legacy(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = self.fixture(Path(directory))
        old = {'periods': [{'entries_html': ['B. Author. No DOI article. Journal, 1994.']}]}
        result = generate_data(rows, old, [], {})
        self.assertEqual(sum(len(p['entries_html']) for p in result['periods']), 2)

    def test_missing_authority_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                load_cv_publications(Path(directory))

    def test_inline_author_initials_do_not_match_other_articles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            (root / 'content/research/publications-generated.tex').write_text(
                r'\item K. Author. First article. Journal, \doi{10.1234/first}, 2024.'
                r'\item K. Another. Second article. Journal, \doi{10.1234/second}, 2024.')
            first, second = load_cv_publications(root)
            self.assertFalse(matches(first, second))

    def test_unsupported_macro_fails(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            latex_html(r'\unknown{citation}')

    def test_unbalanced_conditional_fails(self):
        with self.assertRaises(ValueError):
            full_cv_branch(r'\ifdefined\shortcv missing end')

    def test_html_year_ignores_doi_digits(self):
        self.assertEqual(extract_year('<a href="https://doi.org/10.1073/pnas.1920470117">DOI</a>, 2020.'), 2020)

    def test_optional_zotero_and_list_export(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'library.json'
            with patch('publication_utils.ZOTERO_JSON', path):
                self.assertEqual(selected_zotero_items(), [])
                path.write_text('[]')
                self.assertEqual(selected_zotero_items(), [])

    def test_pdf_default_uses_cv_link(self):
        self.assertEqual(DEFAULT_SOURCE, REPOSITORY_ROOT / 'links/my-cv/build/cv-shim.pdf')


if __name__ == '__main__':
    unittest.main()
