"""Shared construction helpers for tests.

Settings are built by keyword here so that adding a configuration field
cannot silently shift a positional argument in an unrelated test.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from alx.config import XeroSettings  # noqa: E402


def xero_settings(
    *,
    unattended_bill_writes: bool = False,
    unattended_bill_deletes: bool = False,
    approval_ttl_seconds: int = 300,
    default_account_code: str = "",
    default_tax_type: str = "",
    import_vat_account: str = "820",
    customs_duty_account: str = "426",
    clearance_account: str = "425",
    dhl_supplier_name: str = "DHL EXPRESS",
) -> XeroSettings:
    return XeroSettings(
        client_id="id",
        client_secret="secret",
        redirect_uri="http://localhost/callback",
        tenant_id="",
        timeout_seconds=10,
        approval_ttl_seconds=approval_ttl_seconds,
        unattended_bill_writes=unattended_bill_writes,
        unattended_bill_deletes=unattended_bill_deletes,
        default_account_code=default_account_code,
        default_tax_type=default_tax_type,
        import_vat_account=import_vat_account,
        customs_duty_account=customs_duty_account,
        clearance_account=clearance_account,
        dhl_supplier_name=dhl_supplier_name,
    )


def maker_step(width: float, depth: float, height: float, curved: bool = True) -> bytes:
    """A small STEP in mm spanning a package body: with a curved face it stands in for a maker's
    model; without, it is the plain box a placeholder is (refused, Friedl 1 Dec 2026)."""
    corners = [(x, y, z) for z in (0.0, height) for y in (-depth / 2, depth / 2) for x in (-width / 2, width / 2)]
    lines = ["#1=( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) );"]
    lines += ["#%d=CARTESIAN_POINT('',(%r,%r,%r));" % ((i + 2,) + c) for i, c in enumerate(corners)]
    surface = "CYLINDRICAL_SURFACE('',#2,0.1)" if curved else "PLANE('',#2)"
    lines.append("#10=%s;" % surface)
    faces = 1 if curved else 6
    lines += ["#%d=ADVANCED_FACE('',(),#10,.T.);" % (11 + i) for i in range(faces)]
    lines.append("#20=CLOSED_SHELL('',(%s));" % ",".join("#%d" % (11 + i) for i in range(faces)))
    return ("ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\n" + "\n".join(lines) + "\nENDSEC;\nEND-ISO-10303-21;\n").encode()
