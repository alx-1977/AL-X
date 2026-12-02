"""Datasheets fetched by part number through Nexar and DigiKey (2026-11-13)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from alx.providers.datasheet_fetch import DatasheetError, fetch_datasheet  # noqa: E402

PDF = b"%PDF-1.7 a datasheet"


class SimpleError(Exception):
    def __init__(self, detail):
        super().__init__(detail)
        self.detail = detail


class Stand:
    """The internet, as far as these tests need it."""

    def __init__(self, nexar_answers, digikey=None, files=None, product=None, maker="Wurth Elektronik"):
        self.nexar_answers, self.digikey, self.files = list(nexar_answers), digikey, files or {}
        self.product, self.maker = product, maker
        self.fetched, self.asked = [], []

    def post(self, url, data=None, json=None, headers=None):
        if "token" in url:
            return SimpleNamespace(json=lambda: {"access_token": "t"})
        answer = self.nexar_answers.pop(0)
        return SimpleNamespace(json=lambda: answer)

    def get(self, url, headers=None):
        # Only the DigiKey API is read through the client.
        assert "productdetails" in url, url
        self.asked.append(url)
        number = self.product or url.split("/search/")[1].split("/productdetails")[0]
        from urllib.parse import unquote
        return SimpleNamespace(status_code=200, json=lambda: {"Product": {
            "DatasheetUrl": self.digikey, "ManufacturerProductNumber": unquote(number),
            "Manufacturer": {"Name": self.maker}}})

    def download(self, url):
        """The guarded web path: a document or a refusal."""
        self.fetched.append(url)
        if url not in self.files:
            raise SimpleError("status 403")
        return self.files[url]


def part(mpn, url):
    return {"data": {"supSearchMpn": {"results": [{"part": {
        "mpn": mpn, "manufacturer": {"name": "Wurth Elektronik"}, "bestDatasheet": {"url": url},
        "documentCollections": []}}]}}}


class FetchDatasheetTests(unittest.TestCase):
    def setUp(self) -> None:
        from alx.providers import datasheet_fetch
        datasheet_fetch._NEXAR_SPENT.clear()  # each test's keys start fresh

    tearDown = setUp

    def test_the_second_nexar_key_is_tried_and_octopart_copy_kept(self) -> None:
        stand = Stand([{"errors": [{"message": "You have exceeded your part limit of 0."}]},
                       part("691325110002", "https://datasheet.octopart.com/691325110002.pdf")],
                      files={"https://datasheet.octopart.com/691325110002.pdf": PDF})
        with tempfile.TemporaryDirectory() as folder:
            result = fetch_datasheet("691325110002", "Würth", Path(folder), client=stand,
                                     nexar=[("main", "s"), ("eval", "s")], digikey=None,
                                     download=stand.download)
            self.assertEqual(result["source"], "nexar")
            self.assertEqual(Path(result["path"]).read_bytes(), PDF)
            self.assertIn("part limit of 0", result["tried"][0]["result"])
            # Saved once, then found again without asking anyone.
            again = fetch_datasheet("691325110002", "Würth", Path(folder), client=Stand([]), nexar=[], digikey=None,
                                    download=stand.download)
            self.assertEqual(again["source"], "already saved")

    def test_a_page_that_is_not_a_pdf_is_refused_and_nexar_is_next(self) -> None:
        stand = Stand([part("ABC", "https://datasheet.octopart.com/abc.pdf")], digikey="//www.maker.com/abc.html",
                      files={"https://www.maker.com/abc.html": b"<html>", "https://datasheet.octopart.com/abc.pdf": PDF})
        with tempfile.TemporaryDirectory() as folder:
            result = fetch_datasheet("ABC", "", Path(folder), client=stand, nexar=[("k", "s")], digikey=("id", "s"),
                                     download=stand.download)
            self.assertEqual((result["source"], result["url"]), ("nexar", "https://datasheet.octopart.com/abc.pdf"))
            self.assertEqual(result["tried"][0]["result"], "not a PDF")

    def test_an_unreadable_record_is_a_miss_not_a_failure(self) -> None:
        """Review of #243: a record cut short by a stop must not block the part for good."""
        with tempfile.TemporaryDirectory() as folder:
            stand = Stand([], digikey="https://cdn.example.com/a.pdf", files={"https://cdn.example.com/a.pdf": PDF})
            first = fetch_datasheet("ABC", "", Path(folder), client=stand, nexar=[], digikey=("id", "s"),
                                    download=stand.download)
            Path(first["path"]).with_suffix(".json").write_text('{"part_num')
            again = fetch_datasheet("ABC", "", Path(folder), client=stand, nexar=[], digikey=("id", "s"),
                                    download=stand.download)
            self.assertEqual(again["source"], "digikey")
            self.assertEqual(json.loads(Path(again["path"]).with_suffix(".json").read_text())["part_number"], "ABC")
            self.assertFalse(list(Path(folder).glob("*.part")))

    def test_digikey_comes_first_and_nexar_is_not_asked_when_it_works(self) -> None:
        """Friedl, 13 Nov: Nexar's allowance is small and its paid plan is not an option."""
        stand = Stand([], digikey="https://cdn.example.com/abc.pdf",
                      files={"https://cdn.example.com/abc.pdf": PDF})
        with tempfile.TemporaryDirectory() as folder:
            result = fetch_datasheet("ABC", "", Path(folder), client=stand, nexar=[("k", "s")],
                                     digikey=("id", "s"), download=stand.download)
        self.assertEqual(result["source"], "digikey")
        self.assertEqual(stand.nexar_answers, [])   # Nexar never asked

    def test_nothing_found_says_what_was_tried(self) -> None:
        stand = Stand([part("XYZ", "https://www.we-online.com/xyz.pdf")], digikey="https://www.we-online.com/xyz.pdf")
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(DatasheetError) as caught:
            fetch_datasheet("XYZ", "", Path(folder), client=stand, nexar=[("k", "s")], digikey=("id", "s"),
                                     download=stand.download)
        self.assertEqual(caught.exception.code, "not_found")
        self.assertIn("status 403", caught.exception.detail)

    def test_digikey_must_return_the_part_and_maker_asked_for(self) -> None:
        """Review of #243: another maker's part with the same number never wins."""
        stand = Stand([part("LM317", "https://datasheet.octopart.com/lm317.pdf")],
                      digikey="https://cdn.example.com/other.pdf", maker="Other Maker",
                      files={"https://cdn.example.com/other.pdf": PDF, "https://datasheet.octopart.com/lm317.pdf": PDF})
        with tempfile.TemporaryDirectory() as folder:
            result = fetch_datasheet("LM317", "Würth", Path(folder), client=stand, nexar=[("k", "s")],
                                     digikey=("id", "s"), download=stand.download)
        self.assertEqual(result["source"], "nexar")
        self.assertIn("no matching product", result["tried"][0]["result"])

    def test_suffixes_are_one_path_segment_and_look_alike_numbers_get_their_own_files(self) -> None:
        """Review of #243: /NOPB and #PBF stay in the part number; ABC/1 and ABC_1 never share a file."""
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for number in ("LM317T/NOPB", "LM317T_NOPB"):
                stand = Stand([], digikey="https://cdn.example.com/%s.pdf" % len(paths),
                              files={"https://cdn.example.com/%s.pdf" % len(paths): PDF + number.encode()})
                result = fetch_datasheet(number, "", Path(folder), client=stand, nexar=[], digikey=("id", "s"),
                                         download=stand.download)
                paths.append(result["path"])
                if number == "LM317T/NOPB":
                    self.assertIn("LM317T%2FNOPB/productdetails", stand.asked[0])
            self.assertNotEqual(paths[0], paths[1])
            self.assertTrue(Path(paths[0]).read_bytes().endswith(b"LM317T/NOPB"))

    def test_empty_answers_are_explained(self) -> None:
        """Review of #243: no matching part is said, not left blank."""
        stand = Stand([{"data": {"supSearchMpn": {"results": []}}}], digikey="")
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(DatasheetError) as caught:
            fetch_datasheet("NOPE", "", Path(folder), client=stand, nexar=[("k", "s")], digikey=("id", "s"),
                            download=stand.download)
        self.assertIn("no datasheet link", caught.exception.detail)
        self.assertIn("no matching part", caught.exception.detail)

    def test_another_part_with_a_similar_number_is_not_taken(self) -> None:
        stand = Stand([part("691325110002B", "https://datasheet.octopart.com/other.pdf")],
                      files={"https://datasheet.octopart.com/other.pdf": PDF})
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(DatasheetError):
            fetch_datasheet("691325110002", "", Path(folder), client=stand, nexar=[("k", "s")], digikey=None, download=stand.download)


class FamilyNumberTests(unittest.TestCase):
    """19 Nov 2026: "74LVC1G123" is a family (several makers and packages); DigiKey's exact lookup
    answered 404 and the board agent was told only "not found". The parts DigiKey lists come back,
    each with maker and package, for AL/X to choose the exact one."""

    def test_a_family_number_returns_the_parts_with_their_packages(self) -> None:
        class DigiKey:
            def post(self, url, data=None, json=None, headers=None):
                if "token" in url:
                    return SimpleNamespace(json=lambda: {"access_token": "t"})
                assert url.endswith("/search/keyword") and json["Keywords"] == "74LVC1G123", url
                return SimpleNamespace(status_code=200, json=lambda: {"Products": [
                    {"ManufacturerProductNumber": "SN74LVC1G123DCUR", "Manufacturer": {"Name": "Texas Instruments"},
                     "Description": {"ProductDescription": "IC MONOSTABLE 8VSSOP"}, "DatasheetUrl": "//ti.com/a.pdf",
                     "Parameters": [{"ParameterText": "Supplier Device Package", "ValueText": "8-VSSOP"}]},
                    {"ManufacturerProductNumber": "74LVC1G123GD,125", "Manufacturer": {"Name": "Nexperia USA Inc."},
                     "Description": {"ProductDescription": "IC MONOSTABLE 8XSON"}, "DatasheetUrl": "",
                     "Parameters": [{"ParameterText": "Package / Case", "ValueText": "8-XFDFN"}]}]})

            def get(self, url, headers=None):
                return SimpleNamespace(status_code=404, json=lambda: {})

        with tempfile.TemporaryDirectory() as folder, self.assertRaises(DatasheetError) as raised:
            fetch_datasheet("74LVC1G123", "", Path(folder), client=DigiKey(), nexar=[], digikey=("id", "s"),
                            download=lambda url: b"")
        self.assertEqual(raised.exception.code, "ambiguous_part")
        self.assertEqual([(c["part_number"], c["package"]) for c in raised.exception.candidates],
                         [("SN74LVC1G123DCUR", "8-VSSOP"), ("74LVC1G123GD,125", "8-XFDFN")])
        self.assertTrue(raised.exception.candidates[0]["has_datasheet"])

    def test_exact_matches_are_listed_too(self) -> None:
        class DigiKey:
            def post(self, url, data=None, json=None, headers=None):
                if "token" in url:
                    return SimpleNamespace(json=lambda: {"access_token": "t"})
                return SimpleNamespace(status_code=200, json=lambda: {"ExactMatches": [
                    {"ManufacturerProductNumber": "BAT54WS-7-F", "Manufacturer": {"Name": "Diodes Incorporated"},
                     "Description": {"ProductDescription": "DIODE SCHOTTKY 30V SOD323"}, "DatasheetUrl": "x",
                     "Parameters": [{"ParameterText": "Supplier Device Package", "ValueText": "SOD-323"}]}],
                    "Products": []})

            def get(self, url, headers=None):
                return SimpleNamespace(status_code=404, json=lambda: {})

        with tempfile.TemporaryDirectory() as folder, self.assertRaises(DatasheetError) as raised:
            fetch_datasheet("BAT54WS", "", Path(folder), client=DigiKey(), nexar=[], digikey=("id", "s"),
                            download=lambda url: b"")
        self.assertEqual([c["part_number"] for c in raised.exception.candidates], ["BAT54WS-7-F"])

class JlcCopyTests(unittest.TestCase):
    def test_a_part_only_jlc_stocks_comes_from_jlcs_own_copy(self) -> None:
        """2 Dec: SS24FL (Shikues), TPMEG2020EPK and the JSMSEMI 74LV1T34 are not at DigiKey."""
        link = "https://jlc-prod-smt.oss-eu-central-1.aliyuncs.com/smtDataManualFile/1-C111630.pdf?sig=x"
        stand = Stand([], files={link: PDF})
        listings = [{"lcsc": "C111630", "mpn": "SS24FL", "datasheet": link},
                    {"lcsc": "C999", "mpn": "SS24FL", "datasheet": "https://elsewhere/other.pdf"}]
        searched = []

        def search(keyword):
            searched.append(keyword)
            return listings
        with tempfile.TemporaryDirectory() as folder:
            result = fetch_datasheet("SS24FL", "Shikues", Path(folder), client=stand, nexar=[], digikey=None,
                                     download=stand.download, lcsc="C111630", jlc_search=search)
            self.assertEqual((result["source"], result["url"]), ("jlc", link))
            self.assertEqual(searched, ["C111630"])
            self.assertEqual(Path(result["path"]).read_bytes(), PDF)
            with self.assertRaises(DatasheetError):
                fetch_datasheet("SS26FL", "Shikues", Path(folder), client=stand, nexar=[], digikey=None,
                                download=stand.download, lcsc="C5", jlc_search=search)

if __name__ == "__main__":
    unittest.main()
