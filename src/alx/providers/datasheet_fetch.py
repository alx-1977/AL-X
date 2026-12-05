"""A part's datasheet, fetched by part number (2026-11-13).

During the FireFli library audit AL/X could not download ten Würth datasheets:
Würth's site refuses automated downloads. Nexar (Octopart) keeps its own
copy of most datasheets and returns its link for a part number; DigiKey's
product service returns the manufacturer's link. DigiKey is asked first and
Nexar only when that gives no PDF: Nexar's allowance is small. Each link is fetched as a
plain request - never disguised as a browser - and kept only when it is a
real PDF. The file goes to her own storage, so no approval is needed.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import uuid
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.parse import quote

MAX_PDF_BYTES = 60_000_000
_SAFE = re.compile(r"[^A-Za-z0-9._+-]+")

NEXAR_TOKEN = "https://identity.nexar.com/connect/token"
NEXAR_API = "https://api.nexar.com/graphql"
DIGIKEY_TOKEN = "https://api.digikey.com/v1/oauth2/token"
DIGIKEY_DETAILS = "https://api.digikey.com/products/v4/search/{}/productdetails"
DIGIKEY_KEYWORD = "https://api.digikey.com/products/v4/search/keyword"
NEXAR_QUERY = ("query($q:String!){supSearchMpn(q:$q, limit:3){results{part{mpn manufacturer{name} "
               "bestDatasheet{url} documentCollections{name documents{name url}}}}}}")


class DatasheetError(Exception):
    def __init__(self, code: str, detail: str = "", candidates: list | None = None) -> None:
        super().__init__(code)
        self.code, self.detail, self.candidates = code, detail, list(candidates or ())


def _digikey_candidates(client: Any, token: str, client_id: str, part: str, manufacturer: str) -> list[dict]:
    """Parts DigiKey lists for a number that is not one exact part (19 Nov 2026: "74LVC1G123" is
    a family: several makers and packages). Each with maker, package and description, so AL/X
    chooses the exact part; nothing is chosen here."""
    try:
        response = client.post(DIGIKEY_KEYWORD, json={"Keywords": part, "Limit": 25, "Offset": 0},
                               headers={"Authorization": "Bearer %s" % token, "X-DIGIKEY-Client-Id": client_id})
    except Exception:  # noqa: BLE001 - no list is no list
        return []
    if response.status_code != 200:
        return []
    found, seen = [], set()
    try:
        answer = response.json()
    except ValueError:
        return []
    if not isinstance(answer, Mapping):
        return []
    # DigiKey puts parts whose number matches exactly in ExactMatches and the rest in Products
    # (19 Nov 2026: BAT54WS came back as "not found" with its matches in ExactMatches).
    for product in ((answer.get("ExactMatches") or []) + (answer.get("Products") or []))[:40]:
        number = str(product.get("ManufacturerProductNumber", ""))
        if number in seen:
            continue
        seen.add(number)
        maker = str((product.get("Manufacturer") or {}).get("Name", ""))
        if manufacturer and not _same_maker(manufacturer, maker):
            continue
        parameters = {str(p.get("ParameterText", "")): str(p.get("ValueText", ""))
                      for p in product.get("Parameters") or [] if isinstance(p, Mapping)}
        found.append({
            "part_number": str(product.get("ManufacturerProductNumber", "")),
            "manufacturer": maker,
            "package": parameters.get("Supplier Device Package") or parameters.get("Package / Case", ""),
            "description": str((product.get("Description") or {}).get("ProductDescription", ""))[:120],
            "has_datasheet": bool(product.get("DatasheetUrl")),
        })
    return [item for item in found if item["part_number"]]


def _plain(name: str) -> str:
    """A maker's name without accents or punctuation, lower case (Würth = Wurth)."""
    decomposed = unicodedata.normalize("NFKD", name)
    return re.sub(r"[^a-z0-9 ]+", "", "".join(c for c in decomposed if not unicodedata.combining(c)).lower())


def _same_maker(asked: str, found: str) -> bool:
    """Würth and Wurth Elektronik are one maker: compared on the first word, accents aside."""
    first = (_plain(asked).split() or [""])[0]
    return not first or first in _plain(found).split()


_NEXAR_SPENT: set[str] = set()


def _nexar_links(client: Any, credentials: list[tuple[str, str]], part: str,
                 manufacturer: str, tried: list) -> list[str]:
    for client_id, secret in credentials:
        if client_id in _NEXAR_SPENT:
            continue
        try:
            token = client.post(NEXAR_TOKEN, data={"grant_type": "client_credentials", "client_id": client_id,
                                                   "client_secret": secret, "scope": "supply.domain"}).json()
            answer = client.post(NEXAR_API, json={"query": NEXAR_QUERY, "variables": {"q": part}},
                                 headers={"Authorization": "Bearer %s" % token.get("access_token", "")}).json()
        except Exception as error:  # noqa: BLE001 - one source failing is a fact, not the end
            tried.append({"source": "nexar", "url": "", "result": type(error).__name__})
            continue
        if answer.get("errors"):
            # A plan with no part allowance answers with an error: try the next key.
            message = str(answer["errors"][0].get("message", ""))
            tried.append({"source": "nexar", "url": "", "result": message[:120]})
            # A key that answered with an error is asked again only after a restart (25 Nov: its
            # spent allowance was asked twelve times in one job).
            _NEXAR_SPENT.add(client_id)
            continue
        links = []
        for result in ((answer.get("data") or {}).get("supSearchMpn") or {}).get("results") or []:
            found = result.get("part") or {}
            if str(found.get("mpn", "")).upper() != part.upper():
                continue
            maker = str((found.get("manufacturer") or {}).get("name", ""))
            if manufacturer and not _same_maker(manufacturer, maker):
                continue
            best = (found.get("bestDatasheet") or {}).get("url")
            links += [best] if best else []
            for collection in found.get("documentCollections") or []:
                links += [doc.get("url") for doc in collection.get("documents") or [] if doc.get("url")]
        links = list(dict.fromkeys(link for link in links if link))
        if not links:
            # An empty answer is a fact too (review of #243).
            tried.append({"source": "nexar", "url": "", "result": "no matching part with a datasheet"})
        return links
    return []


def _digikey_links(client: Any, credentials: tuple[str, str] | None, part: str, manufacturer: str,
                   tried: list, candidates: list | None = None) -> list[str]:
    if not credentials:
        return []
    client_id, secret = credentials
    try:
        token = client.post(DIGIKEY_TOKEN, data={"grant_type": "client_credentials", "client_id": client_id,
                                                 "client_secret": secret}).json().get("access_token", "")
        # The whole part number as one path segment: /NOPB or #PBF must not
        # become a path or a fragment (review of #243).
        response = client.get(DIGIKEY_DETAILS.format(quote(part, safe="")), headers={
            "Authorization": "Bearer %s" % token, "X-DIGIKEY-Client-Id": client_id})
    except Exception as error:  # noqa: BLE001
        tried.append({"source": "digikey", "url": "", "result": type(error).__name__})
        return []
    if response.status_code != 200:
        tried.append({"source": "digikey", "url": "", "result": "HTTP %d" % response.status_code})
        if response.status_code == 404 and candidates is not None:
            candidates.extend(_digikey_candidates(client, token, client_id, part, manufacturer))
        return []
    product = response.json().get("Product") or {}
    # The product DigiKey returns must be the part, and the maker, asked for
    # (review of #243).
    maker = str((product.get("Manufacturer") or {}).get("Name", ""))
    if str(product.get("ManufacturerProductNumber", "")).upper() != part.upper() or (
            manufacturer and not _same_maker(manufacturer, maker)):
        tried.append({"source": "digikey", "url": "", "result": "no matching product (%s %s)" % (
            maker, product.get("ManufacturerProductNumber", ""))[:120]})
        return []
    link = product.get("DatasheetUrl") or ""
    if link.startswith("//"):
        link = "https:" + link
    if not link:
        tried.append({"source": "digikey", "url": "", "result": "no datasheet link"})
    return [link] if link else []


def api_client():
    """The client for Nexar's and DigiKey's own APIs (fixed addresses, not arbitrary URLs)."""
    import httpx
    return httpx.Client(timeout=30, follow_redirects=False)


def _jlc_links(search, part: str, lcsc: str, tried: list[dict[str, str]]) -> list[str]:
    """JLC's own datasheet copy of the part, by its LCSC number or exact part number (2 Dec 2026:
    the second-source parts JLC stocks, Shikues, TECH PUBLIC, JSMSEMI, are not at DigiKey)."""
    if search is None:
        return []
    try:
        found = search(lcsc or part)
    except Exception as error:  # noqa: BLE001 - a failed search is a fact
        tried.append({"source": "jlc", "url": "", "result": type(error).__name__})
        return []
    wanted = re.sub(r"[^a-z0-9]", "", part.lower())
    links = [item["datasheet"] for item in found if item.get("datasheet") and (
        (lcsc and item.get("lcsc") == lcsc) or (not lcsc and re.sub(r"[^a-z0-9]", "", str(item.get("mpn", "")).lower()) == wanted))]
    if not links:
        tried.append({"source": "jlc", "url": "", "result": "no JLC listing with a datasheet"})
    return links[:1]


def fetch_datasheet(part: str, manufacturer: str, folder: Path, *, client: Any,
                    nexar: list[tuple[str, str]], digikey: tuple[str, str] | None,
                    download: Callable[[str], bytes], lcsc: str = "", jlc_search=None) -> dict[str, Any]:
    """The part's datasheet as a PDF in `folder`, from the first source that gives one."""
    part = (part or "").strip()
    if not part or len(part) > 80:
        raise DatasheetError("arguments_unusable", "part_number is the manufacturer part number")
    # One file per part and maker, never shared by look-alike numbers
    # (ABC/1 and ABC_1), with a record of what it is (review of #243).
    identity = {"part_number": part, "manufacturer": _plain(manufacturer)}
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:10]
    target = folder / ("%s-%s.pdf" % (_SAFE.sub("_", part).strip("._")[:60] or "part", key))
    record = target.with_suffix(".json")
    if target.is_file() and record.is_file() and target.read_bytes()[:5] == b"%PDF-":
        try:
            saved = json.loads(record.read_text())
        except (OSError, ValueError):
            saved = {}  # an unreadable record is a miss, never a failure (review of #243)
        if isinstance(saved, dict) and {k: saved.get(k) for k in identity} == identity:
            return {"path": str(target), "source": "already saved", "url": saved.get("url", ""), "tried": []}
    tried: list[dict[str, str]] = []
    # DigiKey first: free and unlimited. Nexar's allowance is small and its
    # paid plan is not an option (Friedl, 2026-11-13), so it is asked only
    # when DigiKey's link gives no PDF (Würth refuses automated downloads).
    candidates: list[dict] = []
    lcsc = (lcsc or "").strip()
    jlc = ("jlc", lambda: _jlc_links(jlc_search, part, lcsc, tried))
    digi = ("digikey", lambda: _digikey_links(client, digikey, part, manufacturer, tried, candidates))
    # With an LCSC number JLC's copy is the exact part; Nexar's small allowance comes last.
    sources = ((jlc, digi) if lcsc else (digi, jlc)) + (
        ("nexar", lambda: _nexar_links(client, nexar, part, manufacturer, tried)),)
    for source, find in sources:
        links = find()
        for link in links:
            # Datasheet links point anywhere on the web: fetched only through
            # the one guarded path (web_fetch), never directly.
            try:
                body = download(link)
            except Exception as error:  # noqa: BLE001 - each source failing is a fact
                tried.append({"source": source, "url": link,
                              "result": str(getattr(error, "detail", "") or getattr(error, "code", "")
                                            or type(error).__name__)[:80]})
                continue
            if not body.startswith(b"%PDF-") or len(body) > MAX_PDF_BYTES:
                tried.append({"source": source, "url": link, "result": "not a PDF"})
                continue
            folder.mkdir(parents=True, exist_ok=True)
            partial = target.with_suffix(".%s.part" % uuid.uuid4().hex)
            partial.write_bytes(body)
            partial.replace(target)
            # Written whole or not at all: a stop mid-write leaves no half record.
            pending = record.with_suffix(".%s.part" % uuid.uuid4().hex)
            pending.write_text(json.dumps(dict(identity, source=source, url=link)))
            pending.replace(record)
            return {"path": str(target), "source": source, "url": link, "tried": tried}
    if candidates:
        # The numbers themselves, so the next call can use one (P0026 rerun: "DigiKey lists 1" and
        # no number given; 43650-0201 is 0436500201 at DigiKey).
        numbers = ", ".join(item["part_number"] for item in candidates[:8])
        if len(candidates) == 1:
            raise DatasheetError("ambiguous_part", "DigiKey lists %s as %s: call again with part_number %s"
                                 % (part, numbers, numbers), candidates)
        raise DatasheetError("ambiguous_part", "%s is not one exact part number; DigiKey lists %d (%s): call again "
                             "with the exact part_number you choose" % (part, len(candidates), numbers), candidates)
    # What is already saved under a similar name (25 Nov: twelve guessed names for the M-SoM
    # while M524MEA's datasheet sat in the folder).
    stem = re.sub(r"[^a-z0-9]", "", part.lower())
    saved = sorted(path.name for path in folder.glob("*.pdf")
                   if stem and len(stem) >= 3 and stem in re.sub(r"[^a-z0-9]", "", path.name.lower()))[:10] \
        if folder.is_dir() else []
    raise DatasheetError("not_found", "no source gave a PDF for %s: %s%s" % (
        part, "; ".join("%s %s" % (item["source"], item["result"]) for item in tried)[:400],
        ("; already in the datasheet folder: " + ", ".join(saved) + " (read one with read_reference)")
        if saved else ""))


__all__ = ["DatasheetError", "api_client", "fetch_datasheet"]
