"""Direct coverage of the bounded reference-facts provider (D-061)."""
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from alx.providers.reference_file import ReferenceError, read_reference


class ReferenceFileTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.home = Path(self.directory.name).resolve()
        home = patch('alx.providers.reference_file.Path.home', return_value=self.home)
        home.start()
        self.addCleanup(home.stop)

    def read(self, path, **arguments):
        return read_reference({'path': str(path), **arguments})

    def test_credentials_are_refused_before_reading(self):
        for name in ('.ssh/id_rsa', '.env', '.env.local', 'tokens.json',
                     'Library/Keychains/login.keychain-db'):
            with self.subTest(name=name), self.assertRaisesRegex(ReferenceError, 'path_denied'):
                self.read(self.home / name)
        secret = self.home / '.env'
        secret.write_text('private')
        alias = self.home / 'reference.txt'
        alias.symlink_to(secret)
        with self.assertRaisesRegex(ReferenceError, 'path_denied'):
            self.read(alias)

    def test_long_text_continues_from_an_offset(self):
        text = self.home / 'long.txt'
        text.write_text('x' * 24000 + 'tail')
        first = self.read(text)
        self.assertTrue(first['truncated'])
        rest = self.read(text, offset=len(first['text']))
        self.assertEqual((rest['text'], rest['truncated']), ('tail', False))
        for offset in (-1, True, '5'):
            with self.subTest(offset=offset), self.assertRaisesRegex(ReferenceError, 'arguments_unusable'):
                self.read(text, offset=offset)
        # A folder pages from an offset too (2 Dec 2026); a picture still refuses one.
        self.assertEqual(self.read(self.home, offset=1)['kind'], 'folder')

    def test_icloud_placeholder_and_text_folder_facts(self):
        cloud = self.home / 'Library/Mobile Documents/com~apple~CloudDocs'
        cloud.mkdir(parents=True)
        placeholder = cloud / '.board.PcbDoc.icloud'
        placeholder.touch()
        for path in (placeholder, cloud / 'board.PcbDoc'):
            self.assertEqual(self.read(path)['kind'], 'not_downloaded')
        text = cloud / 'notes.txt'
        text.write_text('coverlay 0.05 mm')
        self.assertEqual(self.read(text)['text'], 'coverlay 0.05 mm')
        facts = self.read(cloud)
        self.assertEqual(facts['kind'], 'folder')
        self.assertIn({'name': 'notes.txt', 'kind': 'file'}, facts['entries'])

    def test_image_and_zip_entry_facts(self):
        png = b'\x89PNG\r\n\x1a\n' + b'\0' * 8 + struct.pack('>II', 320, 200)
        image = self.home / 'board.png'
        image.write_bytes(png)
        expected = dict(kind='image', media_type='image/png', width=320, height=200)
        self.assertEqual(self.read(image), expected)
        archive = self.home / 'references.zip'
        with zipfile.ZipFile(archive, 'w') as bundle:
            bundle.writestr('board.png', png)
            bundle.writestr('top.gbr', 'X1Y2D01*')
        self.assertEqual(self.read(archive)['entries'], [
            {'name': 'board.png', 'bytes': len(png)}, {'name': 'top.gbr', 'bytes': 8}])
        self.assertEqual(self.read(archive, entry='board.png'), dict(expected, entry='board.png'))
        self.assertEqual(self.read(archive, entry='top.gbr')['text'], 'X1Y2D01*')

    def test_pdf_returns_per_page_text(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
        writer = PdfWriter()
        page = writer.add_blank_page(100, 100)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'),
            NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):
            DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
        stream = DecodedStreamObject()
        stream.set_data(b'BT /F1 12 Tf (Coverlay) Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
        pdf = self.home / 'report.pdf'
        with pdf.open('wb') as output:
            writer.write(output)
        facts = self.read(pdf)
        self.assertEqual(facts['kind'], 'pdf')
        self.assertEqual(facts['page_count'], 1)
        self.assertEqual(facts['pages'][0]['page'], 1)
        self.assertIn('Coverlay', facts['pages'][0]['text'])
        # 15 Nov: a later page of a long datasheet could not be reached; an
        # offset continues PDF text as it does plain text.
        later = self.read(pdf, offset=3)
        self.assertEqual(later['pages'][0]['text'], 'erlay')
        done = self.read(pdf, offset=len(facts['pages'][0]['text']))
        self.assertEqual((done['pages'], done['truncated']), ([], False))
        self.assertFalse(facts['truncated'])

    def test_pdf_reading_stops_at_a_cut_page_and_carries_on_after_it(self):
        """Review of #247: later pages followed a page cut at 4000 characters, and the next offset
        then skipped that page's unread rest."""
        from unittest.mock import patch
        long_page, second = 'A' * 6000, 'B' * 4000
        pages = [type('P', (), {'extract_text': (lambda self, t=t: t), 'get': (lambda self, k, d=None: []),
                                'get_contents': (lambda self: None)})() for t in (long_page, second)]
        reader = type('R', (), {'pages': pages})()
        pdf = self.home / 'long.pdf'
        pdf.write_bytes(b'%PDF-1.4 stand-in')
        with patch('pypdf.PdfReader', return_value=reader):
            first = self.read(pdf)
            read = ''.join(p['text'] for p in first['pages'])
            self.assertEqual((len(first['pages']), first['next_offset']), (1, 4000))
            rest = self.read(pdf, offset=first['next_offset'])
            read += ''.join(p['text'] for p in rest['pages'])
            while rest['truncated']:
                rest = self.read(pdf, offset=rest['next_offset'])
                read += ''.join(p['text'] for p in rest['pages'])
        self.assertEqual(read, long_page + second)



class LongFolders(unittest.TestCase):
    setUp, read = ReferenceFileTests.setUp, ReferenceFileTests.read

    def test_a_long_folder_is_sorted_paged_and_searched(self) -> None:
        """2 Dec 2026: her datasheet folder holds 386 files; she saw only one unsorted page of it."""
        folder = self.home / "Datasheets"
        folder.mkdir()
        for number in range(450):
            (folder / ("part-%03d.pdf" % (449 - number))).write_bytes(b"%PDF-")
        (folder / "MP2723AGQC-0000-P-1a2b3c4d5e.pdf").write_bytes(b"%PDF-")
        first = self.read(folder)
        self.assertEqual((first["total"], len(first["entries"]), first["next_offset"]), (451, 200, 200))
        self.assertEqual(first["entries"][0]["name"], "MP2723AGQC-0000-P-1a2b3c4d5e.pdf")
        last = self.read(folder, offset=400)
        self.assertEqual((len(last["entries"]), last["truncated"], "next_offset" in last), (51, False, False))
        found = self.read(folder, match="mp-2723")
        self.assertEqual([e["name"] for e in found["entries"]], ["MP2723AGQC-0000-P-1a2b3c4d5e.pdf"])
