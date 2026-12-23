"""The discovery profile reports every retained or excluded dictionary entry."""
import json
import sqlite3
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from contextlib import closing
from pathlib import Path, PureWindowsPath

from skope import portfolio


class CoverageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / 'Kristal'
        self.folder = self.src / '.kristal/v11/dictionaries'
        self.folder.mkdir(parents=True)
        (self.folder.parent / 'dik.project.json').write_text('{}', encoding='utf-8')
        self.work = Path(tmp.name) / 'work'

    def add(self, filename, language, **updates):
        data = {'artifact_type':'kristal_curated_dictionary', 'language':language,
                'namespace_id':'demo', 'entries':[{'semantic_id':'KQ1','preferred_term':'Example'}]}
        data.update(updates)
        (self.folder / filename).write_text(json.dumps(data), encoding='utf-8')

    def test_locales_and_resume(self):
        for lang in ('fr', 'en', 'fr-CA', 'it', 'ja'):
            self.add(lang+'.json',lang)
        summary = portfolio.inventory(self.src, self.work)
        coverage = summary['dictionary_coverage']
        self.assertEqual(coverage['status'], 'partial')
        self.assertEqual(coverage['supported_languages'], ['fr','en'])
        self.assertEqual(coverage['read'], 5)
        self.assertEqual(coverage['retained'], 2)
        self.assertEqual(coverage['excluded_by_reason'], {'unsupported_language':3})
        self.assertEqual(coverage['by_language']['fr-CA']['excluded'], 1)
        self.assertEqual(summary['lexemes'], coverage['retained'])
        self.assertFalse(summary['canonical_write_authorized'])
        self.assertEqual(summary, portfolio.inventory(self.src, self.work))
        self.assertEqual(summary, json.loads((self.work/'inventory.json').read_bytes()))

    def test_reasons_are_exclusive(self):
        self.add('a.json', 'fr')
        self.add('b.json', 'fr')
        self.add('c.json', 'fr', entries=[None, {'semantic_id':'wrong'}])
        self.add('d.json', 'fr', entries=None)
        self.add('e.json', 'fr', namespace_id='')
        self.add('metadata-fr.json', 'fr')
        coverage = portfolio.inventory(self.src, self.work)['dictionary_coverage']
        self.assertEqual(coverage['invalid_lists'], 1)
        self.assertEqual(coverage['excluded_by_reason'], {
            'invalid_entry':2, 'invalid_namespace':1, 'duplicate':1, 'metadata_disabled':1})
        self.assertEqual(coverage['read'], coverage['retained']+coverage['excluded'])
        self.assertEqual(coverage['retained'], 1)

    def test_unique_metadata_directory_zip_and_explicit_inclusion(self):
        self.add('metadata-fr.json', 'fr')
        self.add('other.json', 'en')
        archive = self.src.with_suffix('.zip')
        with zipfile.ZipFile(archive, 'w') as z:
            for file in self.src.rglob('*.json'):
                z.write(file, file.relative_to(self.src.parent).as_posix())
        for source in (self.src, archive):
            for include in (False, True):
                with self.subTest(source=source, include=include):
                    work = self.work / ('zip' if source.is_file() else 'folder') / str(include)
                    summary = portfolio.inventory(source, work, include_metadata=include)
                    self.assertEqual(summary['lexemes'], 2 if include else 1)
                    self.assertEqual(summary['dictionary_coverage']['excluded_by_reason'],
                                     {} if include else {'metadata_disabled': 1})
                    self.assertEqual(summary, portfolio.inventory(source, work, include_metadata=include))
                    with closing(sqlite3.connect(work/'portfolio.sqlite')) as db:
                        for name, in db.execute('SELECT source FROM lexeme'):
                            self.assertNotIn('\\', name)

    def test_windows_relative_path_and_legacy_resume(self):
        self.add('metadata-fr.json', 'fr')
        relative = Path.relative_to
        def windows_name(path, *args, **kwargs):
            return PureWindowsPath(relative(path, *args, **kwargs))
        with patch.object(Path, 'relative_to', windows_name):
            names = [name for _, name, _ in portfolio._source(self.src) if name]
        self.assertEqual(names, ['.kristal/v11/dictionaries/metadata-fr.json'])
        summary = portfolio.inventory(self.src, self.work)
        dbfile = self.work/'portfolio.sqlite'
        with closing(sqlite3.connect(dbfile)) as db:
            db.execute("DELETE FROM setting WHERE key='dictionary_path_style'")
            db.commit()
        original = dbfile.read_bytes()
        with patch.object(portfolio, 'os', wraps=portfolio.os) as win_os:
            win_os.name = 'nt'
            with self.assertRaisesRegex(ValueError, 'NEW working folder'):
                portfolio.inventory(self.src, self.work)
        self.assertEqual(original, dbfile.read_bytes())
        self.assertEqual(summary, portfolio.status(self.work))

    def test_older_state_is_not_rewritten_or_assumed_complete(self):
        self.add('a.json','fr')
        summary = portfolio.inventory(self.src,self.work)
        self.assertEqual(summary['dictionary_coverage']['status'], 'complete')
        with closing(sqlite3.connect(self.work/'portfolio.sqlite')) as db:
            db.execute("DELETE FROM setting WHERE key='dictionary_coverage'")
            db.commit()
        legacy = portfolio.inventory(self.src,self.work)
        self.assertEqual(legacy['dictionary_coverage']['status'], 'not_recorded')
        self.assertEqual(legacy['lexemes'], 1)
