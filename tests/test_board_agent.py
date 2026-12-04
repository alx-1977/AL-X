"""D-083: the board agent does a whole board job in one session, paused between steps.

On 15 Nov AL/X spent 132 reasoning rounds and 15 fresh sessions to reach the
schematic step of a two-part swap. The agent keeps one session, works in big
steps, and waits at each step for Friedl's answer through her.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from alx.contracts import (  # noqa: E402
    CapabilityAttempt, CapabilityAttemptDisposition, CapabilityCall, CapabilityDefinition,
    CapabilityResult, CapabilityResultState, ModelCompletion, SideEffect, StructuredSchema, ValueKind,
)
from alx.specialists.board_agent import REPORT_TOOL, BoardJobAgent  # noqa: E402
from alx.contracts.kicad import presentation_edit_scope  # noqa: E402
from alx.tools.board_agent import (  # noqa: E402
    BOARD_AGENT_KICAD_ACTIONS, DEFINITION, board_agent_call_refusal, build_board_agent_executors,
)

OBJECT = StructuredSchema(ValueKind.OBJECT)
KICAD = CapabilityDefinition("kicad", "KiCad", OBJECT, OBJECT, SideEffect.EFFECTFUL)


def call(arguments: dict) -> dict:
    return {"name": "call_capability", "input": {"capability_id": "kicad",
                                                 "arguments_json": json.dumps(arguments)}}


def report(status: str, step: str) -> dict:
    return {"name": REPORT_TOOL, "input": {
        "status": status, "step": step, "summary": step + " ready", "work_copy_id": "w" * 32,
        "work_copy_revision": "r1", "checks": ["nothing new against the original"],
        "questions": [], "open_points": []}}


class SessionModel:
    """A native session: each request either starts one or answers its pending call."""

    def __init__(self, steps: list) -> None:
        self.steps = list(steps)
        self.requests, self.abandoned, self.sessions = [], 0, 0

    def complete(self, request):
        self.requests.append(request)
        if request.tool_result is None:
            self.sessions += 1
        return ModelCompletion("fake", "opus", {}, {}, tool_use=self.steps.pop(0))

    def abandon_session(self) -> None:
        self.abandoned += 1


class BoardAgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dispatched = []

    def dispatch(self, item):
        self.dispatched.append(item)
        return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True,
                                 CapabilityResult(item.call_id, item.capability_id,
                                                  CapabilityResultState.SUCCEEDED, {"ok": True}))

    def agent(self, model):
        return BoardJobAgent(model, self.dispatch, (KICAD,), Path(self.folder.name))

    def test_presentation_requires_the_latest_report_to_be_schematic_ready(self):
        for status, step in (("question", "schematic"), ("step_ready", "placement"),
                             ("step_ready", "routing"), ("done", "schematic")):
            with self.subTest(status=status, step=step):
                presentation = SessionModel([])
                agent = BoardJobAgent(SessionModel([report(status, step)]), self.dispatch, (KICAD,),
                                      Path(self.folder.name), presentation_model=presentation)
                execute = build_board_agent_executors(agent, lambda: "c")[DEFINITION.capability_id]
                job = execute({"brief": "Engineering"}).values["job_id"]
                self.assertEqual(execute({"job_id": job, "pass": "presentation"}).failure["code"],
                                 "schematic_not_ready")
                self.assertEqual(presentation.requests, [])
                self.assertEqual(execute({"job_id": job, "pass": "presentation", "message": "go"})
                                 .failure["code"], "arguments_unusable")

    def test_presentation_reuses_ready_copy_and_journal_once_across_restart(self):
        copy_id = "w" * 32
        scopes = []
        usage = {"input_tokens": 17, "output_tokens": 13, "cached_tokens": 0, "reasoning_tokens": 0}

        def dispatch(item):
            scopes.append(presentation_edit_scope.get())
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                {"action": "edit", "result": {"work_copy_id": copy_id, "work_copy_revision": "r2"}}))

        class PresentationModel(SessionModel):
            def complete(self, request):
                result = super().complete(request)
                if result.tool_use is not None:
                    return ModelCompletion("presentation-subscription", "presentation-model", {},
                                           tool_use=result.tool_use)
                ready = report("step_ready", "schematic")["input"]
                ready.update(summary="Aligned the root sheet", work_copy_revision="r2")
                return ModelCompletion("presentation-subscription", "presentation-model", ready, usage)

        engineering = SessionModel([report("step_ready", "schematic"), report("step_ready", "placement")])
        folder = Path(self.folder.name)
        original = BoardJobAgent(engineering, dispatch, (KICAD,), folder)
        execute = build_board_agent_executors(original, lambda: "c")[DEFINITION.capability_id]
        job = execute({"brief": "Engineering request"}).values["job_id"]
        presenter = PresentationModel([
            call({"action": "take_edits", "work_copy_id": copy_id}),
            call({"action": "edit", "work_copy_id": "other", "script": "pass", "intent": []}),
            call({"action": "edit", "work_copy_id": copy_id, "script": "pass", "intent": []}),
            None,
        ])
        agent = BoardJobAgent(engineering, dispatch, (KICAD,), folder, presentation_model=presenter)
        execute = build_board_agent_executors(agent, lambda: "c")[DEFINITION.capability_id]
        passed = execute({"job_id": job, "pass": "presentation"})
        self.assertEqual(passed.values["report"]["summary"], "Aligned the root sheet")
        self.assertEqual([item["outcome"] for item in passed.values["calls"]],
                         ["presentation_work_copy_only", "presentation_work_copy_only", "succeeded"])
        self.assertEqual([(scope.work_copy_id, scope.work_copy_revision) for scope in scopes], [(copy_id, "r1")])
        self.assertIsNone(presentation_edit_scope.get())
        request = presenter.requests[0]
        self.assertIn("tools/reference_p0005/", request.messages[1].content)
        self.assertNotIn("Engineering request", request.messages[1].content)
        self.assertEqual(json.loads(request.messages[-1].content)["work_copy"]["work_copy_id"], copy_id)
        self.assertEqual(request.affinity_key, f"{job}:presentation")
        journal = json.loads((folder / f"{job}.json").read_text())
        self.assertEqual(journal["events"][-1]["report"]["work_copy_revision"], "r2")
        self.assertEqual(journal["events"][0]["report"]["work_copy_revision"], "r1")
        calls = [json.loads(line) for line in (folder / f"{job}.calls.jsonl").read_text().splitlines()]
        self.assertEqual([entry["pass"] for entry in calls], ["presentation"] * 3)
        logged = [json.loads(line) for line in (folder / f"{job}.model-calls.jsonl").read_text().splitlines()]
        # The engineering stretch is logged too, without the presentation mark.
        self.assertEqual([entry.get("pass") for entry in logged[:1]], [None])
        model_calls = [entry for entry in logged if entry.get("pass") == "presentation"]
        self.assertEqual([entry["outcome"] for entry in model_calls], ["tool"] * 3 + ["completed"])
        self.assertEqual(model_calls[-1]["session_usage"], usage)
        self.assertEqual((model_calls[-1]["provider"], model_calls[-1]["model"]),
                         ("presentation-subscription", "presentation-model"))
        restarted = BoardJobAgent(engineering, dispatch, (KICAD,), folder, presentation_model=presenter)
        execute = build_board_agent_executors(restarted, lambda: "c")[DEFINITION.capability_id]
        self.assertEqual(execute({"job_id": job, "pass": "presentation"}).failure["code"],
                         "presentation_already_started")
        self.assertEqual(execute({"job_id": job, "message": "Approved"}).values["report"]["step"], "placement")
        self.assertEqual(len(presenter.requests), 4)

    def test_activity_follows_calls_and_survives_a_new_stretch(self):
        from alx.interfaces.diagnostic_feed import VoiceDiagnosticFeed

        folder = Path(self.folder.name)
        feed, status = VoiceDiagnosticFeed(), []
        unsubscribe, _ = feed.subscribe(lambda owner, event: status.append(event))
        self.addCleanup(unsubscribe)

        def dispatch(item):
            result = {"files_changed": ["RS485_Port.kicad_sch"], "gate": {"style": [], "erc": []}}
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True,
                                     CapabilityResult(item.call_id, "kicad", CapabilityResultState.SUCCEEDED,
                                                      {"action": "edit", "result": {"change_report": result}}))

        model = SessionModel([call({"action": "check", "project_dir": "/Projects/P0005-TEST-original"}),
                              call({"action": "edit"}), report("step_ready", "schematic")])
        agent = BoardJobAgent(model, dispatch, (KICAD,), folder,
                              block_catalog=lambda: {"RS485_Isolated_Port": "Isolated port"},
                              status_sink=lambda event: feed.publish(None, event))
        first = agent.work(job_id=None, brief="Draw a port", message=None, max_calls=5)
        job = first["job_id"]
        update = status[-2]
        self.assertEqual((update["project"], update["sheet"], update["call_number"], update["last_check"]),
                         ("P0005", "RS485_Port", 2, "clean"))
        self.assertTrue(status[-1]["terminal"])
        self.assertIn("- RS485_Isolated_Port — Isolated port", model.requests[0].messages[0].content)
        model = SessionModel([call({"action": "edit"}), report("done", "schematic")])
        agent = BoardJobAgent(model, dispatch, (KICAD,), folder,
                              status_sink=lambda event: feed.publish(None, event))
        agent.work(job_id=job, brief=None, message="Continue", max_calls=5)
        self.assertEqual(status[-2]["call_number"], 3)
        lines = (folder / f"{job}.calls.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line)["call_number"] for line in lines], [1, 2, 3])
        detach, replay = feed.subscribe(lambda owner, event: None)
        detach()
        self.assertEqual(replay, ())

    def test_edit_crops_reach_the_next_model_request(self):
        pictures = {"sheet": b"sheet PNG", "board": b"board PNG"}
        def dispatch(call):
            result = CapabilityResult(call.call_id, "kicad", CapabilityResultState.SUCCEEDED,
                                      {"action": "edit", "result": {}, "image_sha256s": list(pictures)})
            return CapabilityAttempt(call, CapabilityAttemptDisposition.EXECUTED, True, result)
        model = SessionModel([call({"action":"edit","script":"pass","intent":[]}), report("step_ready","schematic")])
        agent = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name), image_source=pictures.get)
        agent.work(job_id=None, brief="Draw a sheet", message=None, max_calls=4)
        self.assertEqual([image.data for image in model.requests[-1].tool_images], list(pictures.values()))

    def test_each_stretch_is_a_fresh_session_started_from_the_journal_and_his_preferences(self) -> None:
        prefs = Path(self.folder.name) / "prefs.md"
        prefs.write_text("- GND ports face down.")
        model = SessionModel([call({"action": "edit"}), call({"action": "render"}), report("step_ready", "schematic"),
                              call({"action": "edit"}), report("step_ready", "placement")])
        agent = BoardJobAgent(model, self.dispatch, (KICAD,), Path(self.folder.name), preferences=prefs)
        first = agent.work(job_id=None, brief="On P0009, replace the two RF switches.", message=None, max_calls=10)
        self.assertEqual((first["status"], first["report"]["step"], len(first["calls"])), ("step_ready", "schematic", 2))
        second = agent.work(job_id=first["job_id"], brief=None, message="Approved.", max_calls=10)
        self.assertEqual((second["status"], second["report"]["step"]), ("step_ready", "placement"))
        # A new session for the second stretch, from the journal: the old pictures and results stay behind.
        self.assertEqual(model.sessions, 2)
        self.assertGreaterEqual(model.abandoned, 2)
        fresh = model.requests[3]
        self.assertIsNone(fresh.tool_result)
        history = json.loads(fresh.messages[-1].content)
        self.assertEqual([list(event)[0] for event in history["events"]], ["report", "alx"])
        self.assertEqual(history["events"][-1], {"alx": "Approved."})
        self.assertIn("GND ports face down.", fresh.messages[0].content)
        self.assertEqual(model.requests[0].kind, "board_agent")

    def test_a_job_remembers_what_it_read_across_stretches(self) -> None:
        """19 Nov 2026: 405 calls in one job, 108 exact repeats; each stretch read the same
        datasheets again. An identical unchanging read is answered from the first one, and the
        next stretch is told what was read."""
        def dispatch(item):
            self.dispatched.append(item)
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                {"action": item.arguments["action"], "result": {"path": "/ds/TPT75176B.pdf", "pages": "1-4"}}))
        datasheet = {"action": "fetch_datasheet", "part_number": "TPT75176B-DF6R"}
        reading = {"action": "read_reference", "path": "/ds/TPT75176B.pdf", "offset": 0}
        copy_read = {"action": "read_reference", "path": "/x/.alx/runtime/kicad/abc/project/a.kicad_sch"}
        model = SessionModel([call(datasheet), call(reading), call(datasheet), call(copy_read), call(copy_read),
                              report("step_ready", "schematic"), call(reading), report("step_ready", "placement")])
        agent = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name))
        first = agent.work(job_id=None, brief="Add the RS485 LEDs.", message=None, max_calls=20)
        self.assertEqual(len(first["calls"]), 5)
        # The datasheet was fetched once; work-copy reads always run (edits change them).
        actions = [item.arguments["action"] for item in self.dispatched]
        self.assertEqual(actions.count("fetch_datasheet"), 1)
        self.assertEqual(sum(1 for item in self.dispatched if item.arguments.get("path", "").endswith("a.kicad_sch")), 2)
        self.assertTrue(first["calls"][2].get("repeated_read"))
        second = agent.work(job_id=first["job_id"], brief=None, message="Approved.", max_calls=20)
        self.assertEqual(second["status"], "step_ready")
        history = json.loads(model.requests[6].messages[-1].content)
        asked = [note["asked"].get("action") for note in history["already_read"]]
        self.assertIn("fetch_datasheet", asked)
        self.assertIn("/ds/TPT75176B.pdf", json.dumps(history["already_read"]))
        # Across stretches the identical datasheet read is still answered from the first.
        self.assertEqual(sum(1 for item in self.dispatched if item.arguments == reading), 1)

    def test_a_repeated_facts_lookup_says_so_until_facts_are_saved(self) -> None:
        """28 Nov replay: six of 17 facts lookups asked again for a part just answered."""
        def dispatch(item):
            self.dispatched.append(item)
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                {"action": item.arguments["action"], "result": {"part": "SW1", "found": False}}))
        lookup = {"action": "part_facts", "part": "SW1"}
        saving = {"action": "part_facts", "part": "SW1", "source": "/ds/sw1.pdf",
                  "pins": [{"number": "1", "name": "A", "page": 2}]}
        fitting = {"action": "part_facts", "part": "SW1", "fits": "FireFli_Connectors:J1"}
        model = SessionModel([call(lookup), call(lookup), call(saving), call(lookup), call(fitting), call(fitting),
                              call(lookup), report("step_ready", "schematic")])
        agent = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name))
        done = agent.work(job_id=None, brief="Add a switch.", message=None, max_calls=20)
        self.assertEqual(done["status"], "step_ready")
        self.assertTrue(done["calls"][1].get("repeated_read"))
        self.assertIn("asked_before", json.loads(model.requests[2].tool_result))
        # After a save the lookup runs again: the facts changed.
        self.assertFalse(done["calls"][3].get("repeated_read"))
        # A fits save is a save (review of #255): it runs each time and the next lookup runs again.
        self.assertEqual(sum(1 for item in self.dispatched if item.arguments == fitting), 2)
        self.assertEqual(sum(1 for item in self.dispatched if item.arguments == lookup), 3)

    def test_alx_can_stop_a_running_stretch(self) -> None:
        agent_box = {}

        class StoppingModel(SessionModel):
            def complete(inner, request):
                result = super().complete(request)
                if len(inner.requests) == 2:
                    self.assertTrue(agent_box["agent"].stop(agent_box["job"]))
                return result
        model = StoppingModel([call({"action": "edit"}), call({"action": "edit"}), call({"action": "edit"})])
        agent = self.agent(model)
        agent_box["agent"] = agent
        original = agent._save

        def save(job_id, journal):
            agent_box["job"] = job_id
            original(job_id, journal)
        agent._save = save
        outcome = agent.work(job_id=None, brief="Route it.", message=None, max_calls=10)
        self.assertEqual((outcome["status"], outcome["stop_reason"]), ("stopped", "stopped_by_alx"))
        self.assertEqual(len(outcome["calls"]), 1)
        self.assertFalse(agent.stop(agent_box["job"]))
        executor = build_board_agent_executors(agent, lambda: "c")["delegate_board_job"]
        self.assertEqual(executor({"stop": True, "job_id": agent_box["job"]}).values["status"], "not_running")
        self.assertEqual(executor({"stop": True}).failure["code"], "arguments_unusable")

    def test_every_call_is_journalled_and_a_retry_carries_on_from_it_unless_stopped(self) -> None:
        """15 Nov: a retried session started again from the first brief and made a second copy."""
        def dispatch(item):
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                {"action": "check", "result": {"work_copy_id": "c" * 32, "work_copy_revision": "r7"}}))
        model = SessionModel([call({"action": "check", "project_dir": "/p"}), call({"action": "edit"}),
                              report("step_ready", "schematic")])
        agent = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name))
        outcome = agent.work(job_id=None, brief="Swap U6.", message=None, max_calls=10)
        journal = json.loads((Path(self.folder.name) / (outcome["job_id"] + ".json")).read_text())
        self.assertEqual(journal["work_copy"], {"work_copy_id": "c" * 32, "work_copy_revision": "r7"})
        self.assertEqual(len(journal["receipts"]), 2)
        # A retry starts from the journal as it is, with the work done so far.
        renewed = model.requests[-1].on_retry(RuntimeError("cli_failed"))
        latest = json.loads(renewed.messages[-1].content)
        self.assertEqual(latest["work_copy"]["work_copy_id"], "c" * 32)
        self.assertEqual(len(latest["latest_calls"]), 2)
        # After a stop, a retry is refused instead of starting the agent again.
        agent._stop.set()
        from alx.specialists.board_agent import BoardJobStopped
        with self.assertRaises(BoardJobStopped):
            model.requests[-1].on_retry(RuntimeError("cli_failed"))

    def test_a_stop_that_meets_a_retry_ends_the_stretch_as_stopped(self) -> None:
        from alx.specialists.board_agent import BoardJobStopped

        class RetriedModel(SessionModel):
            def complete(inner, request):
                if len(inner.requests) == 1:
                    inner.requests.append(request)
                    agent.stop()
                    request.on_retry(RuntimeError("cli_failed"))
                return super().complete(request)
        model = RetriedModel([call({"action": "edit"}), call({"action": "edit"})])
        agent = self.agent(model)
        agent._running = "x"
        outcome = agent.work(job_id=None, brief="Route.", message=None, max_calls=10)
        self.assertEqual((outcome["status"], outcome["stop_reason"]), ("stopped", "stopped_by_alx"))
        self.assertIsNotNone(BoardJobStopped)

    def test_a_stretch_stops_at_its_bound_and_an_unknown_job_is_refused(self) -> None:
        model = SessionModel([call({"action": "edit"})] * 5)
        outcome = self.agent(model).work(job_id=None, brief="Route it.", message=None, max_calls=2)
        self.assertEqual((outcome["status"], outcome["stop_reason"], len(outcome["calls"])),
                         ("stopped", "call_limit", 2))
        executor = build_board_agent_executors(self.agent(SessionModel([])), lambda: "c")["delegate_board_job"]
        self.assertEqual(executor({"job_id": "nope", "message": "go"}).failure["code"], "job_unknown")
        self.assertEqual(executor({"brief": "x", "job_id": "y"}).failure["code"], "arguments_unusable")
        self.assertEqual(executor({}).failure["code"], "arguments_unusable")

    def test_each_stretch_is_measured_and_carrying_on_without_progress_needs_his_approval(self) -> None:
        """P0026, 4 Dec 2026: 800 calls over three stretches took ERC from 16 to 15 and nothing noticed."""
        counts = {"erc": 16}

        def dispatch(item):
            self.dispatched.append(item)
            if item.arguments.get("action") == "check":
                values = {"action": "check", "result": {
                    "work_copy_id": "w" * 32, "work_copy_revision": "r", "totals": {"error": 3},
                    "erc": {"totals": {"error": counts["erc"]}}, "library": {"off_library_count": 99}}}
            else:
                values = {"action": "edit", "result": {"work_copy_id": "w" * 32, "work_copy_revision": "r"}}
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED, values))
        model = SessionModel([call({"action": "edit"}), call({"action": "copy_library"})]
                             + [call({"action": "edit"})] * 30)
        agent = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name))
        library_copy = "l" * 32
        board_dispatch = dispatch

        def dispatch_library(item):
            if item.arguments.get("action") == "copy_library":
                self.dispatched.append(item)
                return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                    item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                    {"action": "copy_library", "result": {"work_copy_id": library_copy, "work_copy_revision": "x"}}))
            return board_dispatch(item)
        agent._board_dispatch = dispatch_library
        first = agent.work(job_id=None, brief="Clean up the import.", message=None, max_calls=2)
        # A library copy never becomes the job's copy: the stretch measures the board copy.
        self.assertEqual(json.loads((Path(self.folder.name) / (first["job_id"] + ".json")).read_text())
                         ["work_copy"]["work_copy_id"], "w" * 32)
        job = first["job_id"]
        self.assertEqual(first["progress"]["now"]["erc_errors"], 16)
        self.assertNotIn("moved", first["progress"])
        counts["erc"] = 15
        executor = build_board_agent_executors(agent, lambda: "c")["delegate_board_job"]
        second = executor({"job_id": job, "message": "carry on", "max_calls": 2})
        self.assertTrue(second.values["progress"]["moved"])
        # The third stretch moves nothing: carrying on is refused with the counts.
        third = executor({"job_id": job, "message": "carry on", "max_calls": 2})
        self.assertFalse(third.values["progress"]["moved"])
        refused = executor({"job_id": job, "message": "carry on", "max_calls": 2})
        self.assertEqual(refused.failure["code"], "no_progress")
        self.assertEqual(refused.failure["progress"]["now"]["erc_errors"], 15)
        # Only with continue_without_progress, a call that needs his approval.
        from alx.tools.board_agent import APPROVAL_EXEMPT_WHEN
        from alx.contracts.capabilities import arguments_match
        self.assertTrue(arguments_match(APPROVAL_EXEMPT_WHEN, {"job_id": job, "message": "go"}))
        self.assertFalse(arguments_match(APPROVAL_EXEMPT_WHEN, {"job_id": job, "message": "go",
                                                                "continue_without_progress": True}))
        allowed = executor({"job_id": job, "message": "carry on", "max_calls": 2,
                            "continue_without_progress": True})
        self.assertEqual(allowed.values["status"], "stopped")
        # Every model call of the job is logged against it, not only the presentation pass.
        logged = (Path(self.folder.name) / (job + ".model-calls.jsonl")).read_text().splitlines()
        self.assertGreaterEqual(len(logged), 8)

    def test_a_stretch_near_its_last_call_is_told_to_report(self) -> None:
        """P0026 rerun: stretches cut off at the call limit never said what blocked them."""
        model = SessionModel([call({"action": "edit"})] * 7 + [report("blocked", "schematic")])
        done = self.agent(model).work(job_id=None, brief="Clean up.", message=None, max_calls=7)
        results = [json.loads(r.tool_result) for r in model.requests if r.tool_result]
        self.assertNotIn("stretch_calls_left", results[0])
        self.assertEqual([r.get("stretch_calls_left") for r in results[-6:]], [5, 4, 3, 2, 1, 0])
        # Out of calls, it still has its turn to report what blocks it.
        self.assertEqual(done["status"], "blocked")

    def test_out_of_calls_only_the_report_is_accepted(self) -> None:
        """P0026 rerun: warned, the agent kept calling and three stretches ended with no report."""
        model = SessionModel([call({"action": "edit"})] * 3 + [call({"action": "edit"}), report("blocked", "schematic")])
        done = self.agent(model).work(job_id=None, brief="Clean up.", message=None, max_calls=3)
        self.assertEqual(done["status"], "blocked")
        self.assertEqual(len(self.dispatched), 3)
        self.assertEqual(json.loads(model.requests[-1].tool_result)["refused"], "out_of_calls")
        # An agent that never reports is stopped after the grace turns.
        model = SessionModel([call({"action": "edit"})] * 8)
        stopped = self.agent(model).work(job_id=None, brief="Clean up.", message=None, max_calls=3)
        self.assertEqual((stopped["status"], stopped["stop_reason"]), ("stopped", "call_limit"))
        self.assertEqual(len(model.requests), 6)

    def test_an_edit_of_the_library_copy_never_becomes_the_jobs_board(self) -> None:
        """PR #259 review: after copy_library, an edit of that library copy took over as the job's board."""
        def dispatch(item):
            self.dispatched.append(item)
            action = item.arguments.get("action")
            copy = "l" * 32 if action == "copy_library" or item.arguments.get("work_copy_id") == "l" * 32 else "w" * 32
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                {"action": action, "result": {"work_copy_id": copy, "work_copy_revision": "r"}}))
        model = SessionModel([call({"action": "edit"}), call({"action": "copy_library"}),
                              call({"action": "edit", "work_copy_id": "l" * 32}), report("question", "schematic")])
        done = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name)).work(
            job_id=None, brief="Add a part.", message=None, max_calls=10)
        journal = json.loads((Path(self.folder.name) / (done["job_id"] + ".json")).read_text())
        self.assertEqual(journal["work_copy"]["work_copy_id"], "w" * 32)
        self.assertEqual(journal["library_copies"], ["l" * 32])

    def test_a_report_after_the_calls_ran_out_still_counts_as_no_progress(self) -> None:
        """PR #259 review: reporting as the out-of-calls refusal asks cleared the no-progress stop."""
        def dispatch(item):
            self.dispatched.append(item)
            values = ({"action": "check", "result": {"work_copy_id": "w" * 32, "work_copy_revision": "r",
                                                     "totals": {"error": 1}, "erc": {"totals": {"error": 9}},
                                                     "library": {"off_library_count": 5}}}
                      if item.arguments.get("action") == "check" else
                      {"action": "edit", "result": {"work_copy_id": "w" * 32, "work_copy_revision": "r"}})
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED, values))
        # Reporting straight after the last call, before any refusal, is out of calls too (local review).
        stretch = [call({"action": "edit"}), call({"action": "edit"}), report("blocked", "schematic")]
        agent = BoardJobAgent(SessionModel(stretch * 2), dispatch, (KICAD,), Path(self.folder.name))
        job = agent.work(job_id=None, brief="Clean up.", message=None, max_calls=2)["job_id"]
        second = agent.work(job_id=job, brief=None, message="carry on", max_calls=2)
        self.assertEqual(second["status"], "blocked")
        self.assertIsNotNone(agent.stalled(job))
        executor = build_board_agent_executors(agent, lambda: "c")["delegate_board_job"]
        self.assertEqual(executor({"job_id": job, "message": "carry on"}).failure["code"], "no_progress")

    def test_a_ratings_save_clears_that_parts_lookup(self) -> None:
        """PR #259 review: a save of only category and specs left the old lookup cached."""
        def dispatch(item):
            self.dispatched.append(item)
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                {"action": "part_facts", "result": {"part": "U1"}}))
        lookup = {"action": "part_facts", "part": "U1"}
        ratings = {"action": "part_facts", "part": "U1", "category": "ldo", "specs": [{"name": "vin_max", "value": 6}]}
        model = SessionModel([call(lookup), call(ratings), call(ratings), call(lookup), report("step_ready", "schematic")])
        done = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name)).work(
            job_id=None, brief="Rate a part.", message=None, max_calls=20)
        self.assertEqual(sum(1 for item in self.dispatched if item.arguments.get("category") == "ldo"), 2)
        self.assertFalse(done["calls"][3].get("repeated_read"))

    def test_saving_one_parts_facts_keeps_the_others_lookups(self) -> None:
        """P0026: every facts save threw away every other part's lookup, and each was asked again."""
        def dispatch(item):
            self.dispatched.append(item)
            return CapabilityAttempt(item, CapabilityAttemptDisposition.EXECUTED, True, CapabilityResult(
                item.call_id, item.capability_id, CapabilityResultState.SUCCEEDED,
                {"action": "part_facts", "result": {"part": item.arguments["part"], "pins": [1, 2, 3]}}))
        u1, u2 = {"action": "part_facts", "part": "U1"}, {"action": "part_facts", "part": "U2"}
        save_u2 = {"action": "part_facts", "part": "U2", "notes": "checked"}
        model = SessionModel([call(u1), call(u2), call(save_u2), call(u1), call(u2),
                              report("step_ready", "schematic")])
        agent = BoardJobAgent(model, dispatch, (KICAD,), Path(self.folder.name))
        done = agent.work(job_id=None, brief="Check two parts.", message=None, max_calls=20)
        self.assertTrue(done["calls"][3].get("repeated_read"))
        self.assertFalse(done["calls"][4].get("repeated_read"))
        journal = json.loads((Path(self.folder.name) / (done["job_id"] + ".json")).read_text())
        self.assertIn({"asked": {"action": "part_facts", "part": "U1"}, "found": {"pins": 3}},
                      journal["notebook"])

    def test_the_agent_cannot_approve_write_back_or_open_windows(self) -> None:
        for action in ("approve_step", "write_back", "export", "open_in_kicad", "confirm_layout_readings"):
            refused = board_agent_call_refusal(CapabilityCall("c", "kicad", {"action": action}))
            self.assertEqual(refused.reason_code, "board_agent_action_not_allowed", action)
        for action in BOARD_AGENT_KICAD_ACTIONS:
            self.assertIsNone(board_agent_call_refusal(CapabilityCall("c", "kicad", {"action": action})))
        self.assertIsNone(board_agent_call_refusal(CapabilityCall(
            "c", "kicad", {"action": "edit", "script": "b = load()", "intent": []})))
        self.assertIsNone(board_agent_call_refusal(CapabilityCall("c", "look", {"path": "x"})))
        self.assertIn("open_in_kicad", DEFINITION.purpose)



class ViewerTests(unittest.TestCase):
    def test_a_viewer_opens_in_front_through_launch_services_and_is_found_by_its_process(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import patch
        from alx.providers import coding_process
        calls, found = [], iter(["", "", "4242\n"])

        def runner(argv, **kwargs):
            calls.append(argv)
            return SimpleNamespace(returncode=0, stdout=next(found) if argv[0] == "/usr/bin/pgrep" else "",
                                   stderr="")
        viewer = coding_process.start_kicad_viewer("/Apps/eeschema.app", "/tmp/x.kicad_sch", runner=runner,
                                                   settle_seconds=5)
        self.assertEqual(calls[1], ["/usr/bin/open", "-n", "-a", "/Apps/eeschema.app", "/tmp/x.kicad_sch"])
        self.assertEqual(viewer.pids, (4242,))
        with patch.object(coding_process.os, "kill") as kill:
            viewer.terminate()
        kill.assert_called_once()

    def test_a_window_that_never_opened_is_a_failure(self):
        """18 Nov review: a failed launch returned an empty viewer and counted as shown."""
        from types import SimpleNamespace
        from alx.providers import coding_process
        failed = (lambda argv, **kwargs: SimpleNamespace(returncode=1 if argv[0] == "/usr/bin/open" else 0,
                                                         stdout="", stderr="no application"))
        with self.assertRaisesRegex(OSError, "did not open"):
            coding_process.start_kicad_viewer("/Apps/pcbnew.app", "/tmp/x.kicad_pcb", runner=failed, settle_seconds=1)
        silent = (lambda argv, **kwargs: SimpleNamespace(returncode=0, stdout="", stderr=""))
        with self.assertRaisesRegex(OSError, "no KiCad window appeared"):
            coding_process.start_kicad_viewer("/Apps/pcbnew.app", "/tmp/x.kicad_pcb", runner=silent, settle_seconds=0.3)


if __name__ == "__main__":
    unittest.main()
