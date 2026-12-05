"""Composition root for the first permanent local voice-to-Core runtime."""

from __future__ import annotations

import argparse
import asyncio
from contextvars import ContextVar
from functools import partial
import logging
from uuid import uuid4
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

from alx.bootstrap.program import build_program_runtime
from alx.bootstrap.look import build_look_runtime
from alx.providers.look_image import stored_image
from alx.providers.screen_capture import capture_screen
from alx.providers.coding_process import run_kicad_engine
from alx.continuity.program_source import ProgramCompletionSource
from alx.providers.program import reconcile as reconcile_program
from alx.config.program import ProgramSettings
from alx.bootstrap.providers import build_runtime_providers, verify_core_claude_identity
from alx.bootstrap.mail import (
    build_mail_runtime,
    build_mail_send_runtime,
    captured_invoice_filing_scopes,
    dhl_mail_scopes,
    mail_post_reply_standing_scopes,
)
from alx.bootstrap.research import build_research_runtime
from alx.bootstrap.sandbox import build_sandbox_runtime
from alx.bootstrap.code import CodePart, build_code_runtime
from alx.bootstrap.coding import build_coding_runtime
from alx.bootstrap.pull_request_checks import build_pull_request_checks_runtime
from alx.bootstrap.repository import build_repository_runtime
from alx.bootstrap.repository_authority import build_repository_authority_runtime
from alx.bootstrap.review import build_review_runtime
from alx.bootstrap.tasks import build_task_runtime
from alx.contracts.code import CodeAction
from alx.contracts.cognition import CognitionOrigin
from alx.contracts.continuity import CognitionOpportunity
from alx.contracts.task import ExternalTask, TaskState
from alx.contracts.trace import TraceSubsystem
from alx.contracts.xero import recorded_xero_action
from alx.providers.review_status import subject_reference
from alx.bootstrap.autonomous import (
    AutonomousCognitionRunner,
    InputBoundHolds,
    LedgerSpendAuthority,
    OccasionSpendRelay,
)
from alx.bootstrap.continuity import build_continuity_runtime
from alx.contracts.notebook import OPEN_NOTEBOOK_THREAD_LIMIT
from alx.tools import OPEN_THOUGHT_LIMIT, PENDING_REVISIT_LIMIT
from alx.bootstrap.reasoning import (
    OriginSelectedReasoner,
    autonomous_input_ceiling,
    build_model_reasoner,
)
from alx.bootstrap.xero import (
    BILL_EXECUTION_ACTIONS,
    BILL_TASK_ACTIONS,
    build_supplier_invoice_extractor,
    build_xero_runtime,
)
from alx.bootstrap.dhl import build_dhl_import
from alx.bootstrap.ship24 import build_ship24_runtime
from alx.bootstrap.digikey import build_digikey_provider
from alx.bootstrap.kicad import build_kicad_runtime
from alx.bootstrap.particle_local import build_particle_local_runtime
from alx.capabilities import CapabilityBroker, CapabilityRegistry
from alx.config import (
    merge_settings,
    repository_runtime_settings,
    review_settings,
    autonomous_cognition_daily_budget_usd,
    autonomous_commissioning_limit,
    autonomous_due_check_seconds,
    AUTONOMOUS_MAX_OUTPUT_TOKENS,
    ConfigurationError,
    LiveVoiceSettings,
    LlamaParseSettings,
    ReaderSettings,
    MailSendSettings,
    MailSettings,
    RuntimeSettings,
    XeroSettings,
)
from alx.continuity.completed_work_source import CompletedWorkSource
from alx.continuity.plan_source import PlanAttentionSource, PlanWorkers
from alx.continuity.mail_source import MailCognitionSource, mail_conversation_id
from alx.continuity.occasions import CombinedOccasionSource
from alx.bootstrap.documents import build_document_runtime
from alx.bootstrap.readers import (
    build_reader_runtime,
    reader_listener,
    reader_monitor,
    reader_poller,
)
from alx.interfaces.live_voice import StoredResponse
from alx.interfaces.reader_tile import tile_source
from alx.interfaces.phone import PHONE_CONVERSATION_ID, PhoneLink
from alx.providers.imessage import IMessageChannel
from alx.config.settings import phone_settings
from alx.continuity.pending_relays import SQLitePendingRelays
from alx.continuity.idle_goal_source import IdleGoalSource
from alx.continuity.own_time_source import OwnTimeSource
from alx.continuity.runtime_source import RuntimeStartedSource
from alx.contracts.repository_authority import valid_sha
from alx.continuity import (
    DueCognitionSource,
    FutureCognitionSource,
    SQLiteOpportunityLedger,
)
from alx.observability import ConfiguredPricingWorstCase
from alx.providers import MailPoller
from alx.observability.autonomous_budget import SQLiteAutonomousLedger
from alx.observability.review_allowance import SQLiteReviewAllowance
from alx.conversation import ConversationGateway, ConversationNotFound, SQLiteConversationStore
from alx.core import CoreAgent
from alx.goals import SQLiteGoalStore
from alx.interfaces import (
    LiveVoiceServer,
    VoiceActivityStatus,
    VoiceDiagnosticFeed,
    VoiceSession,
)
from alx.observability import BudgetExceeded, SandboxBudget, SQLiteUsageRecorder
from alx.observability.usage import bill_budget_for
from alx.memories import SQLiteMemoryStore
from alx.safety import AuthorityContext, AuthorityPolicy, SafetyGate
from alx.observability.self_record import SQLiteTraceRecord, keep_briefing, read_log, RuntimeLogHandler, runtime_log_paths
from alx.providers.self_restart import start_restart
from alx.tools.self_restart import build_self_restart_executors
from alx.tools.display import (
    DEFINITIONS as DISPLAY_DEFINITIONS,
    DisplayBoard,
    build_display_executors,
)
from alx.tools.self_diagnosis import (
    DEFINITIONS as SELF_DIAGNOSIS_DEFINITIONS,
    build_self_diagnosis_executors,
)
from alx.specialists.worker import MechanicalWorker
from alx.specialists.board_agent import BoardJobAgent
from alx.bootstrap.look import ALX_STORAGE
from alx.tools.board_agent import (
    APPROVAL_EXEMPT_WHEN as BOARD_AGENT_APPROVAL_EXEMPT_WHEN,
    BOARD_AGENT_CAPABILITIES, BOARD_AGENT_KICAD_ACTIONS, DEFINITION as BOARD_AGENT_DEFINITION,
    board_agent_call_refusal, build_board_agent_executors,
)
from alx.tools.kicad import KICAD as KICAD_CAPABILITY, definition_for as kicad_definition_for
from alx.tools.worker import (
    DEFINITION as WORKER_DEFINITION, WORKER_CAPABILITIES, build_worker_executors,
    worker_call_refusal,
)
from alx.tools.conversation_history import (
    DEFINITION as CONVERSATION_HISTORY_DEFINITION,
    build_conversation_history_executors,
)
from alx.tools.goal_history import (
    DEFINITION as GOAL_HISTORY_DEFINITION,
    build_goal_history_executors,
)
from alx.providers.claude_subscription import SESSION_RECORD_DAYS, ClaudeSubscriptionReasoningModel
from alx.providers.claude_usage import ClaudeUsageReader
from alx.tools.claude_usage import (
    DEFINITION as CLAUDE_USAGE_DEFINITION, build_claude_usage_executors,
)


def _bill_budget_for_turn(
    settings: RuntimeSettings, autonomous_opportunity_id: str
):
    """Choose the bill ceiling from the provider executing this turn.

    The occasion relay is populated only while the autonomous runner is inside
    its Core turn. Voice and observed-mail turns use the conversational
    reasoner, while a populated occasion uses the separately configured
    autonomous reasoner. An impossible autonomous turn without its configured
    provider gets the strict default rather than the subscription allowance.
    """
    if autonomous_opportunity_id:
        provider = (
            settings.autonomous.provider
            if settings.autonomous is not None
            else ""
        )
    else:
        provider = settings.reasoning.provider
    return bill_budget_for(provider)


LOGGER = logging.getLogger(__name__)


def _turn_provenance(store: SQLiteConversationStore):
    """Whether each conversation turn still exists, and its D-013 sources (D-050).

    One read asks about many turns at once; each conversation is loaded once.
    """
    def lookup(keys):
        found = {}
        for conversation_id in {key[0] for key in keys}:
            try:
                turns = store.load(conversation_id).turns
            except Exception:  # noqa: BLE001 - a missing conversation is a missing turn
                continue
            for turn in turns:
                found[(conversation_id, turn.turn_id)] = turn.provenance
        return {key: ((key in found), found.get(key)) for key in keys}
    return lookup


def load_environment(path: Path, inherited: Mapping[str, str] | None = None) -> dict[str, str]:
    """Read simple KEY=VALUE settings while preserving process-level overrides."""
    values: dict[str, str] = {}
    if path.is_file():
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if not key or not key.replace("_", "").isalnum() or not key[0].isalpha():
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            values[key] = value
    values.update(inherited if inherited is not None else os.environ)
    return values


def _completed(attempt) -> bool:
    """True only when a capture actually finished its work."""
    result = getattr(attempt, "result", None)
    values = None if result is None else result.observed_values()
    return bool(values and values.get("completed") is True)


def _coding_repository_root(
    repository_root: Path, authority_root: Path | None
) -> Path | None:
    """Use the checkout AL/X can later publish, recover, and switch.

    No repository authority means no coding: nothing could switch a failed
    job's feature branch back to main, so the process checkout is not a
    fallback.
    """
    if authority_root is None:
        return None
    try:
        if repository_root.resolve() == authority_root.resolve():
            return repository_root.resolve()
    except OSError:
        return None
    return None


def migrate_legacy_conversations(
    goal_store: SQLiteGoalStore,
    conversation_store: SQLiteConversationStore,
) -> None:
    """Move pre-refactor turns once without keeping goals as their owner."""
    grouped: dict[str, list] = {}
    for turn in goal_store.legacy_conversation_turns():
        grouped.setdefault(turn.conversation_id, []).append(turn)
    for conversation_id, turns in grouped.items():
        try:
            conversation_store.load(conversation_id)
            continue
        except ConversationNotFound:
            pass
        related = [
            item for item in goal_store.list_goals()
            if item.conversation_id == conversation_id
        ]
        retention = max(item.retention_until for item in related)
        snapshot = conversation_store.create(conversation_id, retention)
        for turn in turns:
            snapshot = conversation_store.append(turn, retention, snapshot.revision)



# The model and speech services her providers may be, by configured name:
# what to call each and the code that talks to it.
_SERVICES: dict[str, tuple[str, str]] = {
    "claude_subscription": ("Claude", "src/alx/providers/claude_subscription.py, "
                            "src/alx/providers/claude_usage.py"),
    "openai": ("OpenAI", "src/alx/providers/openai.py"),
    "xai": ("xAI", "src/alx/providers/xai.py"),
    "kimi": ("Kimi", "src/alx/providers/xai.py"),
    "codex_subscription": ("OpenAI Codex", "src/alx/providers/codex_subscription.py"),
    "grok_subscription": ("Grok", "src/alx/providers/grok_subscription.py"),
    "elevenlabs": ("ElevenLabs", "src/alx/providers/elevenlabs.py, "
                   "src/alx/providers/elevenlabs_pronunciation.py"),
    "cartesia": ("Cartesia", "src/alx/providers/cartesia.py, src/alx/providers/cartesia_tts.py"),
}


def _integrations(
    provider_settings: Any,
    research_settings: Any,
    others: tuple[tuple[str, str, str, bool], ...],
) -> list[dict[str, str]]:
    """What she is built on, each with the code that talks to it.

    For her setup facts, so she can keep them current: Friedl, 2026-10-14,
    "ALX should always look for the latest and best way any of her current
    integrations are built on". Read from what this runtime composed: a
    service she does not use is not listed.
    """
    uses: dict[str, list[str]] = {}

    def use(provider: str, purpose: str) -> None:
        if provider in _SERVICES and purpose not in uses.setdefault(provider, []):
            uses[provider].append(purpose)

    reasoning = provider_settings.reasoning
    use(reasoning.provider, f"reasoning ({reasoning.model})")
    if research_settings is not None:
        for name in sorted(research_settings.enabled_tiers):
            tier = getattr(research_settings, name)
            use(tier.provider, f"{name} research ({tier.model})")
    speech = provider_settings.text_to_speech
    use(speech.provider, f"your voice ({speech.model})")
    hearing = provider_settings.speech_to_text
    use(hearing.provider, f"hearing Friedl ({hearing.model})")
    listed = [
        {"name": _SERVICES[provider][0], "for": ", ".join(purposes),
         "code": _SERVICES[provider][1]}
        for provider, purposes in uses.items()
    ]
    listed.extend(
        {"name": name, "for": purpose, "code": code}
        for name, purpose, code, composed in others
        if composed
    )
    return listed


def _reviewer_name(review_runtime: Any) -> str:
    """The reviewer a composed runtime actually uses.

    Read from the provider rather than from configuration. Selection accepts
    a name case-insensitively and falls back to the default on an unknown one,
    so the configured string and the composed reviewer can differ — and the
    task store, the observer registry and the poller all have to agree on one
    name or the review is recorded under a service nothing watches.
    """
    provider = getattr(review_runtime, "provider", None)
    return str(getattr(provider, "reviewer", "") or "")


def _watch_review(
    task_runtime: Any,
    conversation_id: str,
    number: int,
    head_sha: str,
    requested_at: datetime,
    reviewer: str,
) -> str:
    """Wait for this requested review through the one task observer.

    Failing to record must not fail the request: the review has already been
    asked for, and losing visibility of it is worse reported than raised.
    """
    if not head_sha:
        return "head_unconfirmed"
    if task_runtime is None:
        return "observer_unavailable"
    try:
        return task_runtime.poller.wait(
            ExternalTask(
                # Two same-second requests are still distinct occasions. A
                # timestamp identifier collided and silently inherited the
                # earlier row's handoff state, so identity is now collision-safe.
                task_id=f"review:{number}:{uuid4().hex}",
                kind="external_review",
                # The configured reviewer, so the watcher and the
                # record name the same one.
                service=reviewer,
                subject_reference=subject_reference(number, head_sha),
                state=TaskState.REQUESTED,
                requested_at=requested_at,
                conversation_id=conversation_id,
            )
        )
    except Exception as error:  # noqa: BLE001 - visibility, not correctness
        LOGGER.warning(
            "A requested review could not be watched: %s", type(error).__name__
        )
        return "observer_unavailable"


# The tree this process imported: `scripts/alx` extracts committed main here,
# so the laws, identity and frontend AL/X runs under are the ones merged with
# her code, never whatever a feature branch in the checkout currently holds.
CODE_ROOT = Path(__file__).resolve().parents[3]


def _with_call_id(variable: Any, prefix: str):
    """Run mechanical work under its own call ID, as a capability result needs one."""
    def run_with(work):
        token = variable.set(f"{prefix}-{uuid4()}")
        try:
            return work()
        finally:
            variable.reset(token)
    return run_with


def running_commit_of(code_root: Path, repository_reader: Any) -> str:
    """The commit this process is running.

    scripts/alx runs committed main from a snapshot directory named by its
    commit, so the code root's own name is the answer. The checkout's HEAD
    can be a feature branch by then, so it is only used when the runtime
    runs straight from the checkout.
    """
    if valid_sha(code_root.name):
        return code_root.name
    return "" if repository_reader is None else repository_reader.head_commit()


async def run(repository_root: Path) -> None:
    environment = load_environment(repository_root / ".env")
    provider_settings = RuntimeSettings.from_environment(environment)
    voice_settings = LiveVoiceSettings.from_environment(environment)
    merge_configuration = merge_settings(environment)
    repository_runtime_configuration = repository_runtime_settings(environment)
    review_configuration = review_settings(environment)
    storage_root = voice_settings.storage_root
    if not storage_root.is_absolute():
        storage_root = repository_root / storage_root
    storage_root.mkdir(parents=True, exist_ok=True)

    diagnostics = VoiceDiagnosticFeed()
    # D-050: her execution trace is kept, not only shown, so she can read
    # back what she did and what failed.
    trace_record = SQLiteTraceRecord(storage_root / "trace.sqlite3")
    diagnostics.subscribe(lambda _owner, event: trace_record.record(event))
    activity = VoiceActivityStatus(diagnostics)
    usage = SQLiteUsageRecorder(storage_root / "reasoning-usage.sqlite3")
    # The Core names the conversation on every budget check, so a dispatch can
    # arm the ceiling for the task that is actually running. A context
    # variable, as the call below is: a planned step runs on a background
    # worker while a turn dispatches on another thread, and each must see its
    # own conversation and call, never whichever was named last.
    current_conversation_id: ContextVar[str] = ContextVar(
        "alx_current_conversation_id", default=""
    )

    # Whether the turn now reaching the Core came from Friedl. Set by the
    # transport, which is the only place that knows; the Core is never told
    # which reasoner or which origin is spending, and must not be.
    person_turn_in_progress = [False]

    def budget_check(conversation_id: str) -> None:
        """Stop a runaway task, and convert that stop into bounded recovery.

        A ceiling that only ever raises leaves the conversation deadlocked:
        the Core checkpoints, the transport keeps listening, and every later
        turn re-raises against the same exhausted window, so the next thing
        Friedl says fails before it is heard. Declaring recovery here gives
        the next turns the configured allowance and nothing more. It is
        idempotent, so being stopped repeatedly never buys a further one.

        The allowance is declared only for a person turn. It exists so Friedl
        is not left talking to a conversation that cannot answer, and a
        background turn does not need it: nobody is waiting on one. On
        2026-09-08 the opposite happened - a stopped task checkpointed in a
        millisecond, background turns cycled through the allowance in the gap
        before Friedl typed, and the conversation could no longer reason at
        all. Reserving it is what keeps the recovery for the person it is for.
        """
        current_conversation_id.set(conversation_id)
        try:
            usage.check(
                conversation_id, allow_recovery=person_turn_in_progress[0]
            )
        except BudgetExceeded:
            if person_turn_in_progress[0]:
                usage.enter_recovery(conversation_id)
            raise

    def telemetry(task_id: str, values: Mapping[str, Any]) -> None:
        """Development panel and durable record see the same measurement."""
        diagnostics.publish(task_id, values)
        usage.record(task_id, values)

    providers = build_runtime_providers(
        provider_settings, telemetry,
        # D-069: each Core session's full record, kept a week.
        session_record_dir=storage_root / "reasoning-sessions")
    # AL/X Core reasons as her own Claude account. Confirmed before anything is
    # composed or served: a wrong or missing login stops startup here.
    verify_core_claude_identity(providers)
    # The most input an autonomous turn may carry, derived once from the
    # conversational Core's recorded context window, because the autonomous
    # instance is that same Core. Refuses to start on a model with no window.
    autonomous_ceiling = (
        None if providers.autonomous is None
        else autonomous_input_ceiling(
            provider_settings.reasoning.provider,
            provider_settings.reasoning.model,
        )
    )
    goal_store = SQLiteGoalStore(storage_root / "goals.sqlite3")
    conversation_store = SQLiteConversationStore(storage_root / "conversations.sqlite3")
    migrate_legacy_conversations(goal_store, conversation_store)
    memory_store = SQLiteMemoryStore(storage_root / "memories.sqlite3")
    registry = CapabilityRegistry()
    # Which subsystem each capability belongs to, for the operator trace,
    # recorded as each runtime registers its own. Composition is the one place
    # that knows which runtime contributed a capability; nothing infers it.
    capability_subsystems: dict[str, TraceSubsystem] = {}

    def register(definitions: Any, subsystem: TraceSubsystem) -> None:
        for definition in definitions:
            registry.register(definition)
            capability_subsystems[definition.capability_id] = subsystem
    current_call_id: ContextVar[str] = ContextVar("alx_current_call_id", default="")
    # Set only on a planned step's background worker. Such a step belongs to
    # no occasion: whatever occasion is running on the Core thread meanwhile
    # is someone else's, and must not choose its budget.
    planned_dispatch: ContextVar[bool] = ContextVar("alx_planned_dispatch", default=False)

    def bind_planned_dispatch(conversation_id: str) -> None:
        """The whole ambient context a background planned step runs under."""
        current_conversation_id.set(conversation_id)
        planned_dispatch.set(True)
    current_goal_state: ContextVar[Any] = ContextVar(
        "alx_current_goal_state", default=None
    )
    mail_settings = MailSettings.from_environment(environment)
    mail_runtime = build_mail_runtime(
        mail_settings,
        storage_root,
        current_call_id.get,
    )
    register(mail_runtime.definitions, TraceSubsystem.MAIL)
    policies = dict(mail_runtime.policies)
    executors = dict(mail_runtime.executors)
    permissions = set(mail_runtime.permissions)
    ship24_runtime = build_ship24_runtime(
        current_call_id.get, environment, storage_root / "ship24-per-call-allowance.sqlite3"
    )
    register(ship24_runtime.definitions, TraceSubsystem.SHIP24)
    policies.update(ship24_runtime.policies)
    executors.update(ship24_runtime.executors)
    permissions.update(ship24_runtime.permissions)
    display_board = DisplayBoard()
    kicad_runtime = build_kicad_runtime(current_call_id.get, environment, storage_root)
    register(kicad_runtime.definitions, TraceSubsystem.ECAD)
    policies.update(kicad_runtime.policies)
    executors.update(kicad_runtime.executors)
    permissions.update(kicad_runtime.permissions)
    # D-073: she shows Friedl things on her screen, over the reader wave.
    register(DISPLAY_DEFINITIONS, TraceSubsystem.CORE)
    policies.update({definition.capability_id: AuthorityPolicy(frozenset({"screen.show"}))
                     for definition in DISPLAY_DEFINITIONS})
    # D-075: she looks at pictures and PDF pages herself.
    look_runtime = build_look_runtime(current_call_id.get, environment, storage_root,
                                      kicad_runtime.provider.design_roots)
    register(look_runtime.definitions, TraceSubsystem.CORE)
    policies.update(look_runtime.policies)
    executors.update(look_runtime.executors)
    permissions.update(look_runtime.permissions)
    executors.update(build_display_executors(
        display_board,
        None if kicad_runtime.provider is None else kicad_runtime.provider.section,
        current_call_id.get,
        read_page=None if kicad_runtime.provider is None else kicad_runtime.provider.datasheet_section,
        read_layout_check=None if kicad_runtime.provider is None else kicad_runtime.provider.layout_check_result,
        read_schematic=None if kicad_runtime.provider is None else kicad_runtime.provider.schematic_section,
        # D-075: the screen as drawn comes back to her as a picture.
        capture=partial(
            capture_screen,
            base_url=f"http://127.0.0.1:{voice_settings.port}",
            browser=Path(environment.get(
                "ALX_CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")),
            store=look_runtime.store, scratch_root=storage_root / "look-scratch",
            execute=partial(run_kicad_engine, timeout_seconds=60))))
    permissions.add("screen.show")
    particle_local_runtime = build_particle_local_runtime(current_call_id.get, environment, storage_root)
    register(particle_local_runtime.definitions, TraceSubsystem.CORE)
    policies.update(particle_local_runtime.policies)
    executors.update(particle_local_runtime.executors)
    permissions.update(particle_local_runtime.permissions)

    def notebook_provenance(source_references, _recorded_at):
        """Resolve cited goal artifacts without copying their evidence.

        A goal snapshot's provenance is a conservative union of the material
        used to produce it. That makes a notebook entry citing any of its
        artifacts inherit D-013 whenever mail contributed. Unknown references
        return None and the notebook capability refuses the write.
        """
        state = current_goal_state.get()
        if state is None:
            return None
        known = {
            *(f"attempt:{item.call.call_id}" for item in state.attempts
              if item.call is not None),
            *(f"evidence:{item.evidence_id}" for item in state.evidence),
            *(f"decision:{item.record_id}" for item in state.decisions),
            *(f"correction:{item.record_id}" for item in state.corrections),
            *(f"progress:{item.record_id}" for item in state.progress),
        }
        if any(reference not in known for reference in source_references):
            return None
        provenance = goal_store.load(state.goal_id).provenance
        if provenance is None:
            return None
        return tuple(provenance for _reference in source_references)

    # D-074: the web, paid questions and her notebook are one capability. Each
    # action is offered only with its own authority: web.read (D-025) for
    # reading and searching, research.spend for a paid question (absent unless
    # a tier and a budget are configured), research.notebook for the notebook.
    research_runtime = build_research_runtime(
        provider_settings.research,
        storage_root,
        current_call_id.get,
        retention_days=voice_settings.goal_retention_days,
        web_read_enabled=voice_settings.web_read_enabled,
        search_settings=voice_settings.web_search,
        provenance_of=notebook_provenance,
        telemetry_sink=telemetry,
    )
    register(research_runtime.definitions, TraceSubsystem.RESEARCH)
    policies.update(research_runtime.policies)
    executors.update(research_runtime.executors)
    permissions.update(research_runtime.permissions)

    opportunity_ledger = SQLiteOpportunityLedger(
        storage_root / "cognition-opportunities.sqlite3"
    )
    # D-024: AL/X may ask for another cognition opportunity later. Requests
    # are created and withdrawn durably here; the occasion sources composed
    # below honour them only while an autonomous Core is configured.
    continuity_runtime = build_continuity_runtime(
        storage_root,
        voice_settings.goal_retention_days,
        current_call_id.get,
        # The conversation the executing Core turn belongs to, taken from the
        # runtime rather than from AL/X. A capability argument could name any
        # thread, and a thought would then be able to attach itself to a
        # conversation it did not arise in.
        conversation_id_source=current_conversation_id.get,
        # So she can close an undelivered occasion once she has decided what
        # to do about it. Only she may: nothing expires it.
        occasions=opportunity_ledger,
        # The same condition that enables every occasion source below. When
        # it is false her requests are still kept, and each receipt says no
        # occasion will arise from it in this runtime.
        autonomous_available=providers.autonomous is not None,
    )
    register(continuity_runtime.definitions, TraceSubsystem.THOUGHTS)
    policies.update(continuity_runtime.policies)
    executors.update(continuity_runtime.executors)
    permissions.update(continuity_runtime.permissions)

    # D-050: she reads her own trace and runtime log, to see for herself what
    # went wrong. Read-only, content-free records; plain permission.
    register(SELF_DIAGNOSIS_DEFINITIONS, TraceSubsystem.CORE)
    policies.update({definition.capability_id: AuthorityPolicy(frozenset({"self.read"}))
                     for definition in SELF_DIAGNOSIS_DEFINITIONS})
    executors.update(build_self_diagnosis_executors(
        trace_record,
        # Where the launcher (scripts/alx) writes the log, whatever the
        # storage root is set to.
        lambda start, end, level, contains, limit: read_log(
            runtime_log_paths(repository_root / ".alx/runtime/live_voice.log"),
            start, end, level, contains, limit),
        current_call_id.get,
        read_usage=usage.between,
        sessions_dir=storage_root / "reasoning-sessions",
        session_days=SESSION_RECORD_DAYS,
        turn_provenance=_turn_provenance(conversation_store),
    ))
    permissions.add("self.read")

    # D-059: read her own subscription limits through the existing Claude login.
    if isinstance(providers.reasoning, ClaudeSubscriptionReasoningModel):
        usage_reader = ClaudeUsageReader(
            providers.reasoning.executable, providers.reasoning.child_environment(),
        )
        register((CLAUDE_USAGE_DEFINITION,), TraceSubsystem.CORE)
        policies[CLAUDE_USAGE_DEFINITION.capability_id] = AuthorityPolicy(frozenset({"self.read"}))
        executors.update(build_claude_usage_executors(usage_reader.read, current_call_id.get))

    # D-057: goal history stays in the same store the Core already owns.
    register((GOAL_HISTORY_DEFINITION,), TraceSubsystem.CORE)
    policies[GOAL_HISTORY_DEFINITION.capability_id] = AuthorityPolicy(frozenset({"self.read"}))
    executors.update(build_goal_history_executors(goal_store, current_call_id.get))
    # Her past conversations, read from the same store the gateway writes.
    register((CONVERSATION_HISTORY_DEFINITION,), TraceSubsystem.CORE)
    policies[CONVERSATION_HISTORY_DEFINITION.capability_id] = AuthorityPolicy(
        frozenset({"self.read"}))
    executors.update(build_conversation_history_executors(
        conversation_store, current_call_id.get))

    # D-024 Phases 2 and 5. The ledgers and the source are constructed here,
    # once, so the paid path is real rather than something that only exists
    # in tests. The due-cognition tick below polls every source; each one
    # produces nothing unless an autonomous Core is configured, which is
    # Friedl's to switch on (EX-001 names the only permitted configuration).
    #
    # The source is enabled only when an autonomous Core is actually
    # configured. Without one an autonomous turn would be refused at the
    # reasoner anyway, so producing occasions nobody can answer would spend a
    # reservation to reach a guaranteed refusal.
    autonomous_budget = SQLiteAutonomousLedger(
        storage_root / "autonomous-cognition-spend.sqlite3",
        autonomous_cognition_daily_budget_usd(environment),
        ConfiguredPricingWorstCase(),
    )
    # Carries what the reasoning boundary spends back to the occasion ledger,
    # so every dollar is inspectable per occasion and not only per day.
    occasion_spend = OccasionSpendRelay()
    cognition_source = FutureCognitionSource(
        continuity_runtime.store,
        opportunity_ledger,
        enabled=providers.autonomous is not None,
    )
    # Restart-safe continuation. A process that stopped between claiming an
    # occasion and recording its outcome left a durable claim behind, and
    # without this the request would stay pending while every later scan
    # skipped it. Recovery reads persisted state only: an occasion with no
    # dispatched reservation cannot have reached the provider and is reclaimed;
    # one that did is retained for inspection rather than replayed.
    reclaimed = cognition_source.recover(autonomous_budget)
    if reclaimed:
        LOGGER.info(
            "Reclaimed %d cognition occasion(s) left claimed by a stopped run",
            len(reclaimed),
        )
    LOGGER.info(
        "Autonomous cognition composed: enabled=%s daily_budget_usd=%.4f",
        cognition_source.enabled,
        autonomous_cognition_daily_budget_usd(environment),
    )

    # D-027 authorises isolated experimentation. The sandbox root is kept
    # apart from the runtime storage root, which holds goals, memories and a
    # private key. The repository, that storage root and the user's private
    # keys are denied to the confined process explicitly.
    #
    # A relative sandbox root is resolved against the repository, exactly as
    # the runtime storage root above is. Passed through as configured, it was
    # interpreted against the process working directory: launching the service
    # from elsewhere silently created a different workspace and a different
    # ledger, so a session lost its history and the day's spend started again
    # from zero.
    sandbox_workspace_root = voice_settings.sandbox.workspace_root
    sandbox_ledger_path = voice_settings.sandbox.ledger_path
    if sandbox_workspace_root is not None and not sandbox_workspace_root.is_absolute():
        sandbox_workspace_root = repository_root / sandbox_workspace_root
    if sandbox_ledger_path is not None and not sandbox_ledger_path.is_absolute():
        sandbox_ledger_path = repository_root / sandbox_ledger_path
    program_root = storage_root / "program-runs"
    program_definitions, program_policies, program_executors = build_program_runtime(
        program_root, ProgramSettings.from_environment(environment).banking_targets,
        current_call_id.get, current_conversation_id.get,
        default_directory=repository_root,
    )
    register(program_definitions, TraceSubsystem.CAPABILITY)
    policies.update(program_policies)
    executors.update(program_executors)
    permissions.add("program.execute")
    program_source = ProgramCompletionSource(
        program_root, opportunity_ledger, enabled=providers.autonomous is not None,
        reconcile=reconcile_program,
    )

    sandbox_runtime = build_sandbox_runtime(
        voice_settings.sandbox.is_usable,
        sandbox_workspace_root,
        sandbox_ledger_path,
        current_call_id.get,
        denied_read_paths=(
            storage_root,
            Path.home() / ".ssh",
        ),
        repository_read_root=repository_root,
        budget=SandboxBudget(
            voice_settings.sandbox.daily_runs,
            voice_settings.sandbox.daily_wall_seconds,
        ),
    )

    # Requesting an external review is effectful and spends paid reviews, so
    # the ones AL/X asks for are counted against Friedl's allowance (three a
    # pull request); past it, one more needs his approval.
    # Compose the sole waiter before publishing the capabilities. The callback
    # runs only after composition; neither a holder nor a second observer is needed.
    review_runtime = build_review_runtime(
        review_configuration.is_usable,
        review_configuration.repository,
        review_configuration.token,
        current_call_id.get,
        reviewer=review_configuration.reviewer,
        allowance=SQLiteReviewAllowance(storage_root / "review-requests.sqlite3"),
        started=lambda number, sha, requested_at: _watch_review(
            task_runtime,
            current_conversation_id.get(),
            number,
            sha,
            requested_at,
            # The resolved reviewer, read from the provider that was actually
            # composed — never the configured string. Selection normalises
            # case and falls back on an unknown name, so `Greptile` and a
            # typo both compose the greptile provider while the raw value
            # says otherwise. The watcher registers its observer under the
            # provider's own name, and the poller finds an observer by the
            # task's service: recording the raw value meant a lookup that
            # matched nothing, and a review nobody ever polled.
            _reviewer_name(review_runtime),
        ),
        # Whether an earlier task already took the verdict of this exact
        # head. Asked only when the request joined a finished round, which is
        # the one case where no further review of that head is coming.
        delivered=lambda number, sha, requested_at: (
            task_runtime is not None
            and task_runtime.store.verdict_already_consumed(
                _reviewer_name(review_runtime),
                subject_reference(number, sha),
                requested_at.isoformat(),
            )
        ),
    )
    task_runtime = build_task_runtime(
        storage_root,
        review_configuration.repository,
        review_configuration.token,
        # The frontend dispatches on `code`; a diagnostic without one renders
        # as "Server diagnostic · unknown", which is what the watcher's lines
        # became. The code names the event and the payload carries only
        # identifiers, a state and a duration, as D-012 requires.
        lambda conversation_id, values: diagnostics.publish(
            conversation_id, {"code": "task.status", **values}
        ),
        # Completion is recorded durably by the watcher. Turning it into a
        # Core turn is the completed-work source's job, through the same
        # runner, ledger and lock as every other occasion. Writing an
        # opportunity here instead left a ledger row nothing consumed, so the
        # Core was never woken.
        lambda task: None,
        # The reviewer being watched, reused rather than rebuilt. Without it
        # the watcher is never composed, and a review AL/X successfully
        # requests is recorded nowhere, polled by nothing, and never handed
        # back to her: the request succeeds and the result never arrives.
        review_provider=review_runtime.provider if review_runtime else None,
    )

    if task_runtime is None:
        # Do not spend review credits when completion cannot be watched.
        review_runtime = None

    # AL/X's repository authority. Hers, never the Coding Agent's: a job
    # commits on the feature branch prepared in the canonical checkout and
    # cannot reach a remote by
    # construction, so what is published, merged, reset or deleted is decided
    # after she has seen what the job produced.
    #
    # One capability carrying one enumerated operation, replacing the narrow
    # publication and canonical-sync capabilities that preceded it. Those were
    # each correct and each was a separate thing to ask for; the surface was
    # the problem rather than the safety, and a capability per verb meant an
    # ordinary git question needed a merge before she could answer it.
    repository_runtime = build_repository_authority_runtime(
        repository_runtime_configuration.is_usable,
        repository_runtime_configuration.root,
        repository_runtime_configuration.repository_identity,
        repository_runtime_configuration.timeout_seconds,
        current_call_id.get,
        merge_configuration.token,
        # The coding runtime is composed below; asked at call time.
        reserve_checkout=lambda: reserve_checkout(),
        release_checkout=lambda: release_checkout(),
    )

    # Capture once for the runtime facts below.
    running_commit = running_commit_of(
        CODE_ROOT, None if repository_runtime is None else repository_runtime.authority,
    )
    # Friedl delegated routine merge authorisation to AL/X. She reads an
    # external review of the current head and decides; this executes that
    # decision against the exact revision she judged.
    merge_runtime = build_repository_runtime(
        merge_configuration.is_usable,
        merge_configuration.repository,
        merge_configuration.token,
        current_call_id.get,
        repository_runtime=repository_runtime,
        review_reader=None if review_runtime is None else review_runtime.provider,
    )

    # Reading check results is not merging and not requesting a review.
    # Those stay behind their own switches. This read is available whenever
    # the repository and token they already use are configured. Each job
    # declares its own permission; the one `code` policy holds those of the
    # jobs composed (D-074), so a job that is not composed is not offered.
    checks_runtime = build_pull_request_checks_runtime(
        merge_configuration.repository,
        merge_configuration.token,
        current_call_id.get,
    )

    # D-028 authorises one bounded coding job in the configured checkout. It is
    # a separate authority from sandbox.execute: the sandbox cannot touch a
    # repository, and this cannot merge, push, deploy or request a review.
    # D-033 fixes that checkout to the canonical repository. The capability
    # creates and switches its feature branch there before implementation.
    # Composed after repository authority and only against its root: a job
    # that fails leaves its feature branch for AL/X to recover and switch
    # back to main, and without that authority nothing could.
    coding_repository = _coding_repository_root(
        repository_root,
        repository_runtime.root if repository_runtime is not None else None,
    )
    if provider_settings.coding.enabled and coding_repository is None:
        LOGGER.warning(
            "Coding checkout lacks repository authority: no coding capability"
        )
    coding_runtime = None

    def reserve_checkout() -> bool:
        return coding_runtime is None or coding_runtime.agent.reserve_checkout()

    def release_checkout() -> None:
        if coding_runtime is not None:
            coding_runtime.agent.release_checkout()

    coding_runtime = build_coding_runtime(
        provider_settings.coding.enabled,
        providers.coding,
        current_call_id.get,
        session=providers.coding_session,
        activity_sink=activity.set,
        telemetry_sink=activity.publish_coding,
        repository=coding_repository,
        goal_state_source=current_goal_state.get,
        # D-052a: the job reads the review it addresses itself, through the
        # same reviewer provider AL/X reads it with.
        review_reader=(
            review_runtime.provider.read if review_runtime is not None else None
        ),
        # What each coding session was told, kept beside her other records.
        briefing_sink=lambda job_id, text: keep_briefing(
            storage_root / "coding-briefings", job_id, text),
        # Her records, wherever configured, are never a coding job's to touch.
        protected_paths=(storage_root, repository_root / ".alx"),
        firmware_root=particle_local_runtime.settings.root,
        firmware_remotes={name: 'https://github.com/' + name + '.git'
                          for name in particle_local_runtime.settings.repositories},
        firmware_compiler=particle_local_runtime.provider.compile,
    )
    # D-055: she restarts herself onto code she has merged. Composed only
    # where she can read main and is running from the launcher's snapshot.
    restart_part = None
    if repository_runtime is not None:
        restart_part = CodePart(build_self_restart_executors(
            lambda: running_commit_of(CODE_ROOT, repository_runtime.authority),
            repository_runtime.authority.main_commit,
            repository_runtime.authority.main_contains,
            lambda: coding_runtime is None or coding_runtime.agent.reserve_for_restart(),
            lambda: coding_runtime is not None and coding_runtime.agent.release_restart(),
            lambda: start_restart(
                repository_root,
                on_failure=lambda: coding_runtime is not None
                and coding_runtime.agent.release_restart(),
            ),
            current_call_id.get,
        ), {CodeAction.RESTART: frozenset({"runtime.restart"})})
    # D-074: every code job above is an action of one capability, `code`,
    # each keeping its own composition, permission and approval rule.
    code_runtime = build_code_runtime(
        (coding_runtime, repository_runtime, checks_runtime, review_runtime,
         merge_runtime, restart_part, sandbox_runtime),
        current_call_id.get,
    )
    if code_runtime is not None:
        register(code_runtime.definitions, TraceSubsystem.CODING)
        policies.update(code_runtime.policies)
        executors.update(code_runtime.executors)
        permissions.update(code_runtime.permissions)

    # D-016 authorises the narrowly scoped supplier-bill capability. Missing
    # configuration leaves Xero absent without weakening mail or voice.
    # D-038. Reading what a mailed document states needs only mail and
    # LlamaParse, so it is composed apart from Xero.
    try:
        document_runtime = build_document_runtime(
            LlamaParseSettings.from_environment(environment),
            mail_runtime.source,
            current_call_id.get,
        )
    except ConfigurationError as error:
        LOGGER.info("Mail document reading unavailable: %s", error)
        document_runtime = None
    if document_runtime is not None:
        register(document_runtime.definitions, TraceSubsystem.MAIL)
        policies.update(document_runtime.policies)
        executors.update(document_runtime.executors)
        permissions.update(document_runtime.permissions)

    # D-039. The one calendar of BHL room-reader sessions.
    try:
        reader_runtime = build_reader_runtime(
            ReaderSettings.from_environment(environment), storage_root,
            current_call_id.get,
        )
    except ConfigurationError as error:
        LOGGER.info("Reader calendar unavailable: %s", error)
        reader_runtime = None
    if reader_runtime is not None:
        register(reader_runtime.definitions, TraceSubsystem.READERS)
        policies.update(reader_runtime.policies)
        executors.update(reader_runtime.executors)
        permissions.update(reader_runtime.permissions)

    xero_approval_ttl_seconds: int | None = None
    # D-074: the DigiKey order read is an action of `xero`, offered when both
    # DigiKey and Xero are configured.
    digikey_provider = build_digikey_provider(environment)
    # For her own setup facts: whether D-018's standing bill authority is on,
    # and which of these integrations were composed.
    unattended_bills = False
    xero_composed = False
    documents_composed = False
    try:
        xero_settings = XeroSettings.from_environment(environment)
    except ConfigurationError as error:
        LOGGER.info("Xero unavailable: %s", error)
    else:
        unattended_bills = xero_settings.unattended_bill_writes
        # Extraction is a bounded LlamaCloud document read. When LlamaParse
        # is not configured the extractor stays absent and capture is not
        # advertised: answering it through the Core or the generic specialist
        # is the expensive path this exists to avoid.
        extractor = None
        try:
            extractor = build_supplier_invoice_extractor(
                LlamaParseSettings.from_environment(environment)
            )
        except ConfigurationError as error:
            LOGGER.info("Supplier invoice extraction unavailable: %s", error)
        documents_composed = extractor is not None
        xero_composed = True
        xero_runtime = build_xero_runtime(
            xero_settings,
            storage_root,
            mail_runtime.source,
            current_call_id.get,
            extractor,
            digikey_lookup=digikey_provider.lookup if digikey_provider is not None else None,
            # A DHL import posts to Xero, so it is an action of `xero`, bound
            # to the same adapter, with the same authority as any other bill
            # write.
            dhl=build_dhl_import(
                mail_runtime.source,
                current_call_id.get,
                xero_settings.import_vat_account,
                xero_settings.customs_duty_account,
                xero_settings.clearance_account,
                xero_settings.dhl_supplier_name,
                xero_settings.unattended_bill_writes,
                processed_mailbox=mail_settings.processed_mailbox,
                freight_account=xero_settings.freight_account,
            ),
        )
        register(xero_runtime.definitions, TraceSubsystem.XERO)
        policies.update(xero_runtime.policies)
        executors.update(xero_runtime.executors)
        permissions.update(xero_runtime.permissions)
        xero_approval_ttl_seconds = xero_settings.approval_ttl_seconds

    # Replying is authorised by DECISIONS.md D-011 and configured separately, so
    # a runtime without send settings reads mail without being able to send it.
    approval_ttl_seconds: int | None = None
    try:
        send_settings = MailSendSettings.from_environment(environment)
    except ConfigurationError as error:
        LOGGER.info("Mail sending unavailable: %s", error)
    else:
        approval_ttl_seconds = send_settings.approval_ttl_seconds
        send_definitions, send_policies, send_executors, send_permissions = (
            build_mail_send_runtime(
                send_settings, mail_runtime.source, current_call_id.get
            )
        )
        register(send_definitions, TraceSubsystem.MAIL)
        policies.update(send_policies)
        executors.update(send_executors)
        permissions.update(send_permissions)

    # D-070: the worker carries out her mechanical briefs. Its calls go
    # through this same broker and gate, with her permissions and none of her
    # approvals, so anything needing one is refused to it. D-074: an action
    # outside its limit on a capability it holds is refused before the broker.
    def worker_dispatch(call):
        refusal = worker_call_refusal(call)
        return refusal if refusal is not None else delegated_dispatch(call)

    # Her broker and gate for a delegate, with her permissions and nothing she was granted per call; each
    # delegate applies only its own limits first (19 Nov review of #247: the board agent's calls
    # went through the worker's narrower list, so make_hierarchical and take_edits always failed).
    def delegated_dispatch(call):
        token = current_call_id.set(call.call_id)
        try:
            return broker.dispatch(call, AuthorityContext(
                principal_reference=voice_settings.primary_person_id,
                granted_permission_references=frozenset(permissions),
                evaluated_at=datetime.now(UTC),
            ), trace_subsystem=TraceSubsystem.WORKER)
        finally:
            current_call_id.reset(token)

    worker_definitions = tuple(
        item for item in registry.list_definitions()
        if item.capability_id in WORKER_CAPABILITIES
    )
    if worker_definitions:
        register((WORKER_DEFINITION,), TraceSubsystem.WORKER)
        policies[WORKER_DEFINITION.capability_id] = AuthorityPolicy(frozenset({"self.read"}))
        executors.update(build_worker_executors(
            MechanicalWorker(providers.worker, worker_dispatch, worker_definitions,
                             image_source=partial(stored_image, look_runtime.store)),
            current_call_id.get,
        ))

    # D-083: the board agent does a whole board job, through the same broker
    # and gate, with her permissions and none of her approvals.
    def board_agent_dispatch(call):
        refusal = board_agent_call_refusal(call)
        return refusal if refusal is not None else delegated_dispatch(call)

    # Its kicad description lists only its own actions (D-083).
    board_agent = None
    board_agent_definitions = tuple(
        kicad_definition_for(BOARD_AGENT_KICAD_ACTIONS) if item.capability_id == KICAD_CAPABILITY else item
        for item in registry.list_definitions()
        if item.capability_id in BOARD_AGENT_CAPABILITIES
    )
    if board_agent_definitions:
        register((BOARD_AGENT_DEFINITION,), TraceSubsystem.WORKER)
        policies[BOARD_AGENT_DEFINITION.capability_id] = AuthorityPolicy(
            frozenset({"self.read"}), approval_required=True, approval_exempt_when=BOARD_AGENT_APPROVAL_EXEMPT_WHEN)
        board_agent = BoardJobAgent(providers.board_agent, board_agent_dispatch, board_agent_definitions,
                                    storage_root / "board-jobs",
                                    presentation_model=providers.board_presentation,
                                    preferences=ALX_STORAGE.expanduser() / "Preferences" / "Schematic and layout.md",
                                    image_source=partial(stored_image, look_runtime.store),
                                    block_catalog=(kicad_runtime.provider.design_block_catalog
                                                   if kicad_runtime.provider is not None else None),
                                    status_sink=partial(diagnostics.publish, None))
        executors.update(build_board_agent_executors(board_agent, current_call_id.get))

    broker = CapabilityBroker(
        registry, SafetyGate(policies), executors,
        trace=diagnostics.trace, subsystems=capability_subsystems,
    )

    def dispatch(call, state):
        current_call_id.set(call.call_id)
        goal_state_token = current_goal_state.set(state)
        # Reaching for any bill capability declares the task routine, so the
        # ceiling applies from the first one rather than from the commit.
        if recorded_xero_action(call.capability_id, call.arguments) in BILL_TASK_ACTIONS:
            # The ceiling counts reasoning calls, so it follows the provider
            # executing this turn. The occasion relay is already the durable
            # boundary between autonomous and conversational turns; no model
            # selection or authority changes here.
            usage.set_budget(
                current_conversation_id.get(),
                _bill_budget_for_turn(
                    provider_settings,
                    "" if planned_dispatch.get()
                    else occasion_spend.current_opportunity_id(),
                ),
            )
        try:
            attempt = broker.dispatch(
                call,
                AuthorityContext(
                    principal_reference=voice_settings.primary_person_id,
                    granted_permission_references=frozenset(permissions),
                    evaluated_at=datetime.now(UTC),
                    approvals=() if state is None else state.approvals,
                    standing_scopes=(
                        *mail_post_reply_standing_scopes(state),
                        *captured_invoice_filing_scopes(state),
                        *dhl_mail_scopes(state),
                    ),
                ),
            )
        finally:
            current_goal_state.reset(goal_state_token)
        # A finished bill closes its ceiling window, so the next invoice gets
        # its own. Only a completed capture counts: settling after a refusal
        # or a returned ambiguity would hand the same bill a fresh ceiling and
        # let it keep reasoning.
        if (recorded_xero_action(call.capability_id, call.arguments) in BILL_EXECUTION_ACTIONS
                and _completed(attempt)):
            usage.settle(current_conversation_id.get())
        return attempt

    # The shortest configured approval window governs, so a capability cannot
    # inherit a longer one from another integration.
    approval_windows = tuple(
        value for value in (approval_ttl_seconds, xero_approval_ttl_seconds)
        if value is not None
    )

    # EX-001, time-boxed: one Core answers Friedl, another answers a turn
    # nobody asked for. Selection is one expression over CognitionOrigin, here
    # and nowhere else. The origin boundary exists whether or not the
    # experiment is configured: absent an autonomous Core an autonomous turn is
    # refused, never answered by the conversational model, because a silent
    # fallback would spend on a Core nobody selected and record the result as
    # if the experiment had run.
    # D-075: each Core reads the images she looked at, by digest.
    look_images = partial(stored_image, look_runtime.store)
    conversational_reasoner = build_model_reasoner(
        providers.reasoning, CODE_ROOT,
        on_request_dispatched=ClaudeSubscriptionReasoningModel.acknowledge_setup_token_notice,
        trace=diagnostics.trace,
        image_source=look_images,
    )
    reasoner = OriginSelectedReasoner(
        conversational_reasoner,
        None if providers.autonomous is None
        else build_model_reasoner(
            providers.autonomous,
            CODE_ROOT,
            AUTONOMOUS_MAX_OUTPUT_TOKENS,
            autonomous_ceiling,
            # The bounds and the budget arrive together; ModelReasoner refuses
            # a partial combination, so a bounded autonomous reasoner that
            # could dispatch without withdrawing anything cannot be built.
            LedgerSpendAuthority(
                autonomous_budget,
                provider_settings.autonomous.provider,
                provider_settings.autonomous.model,
                occasion_spend,
                # Links each reservation to the occasion it serves. Without it
                # reservations are stored anonymously and recovery cannot tell
                # a dispatched turn from an undispatched claim, which would let
                # it replay a call that may already have been billed.
                occasion_spend.current_opportunity_id,
            ),
            on_request_dispatched=ClaudeSubscriptionReasoningModel.acknowledge_setup_token_notice,
            trace=diagnostics.trace,
            image_source=look_images,
        ),
        # EX-001 as amended 2026-11-03: the lighter model reasons first, with
        # the same bounds and the same per-occasion spend record.
        None if providers.autonomous_first_pass is None
        else build_model_reasoner(
            providers.autonomous_first_pass,
            CODE_ROOT,
            AUTONOMOUS_MAX_OUTPUT_TOKENS,
            autonomous_ceiling,
            LedgerSpendAuthority(
                autonomous_budget,
                provider_settings.autonomous_first_pass.provider,
                provider_settings.autonomous_first_pass.model,
                occasion_spend,
                occasion_spend.current_opportunity_id,
            ),
            on_request_dispatched=ClaudeSubscriptionReasoningModel.acknowledge_setup_token_notice,
            trace=diagnostics.trace,
            image_source=look_images,
        ),
    )

    # One condition for both halves of D-036's continuation: the Core may
    # install a plan, and a plan may return to her, only together.
    plan_continuation = providers.autonomous is not None
    process_started_at = datetime.now(UTC)
    repository_reader = (
        None if repository_runtime is None else repository_runtime.authority
    )

    # What she runs on, what she may do without asking, and what runs
    # without her: facts of this runtime's composition, so she never has to
    # guess or search her memory for her own setup.
    research_settings = provider_settings.research
    setup: dict[str, Any] = {
        "reasoning_model": (
            f"{provider_settings.reasoning.provider} {provider_settings.reasoning.model}"
        ),
        "coding": {
            "tool": provider_settings.coding.reasoning.provider,
            "model": provider_settings.coding.reasoning.model,
            "available": coding_runtime is not None,
        },
        "voice_model": provider_settings.text_to_speech.model,
        "speech_recognition": (
            f"{provider_settings.speech_to_text.provider} "
            f"{provider_settings.speech_to_text.model}"
        ),
        "thinking_of_your_own": (
            "available: your own time and request_future_cognition wake you"
            if providers.autonomous is not None else "unavailable in this runtime"
        ),
        "research": (
            {
                name: f"{tier.provider} {tier.model}"
                for name, tier in (
                    ("survey", research_settings.survey),
                    ("compare", research_settings.compare),
                    ("judge", research_settings.judge),
                )
                if name in research_settings.enabled_tiers
            }
            if research_runtime.specialist is not None else "unavailable"
        ),
        "research_calls_per_day": research_settings.limits.daily_calls,
        "supplier_bills": (
            "you create and authorise supplier and DHL bills of any amount "
            "without asking (D-018)" if unattended_bills
            else "bill writes need Friedl's approval"
        ),
        # What she is built on, each with the code that talks to it, so she can
        # keep them current: Friedl, 2026-10-14, "ALX should always look for
        # the latest and best way any of her current integrations are built on".
        "integrations": _integrations(
            provider_settings,
            research_settings if research_runtime.specialist is not None else None,
            (
                ("iCloud Mail", "reading, flagging, filing and sending mail over "
                 "IMAP and SMTP", "src/alx/providers/icloud_mail.py, "
                 "src/alx/providers/icloud_mail_send.py", True),
                ("Xero", "contacts, quotes, invoices and bills through the "
                 "Accounting API", "src/alx/providers/xero.py", xero_composed),
                ("DHL", "import duty bills from DHL's emails and documents",
                 "src/alx/providers/dhl.py", xero_composed),
                ("Ship24", "tracking shipments across supported couriers",
                 "src/alx/providers/ship24.py", True),
                ("DigiKey", "order status, invoices, shipping and structured supplier bill values",
                 "src/alx/providers/digikey.py", digikey_provider is not None and xero_composed),
                ("KiCad", "board DRC, confined pcbnew editing on copies, add-only manufacturing "
                 "exports, home/iCloud reference reading and "
                 "approved write-back", "src/alx/providers/kicad.py", True),
                ("LlamaParse", "reading invoices and other documents",
                 "src/alx/providers/llamaparse.py", documents_composed),
                ("Particle", "the BHL readers: Cloud API, event streams and "
                 "usage", "src/alx/providers/particle.py",
                 reader_runtime is not None),
                ("BehaviorLive", "the BHL session calendar",
                 "src/alx/providers/behaviorlive.py", reader_runtime is not None),
                ("Web search", "searching the public web; pages are read "
                 "directly", "src/alx/providers/web_search.py, "
                 "src/alx/providers/web_fetch.py",
                 research_runtime.fetcher is not None),
                ("GitHub", "your repository: pull requests, checks and merges",
                 "src/alx/providers/github_merge.py, "
                 "src/alx/providers/github_pull_request.py",
                 merge_runtime is not None),
                ("Greptile", "external code review through GitHub",
                 "src/alx/providers/github_review.py", review_runtime is not None),
            ),
        ),
        "reaching_friedl_away": (
            "while he is away, what you say to him goes to his phone by iMessage, "
            "and what he sends from it arrives in the phone conversation"
            if phone_settings(environment).is_usable
            else "unavailable: it waits for his next session"
        ),
        "runs_without_you": [
            "mail is scanned and new mail reaches you as events",
            *(
                ["the reader monitor keeps every BHL reader on its schedule "
                 "and records each step (D-043)"]
                if reader_runtime is not None else []
            ),
        ],
    }

    def runtime_facts() -> dict[str, Any]:
        own_times, _set_at = continuity_runtime.store.own_time()
        presence, presence_since = continuity_runtime.store.presence()
        facts = {
            "started_at": process_started_at.isoformat(timespec="seconds"),
            "running_commit": running_commit,
            "main_commit": (
                "" if repository_reader is None else repository_reader.main_commit()
            ),
            "setup": setup,
            "own_time": list(own_times),
            "presence": {
                "state": presence,
                "since": "" if presence_since is None
                else presence_since.isoformat(timespec="minutes"),
            },
        }
        facts.update(ClaudeSubscriptionReasoningModel.setup_token_notice_facts())
        return facts

    core = CoreAgent(
        goal_store,
        reasoner,
        dispatch,
        registry.list_definitions(),
        memory_store,
        plan_continuation=plan_continuation,
        # A planned step on a background worker names its goal's conversation
        # for the executors, exactly as a reasoning step's budget check does.
        bind_dispatch=bind_planned_dispatch,
        # The operator's live execution trace: each reasoning call's purpose,
        # plan and goal transitions, refusals.
        trace=diagnostics.trace,
        # A background occasion has no person turn; its response reaches the
        # principal, whose relationship memories she is shown on every turn.
        principal_person_id=voice_settings.primary_person_id,
        runtime_facts=runtime_facts,
        approval_ttl_seconds=min(approval_windows) if approval_windows else None,
        budget_check=budget_check,
        # Read from the policies themselves, so a capability that requires an
        # approval grounded in Friedl's turn is bound to one action per turn
        # without anything naming it here. Adding such a capability later
        # inherits the rule; nothing has to remember to list it.
        #
        # A policy that allows a standing scope is excluded. Those are
        # authorised by a scope that stays valid across turns rather than by
        # what Friedl just said, so one instruction does not spend them:
        # binding them stopped mail cleanup after a single message, refusing
        # the second trash or mark-seen of a turn whose authority was never
        # the turn in the first place.
        turn_bound_capabilities=frozenset(
            capability_id
            for capability_id, policy in policies.items()
            if policy.approval_required and not policy.standing_scope_allowed
        ),
        # D-074: the actions of those capabilities that need no approval.
        approval_exempt_when={
            capability_id: policy.approval_exempt_when
            for capability_id, policy in policies.items()
            if policy.approval_exempt_when
        },
        # The other half of the same reading: capabilities that reach outside
        # but need only permission. Without it the Core cannot tell that an
        # approval was never required, so a volunteered one is validated
        # against Friedl's latest turn and a background read is refused.
        approval_free_capabilities=frozenset(
            capability_id
            for capability_id, policy in policies.items()
            if not policy.approval_required
        ),
        # One bounded, recency-ordered list, from the one continuity store,
        # for every turn. There is deliberately no separate assembly for an
        # unprompted turn: a second builder would decide what she is like when
        # nobody is watching.
        open_thoughts=lambda: continuity_runtime.store.open_thoughts(
            OPEN_THOUGHT_LIMIT
        ),
        # Her pending revisits, bounded the same way, for every turn. So she
        # can see what she already asked to come back to, and withdraw what
        # another revisit or finished work has made unnecessary.
        pending_revisits=lambda: continuity_runtime.store.pending()[
            :PENDING_REVISIT_LIMIT
        ],
        # Her open enquiries, from the one notebook store. Context only: a
        # thread never creates an occasion, and nothing here schedules a
        # return to one. Continuity of interest; opportunity stays hers to
        # ask for through request_future_cognition.
        open_notebook_threads=lambda: research_runtime.store.open_threads(
            OPEN_NOTEBOOK_THREAD_LIMIT
        ),
        undelivered_responses=lambda: opportunity_ledger.undelivered(),
        # A refused goal proposal left no trace on 2026-09-04, so a live
        # rejection could not be diagnosed. Mechanical facts to the log only:
        # which references were cited, and which rule refused them.
        record_goal_rejection=lambda record: LOGGER.info(
            "Goal proposal rejected: %s", record,
        ),
    )
    live_server: list[Any] = []
    gateway = ConversationGateway(
        core,
        conversation_store,
        contextual_events=mail_runtime.source.contextual_events,
        conversation_events=program_source.contextual_events,
        # The server is built below; until then there is no screen.
        live_thread=lambda: None if not live_server else live_server[0].live_conversation(),
    )
    # One Core-turn lock for the whole runtime. Person turns and autonomous
    # turns serialize through this same object: AL/X has one Core, so she has
    # one turn at a time regardless of what caused the turn.
    core_turn_lock = asyncio.Lock()
    session = VoiceSession(
        gateway,
        providers.speech_to_text,
        providers.text_to_speech,
        voice_settings.primary_person_id,
        voice_settings.core_step_budget,
        voice_settings.goal_retention_days,
        diagnostics=diagnostics,
        core_turn_lock=core_turn_lock,
        turn_origin_sink=lambda person: person_turn_in_progress.__setitem__(0, person),
        activity=activity,
        undelivered=opportunity_ledger.undelivered,
    )
    # D-043: keeps the readers on their schedules and records every step.
    reader_watch = None if reader_runtime is None else reader_monitor(
        reader_runtime, _with_call_id(current_call_id, "reader-monitor"))
    # D-049: Friedl's phone, by iMessage. Absent unless enabled with his handle.
    phone_configuration = phone_settings(environment)
    phone_link = None
    if phone_configuration.is_usable:
        phone_link = PhoneLink(
            IMessageChannel(phone_configuration.handle),
            session,
            storage_root / "phone-cursor.json",
            continuity_runtime.store.presence,
            poll_seconds=phone_configuration.poll_seconds,
        )
        LOGGER.info("Phone link enabled (iMessage)")
    server = LiveVoiceServer(
        session,
        voice_settings.host,
        voice_settings.port,
        provider_settings.speech_to_text.sample_rate_hz,
        CODE_ROOT / "src/alx/interfaces/assets",
        display=display_board.snapshot,
        display_drawn=display_board.mark_drawn,
        display_asset=display_board.asset,
        reader_tile=None if reader_runtime is None else tile_source(
            reader_runtime.calendar, lambda: datetime.now(UTC), monitor=reader_watch,
            display=ReaderSettings.from_environment(environment).display),
        # Retry copies of delivered replies into Friedl's conversation.
        relay=gateway.relay_response,
        locate=gateway.locate_reply,
        pending=SQLitePendingRelays(storage_root / "pending-messages.sqlite3"),
        # Whether Friedl is here or away, for the icon on his screen.
        presence=continuity_runtime.store.presence,
        phone=phone_link,
        mark_undelivered=opportunity_ledger.mark_response_undelivered,
    )
    live_server.append(server)
    if phone_link is not None:
        phone_link.fallback = lambda text: server.deliver(PHONE_CONVERSATION_ID, text)
    # Every kind of occasion reaches the Core through one producer, one
    # runner and one tick. A finished external task joins the matured requests
    # here rather than bringing a second tick, which would be a competing
    # production path to the same outcome.
    program_source.recover(autonomous_budget)
    occasion_sources: list[Any] = [cognition_source, program_source]
    # A plan that needs her is offered through the same runner. Its
    # attention, offers and cap live on the plan; when automatic offers are
    # exhausted it is retained as a one-line conversation note, which
    # costs no reasoning call. There is no startup recovery: the first tick
    # reconciles every plan exactly as every later tick does.
    plan_source = PlanAttentionSource(
        goal_store, opportunity_ledger, enabled=plan_continuation,
        notify=gateway.retain_plan_stop_note,
        # An offer is paid only if the spend ledger recorded that it reached
        # the provider; a budget stop or a disabled reasoner costs nothing.
        spend=autonomous_budget,
        ready=core.plan_evidence_ready,
    )
    occasion_sources.append(plan_source)
    # An active goal with outstanding work and nothing carrying it forward is
    # offered back to her, a few times, instead of waiting for Friedl to ask.
    idle_goal_source = IdleGoalSource(
        goal_store, opportunity_ledger, enabled=plan_continuation,
        spend=autonomous_budget,
    )
    idle_goal_source.recover(autonomous_budget)
    occasion_sources.append(idle_goal_source)
    def planned_cancel(job):
        if job.call.capability_id == BOARD_AGENT_DEFINITION.capability_id and board_agent is not None:
            board_agent.stop()
        elif coding_runtime is not None:
            coding_runtime.agent.cancel(job.call.call_id)

    plan_workers = PlanWorkers(
        core, core_turn_lock, plan_source,
        # The capabilities with their own cancel: a running coding job, and a
        # running board job (D-083), which also stops when she withdraws its plan.
        cancel_dispatch=planned_cancel,
        cancel_withdrawn=lambda job: (board_agent.stop() if board_agent is not None and
                                      job.call.capability_id == BOARD_AGENT_DEFINITION.capability_id else None),
        reconcile_replies=lambda: (
            gateway.reconcile_plan_announcements(),
            gateway.deliver_plan_stop_notes(lambda turn: server.deliver(
                turn.conversation_id,
                StoredResponse(turn.content, turn.turn_id, turn.conversation_id,
                               turn.provenance.content_expires_at if turn.provenance else None),
            )),
        ),
    )
    # Observed mail joins them for the same reason, and to end the same
    # coupling the due-cognition tick was built to avoid. Mail used to reach
    # the Core only through a generator a live voice session drained, so
    # whether AL/X could think about a message depended on whether a browser
    # was open. Watching the mailbox was already a property of the process;
    # now thinking about what it found is too.
    # Each message continues the thread its own identifier headers name, so
    # unrelated correspondence does not share a history, unfinished goals or
    # autonomous responses. The producer derives that per observation; nothing
    # here chooses a thread.
    mail_cognition_source = MailCognitionSource(
        mail_runtime.source,
        opportunity_ledger,
        enabled=providers.autonomous is not None,
    )
    # The same restart-safe recovery its siblings get. A claim left behind by a
    # stopped run would hide an observation that had already arrived, and
    # nothing would ever raise it again. Done before the runner starts, so no
    # occasion is offered from a half-recovered ledger.
    reclaimed_mail = mail_cognition_source.recover(autonomous_budget)
    if reclaimed_mail:
        LOGGER.info(
            "Reclaimed %d mail occasion(s) left claimed by a stopped run",
            len(reclaimed_mail),
        )
    occasion_sources.append(mail_cognition_source)
    if task_runtime is not None:
        completed_work_source = CompletedWorkSource(
            task_runtime.store,
            opportunity_ledger,
            enabled=providers.autonomous is not None,
        )
        # Finished external work needs the same restart-safe recovery the
        # matured requests get, and for a sharper reason: a claim left behind
        # by a stopped run would hide a result that had already arrived, and
        # nothing would ever raise it again. Done before the runner starts, so
        # no occasion is offered from a half-recovered ledger.
        reclaimed_work = completed_work_source.recover(autonomous_budget)
        if reclaimed_work:
            LOGGER.info(
                "Reclaimed %d completed-work occasion(s) left claimed"
                " by a stopped run",
                len(reclaimed_work),
            )
        occasion_sources.append(completed_work_source)
    # One occasion for this process starting, so work held "until a restart"
    # resumes without Friedl having to prompt it.
    runtime_started_source = RuntimeStartedSource(
        opportunity_ledger, process_started_at,
        enabled=providers.autonomous is not None,
    )
    runtime_started_source.recover(autonomous_budget)
    occasion_sources.append(runtime_started_source)
    # Her own time of day (D-024, amended 2026-10-14).
    own_time_source = OwnTimeSource(
        continuity_runtime.store, opportunity_ledger,
        enabled=providers.autonomous is not None,
    )
    own_time_source.recover(autonomous_budget)
    occasion_sources.append(own_time_source)
    occasion_source: Any = (
        occasion_sources[0]
        if len(occasion_sources) == 1
        else CombinedOccasionSource(*occasion_sources)
    )

    # Occasions too large for the autonomous input bound are held durably and
    # released when the bound changes or the retry interval passes, rather
    # than rebuilt and refused on every tick.
    autonomous_holds = (
        None if autonomous_ceiling is None
        else InputBoundHolds(opportunity_ledger, autonomous_ceiling)
    )
    autonomous_runner = AutonomousCognitionRunner(
        occasion_source,
        opportunity_ledger,
        gateway,
        voice_settings.core_step_budget,
        voice_settings.goal_retention_days,
        response_transport=server,
        spend_observer=occasion_spend,
        commissioning_limit=autonomous_commissioning_limit(environment),
        holds=autonomous_holds,
        trace=diagnostics.trace,
    )
    due_cognition = DueCognitionSource(
        occasion_source,
        autonomous_runner,
        core_turn_lock,
        autonomous_due_check_seconds(environment),
        reopen=None if autonomous_holds is None else autonomous_holds.reopen,
        advance_plans=plan_workers.advance,
        recover_programs=program_source.reconcile_pending,
    )
    # A plan a turn has just made runnable starts on the next tick; wake it,
    # so the first step follows the turn instead of up to a tick later.
    core.plan_runnable_listener = due_cognition.wake
    # Watching the mailbox is not a property of whether Friedl has a browser
    # open, so the scan lives here beside the transport rather than inside a
    # voice exchange. It is purely mechanical: it discovers, advances the
    # cursor and reconciles into durable state, and makes no Core call. What
    # it finds reaches AL/X through the one delivery path a session already
    # owns.

    mail_store_lock = asyncio.Lock()
    mail_poller = MailPoller(
        mail_runtime.source,
        mail_settings.poll_seconds,
        mail_store_lock,
    )
    try:
        async with asyncio.TaskGroup() as runtime_tasks:
            runtime_tasks.create_task(server.serve_forever())
            runtime_tasks.create_task(due_cognition.run())
            runtime_tasks.create_task(mail_poller.run())
            if phone_link is not None:
                runtime_tasks.create_task(phone_link.run())
            if reader_runtime is not None:
                # D-041: today's calendar, kept current for the BHL tile; then
                # D-043: each reader checked and kept on its schedule.
                runtime_tasks.create_task(
                    reader_poller(reader_runtime, _with_call_id(current_call_id, "reader-refresh"),
                                  reader_watch).run())
                # D-043: readers asking for their schedule are answered.
                runtime_tasks.create_task(reader_listener(reader_runtime, reader_watch).run())
            if task_runtime is not None:
                runtime_tasks.create_task(task_runtime.poller.run())
            if sandbox_runtime is not None:
                # D-027's retention deadline is a property of time passing, not
                # of anything happening. Swept only at composition and before
                # each experiment, an idle runtime kept the last session's
                # bytes indefinitely.
                runtime_tasks.create_task(sandbox_runtime.retention.run())
    finally:
        # Planned steps run outside the Core lock, so the lock alone cannot
        # say they are done. Stop starting them and wait for each started one
        # to record its result before anything below closes a store.
        await plan_workers.stop()
        # Cancelling the producer does not stop work already running inside
        # asyncio.to_thread: the coroutine unwinds while the worker keeps going.
        # Closing the stores here would then pull SQLite connections out from
        # under a Core turn mid-write. Taking the shared lock waits for whatever
        # critical section is executing to reach its own durable boundary, and
        # nothing new can start because the producer is already cancelled.
        async with core_turn_lock:
            pass
        # The same wait for the mail scan: cancelling its task does not stop a
        # scan already running on a worker thread, and closing the observation
        # store under one would pull SQLite out from beneath a write.
        async with mail_store_lock:
            pass
        mail_runtime.observations.close()
        conversation_store.close()
        memory_store.close()
        research_runtime.close()
        goal_store.close()


class _AnsweredPageRequests(logging.Filter):
    """Drop the websockets line for an ordinary page request it answered.

    The page polls /presence.json and the reader tile every five seconds over
    plain HTTP on the voice server. websockets logs each answered request as
    "connection rejected (200 OK)": 2,268 lines on 2026-10-15, in the log AL/X
    reads to diagnose herself (D-050). Only that exact record with status 200
    is dropped; a refusal with any other status is still logged.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        return not (
            record.msg == "connection rejected (%d %s)"
            and isinstance(record.args, tuple)
            and record.args[:1] == (200,)
        )


def main(argv: list[str] | None = None) -> None:
    # The checkout is named, not inferred from this file: the launcher runs
    # code extracted from committed main, which lives outside the checkout
    # whose .env, storage and repository authority the runtime serves.
    parser = argparse.ArgumentParser(prog="alx.bootstrap.live_voice")
    parser.add_argument("--checkout", type=Path, required=True)
    repository_root = parser.parse_args(argv).checkout.resolve()
    logging.basicConfig(
        level=logging.INFO,
        handlers=[RuntimeLogHandler(repository_root / ".alx/runtime/live_voice.log")],
    )
    logging.getLogger("websockets.server").addFilter(_AnsweredPageRequests())
    try:
        asyncio.run(run(repository_root))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
