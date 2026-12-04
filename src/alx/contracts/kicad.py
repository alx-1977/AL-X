"""Trusted scope for a delegated presentation edit, outside model arguments."""

from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PresentationEditScope:
    work_copy_id: str
    work_copy_revision: str


presentation_edit_scope: ContextVar[PresentationEditScope | None] = ContextVar(
    "presentation_edit_scope", default=None,
)


# The part_facts fields that save facts; a call with none of them only looks facts up. The pin and
# note fields save the datasheet's facts; category and specs only its ratings (D-086). Read by the
# kicad provider and by the board agent's cache of lookups (PR #259 review: the agent kept its own
# copy without category and specs, so a ratings save left the old lookup cached).
FACT_FIELDS = ("pins", "notes", "aliases", "description", "index", "fits")
SAVE_FIELDS = FACT_FIELDS + ("category", "specs")
