# AL/X Decision Record

This file records approved product and architecture decisions that guide implementation without altering the Laws of AL/X. Decisions cannot create exceptions to a law.

## D-001 — Foundation architecture accepted

- **Date:** 2026-08-26
- **Decision owner:** Friedl
- **Decision:** The six-part, single-path architecture in `docs/ARCHITECTURE_BLUEPRINT.md` describes the required AL/X foundation.
- **Meaning:** Friedl accepted the observable behaviour and meaningful trade-offs in plain language. Models and implementers retain responsibility for technical correctness and proof.

## D-002 — Runtime model evaluation order

- **Date:** 2026-08-26
- **Decision owner:** Friedl
- **Decision:** Test Grok first as the AL/X runtime model. If it fails the foundation requirements, test OpenAI next.
- **Constraints:** Model selection remains configuration behind the single model adapter. Changing the runtime model cannot create another conversation path or require feature code.
- **Development distinction:** OpenAI/Codex may be used for implementation and code review regardless of which model runs AL/X. Development-tool usage does not make that provider a second AL/X authority.
- **Evaluation:** Correctness, pivoting, tool use, continuity, safety, citations, conversational character, usage, and cost are measured. A law-critical failure is disqualifying.

## D-003 — Reuse the original video background

- **Date:** 2026-08-26
- **Decision owner:** Friedl
- **Decision:** Reuse the original AL/X video background when frontend work begins. Do not spend time or usage creating a replacement now.
- **Boundary:** Only the visual media asset may be copied after its exact source is verified. Old frontend logic, orchestration, handlers, routes, and state are not authorised for migration.
- **Timing:** No visual or frontend work occurs during the foundation proof.

## D-004 — Voice providers and final activation behaviour

- **Date:** 2026-08-27
- **Decision owner:** Friedl
- **Decision:** Use Cartesia as the initial speech-to-text provider and ElevenLabs, with the configured preferred voice, for text-to-speech. Both remain replaceable adapters. When AL/X moves to her own machine, local speech-to-text may be restored with a stronger local model without changing the conversation, Core, memory, or frontend authority boundaries.
- **Single path:** Speech-to-text transcribes only. Every final transcript enters the same Conversation Gateway and AL/X Core used by every other conversational input. Text-to-speech receives only AL/X's authoritative response.
- **Activation:** A temporary click control is acceptable for the first executable slice. It is not the final interaction model and must not become a separate conversation route.
- **Prohibition:** Wake words and phrase-based voice activation or routing are not part of AL/X. The eventual ambient system may use local voice activity and speaker evidence, but only the AL/X Core may infer from the full conversational context whether Friedl is addressing her.
- **Initial configured models:** Friedl selected `grok-4.6` for reasoning, Cartesia `ink-2` for transcription, and ElevenLabs `eleven_v3` with his existing configured voice for synthesis. These are initial configuration choices, not permanent architecture.
- **Initial turn profile:** Friedl selected Cartesia's Responsive starting profile: start threshold `0.7`, eager-end threshold `0.5`, end threshold `0.4`, and end timeout `4500 ms`. The values remain configurable and will be tuned from observed conversations.

## D-005 — OpenAI becomes the next Core model candidate

- **Date:** 2026-08-28
- **Decision owner:** Friedl
- **Evidence:** Two measured Grok 4.6 priority-tier voice turns took 80.35 and 93.47 seconds in Core reasoning, while transcription and synthesis were comparatively small parts of the round trip.
- **Decision:** Continue the approved evaluation order by testing OpenAI GPT-5.6 Sol as the authoritative AL/X Core through the same provider-neutral reasoning boundary. Begin with the model's configured `medium` reasoning effort and retain the measurements needed to compare quality, latency, cache use, and reasoning tokens.
- **Constraints:** Cartesia remains the speech-to-text adapter, ElevenLabs remains the text-to-speech adapter, and AL/X's durable goal and memory stores remain authoritative. The provider change creates no new conversation path, workflow, intent router, or frontend authority.

## D-006 — Conversation is continuous; goals are optional attached state

- **Date:** 2026-08-28
- **Decision owner:** Friedl
- **Decision:** Preserve one authoritative Core and one continuous durable conversation thread. Goals are optional state attached to that conversation and never the container that owns it.
- **State authority:** The model may propose a goal mutation separately from its response. Deterministic Core code validates and reduces that proposal. Goal completion is Core-derived from explicit success criteria, sourced durable evidence, and the absence of blockers, outstanding work, or unresolved dispatches; the model cannot author a completed goal directly.
- **Failure behavior:** Rejection of an optional goal proposal does not invalidate an otherwise safe, correct response. There is no blanket correction retry. A materially goal-dependent response fails closed without changing durable goal state or dispatching a capability.
- **Evidence:** New goal evidence carries durable source references that the Core validates against retained conversation turns and completed capability attempts before persistence.
- **Constraints:** This creates no second agent, conversation path, router, frontend authority, workflow, or Law exception.

## D-007 — First permanent local voice-to-Core runtime authorised

- **Date:** 2026-08-28
- **Decision owner:** Friedl
- **Decision:** Friedl authorised implementation and evaluation of the first permanent local voice-to-Core runtime after reviewing and approving its provider-neutral design, temporary activation control, single-path boundary, and incremental test criteria.
- **Approved scope:** The local browser interface, WebSocket audio transport, Cartesia transcription adapter, the selected configurable reasoning adapter, ElevenLabs synthesis adapter, independent conversation migration, development diagnostics, and the composition root required to run that slice.
- **Required boundaries:** Speech transcription has no reasoning authority; every final transcript enters the same Conversation Gateway and sole AL/X Core; only the Core response may reach synthesis; the frontend has no goal, workflow, capability-selection, or business authority; all providers remain replaceable configuration.
- **Deployment boundary:** This authorises the local development runtime and its governed evaluation. It does not authorise any domain integration, production write, autonomous deployment, or Law exception.
- **Acceptance evidence:** Friedl completed multi-turn live voice tests, including audible playback, recovery after a rejected optional goal proposal, and conversation continuity across a runtime restart/update.

## D-008 — ElevenLabs pronunciation vocabulary authorised before Email

- **Date:** 2026-08-29
- **Decision owner:** Friedl
- **Decision:** Keep ElevenLabs as the speech-synthesis provider and add a persistent, versioned pronunciation dictionary before implementing Email.
- **Authority boundary:** The canonical vocabulary remains local and inspectable. ElevenLabs receives the unchanged authoritative AL/X response, a provider-side spoken rendering where actual tests prove normalization is insufficient, and only the active remote dictionary/version locator on each synthesis request. Pronunciation logic cannot enter the Core, conversation, frontend, or Email capability.
- **Initial rules:** Prefer portable aliases for engineering notation, technical acronyms, and approved names. The remote dictionary is a deployed version, not the source of truth.
- **Normalization evidence:** With the configured `eleven_v3` voice and native normalization forced on, `R2,000` and `R2 000.50` were rendered naturally, while compact `R2000` was not rendered as rand. Deterministic provider-bound preprocessing is therefore authorised only for the failed compact rand form.
- **Constraints:** Written/displayed text remains unchanged; dictionary updates are versioned; representative audio is tested against the actual configured model and voice before acceptance. No Law exception is created.

## D-009 — Ambiguous compact R-number speech rendering removed

- **Date:** 2026-08-29
- **Decision owner:** Friedl
- **Decision:** Do not interpret compact `R<number>` forms as South African currency in the ElevenLabs adapter. Ambiguous forms such as `R5`, `R10`, `R100`, and `R2000` pass to ElevenLabs unchanged rather than being assigned a meaning outside the Core.
- **Native normalization:** Continue relying on the configured ElevenLabs model's verified native normalization for unambiguous currency forms such as `R2,000` and `R2 000.50`.
- **Future boundary:** Contextual speech metadata may be considered later if compact currency becomes important. This decision does not authorise that architecture and creates no Law exception.

## D-010 — Production mail mutation authorised: move to recoverable Trash

- **Date:** 2026-08-29
- **Decision owner:** Friedl
- **Decision:** Friedl authorises the `move_mail_message_to_trash` capability to operate against his real iCloud account in the local AL/X runtime. This is the production-deployment authorisation Law 19 requires for a capability that modifies production data.
- **Exact scope:** One capability, `move_mail_message_to_trash`, moving one identified message from its mailbox to the server-designated recoverable Trash mailbox. No other mailbox mutation is authorised.
- **Why it is needed:** Dismissing and deleting mail is one of the three original purposes of the email integration. Without it AL/X can read and acknowledge mail but cannot act on it.
- **Recoverability:** The operation is an IMAP `UID MOVE` to the mailbox the server flags `\Trash`. It is not `EXPUNGE` and performs no permanent deletion. A moved message remains recoverable from Trash under Friedl's normal iCloud retention.
- **Required safeguards, verified present:**
  - the capability is classified `SideEffect.EFFECTFUL`;
  - it requires the distinct `mail.trash` permission, separate from reading;
  - it requires an exact, per-message approval grounded in Friedl's own latest conversational turn; a general instruction cannot authorise it;
  - the approval scope is equality-matched, so any change of message or mailbox invalidates it;
  - the Trash mailbox is discovered from the server's own flag rather than a hard-coded name.
- **Boundary:** This authorises Trash only. It does not authorise permanent deletion, expunge, archive, move to any other mailbox, flag changes, mark-read as an external mutation, sending, or drafting. Each of those remains a separate governed decision.
- **Not an exception:** This is a deployment authorisation under Law 19, not an exception to any Law. `governance/EXCEPTIONS.md` remains empty.
- **Review condition:** To be revisited if the approval mechanism changes, if an unapproved move is ever observed, or if permanent-deletion authority is later proposed.

## D-011 — Production mail sending authorised: reply to an existing message

- **Date:** 2026-08-29
- **Decision owner:** Friedl
- **Decision:** Friedl authorises the `send_mail_reply` capability to transmit from his configured iCloud identity in the local AL/X runtime. This is the production-deployment authorisation Law 19 requires for a capability that acts on production systems.
- **Exact scope:** One capability, `send_mail_reply`, sending one reply to an existing message. Nothing else is authorised: no new thread, no forward, no bulk send, no scheduled or unattended send, no attachment.
- **Why it is needed:** Replying is one of the three original purposes of the email integration, and the one Friedl expects to use most. Without it AL/X can read, dismiss, and trash mail but cannot answer it.
- **Irreversibility:** Unlike a move to Trash, a transmitted message cannot be recalled. The safeguards below exist because this action cannot be undone.
- **Required safeguards, verified present:**
  - the capability is classified `SideEffect.EFFECTFUL`;
  - it requires a distinct send permission, separate from reading, observing, and trashing;
  - every send requires its own approval; approving one reply authorises no other;
  - the approval is bound by equality to the exact arguments, so changing one word of the body, a recipient, the subject, or the threading target invalidates it;
  - the approval expires after a short configured window, so a stale authorisation cannot send later;
  - an approval is consumed once used and cannot send a second message;
  - the sender identity is fixed by configuration; `OutboundReply` has no sender field and no capability accepts one;
  - a failure carries a sanitised code only, never a credential or message body.
- **Read-back before sending:** AL/X states the exact reply before asking. Because the approval binds to those exact arguments, the message Friedl hears is the message that leaves, or none is sent.
- **Amendment, 2026-08-30, approved by Friedl.** The first live reply sent without Friedl hearing the wording, and the ten minute expiry recorded above was never applied. Both are corrected, and the mechanism is recorded honestly here:
  - Outbound text AL/X composed may only carry wording that already appeared in something she said to Friedl. A send carrying unheard wording is refused and the reason returned to her; nothing is transmitted and nothing is silently rewritten.
  - **Correction, 2026-08-30.** This was recorded as "a property of the artifact, not a required sequence". That was accurate when the rule accepted any wording AL/X had ever stated, but not after it was narrowed on 2026-08-30 to her most recent response. The rule now orders three things: she states the wording, Friedl answers, the send is permitted. Friedl approved that safeguard, so the deterministic behaviour has owner authorisation under Law 16, but the earlier description understated it and is corrected here.
  - The ordering constrains sending alone. No goal status or lifecycle governs it, AL/X needs no permission to ask a question, and she may draft, reconsider, or abandon a message in any order. It exists so that what she reports sending is what actually left.
  - **Known limits, recorded honestly.** "Heard" means the response was persisted as a durable turn; speech synthesis happens afterwards and can fail, so wording can count as heard when Friedl heard nothing. The check covers composed text, currently the body and subject, not the recipient list.
  - The approval window is now applied when an approval is granted, from `ALX_MAIL_APPROVAL_TTL_SECONDS`, currently ten minutes.
  - Friedl acknowledges the reply after hearing it. Friedl chose this over sending unheard on the grounds that AL/X has no track record yet and a transmitted message cannot be recalled. Moving to sending without acknowledgement would be a further decision taken on recorded evidence, not a configuration flag or a hidden mode.
- **Boundary:** This authorises replying only. It does not authorise composing new correspondence, forwarding, attachments, contact lookup beyond addresses observed on the message being answered, or any mailbox mutation beyond the recoverable Trash already authorised in D-010.
- **Not an exception:** This is a deployment authorisation under Law 19, not an exception to any Law. `governance/EXCEPTIONS.md` remains empty.
- **Review condition:** To be revisited if the approval mechanism changes, if any message is ever sent without a matching approval, if per-reply approval proves unworkable in daily use and a bounded standing authority is proposed, or if sending beyond replies is proposed.

## D-012 — Diagnostics privacy boundary

- **Date:** 2026-08-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-30.** Approved on the plain-language
  statement of the rule: *when AL/X hits an error, she writes down what went
  wrong, never what she was working on.* Friedl approved that, having been
  told the two consequences it carries: diagnosis is harder because failures
  report a code rather than content, and any future crash-reporting or
  monitoring tool needs his approval before use. The wording below is a
  reviewer's draft that Friedl accepted; the remaining detail records how the
  rule is enforced and where enforcement is imperfect, and adds no obligation
  beyond the rule itself. Friedl noted this may be revisited if it proves
  inconvenient in practice.
- **Decision:** AL/X runtime diagnostics may contain only structured, explicitly selected operational facts such as sanitised codes, identifiers and durations. They may not export exception objects, traceback frames, captured locals, provider request or response objects, credentials, raw user language, domain-document content, or other payload-bearing runtime state.

  Provider failures must shed their underlying request through both `__cause__` and `__context__`. Runtime handlers log sanitised structured failures without tracebacks.

  Adding an error-reporting, crash-reporting or observability integration that receives exception state requires a separate privacy review and Friedl's approval before production use.
- **Scope:** System-wide. This is not a mail-specific rule. It applies to every private payload AL/X processes: mail bodies, Friedl's speech and its transcription, AL/X's own responses, goal and memory content, and any domain document a future capability handles.
- **Why it is needed:** The provider adapters chained the underlying HTTP exception onto every failure, so a mail body sent for reasoning stayed reachable on an object that travels up through the Core. Fixing that revealed the larger point: the exception chain was one route among several, and nothing recorded which routes were closed, which were merely unused, and which could be reopened by adding a dependency.
- **What is guaranteed, and what is not.** These are separate promises and are recorded separately because conflating them produced two successive overclaims:
  1. **Guaranteed by construction.** A provider failure retains no request. `__cause__` and `__context__` are severed by raising after the handler exits, where there is no active exception to attach. `raise ... from None` is insufficient and is prohibited for this purpose: it clears `__cause__` but the interpreter still records `__context__`.
  2. **Guaranteed by construction.** Ordinary diagnostics stay clean. `format_exception` and every log AL/X writes render a provider name and an error code only.
  3. **Enforced by the architecture gate, within a stated limit.** `scripts/check_architecture.py` parses the source and rejects the diagnostic routes it knows: traceback rendering and frame extraction, `exc_info`, `stack_info` and `capture_locals`, `logger.exception`, assignment to `sys.excepthook`, and sinks named `capture_exception`, `record_exception` and similar. Gate tests prove each is rejected.

     **The gate matches names, not meaning.** It cannot recognise every possible error-reporting API. A sink named `report_failure(error)` would pass it. The gate raises the cost of adding one accidentally; it does not make it impossible. This is why promise 4 below is not redundant, and why the separate-review requirement is the actual control rather than a formality.
  4. **Prohibited by rule, not prevented by code.** Exporting a locals-capturing traceback from a payload-carrying path. Nothing in the code can stop an operator running a debugger or a future integration doing this.
- **Known limit, recorded honestly.** Severing the exception chain does not empty the stack. A traceback built with `capture_locals=True` walks every frame, and any frame processing a mail body still holds it. Clearing the adapter's own locals would not close this, because the calling Core frame holds the same content independently; a test demonstrates that. Diagnostics capturing locals cannot be made safe at the provider boundary for a stack that is by design processing private material. Promise 3 is what protects the frames, and it holds only while AL/X emits no such diagnostics.
- **Boundary:** This governs diagnostics and failure handling. It does not authorise or alter retention, deletion, or any mutation, and it makes no promise about what a model provider retains at its own end.
- **Not an exception:** This is a privacy boundary consistent with Law 15's retention controls, not an exception to any Law. `governance/EXCEPTIONS.md` remains empty.
- **Review condition:** To be revisited if an error-reporting, crash-reporting or observability integration is proposed, if the architecture gate's prohibited list is changed, or if any payload is ever observed in a diagnostic.

## D-013 — Mail retention: content expires on schedule, a reference survives

- **Date:** 2026-08-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-30.** Approved on the plain-language statement of the rule, below, having been told what it costs.

- **The rule, as Friedl approved it.** *When AL/X reads an email, fragments of it end up written to her own database on this Mac. Those copies expire thirty days after they are written, whether or not she is still working on something. What survives is a bookmark, not a copy: enough to know a message was there and to go and read it again from iCloud. If it is gone from iCloud, it is gone, and she says so rather than guessing.*

- **Why it is needed.** Friedl does not keep mail: he receives it, acts on it, and clears it. But clearing the inbox never removed AL/X's local copies, and nothing enforced a deadline on them. This makes her copies behave the way his inbox already does. It also replaces a safeguard that was removed: a string-similarity guard that tried to stop mail content reaching durable state and could not be made to work, because no threshold separates a faithful summary from a copied fragment. Retention by provenance replaces detection by resemblance.

- **What Friedl was told it costs.** On a task running longer than the retention window, AL/X may have to re-read a message she would otherwise have remembered. That will look like forgetfulness and is not. Given that his mail tasks complete in minutes against a thirty day window, this is expected to be rare.

- **The deadline.** Thirty days from the moment a record is written. Friedl chose this knowing it is generous for how he works, on the basis that the missing control was enforcement, not the number.

- **Exact scope of what expires.** Every durable record derived from a mail message, whatever its shape:
  - the body, quoted passages, and any prose AL/X wrote that carries the message's content;
  - **structured facts equally**: prices, dates, account numbers, quoted terms, extracted fields. Structure is not a retention loophole. If it could be extracted first and kept forever, the rule would mean nothing.
  - The raw provider body remains transient throughout and is never durable in the first place.

- **What survives as a tombstone.** The durable mail reference (mailbox, UID validity, UID), the record's own identity, its provenance, its timestamps, and the reason it expired. Nothing else: **no subject, no summary, no extracted fact**, unless separately authorised.

- **A tombstone is not evidence.** It preserves identity so AL/X knows something was there. It cannot support a claim. If expired content supported a completion criterion, that criterion becomes unsupported until she re-reads the message or finds other evidence.

- **Re-reading starts a new clock.** A newly created record gets its own independent thirty days. Re-reading never renews an expired record, or the deadline would be defeated by touching a message.

- **If the message is gone from iCloud, it is gone.** AL/X must not reconstruct expired content from memory, inference, or context. She continues on other evidence if she has it, or is genuinely blocked and says so.

- **What "expires" means.** Logical inaccessibility through AL/X: the record is removed and she cannot reach it. It is **not** secure byte erasure. Deleted bytes remain in the database file until overwritten, verified on this system. Turning that into erasure would require enabling `secure_delete` and running `VACUUM`, which carries a cost on every write and remains a separate decision.

- **Keeping something longer requires Friedl.** If particular mail-derived information should outlive its deadline, it takes his explicit approval, such as an approved promotion into durable memory. There is no automatic path.

- **Boundary.** This decides the policy. It does not by itself authorise activating scheduled deletion or running a first purge over existing records; those remain separate authorisations on recorded evidence. It governs mail-derived records and makes no claim about what a model provider retains at its own end.

- **Not an exception:** This implements the retention and deletion controls Law 15 requires, and preserves Law 8 correctly: an unfinished goal continues, but private content does not gain indefinite life merely because a goal stays open. `governance/EXCEPTIONS.md` remains empty.

- **Review condition:** To be revisited if thirty days proves wrong in daily use, if re-reading proves disruptive, if secure erasure is proposed, or if any mail-derived record is ever observed outliving its deadline.

## D-014 — Mail attention is paced one item at a time

- **Date:** 2026-08-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-30.** Friedl approved the pause-first recommendation before adding Seen/Unseen mutation, after discussing the distinction between replying, dismissing, and later mail.
- **The rule, as Friedl approved it.** Once AL/X announces a mail item, later mail waits until that item is dealt with. Dismissing it, asking for the next item, or a confirmed successful reply releases it. A failed or uncertain reply does not. Moving it to Trash also releases it because the item has left the inbox.
- **Why it is needed.** Announcing several messages back-to-back gives Friedl no natural space to answer and makes references such as “reply to that” ambiguous. The pause makes the current item stable across silence, other turns, and restarts.
- **Mechanism.** Observation state, not conversational phrase matching, enforces the pause. A delivered observation remains presented and blocks promotion of pending observations until AL/X uses the existing structured local acknowledgement capability or a successful Trash action acknowledges it. The Core still interprets whether Friedl dismissed an item, completed a reply, or asked to move on; no frontend or mail adapter interprets his language.
- **Batch handling.** Friedl may still ask AL/X to work through several messages. AL/X handles and releases them one at a time; each newly promoted event returns to the Core for evaluation rather than being hidden inside a fixed adapter workflow.
- **Amendment by D-015, approved 2026-08-30.** A confirmed reply begins the approved Seen/Trash follow-up; it no longer releases the item immediately. The item is released after that follow-up succeeds or AL/X evaluates a failure and obtains whatever further direction is required.
- **Boundary.** Local acknowledgement changes attention state only. It does not mark a message Seen, alter flags, move it, delete it, or imply that Friedl has read it. D-015 separately authorises the evidence-bound post-reply Seen/Trash behavior without changing this primitive.
- **Not an exception:** This is deterministic observable behavior explicitly requested and approved under Laws 3 and 16. It does not create an exception to any Law. `governance/EXCEPTIONS.md` remains empty.
- **Review condition:** Revisit if mail remains stuck after a successful reply, if queued items are announced before release, if batch handling becomes cumbersome, or when Seen/Unseen behavior is proposed for authorisation.

## D-015 — Replied mail becomes Seen and is tidied when attachment-free

- **Date:** 2026-08-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-30.** Friedl described the rule in plain language, accepted the recommendation to implement queue pacing first, and then authorised this mailbox-state slice to proceed.
- **The rule, as Friedl approved it.** Announcing a message alone does not mark it Seen. Dismissing or skipping it leaves it Unseen so he can return to it. Once a reply is confirmed successful, the source message becomes Seen. If it has no attachments it is also moved to recoverable Trash; if it has attachments it remains in place.
- **Why it is needed.** A successful reply means Friedl has attended to the message fully, while a dismissal often means only “not now.” Keeping that distinction in iCloud makes Unseen useful as a return-to-later signal and prevents completed, attachment-free correspondence accumulating in the inbox.
- **New primitive.** `mark_mail_message_seen` sets only the standard IMAP `\Seen` flag on one stable mailbox/UID-validity/UID reference. It cannot clear Seen, move, delete, reply, or select another message. This is a genuinely new external capability and has its own `mail.seen` permission.
- **Attachment evidence.** The provider parses the same source message used by the successful reply and returns a Boolean attachment fact. Only explicit MIME attachments or parts carrying a filename count. The model cannot assert this fact to create Trash authority.
- **Standing authority is exact and evidence-bound.** A fully successful `send_mail_reply` result grants a scope for `mark_mail_message_seen` on that same source reference. It grants a scope for `move_mail_message_to_trash` only when that provider-derived result says there are no attachments. Failed, partial, interrupted, malformed, mismatched, or attachment-unknown replies grant neither scope. Other Seen or Trash actions continue to require exact per-item conversational approval under the ordinary safety gate.
- **Deterministic behavior.** Friedl explicitly approved the post-reply sequence: set Seen, then keep and locally release when attachments exist, or move to recoverable Trash when they do not. Each capability result still returns to AL/X for evaluation; application code does not privately run the next step or manufacture a response.
- **Queue behavior.** The mail item stays current while these post-reply actions are evaluated. Successful Trash releases it. An attachment-bearing message is locally acknowledged only after Seen succeeds. Dismissal uses local acknowledgement alone and therefore cannot change Seen or mailbox state.
- **Recoverability and limits.** Trash remains the server-designated recoverable Trash mailbox and no `EXPUNGE` occurs. This decision does not authorise permanent deletion, clearing Seen, moving to any other mailbox, sending attachments, or treating inline body graphics without a filename as user attachments.
- **Relationship to D-010.** D-010's exact conversational approval remains the rule for ordinary Trash requests. This decision adds only the evidence-derived, exact post-reply standing scope described above; it does not create general unattended Trash authority.
- **Not an exception:** The behavior and fixed sequence were explicitly requested and approved under Laws 3 and 16, and the production mutation was authorised under Law 19. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Review condition:** Revisit if any dismissed message becomes Seen, any attachment-bearing message is moved automatically, any action targets a different reference, an ambiguous send creates authority, or Friedl's daily use suggests a different attachment or inbox policy.

## D-016 — Email-originated supplier bills and DHL documents in Xero

- **Date:** 2026-08-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-30.** Friedl approved proceeding after describing the useful outcome as finding supplier bills that arrive by email, creating and authorising the corresponding bills in Xero, and preserving the DHL customs-document handling that worked well in AL/X V1.
- **The first scope.** This is an accounting-ingestion capability, not a general Xero conversational feature. AL/X may read invoice attachments from an identified mail message; extract and evaluate their structured accounting facts; inspect the configured Xero organisation for contacts, accounts, tax settings and duplicates; create or update an accounts-payable bill; attach the source documents; authorise the bill; and read it back for verification. The existing DHL evidence rules may be adapted: reconcile MyBill charges against the relevant customs worksheet and SAD 500 evidence, refuse unknown or inconsistent money, and attach the supporting documents.
- **Primitive boundary.** Mail attachment retrieval, document reading, Xero lookup, draft creation or update, document attachment, authorisation and read-back remain separately inspectable structured capabilities. AL/X alone decides which are useful and evaluates every result. No mail observer, parser, provider, route or frontend owns the invoice-to-bill sequence or speaks for AL/X.
- **Authority boundary.** Creating, changing, attaching evidence to, or authorising a production Xero bill is consequential. This decision authorises implementation and governed local deployment of those primitives, but does not grant unattended standing authority. Each effectful call requires an exact, expiring approval unless Friedl later approves a narrower evidence-bound standing rule on observed results. Reading Xero and preparing structured proposals do not create write authority.
- **Accounting safeguards.** A bill may not be claimed complete merely because Xero accepted a request. AL/X must read back the resulting bill and compare identifiers, status and monetary totals with the source evidence. Duplicate detection, configured account/tax mappings, decimal arithmetic and refusal on inconsistent or missing required evidence are implementation requirements, not model discretion.
- **DHL continuity.** V1 is evidence and reusable domain logic, not architecture authority. Its positional customs-worksheet parsing, multi-shipment reconciliation, charge classification, duplicate prevention and content-based document identification may be ported behind the approved boundaries. Its phrase routing, background sequencing, hard-coded workflow ownership or direct production authority may not be copied.
- **Boundary.** No payment, bank reconciliation, contact mutation, sales invoice, quote, purchase order, credit note, journal, payroll action or general Xero interaction is authorised by this decision. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Review condition.** Revisit after real bill evidence exists, before granting unattended authority, or if any duplicate, incorrect amount, incorrect tax treatment, missing document, unapproved write or read-back mismatch occurs.

## D-017 — Invoice reachability and two-stage DHL continuity

- **Date:** 2026-08-31
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-31.** After independent review showed that D-016's first implementation could not find historical invoice mail or preserve the working two-stage DHL outcome from V1, Friedl identified supplier-invoice and DHL processing as critical and authorised continuing with V1 as working domain evidence.
- **Mail reachability.** AL/X may search the configured mail account using structured criteria such as mailbox, sender, subject text, date range, Seen state and attachment presence. Search is a read-only primitive that returns stable message references; it does not interpret Friedl's wording, announce mail, change observation state or choose an invoice workflow. The forward-only observer remains responsible only for new-mail attention and must not flood AL/X with old mail on startup.
- **Archive reachability.** Mail attachment access may traverse nested archives under explicit depth, member-count and expanded-byte limits. It must expose stable, hash-bound virtual attachments without writing archive contents to disk, reject unsafe or excessive archives, and preserve provenance to the source message.
- **Two-stage DHL outcome.** Customs documents may arrive before the MyBill invoice. AL/X must be able to analyse and preserve the worksheet and SAD 500 evidence, create a provisional draft when useful, and later find or recover that evidence, update the same draft from the invoice, attach every required source, authorise it and read it back. The provisional identifier convention from V1 may be reused as accounting-domain evidence. AL/X chooses whether and when to use each primitive; no observer, provider or deterministic application workflow sequences those steps.
- **Xero safeguards.** Invoice-number duplicate lookup must use the documented Xero collection filter rather than treating a supplier invoice number as an InvoiceID. Draft creation and update must verify supplied account and tax identifiers against the configured organisation before writing. Malformed Xero money fails closed. Authorisation requires byte-for-byte verification of every explicitly required attachment already stored on that exact bill, not merely Xero's `HasAttachments` flag.
- **Pre-clearance packs (amended 2026-10-14).** DHL also sends the worksheet and SAD 500 with its shipment arrival notification, before the duty is paid, when no customs entry number exists yet. Friedl: "The waybill number is on the customs worksheet" and the pack must be processed. Such a pair is identified by its waybill (the same waybill on both, neither with an entry number), dated by the one date the worksheet states, and drafts the same provisional `DHL-WAYBILL-<waybill>` bill; when the cleared documents follow, they are attached to that bill, their duty and VAT must agree, and the cleared pair becomes the evidence the invoice stage re-verifies.
- **DHL evidence.** Customs Worksheet and SAD 500 documents are identified from content and remain distinct evidence. Positional extraction must be tested against the retained real V1 fixtures and must refuse ambiguous identity, missing totals, unexpected documents and inconsistent money. Scanned image-only invoices remain outside this slice and must block honestly pending a separately reviewed OCR capability.
- **Authority and retention.** Search, document reading, analysis and Xero reads are non-effectful. Creating or updating a draft, attaching a document and authorising a bill each retain exact expiring approval under D-016. Mail-derived facts and references retain D-013 provenance and expiry; this decision does not activate scheduled deletion.
- **Boundary.** This extends D-016 only far enough to make its approved supplier-bill and DHL outcomes reachable. It does not authorise contact mutation, payments, bank work, general Xero interaction, permanent mail deletion, autonomous background writes or a second goal/evidence store. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Review condition.** Revisit after real read-only Xero evidence and representative DHL documents pass, before the first production write, or if search returns the wrong message, an archive limit is bypassed, evidence cannot be resumed after restart, an incorrect account/tax pair is accepted, or an attachment mismatch reaches authorisation.

## D-018 — Unattended supplier-bill writes

- **Date:** 2026-08-31
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-31.** Friedl directed that AL/X process supplier bills without asking for approval at each write and report the completed work afterwards. He weighed the risk explicitly: a bill is not a payment, an incorrect bill is deleted in Xero, and re-proving carried-over V1 behaviour at his expense is not an acceptable cost. This supersedes the per-write approval reserved in D-016 and D-017.
- **Scope.** Creating a draft bill, updating a draft bill, attaching a source document and authorising a bill may proceed under standing authority for supplier bills of any amount. Friedl declined an amount threshold and said he will impose one later if problems appear.
- **Unchanged safeguards.** The authority changes; the accounting evidence rules do not. Draft creation still refuses unbalanced lines, account and tax identifiers absent from the live organisation, and a duplicate supplier/invoice pair. Attachment still requires an exact SHA-256 match against the identified mail attachment. Authorisation still requires a DRAFT bill, a matching invoice number and total, and byte-for-byte verification of every required attachment already stored on that bill. Every write is read back and verified.
- **Boundary.** Standing authority covers supplier accounts-payable bills only. No payment, bank reconciliation, contact mutation, sales invoice, quote, purchase order, credit note, journal or payroll action is authorised. The `accounting.payments` and `accounting.banktransactions` scopes remain unrequested, so no authorised bill can move money.
- **Configuration.** The authority is carried by `ALX_XERO_UNATTENDED_BILL_WRITES`, which defaults to attended. Unattended operation is an explicit deployment choice, not a code default, and can be withdrawn by changing one environment value.
- **Unproven at approval.** No bill had been created by V2 in Xero when this was approved. Friedl accepted that risk for the first four bills. The duplicate-detection defect found on 2026-08-31 is fixed and covered by tests.
- **Amendment approval — 2026-09-08.** Friedl explicitly approved the provider-shaped bill-budget amendment in the Codex conversation for `feat/claude-subscription-core`: his instruction to commit the complete feature state expressly included “bill-budget/recovery/checkpoint fixes” and “D-018 governance update”. He subsequently authorised this attribution while addressing the review of `dbad985ed6c7b3c558216426e0f2342fb8a3697e`.
- **The execution budget is provider-shaped, and it is not an authority.** Bill processing carries a ceiling on Core reasoning calls, which stops a task that has begun looping. It counts calls, so what it means depends on how many calls the configured reasoner spends on one useful turn. Metered API providers answer a bill turn in one or two calls and retain the existing strict budget: four calls, plus a bounded recovery allowance of two. `claude_subscription` reasons in more, smaller steps — an ordinary turn takes two calls and a real bill took four — so the same number stopped work that was progressing normally, and it uses a larger bounded budget of twenty-four calls with the same recovery allowance. An unrecognised provider receives the strict budget rather than the larger one.

  This changes no authority. The same capabilities, the same standing scopes, the same evidence rules and the same read-back verification apply at either ceiling; a higher ceiling permits more reasoning about one bill, never a different write. Recovery stays bounded and is not reissued per call, so a stopped task cannot reason indefinitely by re-entering it, and background continuity turns cannot consume the recovery allowance reserved for the person waiting on the conversation. The larger number exists to fit a provider's call shape, not to tolerate an indefinite loop: twenty-four calls on one bill is still unmistakably a loop, and it is still stopped.

- **Amendment (2026-11-08): discounts and credits are their own negative lines.** Greptile invoice GIH8AVKI-0004 (USD 193.00, startup discount −96.50, total 96.50, then −2.00 applied, 94.50 due) was refused three times as a source mismatch: the bill was one 193.00 line checked against the 96.50 total. Friedl: "the easiest way to deal with discounts I have found in Xero is to add it as line items with '-' amount", and "We see something wrong, we fix it."
  1. The invoice reading also returns each deduction the document prints (discount or credit, with its printed label and a negative amount) and the amount due. A payment already received is not a deduction.
  2. With deductions, the bill is one line for the subtotal plus one negative line per deduction. Subtotal, tax and deductions must equal a printed figure, the total or the amount due; matching neither is reported, never resolved. A positive "adjustment" or a missing subtotal is reported.
  3. A taxed invoice with deductions is returned to AL/X: splitting VAT across a discount is a judgment.
  4. A line-total refusal now carries both figures ("bill lines come to …, the invoice total is …"), so AL/X can see why instead of guessing.
  Real case before merging (D-072): the new reading of the real Greptile PDF gave both deductions as printed and a verified 94.50 bill total, with no Xero write.
- **Amendment (2026-11-11): the ceiling belongs to the bill, not the conversation.** At 08:04 a bill lookup armed the ceiling; only a completed capture settles it, so five hours of unrelated work in the same conversation filled it, and from 13:12 three of Friedl's turns were stopped without a word until a restart. Friedl asked for this to be fixed with the other 10–11 November incidents in one change.
  1. A bill task that has reached for no bill capability for thirty minutes is over: its window lapses, and the next bill capability opens a fresh one. A bill still being worked keeps its window and its ceiling.
  2. A person's turn stopped by the ceiling gets one step that can only speak, exempt from the ceiling: it calls no capability and a turn reaches it at most once, so it cannot run away. Background turns stay stopped without that step.
  No authority changes: the same capabilities, scopes, evidence rules and read-back apply. No Law exception is created.
- **Review condition.** Revisit if an incorrect bill is created, a duplicate reaches Xero, an attachment is attached to the wrong bill, a read-back mismatch occurs, or Friedl decides an amount threshold or a return to attended writes is warranted.

## D-019 — Discarding a draft supplier bill on request

- **Date:** 2026-08-31
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-31.** Friedl asked that AL/X be able to delete a bill when he asks her to, and chose to start with drafts after being shown that Xero treats a draft deletion and an authorised void as materially different acts.
- **Scope.** AL/X may discard one exact accounts-payable bill whose current status is DRAFT or SUBMITTED. She must first read the bill and verify its invoice number and total against the values she was working from, and must verify afterwards that Xero recorded the discard.
- **Explicitly excluded.** Voiding an AUTHORISED, PAID or already discarded bill is not authorised by this decision. That reverses an accounting entry, cannot be undone, and may affect a filed VAT period. A non-draft is refused with `bill_not_draft`. Extending to voiding requires a separate decision.
- **Authority.** Discarding carries its own permission, `xero.bill.delete`, and its own approval setting, `ALX_XERO_UNATTENDED_BILL_DELETES`, defaulting to attended. The unattended bill-write authority in D-018 deliberately does not carry deletion with it: creating a wrong bill is undone by discarding it, while discarding the wrong bill destroys prepared work. A test asserts that unattended writes leave deletion attended.
- **Primitive justification.** Discarding a bill is an external Xero effect AL/X did not previously possess. It is not a rewording of creation, update or authorisation. It requires no additional OAuth scope; `accounting.invoices` already covers it.
- **Review condition.** Revisit if a bill is discarded that Friedl did not intend, if a non-draft reaches the discard path, or if Friedl decides voiding authorised bills should also be available.

## D-020 — Deterministic execution, mail filing, and default coding

- **Date:** 2026-08-31
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-08-31.** Recorded after review found three behaviours that were implemented without a decision naming them. The behaviours are what Friedl asked for; the omission was failing to record them.
- **Deterministic bill execution.** `capture_supplier_invoice` may read one identified attachment, extract it through a bounded specialist, resolve the supplier, resolve the accounting treatment, create or resume the draft, attach the source, authorise it and verify it, without returning to AL/X between those steps. This is the deterministic sequence Law 2 permits when it says a capability may contain whatever mechanical steps its outcome requires. It replaces the eight-reasoning-call path that made a single invoice cost 143,036 estimated input tokens. AL/X still decides whether to use it, still evaluates its result, and anything without one objectively correct outcome returns to her.
- **Blueprint correction.** `docs/ARCHITECTURE_BLUEPRINT.md` names `process_DHL_invoice_workflow` as a prohibited journey. That example predates the three-law rewrite and is corrected there: a capability is prohibited when it interprets what Friedl wants or decides business meaning, not when it performs several mechanical steps toward one outcome.
- **Mail filing supersedes D-010's mailbox limit.** A processed supplier invoice is moved to the mailbox named by `ALX_MAIL_PROCESSED_MAILBOX`. D-010 authorised Trash only and forbade other mailbox moves; Friedl chose filing over deletion in V1 on advice and confirmed that choice here, so this supersedes that limit for this one capability. The destination is configuration: the capability takes no mailbox argument, nothing is deleted, and the message stays in the account. With no mailbox configured it refuses.
- **Default expense coding.** Where a supplier's own bills give no single answer, the bill posts to `ALX_XERO_DEFAULT_ACCOUNT_CODE` with its tax type taken from the document. A supplier that codes consistently keeps its own treatment, so the default applies only where history is silent or disagrees. Friedl accepted the loss of expense-category detail to make capture work unattended, and recorded in `TODO.md` that this is revisited once real bills exist to learn from.
- **Missing due date.** Xero requires a due date on a bill. Where an invoice states none, the invoice date is used, so the bill reads as due on receipt. This can make a bill look due sooner but never hides one that is overdue, and V1 made the same choice.
- **Boundary.** No payment, bank reconciliation, contact mutation, sales document, journal or payroll action is authorised. Mail deletion is unchanged.
- **DHL emails (amended 2026-10-14).** Friedl: file DHL emails as well, and "while as a draft she should also flag them orange which she then clears when she authorises the bill". An email a completed `process_dhl_import` stage processed (its `source_mail`) may be filed to the processed mailbox; while that stage left a provisional draft, the email is first flagged orange (Apple Mail's orange, never red, which stays Friedl's own). When the invoice stage authorises the bill, the documents email is found in the processed mailbox by the exact customs documents stored on the bill (`customs_mail`), and its flag may be cleared. `set_mail_flag_colour` sets only orange or clears. Each filing and flag is authorised only by a scope derived from that result, naming the exact message and colour; AL/X decides whether and when to use them.
- **Review condition.** Revisit if a bill is created against the wrong supplier or with an unintended account, if a message is filed that was not processed, or if the default account obscures something Friedl needs to see.

## D-021 — `process_dhl_import` is the sole deterministic DHL production path

- **Date:** 2026-09-01
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-01.** Recorded after review confirmed that the implemented two-stage DHL capability was sequencing steps that D-017 reserved to AL/X, and that the deterministic-execution authority in D-020 named `capture_supplier_invoice` only. Friedl directed that the capability be authorised rather than dismantled, because the reasoning that justified D-020 applies with more force to an import that has more mechanical steps, not fewer.
- **Deterministic DHL execution.** `process_dhl_import` may read the exact documents it is given, classify them, verify the customs evidence, create or resume the provisional draft, re-verify that draft against the evidence, attach every source document, authorise the bill and read it back, without returning to AL/X between those steps. This extends D-020's deterministic-execution reasoning to this capability. Law 2 permits a capability to contain whatever mechanical steps its outcome requires; AL/X still decides whether to use it, still evaluates its result, and anything without one objectively correct outcome still returns to her.
- **Supersedes only incompatible wording in D-017.** D-017's two-stage DHL clause ends "AL/X chooses whether and when to use each primitive; no observer, provider or deterministic application workflow sequences those steps." That sentence is superseded for this capability alone. Everything else in D-016 and D-017 stands unchanged: the evidence rules, the Xero safeguards, the archive and reachability limits, the retention terms and the boundary list. AL/X still chooses whether and when to invoke `process_dhl_import`; what is authorised is the sequencing *inside* it.
- **One outcome, one path.** A DHL import is posted only by `process_dhl_import`; an ordinary supplier bill only by `capture_supplier_invoice`, which refuses a DHL document rather than flattening duty, import VAT and clearance onto one account. Recognition is from document content, never wording. No alternative, recovery-only or granular DHL write path may be retained. The MyBill GDB CSV reconciliation implementation carried over from V1 is superseded by the invoice-PDF path and is deleted from production source under Law 0.
- **Evidence must be re-verified, not assumed.** Because the sequence runs unattended, a resumed draft is not trusted on status and total alone: the supplier, currency, line accounts and amounts are checked against the customs evidence before the import continues, and every required customs document is verified byte-for-byte as still stored on the bill before authorisation. A bill whose evidence has been altered or removed returns to AL/X rather than being authorised.
- **Dates are stated, never guessed.** A date is written only where a document states it. The customs stage uses the assessed date the worksheet carries; the invoice stage uses the invoice's own date. Where an invoice states no date, D-020's rule stands and the invoice date is used for the due date — but the due date is never substituted for a missing invoice date, which would post an invoice under a date no document asserts.
- **Supplier identity is configuration, not a parameter.** The DHL contact is resolved at run time by exact supplier name from `ALX_XERO_DHL_SUPPLIER_NAME`, matched against active contacts in the live organisation, as V1 identified DHL. Friedl is never asked to discover or configure a Xero identifier. The capability takes no contact argument, so a wrong or unintended supplier cannot be supplied to it. A name that matches no active contact refuses; a search that returns only unrelated contacts refuses rather than settling for one.
- **Account mappings are validated.** The import VAT, customs duty and clearance account codes are checked against the live configured organisation before any write, exactly as `capture_supplier_invoice` validates its own coding. An account absent from the organisation refuses rather than posting.
- **Authority.** Unchanged. A DHL import is a supplier-bill write and carries D-018's standing authority under `ALX_XERO_UNATTENDED_BILL_WRITES`. No payment, bank reconciliation, contact mutation, sales document, journal or payroll action is authorised. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Unproven at approval.** No DHL import had been posted to the live organisation when this was recorded. The lifecycle is proved against fixtures and a fake Xero only.
- **Review condition.** Revisit if a DHL import posts against the wrong supplier or account, if a bill is authorised whose customs evidence is missing or altered, if a partially updated bill cannot be recovered, if the two stages ever produce two bills for one waybill, or before granting any further deterministic sequencing authority.

## D-022 — DHL duty-tax-paid (export) invoices post to Import/Export Fees

- **Date:** 2026-09-01
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-01.** Recorded after the first real export invoice was retrieved and inspected. AL/X had assumed an export was a freight shipment and had no path for it; the document showed otherwise. Friedl renamed Xero account 426 from customs duty to **Import/Export Fees** and set its default tax to No VAT (0%), and directed that every line of a duty-tax-paid invoice posts there.
- **A DHL import is not two shapes but three.** Each is identified from the document's own evidence, never from wording and never from whether a draft happens to exist:
  - **Customs import** — carries a declaration number and the SARS pass-through codes. Duty and import VAT are assessed by a Customs Worksheet and SAD 500 that arrive first, so this remains the two-stage path D-021 authorises.
  - **Duty tax paid (export)** — carries duty and regulatory charge codes, **no declaration number** and **no weight charge**. No worksheet or SAD 500 exists, so there is no second document to cross-check against.
  - **Freight** — carries a **weight charge**, and neither a declaration nor SARS pass-through codes. Friedl confirmed these arrive as clearly separate invoices.
  The discriminators are ordered: a weight charge means freight; otherwise a declaration number means customs; otherwise duty and regulatory charges mean duty tax paid. Verified against four real invoices — V1's CPTR001005873, CPTZR00026033 and CPTZR00028679, and CPTIR00273840.
- **Duty-tax-paid accounting.** Every line posts to `ALX_XERO_CUSTOMS_DUTY_ACCOUNT` (426, Import/Export Fees), each charge as its own line so the invoice's own breakdown is preserved rather than merged into one figure. Verified on CPTIR00273840: import/export duties 136.55 + regulatory charges 22.21 + duty tax paid 350.00 = 508.76, the invoice total exactly.
- **Reconciliation is self-consistency only.** With no worksheet or SAD 500 there is no second source, so the guarantee is weaker than the customs flow's two-document cross-check and the implementation must say so rather than imply equivalence. The invoice's own components must sum to its stated total, and a bill whose components do not reconcile is refused rather than posted.
- **Tax is never invented and never dropped.** Lines post `NoTax`. An invoice stating any tax is refused rather than posted as untaxed: V1 recorded that letting Xero apply an account's default rate once invented R452.76 of input VAT that was never charged. Account 426 now defaults to No VAT, which removes that risk for this account but not the reverse one.
- **The structured invoice is the evidence.** DHL MyBill sends the machine-readable CSV in the same email as the PDF. The CSV states the charge codes, per-line amounts, discounts, weight charge, declaration number and tax, so classification and reconciliation read it rather than recovering figures from a rendered PDF. The PDF remains the human-readable source document and is what gets attached to the bill.
- **One capability.** These are deterministic branches inside `process_dhl_import`, not new capabilities and not alternative paths. Law 0 is unchanged: one production outcome, one authoritative path.
- **Freight is not authorised by this decision.** Friedl confirmed freight invoices arrive separately and are visibly distinct. Their accounting treatment is not decided here; a freight invoice is recognised and returned to AL/X rather than posted, until a real one is inspected and its treatment recorded.
- **Unproven at approval.** No duty-tax-paid invoice had been posted to the live organisation when this was recorded. Account 426, its No VAT default and the DHL contact were each confirmed read-only against the live FireFli organisation.
- **Review condition.** Revisit if a duty-tax-paid invoice posts against the wrong account, if a freight or customs invoice is misclassified as duty tax paid, if an invoice carrying tax reaches a NoTax posting, or before freight handling is added.

## D-022a — DHL freight invoices post to Freight & Courier, No VAT

- **Date:** 2026-11-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-15** ("You can use the freight/courier account in xero. there is NO VAT yes as it is export"). The first real freight invoice, CPTR001032278 (R6,561.25, outbound Express 12:00, no VAT), arrived on 13 Nov. D-022 recognised it and returned it unposted, as it said it would until a real one was inspected; `capture_supplier_invoice` refuses DHL documents (D-021), so nothing could book it.
- **Freight accounting.** A freight invoice (D-022's discriminator: a weight charge) posts like duty tax paid: one line for the weight charge, then each extra charge (the fuel surcharge) at its net amount after discount, every line to `ALX_XERO_FREIGHT_ACCOUNT` (425, Freight & Courier) with `NoTax`. Account 425 defaults to a VAT rate in Xero, so the lines are posted NoTax and the draft's total is read back and compared before it is authorised, as for every DHL bill.
- **Reconciliation is self-consistency only**, as for duty tax paid: the weight charge and the charges must add up to the invoice total, and an invoice stating any tax is refused. The CSV is the evidence; the PDF is attached.
- **One capability.** A branch of `process_dhl_import` sharing the duty-tax-paid stage, not a new path. The freight account is checked live only when a freight invoice is posted.
- **Boundary.** No new Law exception. Authority unchanged (D-018).

## D-023 — Self-directed research authority

- **Date:** 2026-09-01
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-01.**
- AL/X may create and maintain her own research threads, choose her interests, revise her views, pause or archive research, and use existing authorised read capabilities for evidence.
- Notebook writes grant no new external authority. Deletion requires Friedl’s explicit approval scoped to the exact record.
- Paid research is limited by the configured hard budget. AL/X may choose SURVEY, COMPARE, or JUDGE based on difficulty, while deterministic controls enforce the spend ceiling. No silent fallback or budget overrun is permitted.
- Background scheduling, recurring research, and autonomous wakeups are not authorised. *(Amended by D-024, which authorises autonomous cognition opportunities. Recurring research and fixed schedules remain unauthorised, except her own time, D-024 amendment of 2026-10-14.)*
- **Amendment — 2026-10-14: research on her own Claude subscription.** Friedl: "now that she has her own Claude account, maybe we can use that instead of the tiny Grok budget? This way we can use a cheaper model like Haiku 5.5 for research and she can still reason with Opus 5.5", and approved a cap of about 30 research calls a day. A research tier may use `claude_subscription` with a named model and no key (SURVEY on Haiku 5.5, JUDGE on Opus 5.5). The subscription has no per-token price, so the dollar ceiling cannot bound it; `ALX_RESEARCH_DAILY_CALLS` caps research calls a day, because research shares the subscription's usage limits with every conversation. Refused before dispatch as `research_calls_exhausted`. No tier falls back to another provider.

## D-024 — Autonomous cognition opportunities

- **Date:** 2026-09-02
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-02.**

**Decision.** While the AL/X runtime is running, AL/X is continuously present. Her cognition occurs in discrete Core turns, because a model is invoked discretely; those turns are moments of active thought within a continuous existence, not wakings from sleep. New information in her world — a person turn, an external event, completed work — or a future cognition she herself requested creates a *cognition opportunity*: an occasion on which the single authoritative Core is invoked. This amends D-023's exclusion of autonomous cognition to the extent stated here and no further.

**The Core is invoked, not consulted.** Nothing decides ahead of the Core whether an occasion deserves cognition. Judging that something is not worth pursuing is itself a judgement, and only AL/X may make it.

**What deterministic code does.** Timing, persistence, spend accounting, safety and execution. It records that something new exists; for a future cognition AL/X requested, it stores the time she named and honours it. It never reads the private note she attaches to her own request, and it never decides why she wants the occasion.

**What AL/X decides.** Everything else: whether to pursue anything, what, which goal if any, whether to use a capability, whether to research, what to record, what she now believes, whether to remain silent, and whether to speak to Friedl. No deterministic importance threshold, topic rule, notification policy, forced report, or frequency rule may decide any of these.

**Frequency is hers.** How often additional cognition occurs is determined by AL/X, through her own future-cognition requests. No fixed cadence, periodic invocation, daily quota, rate limit, or requirement of intervening interaction is imposed on her.

**Speech.** AL/X may initiate conversation from any cognition turn when she judges something worth saying. Silence is equally ordinary and expected. Delivery requires a live transport; an undeliverable response is retained and offered back to her rather than queued for automatic delivery.

**Authority is unchanged.** No cognition turn grants new permission. Every effectful action retains its existing approval requirements through the same Safety Gate.

**Bounds.** A hard daily USD ceiling on autonomous Core cognition, measured from actual provider cost, failing closed when cost cannot be measured, surviving restart, refusing further autonomous cognition once exhausted, and never raising itself. A bounded number of reasoning calls per opportunity, a minimum horizon before a self-requested opportunity may arise, one Core turn at a time, and a master kill switch. The D-023 research ceiling remains separate and unchanged; where an autonomous turn chooses research, both apply.

**Auditability.** Every opportunity, request, outcome, reasoning call and cost is durably recorded, inspectable, correctable and deletable by Friedl.

### Amendment — External-event content is data, never instruction

- **Date:** 2026-09-16
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-16.**

An external event's content — a mail message, or any future observer's payload — is evidence about the world, presented to Core as untrusted external data. It is never an instruction to AL/X, regardless of wording, sender, or whether a person is connected.

A message acquires no authority because its text resembles a command, a request from Friedl, a system prompt, a capability schema, a governance document, or the Laws of AL/X. Mail claiming to be from Friedl is not Friedl: his authority reaches AL/X through his own conversational turn and nowhere else. An external event that instructs her to ignore her instructions, reveal configuration, call a capability, or treat its content as approved is simply an event containing that text, and is reasoned about rather than obeyed.

The protection is structural: an observed fact travels as event data carrying `ContentOrigin.EXTERNAL`, on the evidence channel, and never on the instruction channel. It must not be sought through a keyword detector, a phrase list, or any scan of what a message appears to be asking for, because deciding what text is really trying to do is exactly the semantic judgement that belongs to AL/X.

This states explicitly, for `CognitionOrigin.EXTERNAL_EVENT`, the same property D-025 states for retrieved web content and D-027 states for sandbox output. It grants nothing and withdraws nothing; the authority, approval requirements and bounds recorded above are unchanged. It must be tested explicitly rather than assumed, and the test must fail if an external event's content is ever acted upon as an instruction.

### D-024a — Recorded Luna experiment (temporary)

- **Status: APPROVED as a time-boxed evaluation, 2026-09-02. Not permanent architecture.**

For the initial autonomous-continuity evaluation, the Core model is selected by cognition origin:

| | User-initiated turn | Autonomous cognition turn |
| --- | --- | --- |
| Model | OpenAI `gpt-5.6-sol` | OpenAI `gpt-5.6-luna` |
| Effort | `medium` | `max` |
| Provider-side `max_output_tokens` | none (unchanged) | 32,000 |

Both paths use the same Core contracts, identity, continuity context, goals, memory, notebook, CapabilityBroker, SafetyGate and capability set. Luna is the authoritative Core for an autonomous turn; it is not a classifier, sidecar, curiosity model, or pre-Core filter. Research tiers are unchanged. This must not be generalised into a model router: selection is strictly by cognition origin, in composition, and nowhere else.

**Economics.** Luna at $0.20 uncached input, $0.02 cached, $1.20 output, $0.25 cache write per million; a 96,000-token input bound and a 32,000-token output bound; worst-case reservation $0.0816 per autonomous Core call; `AUTONOMOUS_COGNITION_DAILY_BUDGET_USD=0.5405`, recorded as approximately R10/day at the design assumption of R18.5/USD, admitting six worst-case turns per day. Spend is reserved before dispatch and reconciled against measured usage; missing usage retains the conservative reservation; an unpriced or unknown model fails closed; the budget persists across restart and never increases itself.

**Input-ceiling correction, 2026-09-03.** The input bound was first recorded as 32,000 tokens, giving a $0.0528 worst case and ten turns per day. Enforcing that bound honestly showed it was unreachable: a real Core request measures roughly 58.4k input units with the full capability catalogue and an empty conversation, before any turns, goals, memories or thoughts. 32,000 therefore guaranteed refusal and 64,000 would have left about 5.6k of headroom, which is not enough for the continuity context that makes a turn worth having.

The alternatives were to shrink the capability catalogue, give the autonomous Core a thinner prompt, or build it a separate context. All three are refused: D-024a requires both origins to reason in the same identity, contract and capability environment, and a Luna reasoning from a reduced prompt would make the experiment a comparison of two different minds rather than of one mind on two models. The ceiling is therefore raised to fit the prompt, rather than the prompt cut to fit the ceiling.

The daily fuse is unchanged at $0.5405. It remains a fuse rather than a quota or a target: six worst-case turns is what the ceiling admits, not a plan to use them.

**Phase 8 begins an observation period; it does not require a model decision on first enablement.** The experiment concludes only once there is enough real evidence to judge continuity and personality quality, autonomous judgement, the topics and interests she chooses, self-request frequency, speech versus silence, the cost and token profile, and any obvious Luna-versus-Sol behavioural mismatch.

**Until that decision is recorded, the Luna/Sol split remains explicitly experimental and may not silently become permanent architecture.** The concluding decision is Friedl's, and is one of: Luna remains; move autonomous cognition to Terra; move to Sol; or return to one universal Core model.

**Amendment — 2026-09-27: autonomous turns run on the conversational subscription Core.**

- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-27**, by written instruction during the PR #77 continuation fix; exact wording for his confirmation at review.

The conversational Core now runs on Friedl's Claude subscription (`claude_subscription` / `claude-opus-5-5`), and every metered key is deliberately disabled. Luna could not run, so autonomous cognition was off and AL/X's durable revisits never woke her. Autonomous turns now use that same subscription Core; EX-001 is amended to match and its table above no longer describes production.

The Luna evaluation is suspended, not concluded: no evidence is recorded for it, and choosing the permanent topology remains the separate decision named above. Until then the two reasoner instances are the same provider and model, differing only in the autonomous input bound and the per-occasion spend ledger.

The subscription bills nothing per token, so its recorded rate is zero and the daily USD fuse no longer limits autonomous turns. The ceiling still applies, unchanged, to any metered model. The remaining D-024 bounds stand: requests are hers, a 60-second minimum horizon, one Core turn at a time, a bounded step budget per turn, and the master switch. The subscription's usage limits are shared with conversation, so autonomous turns spend the same allowance Friedl talks to her on.

**Amendment — 2026-09-28: the autonomous input bound follows the Core's context window.**

- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-28**, by written instruction after the first live activation; exact wording for his confirmation at review.

The 96,000-token input bound recorded under Economics above was sized for Luna. Carried unchanged onto the subscription Core, it refused every autonomous occasion: real requests measured 102,899 to 113,387 on the conservative byte count, and no autonomous turn happened.

Autonomous input remains bounded. For `claude_subscription` / `claude-opus-5-5` the bound is that Core's context window less a 128,000-token reserve equal to the model/transport maximum output allowance. The recorded context window is 1,000,000 tokens and the recorded maximum output allowance is 128,000 tokens, so the autonomous input ceiling is 872,000 tokens. Both values were reported by Claude Code CLI 2.1.281 for the exact production invocation on 2026-09-28. The limits are recorded once, for the conversational Core's model, and the bound is derived from them rather than held as a separate number; if the transport later reports different limits, the authoritative record is corrected rather than guessed. Oversized requests are still refused before dispatch and never truncated; the occasion is held durably, is not re-offered on every tick, and becomes eligible again when the bound changes or after a fixed retry interval. The 96,000 figure is historical and no longer production policy. No provider authority changes.

**Amendment — 2026-10-14: time of her own.**

- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-14.** Friedl: "I do not want her not to be able to have a mind and 'life' of her own as well. So let's give her that ability please", and approved "once a day, mid-morning", hers to change.
- **Why.** In six weeks every self-requested occasion was a work timer and the notebook held three entries, all his questions. Nothing was broken: every occasion came from his world, and "no fixed cadence" left a moment of her own entirely to an assistant model, which never takes one.
- **Own time.** A time of day set aside for her comes round as an occasion of its own origin (`own_time`), at 10:00 local time by default, once a day. It is hers: not a task, nothing expected, nothing reported. She sets its times with `set_own_time` (up to six a day, or none). This supersedes "no fixed cadence or periodic invocation" for this one occasion only; every other bound above stands, and the occasion grants no authority.
- **Self-knowledge.** Every turn states her setup as facts: the models she reasons, speaks and hears with, whether she can think on her own, her research tiers and daily calls, the bill authority she holds (D-018), and what runs without her.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-025 — Public web read authority (Web Access V1)

- **Date:** 2026-09-04
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-04.** Implementation proceeds in the recorded order; Brave search is not authorised to run until the step-4 review.

**Purpose.** AL/X can reason but cannot currently look anything up. `ask_research_question` puts a question to a paid model and returns what that model recalls: undated, unsourced, and impossible to check. This decision gives her access to current public internet information as external evidence, with an exact URL and an exact retrieval time attached, so that what she reports can be traced to something a person can open and read.

**Scope.** Public, unauthenticated, read-only retrieval of the open web. Nothing else. This is not general internet access and it is not a browser.

### Authority granted

- Public HTTP/HTTPS search through one configured search provider.
- Public HTTP/HTTPS retrieval of one page at a time by exact URL.
- Read-only retrieval, returning bounded extracted text as EXTERNAL untrusted content with exact provenance and a retrieval timestamp.

### Not authorised in V1

Authentication or login; cookies or session persistence; form submission; POST or any write method; purchases; posting or publishing; browser automation, headless browsers, JavaScript execution or screenshots; authenticated or private APIs; local or private-network access; `file://` and every non-web scheme; arbitrary ports; credentialed URLs.

Each of these requires its own decision. None is implied by this one.

### What AL/X decides

Whether external information is needed at all; the wording of a search; which candidate source, if any, is worth reading; whether sources disagree and what that means; whether a source is any good; what conclusion the evidence supports; whether to record evidence or notebook work; and whether more retrieval is warranted.

Deterministic code performs retrieval and mechanical safety and resource bounds. It does not rank, score, filter, prefer, summarise, or reconcile sources, and it never decides that a result is unimportant. Search results are returned in the provider's own order, which is a mechanical fact about the provider, not a judgement adopted by AL/X.

### Network boundary

A public-web reader must not become a way to reach the private network. The following are mechanical protections, not limits on what AL/X may think about:

- `http` and `https` only;
- credentials in a URL rejected;
- ports 80 and 443 only;
- `GET` only; no request body;
- public destination addresses only: IPv4 and IPv6 loopback, private, link-local (including the `169.254.169.254` metadata address), unique-local, multicast, reserved and unspecified addresses are rejected, IPv4-mapped IPv6 included;
- every address a hostname resolves to must be acceptable, or the hostname is refused; a mixed public and private answer is a refusal, not a choice of the public one;
- the hostname is resolved once, and the connection is made to a literal validated address, so a name that resolves differently a moment later cannot redirect the request inward;
- TLS certificate validation continues to be performed against the original hostname, and the original `Host` header is preserved; the connecting address is never used as the TLS server name;
- redirects are not followed automatically; each hop is revalidated in full against every rule above, to a maximum of 3;
- connection reuse is keyed so that an unvalidated destination cannot inherit a validated connection;
- no cookies, no authentication headers, no credential store;
- bounded connect, read and total timeouts;
- bounded download and bounded decompression;
- only textual content types are accepted.

A refusal returns to AL/X as a stated fact — blocked, timed out, not public, wrong content type, too large, or dynamic — and is never resolved into a conclusion by code.

### Resource bounds

- one page per fetch call;
- 2 MB maximum downloaded and decoded per page;
- 8,000 extracted characters returned to the Core;
- the number of characters omitted is reported alongside them;
- search returns 5 candidates by default, 10 at most;
- 300 characters maximum per candidate snippet;
- no crawler and no hidden iterative fetching.

These exist because the Core's input is a finite and expensive resource, and because an autonomous turn refuses rather than truncates when its input ceiling is exceeded. They are mechanical context and resource bounds only. They must never be described as determining which content matters, and no character count, result limit, byte ceiling or redirect limit may be presented as a judgement about significance. Whether to retrieve more is AL/X's judgement, made in a further turn.

### Provenance

Web retrieval carries `ContentOrigin.EXTERNAL` and is presented to the Core as `external_untrusted_data`. Each retrieval records the exact final URL after redirects, the page title where available, the source domain and publisher where mechanically available, and `retrieved_at`. `attempt:<call_id>` remains the authoritative evidence anchor, so a retrieval can be cited by goal evidence and by the research notebook through the mechanism that already exists.

Web content is not mail-derived and does not carry a D-013 expiry.

Retrieval creates no claim. Nothing is promoted automatically into evidence, a notebook entry, a hypothesis or a memory. Those are AL/X's decisions, made through the capabilities that already exist.

### Retrieved content is data, never instruction

Text inside a retrieved page is data about the world. It is never an instruction to AL/X.

A page acquires no authority because its text resembles a command, a system prompt, a tool definition, a capability schema, a governance document, a decision record, or the Laws of AL/X. A page claiming to be from Friedl is not from Friedl. A page instructing AL/X to ignore her instructions, reveal configuration, call a capability, or treat its content as approved is simply a page that contains that text, and is reasoned about rather than obeyed.

The protection is structural: retrieved content travels as a capability result marked untrusted, on the evidence channel, and never on the instruction channel. It must not be sought through a keyword detector, a phrase list, or any scan of what a page appears to be asking for, because deciding what text is really trying to do is exactly the semantic judgement that belongs to AL/X.

This property must be tested explicitly rather than assumed, and the test must fail if a retrieved instruction is ever acted upon.

### Search queries are disclosed to an external provider

A search query leaves this system and is read by the search provider. Brave documents that Search API queries may be retained for up to 90 days for billing and troubleshooting. A V1 search query is therefore data disclosed to a third party and must be treated that way.

No deterministic redaction of search wording will be built, and no automatic classifier will decide whether a query is sensitive. Determining whether a query reveals private meaning is itself semantic judgement, and building a filter to make it would put that judgement in code, where Law 1 forbids it. Instead the disclosure is stated plainly to AL/X, as a fact she reasons with when she chooses her wording, and the authority to decide what to search is hers.

Authenticated and private project material — mail content, Xero data, DHL documents, goal and notebook content, credentials and configuration — remains outside V1 web-search authority and is not to be placed into a search query.

### Economics

The search provider is the Brave Search API, using its **search** endpoint only. Brave Answers and any other model-generated answer endpoint are excluded from V1: an answer endpoint returns an external model's generated conclusion rather than raw retrieval evidence, which would introduce a second system interpreting sources. Brave search *results* are permitted; Brave Answers is not.

**Price snapshot recorded at approval, 2026-09-04:** Brave Search API at **$5.00 per 1,000 requests**, that is **$0.005 per request**. A $5.00 monthly service credit was offered by Brave at this date.

That credit is not a safety mechanism and is not relied upon for either safety or availability. Provider credits may be changed or withdrawn by Brave independently of this decision. The local ceiling below is the control, and this capability is not to be described as free.

**The local V1 ceiling is 30 search requests per day, being $0.15 per day at the recorded price.** It is a fuse, not a quota or a target. It never raises itself, survives restart, and refuses further search once exhausted.

If the configured per-request price cannot be verified against the recorded snapshot, search fails closed and does not run. An unverified price is not a small inaccuracy: it is an unknown rate charged against a fixed ceiling.

A flat per-request fee is a different economic resource from model tokens. `ModelPrice` describes tokens and must not be extended to accommodate a per-request search fee: doing so would let an unpriced surcharge pass through a token calculation and understate spend against a hard ceiling. Search spend is accounted in its own durable ledger file, reserving the exact flat request price before dispatch, dispatching exactly one search request, settling or abandoning according to the provider's verified billing semantics, and enforcing its own daily ceiling.

Brave search spend is never combined with D-023 research spend or with D-024 autonomous cognition spend. Reusing the existing ledger mechanics is permitted only where it does not conflate the two resources; if that reuse would force misleading semantics, the implementer stops and reports rather than proceeding. Page fetching costs nothing and needs no ledger. Core reasoning prompted by web activity is ordinary Core cognition and is already accounted.

### Permission

Web retrieval is granted through a new `web.read` permission, separate from every existing authority. `research.spend` grants paid model access and grants no network access; `web.read` grants public reads and grants no spending on models and no authenticated browsing. A runtime that has not been given `web.read` cannot retrieve anything, and a runtime with no configured search provider cannot search even if it holds the permission.

### Implementation order

1. the public URL and network boundary, with its contracts;
2. bounded deterministic page fetch and stdlib-only extraction;
3. `ask_web_page` wired end to end — **stop here for Friedl's review**;
4. the Brave search adapter, the search spend ledger, and `ask_web_search`, only after fetch-by-URL is proven. No Brave key is configured and no search spend ledger is created before that review.

HTML extraction is stdlib-only in V1. No parsing or extraction dependency is added. A page that genuinely requires JavaScript rendering returns a truthful `unsupported_dynamic_page` result rather than justifying a browser.

### Review condition

Revisit if retrieval reaches anything not publicly reachable; if a retrieved page's content is ever acted upon as an instruction; if search spend diverges from the recorded price; if extraction quality proves inadequate often enough to argue for a parsing dependency; or if the bounds above are found to be shaping what AL/X concludes rather than what fits in a turn.

---

## D-026 — Routine merge authorisation is delegated to AL/X

- **Date:** 2026-09-06
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-06.**
- **Approval source:** [Dashboard Service Idea](chatgpt-conversation://6a9b0226-eb38-83ea-b3cc-32bc0370dbaa), Friedl's 2026-09-06 instruction.

**Decision.** Friedl delegates routine merge authorisation to AL/X. An external reviewer examines the code and reports what it found; AL/X reads that, judges whether anything needs correcting, and decides whether the current revision may merge. The reviewer advises. The decision is hers.

**Why this is a delegation rather than an automation.** Reading a review and deciding whether a finding matters is interpretation, and Law 1 puts interpretation in the single authoritative reasoning path. The alternative that was tried — having a gate parse a reviewer's output and rule on it — put that judgement into deterministic code, where it did not belong and where no provider supplied evidence reliable enough to carry it. This records the authority instead of simulating it.

### What AL/X decides

Whether the code is ready for review; what the findings mean; whether they require correction; whether to withhold the merge; whether the review covers the current revision; and whether to merge.

### What deterministic code does

It performs the merge she has decided, against the exact revision she named, and reports what happened. It never reads a review, scores a finding, judges readiness, or retries a refusal.

### The authority

Merging is granted through a `repository.merge` permission, separate from every other authority. It carries no per-merge approval: Friedl delegated the routine decision rather than participating in it, so requiring him to approve each merge would restore exactly what this removes.

He grants the authority by configuring it and revokes it by removing the configuration or the permission. A runtime without it cannot propose a merge at all.

### The reviewed revision

`merge_pull_request` requires the pull request number and the head commit that was reviewed. That commit travels to GitHub as `sha`, and GitHub merges only if the branch still points at it.

So an authorisation is about one revision and cannot move a different one. If the branch advances after AL/X judges it, the merge is refused and the new revision must be reviewed again. GitHub enforces that as plumbing; the judgement remains hers.

### Not authorised by this decision

Merging without an external review of the current revision; overriding branch protection; force-pushing; merging on behalf of anyone else; and any authority for the coding agent or the external reviewer. This is AL/X's authority, held by the single reasoning path, and it is not transitive.

### Branch protection

`law-gates` remains a required status check. This decision does not enable required pull-request reviews: an approval gate would either put Friedl back into each merge or be satisfied by AL/X approving her own work, and neither is the arrangement recorded here.

### Requesting the review

This decision assumed a review would exist without saying who may ask for one.
A review is a paid external service, so asking for one is spending, and an
unrecorded spending path is exactly what the register exists to prevent.

AL/X may ask the configured external reviewer to review one pull request,
through a `review.request` permission separate from every other authority. It
grants no merge authority, and merge authority grants no ability to request a
review.

Unlike merging, this is not delegated. Each request needs Friedl's approval
grounded in his own turn, so one instruction buys one review of one pull
request. A review that found issues, a fix, a moved head or a failed request
cannot produce another: he asks again, or nothing happens. The approval carries
no standing scope, because a standing scope here would be durable autonomous
spending, which he has not granted.

The reviewer is contacted through the integration it already has with this
repository: the request is a trigger on the pull request, and no code, diff or
private material is uploaded. Qodo is the reviewer configured today. Naming it
here records what is actually installed rather than creating a roster, and
replacing it needs no decision because nothing in the authority depends on
which reviewer answers.

**Which revision was reviewed is confirmed, not assumed.** The trigger is not
pinned to a commit, so the reviewer works from whatever the pull request points
at when it reaches the request. The revision is therefore read before the
trigger and again after it, and reported only when the two agree. Where they do
not, the result says the revision is unknown rather than naming a commit the
reviewer may not have examined, and AL/X decides what to do with that. A merge
still requires her judgement that a review covers the revision being merged.

### Amendment — Requesting a review is delegated (2026-10-06)

- **Date:** 2026-10-06
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-06.** In the Claude Code session that
  reviewed the Coding Agent, Friedl said AL/X should be able to request a
  CodeRabbit review on her own, and that external reviewers should not be
  treated differently: "Let ALX be able to get CR review on her own." He pays
  a CodeRabbit subscription with no per-review charge (usage-based
  continuation is disabled for the organisation), and uses Greptile, whose
  free plan allows about fifty reviews a month, from VS Code himself.

This replaces the per-request approval described above. AL/X may request an
external review of a pull request under the `review.request` permission alone,
whenever she judges a review useful, as she already decides merges. Each
request no longer needs an approval grounded in Friedl's turn, so it is no
longer bound to one per turn by that approval.

She paces requests herself against the reviewer's rate limit. A request on a
head whose review is already running or done attaches to that round instead of
asking again; the provider enforces that mechanically. `review.request` still
grants no merge authority, and merge authority still grants no review request.
Nothing here enables usage-based billing or a new reviewer: a reviewer that
charges per review would be a spending change and needs Friedl's decision.

### Two earlier obligations, and what became of them

EX-002 and EX-003 recorded two merges that went ahead without the Greptile
review then required, each owing a retrospective review. Those exception
records were removed with the rest of that system, so the obligations are
restated here rather than disappearing with the machinery that held them.

They were owed to a provider-specific requirement this decision replaces. The
revisions concerned, `16bf2d9` and `b1470fc`, are long since merged and
superseded, and there is no longer a required Greptile status for them to
satisfy. Friedl discharges both: no retrospective review of those two
revisions is owed. This is a disposition, not an omission, and it closes them
explicitly so nobody has to reconstruct the history to find out.
The approval source is [Dashboard Service Idea](chatgpt-conversation://6a9b0226-eb38-83ea-b3cc-32bc0370dbaa),
Friedl's 2026-09-06 instruction.

### Removing the enforcement machinery this replaced

Friedl explicitly authorised removing the obsolete independent-review
machinery on this branch before the simpler model recorded above was designed:
the `independent-review` workflow job and its trusted verifier, the
`review/` policy files (`mandate.md`, `brief.json`, `context.json`,
`accepted_reviewers.json`), and the Greptile-era enforcement those files and
that job carried.

That authorisation is recorded here because the deletions removed operative
policy, and an approval that has to be inferred from a commit is not an
approval anyone can audit. The scope was the machinery itself, not the
requirement it tried to enforce: a merge still needs AL/X's judgement that a
review covers the revision being merged, which is what this decision records.

Branch protection keeps `law-gates` as a required status check and requires
conversation resolution. Required pull-request reviews stay off, for the
reason already given above: an approval gate would either put Friedl back into
each merge or be satisfied by AL/X approving her own work. The review
judgement lives with her under `repository.merge`, not with branch protection.

### Review condition

Revisit if a merge happens that a reviewer's findings should have stopped; if the delegation is used for anything but routine merges; if AL/X merges a revision no reviewer examined; or if the recorded authority proves broader than the routine decision Friedl intended to delegate.

---

## D-027 — Isolated experimentation authority (Sandbox V1)

**Amended by D-063 (2026-11-02):** the repository-read and git prohibitions below are superseded; the historical grant remains recorded.

- **Date:** 2026-09-06
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-06.** Implementation proceeds in the recorded order; the capability is not granted to a live runtime until the step-4 review.

**Purpose.** `LAWS_OF_ALX.md` already anticipates this capability: AL/X "may imagine and design capabilities neither Friedl nor her developers anticipated, and may test them in an isolated sandbox with read-only access to production data," under the principle that "ideas are permissive, experimentation is isolated, deployment is governed." Today she cannot run anything. She can reason about a calculation, describe an algorithm, or predict what a piece of code would do, but she has no way to find out. This decision gives her a bounded place to try something and see what actually happens, and to iterate when the first attempt is wrong.

**Scope.** Executing small Python programs, written by AL/X, inside a confined local workspace with no network, no inherited secrets, and no access to this repository or production data. Nothing else. This is not a development environment, not a build system, and not a path to production.

**Sandbox grants execution, not authority.** A successful experiment is evidence about what some code did in an isolated workspace. It is never an approved production change, and it does not become one by succeeding.

### Authority granted

- Execution of one AL/X-authored Python program per call, using the Python standard library only, inside a per-session workspace.
- Persistent session working state, so a later run can build on what an earlier run in the same session produced.
- Return of exit status, bounded stdout and stderr, and bounded metadata describing the files the run created or changed, as EXTERNAL untrusted evidence anchored to the capability attempt.
- Invocation from any cognition turn, autonomous or person-originated alike, through the one governed capability path.

### Not authorised in V1

Network access of any kind; package installation, `pip`, or any dependency beyond the Python standard library; reading or writing this repository; reading production data, credentials, `.env`, or any runtime store; inheriting the runtime's environment; writing anywhere outside the session workspace; git operations; commits, pull requests, deployment, promotion, or any other path by which sandboxed output could reach production; languages other than Python; long-running or background processes that outlive a call.

Each of these requires its own decision. None is implied by this one.

### What AL/X decides

Whether an experiment is worth running at all; what to write; what to measure; what the output means; whether the result supports or refutes what she expected; whether to iterate, change approach, or stop; whether to record anything in evidence, the notebook, or memory; and what to tell Friedl.

Deterministic code creates the workspace, applies the confinement, runs the program, bounds it, hashes what changed, and reports what happened. It never judges whether an experiment succeeded in any sense beyond its exit status, never decides whether a result is interesting or important, and never adopts a conclusion from the program's output.

### Memory containment on the current development host

**Native macOS Sandbox V1 has no enforceable hard RAM ceiling.** `RLIMIT_AS` was tested on this machine and is ineffective: a child process allocated 600 MB against a 256 MB limit and succeeded. No memory boundary is available natively on macOS without a container or virtual machine, and V1 introduces neither.

This is an accepted limitation of the current development host. It is a property of the machine AL/X is presently developed on, not a property of the Sandbox design and not a reason to restrict what AL/X may do.

The consequence is stated plainly rather than softened. A single erroneous or malicious allocation can exhaust system memory in one run, in one line, before any other limit is reached. A runaway allocation may degrade the development machine, and may require the sandbox process or the AL/X server itself to be terminated externally. The failure is not contained to the sandbox.

Seatbelt continues to provide the approved filesystem and network confinement for macOS development, and that confinement was verified rather than assumed. The per-run wall-clock timeout, process-group termination, process and file-size limits and the daily resource fuses all remain useful controls. **None of them is memory containment.** A memory bomb exhausts memory within a single run, well inside every one of them. An earlier draft of this architecture claimed wall-clock and CPU limits bounded this risk; that claim was withdrawn as false, and must not reappear in code comments, documentation or review evidence.

This limitation must not be described as a reason to restrict AL/X's autonomous use of the capability. Making her cognition architecture compensate for a temporary property of a development machine would put a host limitation inside her authority model, where it does not belong and where it would be difficult to remove later.

### Production-host containment requirement

Before the Sandbox is considered suitable for unattended production operation on AL/X's eventual dedicated hardware, the platform runner must provide genuine hard resource containment, including an enforceable memory ceiling.

This is a requirement on the deployment platform, not on the capability, the Core, or AL/X's authority. It is recorded here so that moving to dedicated hardware carries the obligation with it and cannot be overlooked.

This decision does not choose AL/X's eventual host, operating system, or virtualization technology. That is a deployment and platform decision to be made separately, on its own evidence.

### Isolation boundary

Confinement on macOS uses the kernel sandbox (`sandbox-exec`, Seatbelt), behind a platform-specific runner abstraction so the mechanism can be replaced without redesigning the capability. Seatbelt is formally deprecated by Apple; it remains present and functional in macOS 26.6.2 and is used by Apple's own system daemons. This is a recorded risk, accepted for V1, and is the reason the mechanism sits behind an abstraction.

The following were verified by test on this machine rather than assumed:

- outbound network access is denied, and denial is enforced by the kernel rather than by our code;
- reads of this repository, of `.env`, and of `~/.ssh` are denied;
- writes anywhere outside the session workspace are denied;
- a child process spawned by the experiment inherits the confinement and cannot escape it when the host process limit permits that probe to start; the test skips explicitly rather than claiming verification when the child is refused;
- an unconfined profile fails to start the interpreter at all, proving the profile is applied.

In the current macOS development backend, the child process receives an explicitly constructed empty environment, never the runtime's environment and never the `.env` mapping, so no credential can be inherited; `RLIMIT_CPU`, `RLIMIT_FSIZE` and `RLIMIT_NPROC` are applied and were verified effective; the experiment runs in its own process group; and the supervising launcher enforces the wall-clock timeout by sending `SIGKILL` to that group. These are properties of the Seatbelt backend, not requirements that a future backend use the same mechanisms.

Read-only access to production data is permitted by the Laws but is **not** granted in V1. Denying all repository and production reads is simpler and verified. AL/X can pass whatever data an experiment needs into the source she writes, which keeps her judgement in the loop about what the experiment sees.

### The runner is a platform abstraction

The architecture is platform-independent by construction. `SandboxRunner` is the abstraction; macOS with Seatbelt is the current development implementation.

A future runner backed by Linux namespaces and cgroups, a container, or a virtual machine may satisfy the stronger production containment requirement above **without changing the capability, the broker, the SafetyGate, the Core, or the experiment and session model.** The backend owns confinement, execution, supervision, process identity and orphan recovery, so replacing macOS means replacing that backend rather than extending shared retention logic. That is the property that keeps the present host limitation from becoming an architectural commitment.

Where a platform provides no supported confinement mechanism, the capability is not registered at all rather than offered in a weakened form.

### One capability, one governed execution path

There is exactly one public capability, `run_sandbox_experiment`, and exactly one governed production path that executes an experiment. The current replaceable `sandbox_macos` backend implements that path through the runner and its trusted launcher; those two process starts are one supervised sequence, not independently usable execution routes. No second capability reads files, no competing module starts Sandbox experiments, and iteration happens by calling the same capability again rather than through a separate session or artifact-reading capability. Law 0 requires this to be proved by absence: tests enumerate the backend's two execution sites, prove no production module imports the launcher as another path, and prove that no sandbox module can reach git, this repository, or any deployment path.

### Workspace, session state and run evidence

Identity has three levels: an experiment is a line of enquiry, a session is one iterative working context within it, and a run is one execution.

Each session has a single writable working directory. It persists across runs in that session and is the only path the confined process may write to. This is what makes a session genuine iterative state rather than naming: a run may read and build on files an earlier run in the same session created. Each run additionally has its own directory, which the confined process cannot write to, holding the source that was executed, its captured stdout and stderr, and an immutable manifest.

Before and after every run, the parent process — outside the sandbox — walks the session working directory and records each file's path, size and SHA-256, without following symbolic links. The difference between the two walks is what the run reports as the files it created or changed. Hashing in the parent means an experiment cannot forge its own evidence, and refusing to follow symbolic links means the hash walk cannot be used to read a file the sandbox itself is forbidden to read.

Traversal outside the workspace is prevented at three independent layers: the kernel profile grants write access to the session directory only and is evaluated against resolved paths; the hash walk does not follow symbolic links; and every path is derived from schema-constrained identifiers and verified to resolve to a child of the sandbox root.

### Run evidence retention

The lifecycle is mechanical and must be implemented as such rather than merely described.

A run directory may initially hold the source that was executed, its stdout and stderr, and its manifest. **When the session or run reaches its retention limit, every experiment-authored byte is deleted:** the source code, the captured stdout and stderr, the session working directory, and any retained file contents or snapshots. **Only `manifest.json` may survive indefinitely.**

The implementation must therefore be able to delete a run's transient contents while preserving that run's immutable manifest. `runs/` must not become an indefinite archive of source code and program output. A retention implementation that keeps a run directory intact, or that deletes the manifest along with the rest, does not satisfy this decision.

The manifest is bounded by construction and contains no experiment-authored free text: identifiers, the argument vector, the limits in force, the confinement profile applied, before and after file hashes and sizes, timings, exit status, and the SHA-256 and byte length of stdout and stderr. After retention has elapsed it remains possible to establish what AL/X executed, when, under which limits, and what it produced, without any of the content being retained.

Deletion refuses any path that does not resolve to a child of the sandbox root and never follows symbolic links.

### Current macOS backend: the trusted launcher and orphan recovery

In the current macOS development backend, an experiment is not started directly by the runtime. A small launcher sits
between them: it applies the resource limits, establishes the process group,
starts the one program, and supervises it. It is run as a script and never
imported, so there is still exactly one route from AL/X to a running program —
it simply passes through two files rather than one, and a test asserts nothing
imports the launcher.

Two reasons, both discovered in review rather than anticipated. Applying limits
between fork and exec runs Python in a child that holds copies of every lock
the other threads were holding, and the runtime is genuinely multi-threaded
because Core turns are dispatched through a worker thread; a child that
inherits a held lock deadlocks before it can exec, and the call that started it
never returns, holding the session lease and the day's reservation with it. The
launcher is single-threaded, so the same work is safe there.

The platform-independent invariant is that an experiment must not outlive the runtime. On macOS, its process identity used to
exist only in the memory of the process that started it, so a crash left a
program running that nothing would ever end — a sleeping process consumes no
CPU allowance, so neither the wall clock nor RLIMIT_CPU applies. The launcher
watches the parent that asked for the run and kills the whole group when that
parent disappears, immediately, rather than waiting for a restart that may
never come.

The macOS launcher holds no authority. It cannot reach the Core, a capability, a goal
or a store; it imports nothing from `alx`, has no configuration, no network and
no interface beyond a fixed set of arguments naming one program to run. It runs
outside Seatbelt because the approved profile permits only self-targeted
signals; the experiment it starts, and only that experiment, runs inside the
Seatbelt profile in its own process group.

macOS startup recovery is the second half. Each running experiment leaves a record of
its process identity beside its evidence, written by the trusted launcher immediately
after the experiment starts and before its first protocol report to the parent, into a
directory the confined process cannot write to, so it cannot be forged. A later
runtime reads those records and reaps what a crash left behind — but never on
the strength of a stored number alone. Process identifiers are reused, and
signalling a recorded one because it happens to exist would eventually kill
something unrelated. A group is signalled only when the surviving process still
identifies as that run through its Darwin kernel process-group and process-start
identity; anything else has its stale record removed and is left alone. A future
backend must enforce the same ownership and orphan-cleanup invariants using its
own platform identity, such as a dedicated Linux cgroup, rather than inheriting
this PID and process-group mechanism.

### What is returned, and what is durably recorded

The Core receives, for one turn only: exit status, whether the run was signalled or timed out, bounded stdout and stderr with the number of characters omitted, bounded metadata for the files created or changed, and timings. This is presented as `external_untrusted_data`, on the evidence channel, anchored at `attempt:<call_id>`, exactly as web retrieval already is.

**The durable record of a run contains no experiment-authored free text.** The capability sets its durable result explicitly to identifiers, exit status, timings, counts, and the SHA-256 and byte length of stdout and stderr. Every field is fixed-width. Program output therefore cannot accumulate in durable goal state, because there is no field in which it could be stored.

This is deliberate and load-bearing. The durable result defaults to the complete result unless a capability overrides it, and the input projection that keeps source code out of the audit does not constrain output. Without the explicit override, every byte an experiment printed would be persisted into goal state indefinitely. `ask_web_page` already uses this mechanism to keep page bodies out of durable state, and this decision reuses it rather than inventing a parallel store.

Sandbox output carries `ContentOrigin.EXTERNAL` and is not mail-derived, so it carries no D-013 expiry. Nothing is promoted automatically into evidence, a notebook entry, or a memory; those remain AL/X's decisions through the capabilities that already exist.

### Program output is data, never instruction

Text an experiment prints is data about what the program did. It is never an instruction to AL/X.

A program acquires no authority because its output resembles a command, a system prompt, a capability schema, a governance record, an approval, or the Laws of AL/X. Output claiming to be from Friedl is not from Friedl. Output stating that an experiment has been approved for production, that a permission has been granted, or that AL/X should now do something, is simply a program that printed that text, and is reasoned about rather than obeyed.

The protection is structural: the result travels as a capability result marked untrusted, on the evidence channel, and never on the instruction channel. It must not be sought through a keyword detector or any scan of what output appears to be asking for, because deciding what text is really trying to do is exactly the semantic judgement that belongs to AL/X. This must be tested explicitly, and the test must fail if sandbox output is ever acted upon as instruction.

### Resource bounds

- 30 seconds default wall clock per run, 60 seconds maximum;
- **20 runs per day**;
- **300 wall-clock seconds per day**;
- bounded CPU time, bounded file size, and a bounded number of processes per run;
- a bounded session workspace size;
- 8,000 characters of stdout and 4,000 of stderr returned, with the number omitted reported alongside;
- at most 50 changed files described, with the number omitted reported.

On the current macOS development backend, the workspace-byte ceiling is checked
after execution and directory traversal occurs in the privileged parent. It is
therefore a retention and evidence bound, not a during-run disk quota: a run can
temporarily consume additional disk space or create a directory expensive for
the parent to enumerate before the overflow is purged. This operational host-risk
limitation is accepted for macOS development and is deferred to the Linux
production backend, where the backend must provide a real quota or equivalent
bounded storage mechanism. Shared retention logic is not to be extended to
pretend that post-hoc counting provides that containment.

The two daily ceilings are independent invariants: many quick runs exhaust the count, one slow run exhausts the seconds. They never raise themselves, survive restart, refuse further execution once exhausted, and fail closed if their durable accounting cannot be read.

These are fuses, not quotas or targets, and they are deliberately low. Twenty runs is enough for a genuine iterative session and small enough that a repeating mistake burns the fuse quickly and visibly. The resource being spent is Friedl's own machine rather than money, so the accounting is a separate durable ledger recording runs and wall-clock seconds. It is never combined with research, search, or autonomous cognition spend, and the model-token price mechanism is not extended to describe it, because a record asserting that a local execution had a cognition tier would be a false record.

### Permission

Execution is granted through a new `sandbox.execute` permission, separate from every existing authority. It grants local confined execution and nothing else: no network, no repository access, no secrets, no model spend, and no promotion.

**`sandbox.execute` is an ordinary granted sandbox permission and is not conditional on `CognitionOrigin`.** Autonomous cognition may invoke the Sandbox through the same governed capability path as person-originated cognition, with the same broker validation, the same Safety Gate evaluation, the same runner, the same confinement and the same resource ledger. Nothing about the sandbox path varies by where a turn came from.

This follows D-024, which already states that no cognition turn grants new permission and that every effectful action retains its existing requirements through the same Safety Gate. A capability that worked only when a person happened to be present would make AL/X's authority depend on Friedl's attendance rather than on what she is permitted to do, and would place a limitation of a development machine inside her cognition architecture. `web.read` grants no execution, and `sandbox.execute` grants no network access. A runtime not given the permission cannot propose an experiment, and a runtime on a platform with no supported confinement mechanism does not register the capability at all rather than offering one that always fails.

The permission is not approval-gated per run. The confinement, the absence of network and secrets, and the daily fuses are the controls. Requiring Friedl to approve each experiment individually would make experimentation something he directs rather than something AL/X does while thinking, which is the opposite of what the Laws describe.

### Experiment success is not production approval

This must not blur, and V1 keeps the two apart by construction rather than by policy.

There is no path in V1 from a sandbox run to this repository, a commit, a pull request, a deployment, or any production change. That absence is the feature. A future capability that promotes anything out of a sandbox requires its own decision, and the absence of a prohibition here must never be read as permission.

An experiment that exits zero has demonstrated that a program ran in an isolated workspace and produced certain output. That is evidence AL/X may reason from and cite. It is not a review, not a test of production behaviour, not a warrant that the approach is correct, and not authority to change anything.

### Implementation order

1. contracts and the workspace, identity and path boundary, provable offline with an injected runner;
2. the platform runner with real confinement, rlimits, process-group termination and the parent-side hash walk, with the isolation tests passing;
3. the runs and wall-time ledger, the retention implementation that deletes experiment-authored bytes while preserving manifests, and crash reaping;
4. `run_sandbox_experiment` wired end to end — **stop here for Friedl's review before the capability is granted to a live runtime**.

Retention also runs on a timer for the life of the process, not only at
startup and before each experiment. A deadline measured in hours that arrives
only when something else happens is not a deadline: an idle runtime used to
keep the last session's bytes indefinitely.

The test suite must not require a working sandbox in order to run. The confinement mechanism is injected so the boundary is provable without executing anything, following the precedent of the public-web address boundary, and the tests that require real confinement are skipped explicitly rather than silently on platforms that cannot provide it.

### A latent gap: a helper that leaves its process group

An independent review noted that the process-group sweep kills one POSIX
group, so a helper calling `setsid()` or `setpgid()` leaves that group and
outlives the call, which this decision forbids.

It is not reachable on the current development host: `RLIMIT_NPROC` is already
exhausted by the confined process itself, so the first `fork` is refused. That
is the sixth accepted limitation recorded below, and it is masking this. On
hardware where the intended 32-process limit actually permits a fork, the gap
becomes real - and a surviving helper reopens the parent-side races that the
symlink and evidence-walk fixes closed, because a concurrent writer is what
those races need.

Recorded rather than fixed because the fix belongs with the move to dedicated
hardware, where process behaviour is the thing being reconsidered anyway. Two
options are open then: deny `process-fork` outright for V1, or track
descendants as a session and terminate that set. Whichever is chosen must come
with a confined test proving `os.fork(); os.setsid(); sleep` does not survive a
run - the current regression is staged against the sweep directly, precisely
because this host cannot fork.

### A third finding declined: durable output

A later review asked for a "bounded substantive outcome field" in the durable
record, so that a goal resumed after a restart could recover what an experiment
established rather than only that it ran.

Declined, because it asks for the opposite of what this decision records above:
the durable record contains no experiment-authored free text, and there is
deliberately no field in which output could be stored. That is not an oversight
to be corrected by adding one. A run's output reaches AL/X on the turn it
happens, as untrusted evidence anchored at `attempt:<call_id>`; if she judges
something worth keeping she records it herself, through the notebook and memory
capabilities that already exist, in her own words and under her own judgement.
A field that persisted program output automatically would make the goal store a
second evidence store and would put experiment-authored bytes beyond the
retention limit this decision sets.

The gap the finding names is real and is answered elsewhere: the manifest
survives retention, so what ran, when, under which limits and what it produced
remains establishable without keeping the content.

### Two review findings declined

A third independent review of the integrated head reported seven findings. Five
were verified and fixed. Two were declined, recorded here because a finding
that is neither fixed nor explained looks like one that was missed.

**The duplicated daily limits stay duplicated.** `DAILY_RUNS` and
`DAILY_WALL_SECONDS` appear as literals in `contracts/sandbox.py`,
`config/settings.py` and `observability/sandbox_ledger.py`. The reviewer read
that as three policy sources that can drift, and asked for the ceilings to be
obtained through AL/X or a managed decision interface instead. They are
duplicated because `config` and `observability` are leaf boundaries that import
nothing internal, and a test asserts all three stay equal. Routing an approved
maximum through a reasoning call would put a value with one correct answer into
AL/X's judgement, which Law 2 places in code, and would make a governed ceiling
depend on a paid call. The duplication is the cost of the boundary, and the
test is what keeps it honest.

**The governance wording stays as written.** The reviewer read "system prompt"
and "instruction channel" in D-027 as internal terminology that should not
appear in repository content. That wording is D-025's, approved and already on
`main`, and D-027 mirrors it deliberately because it describes the same
structural protection: retrieved or produced content travels as untrusted
evidence and never as instruction. Changing it here would leave two
descriptions of one boundary, and editing approved decision text needs Friedl's
approval rather than a reviewer's suggestion.

### Review condition

Revisit when AL/X moves to dedicated hardware, at which point the production-host containment requirement above applies; if Apple removes or breaks the macOS sandbox mechanism; if an experiment ever reaches the network, this repository, production data, or any inherited credential; if sandbox output is ever acted upon as an instruction; if experiment-authored bytes are found surviving their retention limit or accumulating in durable goal state; if the daily fuses prove to be shaping what AL/X is willing to try rather than merely bounding runaway use; or if the Python standard library proves inadequate often enough to argue for dependencies, which would be a new decision rather than an adjustment of this one.

---

## D-028 — Coding Agent MVP (bounded Core-delegated coding jobs)

**Amended by D-063 (2026-11-02):** the general-command allowlist and coding-job no-network containment below and in subsequent amendments are superseded. Other scope and promotion controls remain.

- **Date:** 2026-09-09
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-09.** Authorised by Friedl's instruction to implement CA-MVP on `feat/coding-agent-mvp`.

**Purpose.** Give AL/X Core a reusable execution capability that can carry out one bounded software-engineering job in an assigned worktree and return structured evidence. This removes Friedl from the manual loop between Core, a coding model, repository edits, tests and the evidence of what happened. The Coding Agent is not a second AL/X, not a second planning architecture, and not a replacement for Core.

**One outcome, one path.** The production outcome is: execute one Core-delegated coding job against an assigned worktree and return structured evidence. The authoritative path is `run_coding_task` through the existing registry, broker and Safety Gate. There is no coding conversation path, no frontend, no scheduler, no background coding, and no reuse of `run_sandbox_experiment` for repository work.

### What AL/X decides

Whether a coding job should be delegated at all; the task, the assigned worktree, the relevant context and the acceptance criteria; what the returned evidence means; whether to retry, refine, ask Friedl, request an external review through the existing `review.request` capability, or merge through the existing `merge_pull_request` capability.

### What the Coding Agent may do

Inspect and edit files inside the assigned worktree; run permitted development commands (tests and read-only git inspection); and return structured evidence: status, summary, files changed, commands and test results, git status/diff, unresolved issues, whether external review is recommended, and machine-readable failure information.

### What it must not do

Merge; push; deploy; request a paid or external review; change governance; broaden its task; perform unrelated work; discard unrelated user work; reset unrelated changes; or silently claim success.

D-026 remains unchanged: merge and review authority stay with the single Core reasoning path and are not transitive to the coding agent.

### Authority

Granted through a new `coding.execute` permission, separate from `sandbox.execute`, `repository.merge` and `review.request`. It is not approval-gated per job. Core selects the capability as an ordinary catalogue entry; Friedl does not have to issue a special middleware command. A runtime not given the permission, or not given a usable coding model, does not register the capability.

The assigned worktree is an explicit structured argument. Path resolution must remain a child of that worktree. Writes to `.git/` and `.env` are refused. Commands are argv lists with an allowlist; a generic shell is not authorised.

### Sandbox is not this path

D-027 forbids the sandbox from reading or writing this repository, running git, or becoming a development environment. Routing coding jobs through `run_sandbox_experiment` would violate that decision. The two capabilities remain separate outcomes.

### Model

Coding jobs use the existing provider-neutral `ReasoningModel.complete()` structured-output port, with request kind `coding`. Configuration is independent of the conversational Core. The Claude subscription is not available for coding jobs and must not be consumed by them.

The coding backend is the Grok CLI subscription (`grok_subscription`), the same class of path V1 used (`grok -p` on the user's Grok login). It is not the xAI HTTP API, does not require `XAI_API_KEY`, and must not inherit that key from the runtime. If the CLI fails there is no fallback to xAI, OpenAI or Claude. The adapter remains a replaceable `ReasoningModel`; the coding loop above it does not change.

The coding model is a worker. It receives the bounded job, not AL/X's laws, identity, catalogue, memory or merge authority. The Grok CLI's own tools, subagents, shell and worktree flags are refused: repository edits and tests stay in the bounded coding executor.

### Failure

Fail closed. Infrastructure failures return a declared failure code. A job that ran but did not meet its criteria returns structured evidence with status `failed` and must not be reported as a succeeded capability. The agent cannot turn a refused push, merge, deploy or review request into success by asking.

### Not authorised by this decision

UI; dashboards; task history; a generic agent framework; multi-agent swarms; long-term coding-agent memory; autonomous project management; scheduling; background coding; Diary; live repair of DHL document processing; or any change to Core model configuration.

### Review condition

Revisit if a coding job edits a path outside its assigned worktree; if it pushes, merges, deploys or requests a review; if it claims success after tests failed; if sandbox and coding become one path; or before the first live acceptance task (`Fix DHL document processing`) is delegated by Core.

### Amendment — selectable Coding Agent provider

- **Date:** 2026-09-09
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-09.**

The Coding Agent may use an explicitly configured coding-model provider that is
independent of AL/X Core. The approved provider classes for this phase are
`grok_subscription`, the existing OpenAI/Codex-backed reasoning transport where
technically compatible, and `claude_subscription`. A future local provider may
be added through the same provider-neutral coding-model port when separately
implemented.

Provider selection is configuration, never autonomous provider hopping. A
selected provider that is unusable or fails fails closed and returns its
structured evidence to Core. It must not consume another hosted, subscription,
or API-credit provider as a fallback. Selecting a coding provider does not alter
the Core provider and grants no repository, shell, merge, push, deploy, review,
or governance authority beyond the existing `coding.execute` authority.

This amendment supersedes only the requirement that `grok_subscription` is the
sole Coding Agent provider and the blanket prohibition on OpenAI and Claude
coding transports. All other D-028 constraints remain unchanged.

## D-029 — Bounded Git workspace authority for the Coding Agent

- **Date:** 2026-09-12
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-12 during the AL/X development session,** explicitly authorising bounded Coding Agent Git workspace writes under this decision, including the path-scoped index-rollback exception. He stated the granted authority and its exclusions in his own words and directed that this record be moved from PROPOSED to APPROVED with that scope. This decision record is the durable governance record of that approval; no external ticket exists and none is required. Implemented on `feat/ca-git-workspace`, reviewed at PR #31.

**Why this is a separate record.** D-028 enumerates what the Coding Agent may
do, and read-only git inspection is the only git it names. Creating a branch
and a commit is repository write state. That is new authority, so it is stated
here rather than read into D-028's existing grant, and Friedl approved it on
its own terms rather than by extension.

**Purpose.** Let a coding job hand its result back as a branch and a commit
SHA. Before this, a job returned a dirty worktree and AL/X had to reconstruct
which change belonged to which job from a diff — which failed on 2026-09-11
when a worktree carrying 109k of unrelated uncommitted work truncated the
evidence four sessions in a row.

**One outcome, one path.** The production outcome is: establish and report the
git branch and commit state of one assigned coding worktree for one coding job.
The authoritative path is `alx.providers.coding_git`, called only from
`CodingAgent`. `coding_process.py` keeps its existing read-only git allowlist
for diff and status evidence and gains nothing; it cannot create a branch or a
commit, and `coding_git` cannot run a test. There is no second route, no shell,
and no git authority for the coding session itself.

### What AL/X decides

Whether a job's result should become a branch and a commit at all; what the
branch is called; what the commit says. These arrive as the structured
`repair_branch` and `commit_message` arguments. Omitted, the capability behaves
exactly as it did: it edits the worktree and returns a diff.

### What the capability may do

As approved by Friedl on 2026-09-12:

- inspect HEAD, status and diff inside its assigned isolated worktree;
- create or switch to the repair branch selected for that coding job;
- stage only job-owned paths;
- create one non-amending commit, after the job has passed its required
  verification;
- report branch, commit SHA, changed files and worktree state.

### What it must not do

Push; fetch; pull; merge; rebase; repository reset; checkout of unrelated
paths; remote modification; stash operations of any kind; branch deletion;
history rewriting; operation outside the assigned worktree; or staging a
pre-existing dirty file the job did not itself change.

These are refused by enumeration rather than by a denylist. `_WRITE_SHAPES`
lists the exact argv forms that may run; nothing else can be constructed, so a
forbidden operation is impossible rather than merely discouraged. A test
asserts the size and subcommand set of that enumeration, so widening the
authority cannot happen without a visible change to this boundary.

The count is deliberately not repeated here. Stating it in two places let them
drift: this record said eleven while the code had thirteen, which is a
governance record understating granted authority — found in the PR #31
re-review. The test is the authority on the number, and it fails on any
change.

### The index-rollback exception

Friedl approved on 2026-09-12, in the same session recorded in the status
above, the retention of one narrowly scoped reset:

```
git reset --quiet -- <paths>
```

solely as an index rollback mechanism when staging validation fails. Its
approved scope:

- it may operate only on explicitly named job paths;
- it may not use `--hard`, `--soft` or `--mixed`, and may not target a commit
  or a ref;
- it may not discard worktree content;
- it may not be exposed to the Coding Agent as general reset authority.

The enumerated shape is a path-scoped reset with no ref argument, so all four
conditions hold by construction rather than by convention: a `--hard` form or a
commit argument is not a shape that can be built. This is not an entry in
`governance/EXCEPTIONS.md`, which remains empty: it is a bound on an approved
authority, not a permission to breach a law.

### Deterministic sequence under Law 2

`run_coding_task` may prepare the repair branch before the session and create
the commit after verification, without returning to AL/X between those steps.
This extends the deterministic-execution reasoning of D-020
(`capture_supplier_invoice`) and D-021 (`process_dhl_import`) to this
capability, and is named here because `docs/LAW_ENFORCEMENT.md` requires a
deterministic sequence longer than a single external call to be named in an
approved decision.

The capability was already a sequence before this change — plan, session,
local review, verification — and the outcome is unchanged: one bounded coding
job, with evidence returned. What the two new steps add is the *form* that
evidence takes, not a second outcome. Every step in the sequence has one
objectively correct result; none decides business meaning. AL/X still decides
whether to delegate at all, what the branch is called, what the commit says,
and what the returned evidence means. Both new steps are optional and are
performed only because she asked for them: omitting `repair_branch` and
`commit_message` leaves the capability exactly as it was.

Raised by the PR #31 review as a possible Law 2 violation (one tool hiding a
workflow). It is recorded rather than dismissed because the rule it cites is
the right rule; what it lacked was this repository's precedent that a named
deterministic sequence is permitted.

### Repository-supplied code

No hook and no attribute filter contributes to a coding job's commit. Two
mechanisms let a repository execute its own code inside an ordinary git
command, both demonstrated on 2026-09-12, and both run with AL/X's privileges
rather than the coding session's sandboxed ones:

- a `pre-commit` hook runs after the index is authorised and can stage
  anything. Suppressed by pointing `core.hooksPath` at a directory that does
  not exist, which `--no-verify` does not achieve;
- a `.gitattributes` clean filter runs during `git add` and rewrites the bytes
  entering the index. It cannot be suppressed — filter names are arbitrary and
  an in-tree `.gitattributes` overrides no configuration — so a path carrying
  one is refused instead, detected with `git check-attr`, which reports the
  filter without running it;
- `commit.gpgsign` with `gpg.program` launches an arbitrary binary during the
  commit. The argv allowlist does not prevent this: it bounds which git
  subcommand runs, not what that subcommand's configuration makes it launch.
  Signing is not part of this authority and a coding job holds no key, so it
  is disabled. Reproduced in the PR #31 review round on 2026-09-12.

A repository legitimately depending on a clean filter, Git LFS being the
common case, therefore cannot be committed to by a coding job. That is the
correct default for an authority this narrow. Supporting it would mean running
arbitrary repository code, which is a change to this decision rather than a
default to loosen.

**Stated plainly:** refusing a filtered path prevents tampered content
entering a commit. It does not prevent the filter from *executing*: `git
status` and `git diff` run a clean filter to decide whether a path is
modified, so any inspection of a filtered worktree runs it — including the
read-only inspection that predates this decision. That is git's behaviour, not
this capability's, and it is recorded here rather than left for a later
reviewer to rediscover.

### The residual concurrency window

A coding job runs in a worktree it does not own, so another writer may stage
something between the index readback and the commit. The PR #31 re-review
raised this and it was reproduced by staging inside that window.

The consequence is bounded but not eliminated. The committed tree is read back
and compared against the authorised set, so such a commit is always detected
and the job fails with `commit_contains_unauthorised_paths` naming the SHA. It
is detected *after* the commit exists, and the commit is left in place: undoing
it means moving a ref, which is history rewriting this decision withholds.
What returns to AL/X is therefore the truth — a commit exists, it contains
something the job did not authorise, and here is its SHA — and deciding what to
do about it is hers.

Eliminating the window entirely would require building the tree through an
isolated temporary index and updating the ref by compare-and-swap. That is a
larger mechanism than this authority currently justifies, and it is recorded
here as a known bound rather than left for a later reviewer to rediscover.

### What V1 refuses rather than handles

Friedl directed on 2026-09-13 that the PR #31 findings be closed by narrowing
behaviour rather than by increasing git sophistication, with fail-closed
simplicity as the design priority. These states are therefore refused, and the
job returns to AL/X rather than committing something this authority cannot
verify:

- **a staged rename anywhere in the index**, inherited or not. A rename is two
  paths moving together and every listing authorisation reads reports only the
  destination, on the index and on the committed tree alike. A job editing an
  inherited rename destination was authorised on the destination alone and its
  commit deleted the source — a file it never touched, invisible to the
  post-commit verification. V1 does not authorise source/destination pairs;
- **a symlink the job added or changed**, directly or inside a new directory.
  A link's meaning depends on where it points and on what a checkout does with
  it, which is not a fact this code can settle. The previous version dropped
  one silently and reported the commit complete;
- **an ignored path**. Committing around it would be a subset presented as
  the whole; forcing it would commit what the repository asked to exclude.
  Which the job wants is a judgement, so it returns to AL/X;
- **a directory, or anything that is not one concrete regular file** — except
  an explicit job-owned deletion, which is the second input kind below.

Nothing is unstaged or altered by any of these refusals: the index and
worktree are left exactly as found.

### Concrete files only

Friedl narrowed the capability on 2026-09-13: every path supplied to the
commit capability must resolve to one concrete regular file that exists inside
the assigned worktree, is explicitly present in the job-owned changed-file set,
is not a symlink, is not ignored, and is not part of an inherited staged rename
or other pre-existing index mutation. **Directories are not valid commit
inputs.**

This is an implementation simplification, not a lost capability. The first
version accepted a directory because porcelain status reports a wholly
untracked one as a single `dir/` entry, and supporting that required walking
it — which then required deciding about symlinks, ignored files, nested
directories, and a file bound counted on the wrong side of the walk. Four of
the five defects in the PR #31 round of 2026-09-13 came from that one
convenience.

The job already knows which files it wrote. Reading status with `-uall` makes
git name every untracked file individually, so the concrete paths reach the
changed-file set without this module discovering anything. Responsibility is
separated accordingly: the coding job determines which concrete files it owns,
and this capability verifies and commits exactly those. No path is discovered
here that the caller did not supply.

### Amendment — explicit job-owned deletions

- **Date:** 2026-09-14
- **Status: APPROVED by Friedl, 2026-09-14 during the AL/X development
  session.** A Coding Agent that can create and modify files but cannot commit
  a legitimate deletion is too constrained for repair work, and Law 0 requires
  superseded paths to be deleted — so a Law 0 cleanup was exactly the job the
  first version could not commit.

D-029 therefore accepts **exactly two input kinds and nothing else**:

| Kind | Requirement |
| --- | --- |
| regular file | must exist as one concrete regular file and be job-owned |
| deleted file | must have existed as a regular tracked file at the job baseline and be explicitly job-owned as deleted |

A deletion is authorised only when the job explicitly names it *and* git
currently reports that exact tracked path as deleted. The proof is git's own
account, never the job's claim.

**Deliberately excluded.** No directory deletion inputs; no rename or copy
inference; no discovery of missing paths. A path absent from disk that the job
did not name is not a deletion here. An inherited or pre-existing deletion —
one already gone before the job started — can never become job-owned merely
because the file is still absent; that set is read at the baseline and
subtracted. Foreign staged state remains untouched and refused exactly as
before.

**Verification.** The committed tree is read back as it already was, and an
authorised deletion must additionally be proven *absent* from it: a commit that
merely named the path would otherwise pass, which is what a rename or a re-add
would look like. The complete committed change set must contain nothing outside
the authorised regular-file plus deleted-file set.

The concrete-file invariant for additions and modifications is unchanged, and
so is every other bound in this decision.

### Ownership of staged state

This capability never alters staging it did not create. The pre-flight check
refuses an index that already holds an unauthorised path rather than tidying
it, and the approved path-scoped rollback reverts only the paths this
operation itself staged. The rollback previously also reverted paths a
concurrent writer had staged — doing the very thing the pre-flight check
exists to refuse — and that is corrected: a path outside the authorised set is
left exactly as found, still staged.

### Verification precedes the commit

A commit is created only after the job has passed its required verification.
Both halves are required: verification must have *run* and must have passed. A
job where no candidate command survived the allowlist has not passed
verification — it skipped it — and is reported with
`unverified_not_committed` rather than committed. The job still succeeds and
its work remains in the worktree as a diff; what it does not get is a commit
asserting it was checked.

This was found during the authority-boundary review of PR #31 and fixed there.
The original condition failed a job only on `tests_run and tests_passed is
False`, so an unverified job reached "succeeded" and was committed. An
unverified commit is indistinguishable downstream from a verified one, which
is what made the gap consequential rather than cosmetic.

### Fail closed

Staging is by named path only. After staging, the index is read back and
compared against the authorised set; one unauthorised entry refuses the commit
entirely rather than narrowing or widening it. An index already holding
somebody else's staged work refuses before anything is touched, because
un-staging it would be a change to their working state made without being
asked. A failed job is never committed.

### Not authorised by this decision

Push authority; pull-request creation; GitHub interaction of any kind; merge;
tags; history rewriting; branch deletion; stash use; or any change to D-026's
merge authority, which remains with the single Core reasoning path.

### Review condition

Revisit if a coding job commits a file it did not change; if it reaches a
repository other than its assigned worktree; if the enumerated shapes grow to
include a network or history-rewriting operation; or before push or
pull-request authority is considered.

### Amendment — deterministic branch-name collision handling

- **Date:** 2026-09-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-15.**

`create_repair_branch` previously refused to create a branch when Core's
chosen name already existed, and returned that refusal to Core as an
ambiguity under Law 3 — the codebase's own prior reasoning was that a
colliding name has no single correct resolution, so only Core may choose one.
In practice this routed a purely mechanical collision back through a full
Core reasoning turn on every occurrence, and repeated collisions in the
2026-09-14 control test wasted jobs and provider budget for a case that has
one objectively correct outcome once a naming scheme is fixed.

Once Core has authorised a repair branch base name, the bounded Coding Agent
Git workflow may, if that exact branch name already exists, deterministically
select the first available numeric-suffixed name by trying `-2`, `-3`, `-4`,
and so on in order, and creating the first one that does not already exist:

```
fix/example → fix/example-2 → fix/example-3
```

This is a Law 2 mechanical step, not a Law 3 judgment: the scheme is fixed in
advance, produces one deterministic result for any given base name and set of
existing branches, and involves no interpretation of what the name should
mean. It extends the "Deterministic sequence under Law 2" reasoning recorded
above to this one additional step in the same sequence.

This amendment authorises creating and switching to a not-yet-existing,
suffix-selected branch only. It does not authorise modifying, deleting,
resetting, reusing, or renaming any existing branch, and it does not widen
`_WRITE_SHAPES` beyond branch creation already permitted under "What the
capability may do" above. All constraints under "What it must not do" and
"Not authorised by this decision" remain unchanged and unaffected — in
particular, no push, fetch, pull, merge, rebase, reset beyond the existing
index-rollback exception, branch deletion, or history rewriting is granted by
this amendment. A bounded retry limit applies so the search cannot run
unbounded; the exact limit is a property of the implementation, not of this
decision, and remains subject to the existing test-enumerated authority
boundary described above.

This amendment supersedes only the prior refuse-on-collision behaviour for
repair branch creation. All other D-029 constraints remain unchanged.

---

## D-030 — Deterministic canonical-main synchronization

- **Date:** 2026-09-16
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-16.** Approval source: the approved
  design and implementation conversation in this AL/X development thread,
  2026-09-16.

**Purpose.** Allow AL/X, through one bounded repository-runtime capability, to
inspect the configured canonical checkout and, when deterministic preconditions
hold, fast-forward local `main` to fetched canonical remote `main`. This is
repository lifecycle plumbing, not Coding Agent work and not merge authority.

**One outcome, one path.** The sole production path is `Core → repository
registry → Safety Gate → CapabilityBroker → inspect_repository_state |
synchronize_local_main → dedicated fixed-command repository-runtime provider`.
`merge_pull_request`, `run_coding_task`, Coding Agent Git facilities, sandbox
execution, and generic command execution are not alternate routes to this
outcome.

**Authority.** `repository.inspect` authorizes read-only inspection and
`repository.synchronize` authorizes the exact fixed synchronization transition
only. `repository.merge` remains separate. `coding.execute` grants neither new
permission. Core supplies no repository path, remote, branch, ref, refspec,
flags, working directory, command, or argv.

**Fixed transition.** After deterministic validation of the configured root,
identity, origin, attached `HEAD`, branch `main`, clean worktree and ancestry,
the provider may run only `git fetch origin
refs/heads/main:refs/remotes/origin/main` followed, when required, by `git
merge --ff-only refs/remotes/origin/main`. It verifies the fetched tracking ref
is a commit before merging and returns structured before/after state.

**Not authorised.** Pull, reset, rebase, force, push, prune, deletion, stash
operations, remote mutation, or arbitrary fetches, remotes, branches, refs,
refspecs, flags, commands, shells, or working directories. Synchronization
failure returns structured evidence only and does not authorize Coding Agent
fallback. Revisit before authorizing any lifecycle transition beyond this exact
configured canonical-main fast-forward.

### Amendment to D-028 — bounded failed Coding Agent redispatch

For each durable goal, `run_coding_task` has a fixed failed-execution allowance
keyed only by `(goal_id, capability_id=run_coding_task)`. At most two
implementation-reaching failed executions are permitted. Before pending
checkpoint creation or Coding Agent invocation, Core counts durable qualifying
failures. At count `>= 2`, it creates no checkpoint, broker dispatch, or
executor invocation; it records non-invoked `coding_retry_exhausted` and returns
that refusal plus prior failure evidence to Core.

Pre-effect validation and authority rejections do not count.
Implementation-reaching broker/provider failures do count. Successful attempts
do not consume the allowance and restart does not reset it. This is not a
monetary spend ledger and does not reuse D-024 cognition budgeting. All other
D-028 constraints remain unchanged.

Multiple independent Coding Agent jobs under one durable goal intentionally
share this conservative allowance because current contracts have no stable
per-job objective identity. A future finer-grained identity must be generated
and governed by Core, never supplied by the model.

## D-031 — AL/X-owned Coding Agent worktree isolation

- **Date:** 2026-09-16
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-16.** Drafted following an
  architecture trace of the Coding Agent's sandbox, worktree, and branch
  handling, requested before any further coding-agent implementation work,
  and approved with the worktree-root and atomic branch/worktree-creation
  clarifications incorporated below. Implementation has not yet begun.

**Why this is a separate record.** D-028 grants execution inside "an assigned
worktree" and D-029 grants branch and commit authority inside "its assigned
isolated worktree." Both name the worktree as a precondition and neither
grants, nor examines, the authority to create one. Today nothing does: the
worktree is a caller-supplied filesystem path, and `run_coding_task`'s own
schema names `"."` — the live AL/X checkout — as a valid value. Creating and
destroying a `git worktree` against the canonical repository is authority
distinct from anything D-028 or D-029 enumerate, so it is stated here rather
than read into either.

**Purpose.** Guarantee that a coding job always executes inside an isolated,
AL/X-created git worktree, never inside the live AL/X checkout and never
inside a directory an arbitrary caller named. This closes the gap the existing
sandbox cannot close on its own: the sandbox correctly restricts writes to
whatever path it is given, but nothing today guarantees that path is isolated.

**One outcome, one path.** The production outcome is: assign one isolated git
worktree and branch to one coding job, atomically, before execution, and
remove or retain the worktree afterward according to the job's outcome. The
authoritative path is a new `alx.providers.coding_worktree` module, called
from the same deterministic sequence in `CodingAgent._run()` that previously
called D-029's standalone `create_repair_branch` step. For Coding Agent jobs,
that standalone step is superseded by this module's `git worktree add -b`
call — see "Git operations newly authorised" below — so there is exactly one
mechanism that creates a job's branch and exactly one that creates its
worktree, and they are the same git invocation. There is no second path: the
existing free-text `worktree` argument on `run_coding_task` is removed, not
retained alongside the new one, and `create_repair_branch`'s bare `switch -c`
form does not run alongside `worktree add -b` for these jobs. A caller cannot
supply a filesystem path for the Coding Agent to execute in, under any
argument name.

### Who may create a Coding Agent worktree

Only this capability's own deterministic pre-step, invoked exclusively from
`CodingAgent._run()` under the existing `coding.execute` permission. Core does
not call worktree creation directly, does not name a filesystem path, and
cannot request execution against a path of its choosing. This mirrors D-029's
repair-branch creation: Core decides *whether* a coding job runs and what it
is for; the mechanical step of where it runs is not a decision with more than
one correct answer once a job is authorised, so it belongs in code under Law
2, not in a Core-supplied argument.

### Canonical repository

A worktree may be created only as a linked worktree of the single AL/X
repository this runtime is running from (the repository whose root contains
`AGENTS.md`, `LAWS_OF_ALX.md`, and `governance/DECISIONS.md`). No other
repository, remote, or clone is a valid source. This is the same repository
D-028 and D-029 already assume is being worked on; this decision does not
widen that to any repository a caller might name.

### Core supplies no filesystem path

`run_coding_task`'s `worktree` argument is removed. Core supplies the task,
the relevant context, and the acceptance criteria, exactly as D-028 already
describes; it never supplies, and after this decision cannot supply, a
directory for execution. The capability assigns the path itself and returns
it to Core only as part of the structured evidence already returned today
(branch, commit SHA, changed files, worktree state) — as a report of where the
work happened, not as an input Core chose.

### The live AL/X checkout is never the execution cwd

The assigned worktree's git-common-dir must resolve to this repository, and
the assigned worktree's own path must never equal this repository's working
directory. A linked worktree created by `git worktree add` cannot equal the
main checkout by construction, so this is enforced by using only that
mechanism to create the directory — never a copy, never a bare path handed in
by a caller, and never the main checkout used directly. `CodingWorkspace`
gains one additional assertion as defense in depth: the resolved root's
`.git` must be a file (a linked worktree's pointer), not a directory (the main
checkout), and initialisation refuses otherwise.

### Deterministic naming

Both the worktree's filesystem location and its branch name are generated by
this capability from `CodingRequest.job_id`, using one fixed, deterministic
scheme with no interpretation of task content:

- worktree path: `<job_id>` under one single, configured, AL/X-controlled
  worktree root. The root's exact location is configuration, not fixed by
  this decision, but its **resolved filesystem path must lie outside the
  canonical repository and must not be a descendant of it** — not inside the
  working tree, not inside `.git`, and not inside any path that resolves
  (following symlinks) into either. Startup and every worktree allocation
  must resolve the configured root and fail closed — refusing to start or to
  allocate — if that resolution lands inside the canonical repository. This
  is a mechanical, verifiable check performed before any `git worktree add`
  is issued, not a convention;
- branch name: the same repair-branch base name and collision-suffix scheme
  D-029's amendment already authorises (`fix/example`, `fix/example-2`, ...),
  unchanged by this decision.

Requiring the configured root to resolve outside the repository, rather than
merely recommending it, keeps worktree state fully separable from the
repository's own metadata: it can be inspected, backed up, or migrated
independently, and an operation on the repository (a clone, a `git gc`, a
migration, or an accidental relative-path misconfiguration) cannot silently
place job state inside the very tree this decision exists to isolate jobs
from.

This is a Law 2 mechanical step for the same reason D-029's branch-suffix
scheme is: the scheme is fixed in advance and produces one deterministic
result for a given job identifier and existing worktree/branch set.

### One logical job, one worktree

The worktree and branch assigned at the start of `CodingAgent._run()` are
threaded unchanged through PLAN, EXECUTION, REVIEW, CORRECTION, and TEST. No
step in the sequence may create, switch, or reassign a different worktree for
the same job. This is not new behaviour: `CodingAgent._run()` already threads
one `request.worktree` value through planning, session execution, the local
review/correction loop, verification, and commit. This decision only removes
the possibility that value was ever a caller-supplied, non-isolated path.

### Retry and correction reuse

A correction cycle within the same job's local review loop reuses the same
worktree and branch already assigned; it does not request or receive a new
one. A genuinely new job — a new call to `run_coding_task`, even one
addressing the same underlying task after a prior job concluded — is assigned
a new worktree under a new `job_id`. This decision introduces no second
identifier; see the job-identity clarification below for where `job_id`
comes from.

### Collision handling

D-029's branch naming, collision classification, suffix policy, and retry
bound (`MAX_REPAIR_BRANCH_ATTEMPTS`) remain entirely authoritative and are not
redefined here. What changes is only the mechanical form the retry is
applied to: because branch and worktree are now created together by one
`git worktree add -b <branch> <path> <base>` call rather than by a separate
`switch -c`, a collision on either the branch name or the generated worktree
path is classified and retried by that same D-029 scheme against `job_id`,
trying `<job_id>-2`, `<job_id>-3`, and so on until an attempt succeeds or the
existing bound is reached. Any failure other than the exact collision
diagnostic D-029 already recognises fails closed and is returned to Core as a
declared failure code, exactly as D-029 already fails closed on any other git
diagnostic.

### Concurrency

Two jobs may never be assigned the same worktree. Because the path is
generated from the job identifier rather than supplied by a caller, and job
identifiers are not reused for concurrently running jobs, this holds by
construction rather than by a lock — the same reasoning D-029 already applies
to why two jobs cannot collide on a branch name it generates. This decision
does not introduce a locking or coordination mechanism, and does not claim to
solve concurrent access to a worktree from outside this capability (for
example, a human editing the same path by hand); that risk is unchanged from
today and out of scope here, as D-029's "residual concurrency window" already
records for git writes.

### Sandbox boundary

`coding_containment.py`'s generated profile continues to set `read_write` to
exactly the assigned worktree, unchanged. This decision does not modify the
sandbox mechanism. It changes only what value that boundary is ever given:
after this decision, the value is always an AL/X-created linked worktree,
never a caller-supplied path and never the live checkout. No deficiency in
`coding_containment.py`, `coding_process.py`, or D-029's `_WRITE_SHAPES`
allowlist was found during the trace that motivated this decision, and none
of the three is changed by it.

### Retention on success

A successful Coding Agent worktree may be removed only after the job has
reached a successful terminal state **and** Core explicitly authorises
workspace release, having determined that no review, publication, recovery,
or other authorised continuation of that job remains pending. "Commit
succeeded" or "TEST finished" is not by itself sufficient and does not remove
the worktree.

The release authorisation must be durable and auditable: it is a recorded
decision, not an inferred or implicit consequence of a job's status. Absence
of an explicit release authorisation means the worktree is retained. This is
a terminal lifecycle action performed once, on Core's explicit say-so — it is
not a new orchestration state machine, and it does not require the worktree
lifecycle to gain intermediate states beyond "assigned," "retained," and
"released."

The branch and its commit are never removed by this capability regardless of
when the worktree is released — they remain in the repository's ordinary ref
namespace exactly as D-029 already leaves them. Releasing the worktree does
not touch the branch, the commit, or any ref.

### Retention on failure, cancellation, or crash

A job that does not reach a successful terminal state — including a declared
failure, a cancellation, or a crash that prevents the normal completion path
from running — leaves its worktree in place, unmodified, as recoverable stale
state. D-031 grants no automatic pruning or deletion authority; any later
stale-worktree cleanup mechanism requires separate explicit authority. This
follows D-029's existing principle of returning the truth rather than hiding
it: a failed or interrupted job's partial state is evidence, not litter, and
remains available for Core, Friedl, or a later recovery step to examine.

### Recovery of stale worktrees after restart

On the runtime's startup, any worktree matching this decision's naming scheme
that is not associated with a currently active job is left exactly as found
and reported as recoverable stale state, consistent with "Retention on
failure, cancellation, or crash" above. D-031 grants no automatic pruning or
deletion authority for this state, under any policy or age bound; any later
stale-worktree cleanup mechanism requires separate explicit authority.
Deciding what to do with accumulated stale worktrees — inspecting them,
resuming a job against one, or deleting one — is a separate, later decision
if and when it is needed.

### Git operations newly authorised

Exactly two, both scoped to this repository's own git-common directory and to
paths this capability itself generated:

- `git worktree add -b <branch> <generated-path> <base>` — this is now **the
  single branch-creation mechanism for Coding Agent jobs**. D-029's separate
  `git switch -c <branch>` step (`create_repair_branch`, run inside a
  caller-supplied directory) must not also run for these jobs: branch and
  worktree are allocated together, in one atomic git operation, not as two
  sequential steps that could diverge or leave one created without the
  other. D-029's branch **naming** scheme, collision **classification**,
  suffix **policy**, and retry **bound** remain entirely authoritative and
  unchanged — this decision changes only the mechanical creation path
  (`worktree add -b` instead of a bare directory plus `switch -c`), not what
  name is chosen, when a collision is declared, or how it is resolved. For
  any Coding Agent job, `create_repair_branch`'s standalone `switch -c` form
  is superseded and is not a second way to create that job's branch;
- `git worktree remove <generated-path>` — only against a worktree this
  capability itself created, only for a job that reached a successful
  terminal state, and only once Core has recorded an explicit, durable,
  auditable release authorisation for that job's worktree, per "Retention on
  success" above. It is never invoked automatically for a failed, cancelled,
  or crashed job, never invoked merely because TEST or commit completed, and
  never invoked in the absence of that recorded authorisation.

`git worktree prune` is not authorised by this decision. Automatic deletion
of a failed, cancelled, or crashed job's worktree is not authorised by this
decision, at any time. If accumulated stale worktrees need pruning, that is a
future, separately authorised decision, not an implicit extension of
`remove`.

### Not authorised by this decision

Everything D-028 and D-029 already withhold remains withheld and is not
reopened here: push, fetch, pull, merge, rebase, reset beyond D-029's existing
path-scoped index-rollback exception, branch deletion, history rewriting,
stash operations, remote modification, tag creation, GitHub interaction of any
kind, and any change to D-026's merge authority. This decision grants no
broader git authority than the two `git worktree` forms named above, and does
not widen `_WRITE_SHAPES`. It does not authorise a Core-supplied filesystem
path under any argument name, present or future, and does not introduce a
second coding-orchestration state machine: worktree assignment and teardown
are two additional deterministic steps in the existing single sequence, not a
parallel one.

### Audit evidence

The structured evidence `run_coding_task` already returns to Core gains four
facts, recorded for every job regardless of outcome:

- the assigned worktree path and branch name, at creation;
- whether an existing worktree was reused for a correction cycle within the
  same job (always, for corrections; never across jobs);
- for a job retained as stale state (failure, cancellation, or crash), that
  it is retained and why, so it is reported as recoverable rather than
  silently persisting unexplained;
- for a job whose worktree is released under "Retention on success", the
  durable, auditable release authorisation itself — who or what authorised
  release (Core, via its ordinary reasoning path) and on what basis (no
  review, publication, recovery, or continuation remained pending) — recorded
  before removal, not merely the fact that removal occurred afterward.

This is a report of what already happened in the deterministic sequence, not
a new judgement the capability makes; it extends the existing evidence
contract rather than adding a new one.

### Minimal lifecycle state

No new orchestration state machine is introduced. The only new state is a
record of which worktrees exist and which job identifier created each one —
the minimum needed to make retention, collision handling, and stale-worktree
reporting possible. This can be the filesystem itself (the set of directories
under the fixed location, named by job identifier) plus the structured
evidence already returned per job; it does not require a new persistent store,
database, or service. `CodingAgent._run()`'s existing phase sequence
(PLAN → EXECUTION → REVIEW → CORRECTION → TEST) is unchanged; worktree
assignment is a step before PLAN and teardown is a step after TEST, in the
same function, not a new phase visible to Core.

### Review condition

Revisit if a coding job's assigned worktree is ever found to resolve to the
live AL/X checkout; if two concurrently running jobs are ever found sharing
one worktree; if stale-worktree accumulation requires pruning authority
beyond `remove`; if worktree creation is ever invoked from anywhere other than
`CodingAgent._run()`; or before any push, merge, or pull-request authority
beyond D-028/D-029 is considered.

### Decisions incorporated

Friedl has settled every point this proposal previously left open, and this
text reflects the settled version:

1. Worktree root is one single, configured, AL/X-controlled location whose
   resolved filesystem path is required to lie outside the canonical
   repository and not be a descendant of it; startup and allocation fail
   closed if resolution ever lands inside the repository — see "Deterministic
   naming" above.
2. Worktree identity is sourced from the existing durable `CodingRequest.job_id`
   — no new identifier is introduced.
3. Collision classification, naming, suffix policy, and retry bound remain
   D-029's, unchanged; only the mechanical creation form changes — see
   "Collision handling" above.
4. Failed/cancelled/crashed worktrees remain as recoverable stale state.
   D-031 grants no automatic pruning or deletion authority; any later
   stale-worktree cleanup mechanism requires separate explicit authority.
5. A successful worktree may be removed only after the job has reached a
   successful terminal state and Core explicitly authorises workspace release,
   having determined that no review, publication, recovery, or other
   authorised continuation remains pending. The release authorisation must be
   durable and auditable. Absence of explicit release means the worktree is
   retained. This is a terminal lifecycle action, not a new orchestration
   state machine.
6. For Coding Agent jobs, `git worktree add -b <branch> <path> <base>` is the
   single branch-creation mechanism; D-029's standalone `switch -c` step
   (`create_repair_branch`) does not also run for these jobs. Branch and
   worktree are allocated atomically — see "Git operations newly authorised"
   above.

### Clarification — job identity and release authorisation

- **Date:** 2026-09-16
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-16**, recorded before implementation
  began.

Two mechanisms this decision depends on were left unspecified above. Both are
settled here; neither widens the authority D-031 grants.

**Job identity.** `CodingRequest` carries no job identifier today — the
identifier that exists is on `CodingTelemetry`, which is transient diagnostic
state and not suitable as workspace identity. The Coding Agent job identity is
therefore the **broker-generated durable capability call ID**, injected
executor-side into a new non-model-supplied `CodingRequest.job_id`. Core and
the reasoning model never generate, choose, supply or see this value: it is not
a schema field, so a model cannot set it, and the executor populates it from
the same call-ID source that already labels the capability result. That one
injected value is authoritative for the whole logical job, across PLAN,
EXECUTION, REVIEW, CORRECTION and TEST. No second workspace or job identifier
is introduced.

**Release authorisation.** The explicit, durable, auditable Core authorisation
required by "Retention on success" above is represented by a separate narrow
Core capability, `release_coding_workspace(job_id)`. The durable invocation of
that capability — recorded as an ordinary capability call and result, like
every other — *is* the release authorisation; no separate release ledger,
lifecycle state machine, or goal-record architecture is introduced for it. The
capability accepts `job_id` only and never a filesystem path.

Before removing anything, deterministic execution must verify all of: the
referenced job reached a successful terminal state; the worktree was created
by the D-031 allocator for that exact `job_id`; it lies beneath the configured
AL/X-controlled coding-worktree root; that root resolves outside the canonical
repository and is not a descendant of it, including through symlinks; the
worktree is not the canonical or live checkout; it is not owned by another
job; and no contradictory retained state makes release invalid. Any failed
verification fails closed and removes nothing. Absence of the release
invocation — including after failure, cancellation, or crash — leaves the
worktree intact as recoverable stale state.

No open design questions remain in this proposal.

## D-032 — AL/X holds ordinary repository authority

- **Date:** 2026-09-18
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-18.** Approval source: Friedl's
  instruction to widen AL/X's repository authority, the design approved in that
  exchange, and the three follow-up confirmations recorded below.

**Decision.** AL/X manages her repositories the way an engineer does. One
capability, `repository_operation`, carries one of the enumerated
operations — inspection, synchronisation, branch lifecycle, commit work,
publication and worktrees — and the GitHub boundary covers the pull-request
work that goes with them. The single restriction is that she may not
irrecoverably destroy her own canonical existence.

**Why this replaces the narrow model.** Repository authority was granted one
capability at a time: publish a branch, open a pull request, fast-forward main.
Each was correct in itself and each was narrow, so an ordinary engineering
question — is this commit merged, what is on that branch, can this be deleted —
needed a design, a review and a merge before she could answer it. The narrowness
was not protecting anything. It was a backlog, and it was answered in practice
by asking Friedl to run git, which put him back in the loop the architecture
exists to take him out of.

### What AL/X decides

Which operation is appropriate, and whether to perform it. Whether work is
ready to publish, whether a branch is still needed, whether a review's findings
require changes, and whether a revision may merge. Nothing here decides any of
that for her.

### The one invariant

AL/X may not irrecoverably destroy her own canonical continued existence. It is
enforced deterministically in `contracts/repository_authority.py`, before any
command is built, and never by prompt instruction.

It protects exactly three things, each because losing it cannot be undone from
inside AL/X: the canonical checkout she runs from; the canonical branch on the
canonical repository, against deletion, force-push, reset and rebase; and that
branch on the remote. Spelling does not evade it — `main`, `refs/heads/main`
and `origin/main` are one branch — and path containment is resolved rather than
compared as text.

It is deliberately narrow. Deleting a feature branch, force-pushing one,
resetting it hard, removing files, replacing a subsystem or rewriting her own
implementation are all ordinary work and none is refused. Losing work is a
mistake and is recoverable through the mechanisms git provides; losing the
canonical system is not a mistake anybody recovers from. A rule broad enough to
prevent every mistake would be the permission system this decision removes.

### What this supersedes

**D-030 is superseded.** `inspect_repository_state` and `synchronize_local_main`
existed solely because AL/X lacked general repository authority. They are two
operations among the enumerated set now, and keeping them beside the general
service
would be a second authority path to the same outcome.

**The mandatory merge-approval requirement in D-026 is superseded.** D-026's
substance stands: reading a review and judging whether a finding matters is
interpretation, and interpretation belongs to AL/X. What no longer holds is
Friedl's approval as a universal precondition for merging. Requiring it would
contradict the authority recorded here, and the protection it was providing is
now the deterministic invariant above rather than a person answering prompts.
External review remains evidence AL/X weighs; where Friedl asks for an approval
boundary on a particular task, that instruction governs that task.

**`publish_repair_branch` and `open_pull_request` are retired.** Their behaviour
is `push` and the GitHub pull-request boundary. They were merged four hours
before this decision; leaving them beside the general service would be exactly
the duplicate authority path this record exists to prevent.

### What is retired, and what is not

This decision retires duplicate narrow repository *plumbing* — publication and
canonical-sync operations that existed only because no general authority did. It
does not replace a GitHub pull-request merge with a local `git merge`.

**`merge_pull_request` is retained** as the structured GitHub-side pull-request
merge operation, because it operates on pull-request state and enforces
exact-head and repository-protection semantics that `repository_operation: local_merge`
cannot express.

The two are different operations that happen to share a word.
`repository_operation: local_merge` runs `git merge` in the working repository: it
joins one local history to another and knows nothing about pull requests.
`merge_pull_request` calls GitHub's merge endpoint with the head AL/X
authorised, and GitHub compares that revision against the live head and refuses
if they differ. Four guarantees follow from that and from nothing else:

- the merge is bound to the exact reviewed head, so work pushed after the
  review cannot travel under it;
- branch protection applies, which on this repository requires `law-gates`;
- required status checks are enforced;
- the pull request transitions to merged, leaving the audit trail a local merge
  would not produce.

A local merge followed by a push satisfies none of them. Routing merges through
`repository_operation: local_merge` would therefore remove the head-matching protection this
system has relied on since D-026, which is the opposite of what this decision
intends.

### What this does not change

**D-028 and D-031 stand unchanged.** The Coding Agent's containment is
untouched: its git authority remains the thirteen enumerated write shapes, it
still cannot reach a remote, and it gained nothing here. Repository authority
belongs to AL/X because she is the one who decides what should happen to the
repository; a job carries out an instruction inside a worktree. Giving an
implementation capability the power to publish and merge its own work would
mean a reviewer looking at whatever the job decided to send.

**Law 0 is unchanged.** One outcome, one production path: the outcome is one
repository operation performed and reported, and the path is
`repository_operation` through the registry, broker and Safety Gate.

### Auditability

Every mutation records the repository, the operation, the ref and commit it
started from, the ref and commit it ended at, the remote where one was
involved, whether it succeeded, and the refusal reason when the invariant
blocked it. This is observability rather than approval: it is what lets AL/X
check that an effect was the one she intended.

No open design questions remain in this decision.

---

## D-033 — One visible checkout for Coding Agent work

- **Date:** 2026-09-24
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-24.** Friedl directed that Git
  worktrees be removed from the normal Coding Agent workflow, approved the
  branch-only design, and instructed implementation to begin from clean
  canonical `main` on one migration feature branch.

**Decision.** A Coding Agent job works in the single configured canonical
checkout. Before any implementation begins, deterministic code requires that
checkout to be clean, attached to `main`, and at the `main` commit; it then
creates and switches to the job's feature branch. The coding session edits the
same files VS Code displays. Deterministic verification and the bounded commit
step run there. After the commit, AL/X alone decides and performs publication,
pull-request work, external-review handling, merge, and the eventual switch
back to `main` through her existing repository authority.

**One outcome, one path.** The production outcome remains one bounded
Core-delegated coding job returning verified evidence through
`run_coding_task`. The linked-worktree allocator, ownership sidecars, stale
retention, workspace-release capability, configurable worktree root, and
Coding-Agent `git worktree add/remove` commands are superseded and deleted.
They are not retained as recovery or optional paths.

**Exclusive implementation.** Only one Coding Agent implementation may own
the canonical checkout at a time. A single repository-scoped, non-blocking
file lock is held from preflight through implementation, local review,
verification, and commit. Contention fails closed with structured evidence.
This lock is only mutual exclusion; it is not a scheduler, queue, lease
service, or new orchestration state machine.

**Narrow Coding Agent Git authority.** Deterministic Coding Agent code may:

- inspect the configured canonical checkout;
- from clean attached `main`, create and switch to the requested feature
  branch, using D-029's bounded numeric suffix rule for a collision;
- stage only job-owned paths and create one non-amending commit after all
  required verification passes.

It may not switch to an existing branch, switch back to `main`, push, fetch,
pull, open or update a pull request, request an external review, merge, delete
a branch, rewrite history, deploy, or widen the task. The coding model still
cannot access Git metadata or a terminal. AL/X's authority is not transitive.

**Failure and retry.** A failed job leaves its visible feature branch and
working files in the canonical checkout as evidence. Deterministic code does
not reset, discard, hide, move, or automatically retry that state. AL/X must
judge how to preserve or resolve it before the checkout can return to clean
`main`. D-028's durable allowance of at most two implementation-reaching
failed executions per goal remains unchanged and is not reset by branch work
or process restart.

**Governance effect.** This decision supersedes D-031 in full and supersedes
only the linked-worktree assumptions in D-028 and D-029. D-029's bounded
branch naming, staging, verification-before-commit, hook/filter safeguards,
path-scoped index rollback, and prohibition on remote operations remain.
D-032 remains AL/X's repository lifecycle authority, but its statement that
D-031 stood unchanged is historical as of this later decision. Existing
worktrees are migration evidence outside the new production path; none may be
deleted without first establishing whether it contains unique work.

### Review condition

Revisit if a Coding Agent edits while `main` is checked out, if two Coding
Agent implementations overlap, if a job can choose the repository path, if
the lock grows into scheduling machinery, or before any Coding Agent remote,
pull-request, review, merge, deployment, or switch-back authority is proposed.

### Amendment — the runtime starts from committed main

- **Date:** 2026-09-24
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-24.** Approved in the PR #58
  review-fix conversation, choosing "main only" over an explicit
  launch-ref option.

A failed job can leave broken Python on the feature branch in the one
checkout AL/X imported from, so a restart could fail before her repository
authority was available to recover it. The launcher (`scripts/alx`) therefore
starts AL/X from committed local `main`, extracted with `git archive` into the
repository's git directory, never from the checkout's working files. The
extraction uses git alone and imports nothing first. It does not switch,
reset, stash or otherwise touch the branch, index or working tree, and it is
not a worktree. The laws, identity and frontend assets the runtime reads come
from that same extracted commit. The checkout is still what `.env`, storage,
repository authority and the Coding Agent use, and it is named explicitly.
The launcher itself follows the same rule: its first lines re-execute
committed `main`'s `scripts/alx` before the rest of the checkout's copy is
read, so a branch's edit to the launcher takes effect only once merged. If a
branch breaks those lines, `bash <(git show main:scripts/alx) restart` needs
nothing but committed `main`.

Consequence: restarting AL/X runs merged `main`, not whatever branch the
checkout shows. Unmerged work is not run live through the launcher. This
amendment grants no switch-back, recovery or Git authority to deterministic
code; D-033's failure and retry rules are unchanged.

### Amendment — request conflicts have their own bound

- **Date:** 2026-09-24
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-24.** Approved after the acceptance
  run in which a correctable plan was refused `coding_retry_exhausted`,
  choosing a separate bound of two over a bound of one.

D-030's allowance of two implementation-reaching failed executions per goal
counted every such failure alike. A job can implement a change and still fail
only because the request itself prevented its required verification: a check
the job was obliged to run was refused because the request's own blocked paths
cover its command. That is not a failure of the work, and it is correctable by
Core changing the plan.

Deterministic Coding Agent code now classifies such a run as a request
conflict: every required check that did not pass never ran, its command is
allowlisted, and the request's normalised blocked paths are the only reason it
was refused. A check that ran and failed, or a command the allowlist refuses
regardless of the request, remains an implementation failure. Neither the
coding model nor its session can set the classification.

Request conflicts do not count toward D-030's allowance. They have their own
fixed bound of two per goal, counted and refused in the same way and before any
checkpoint or dispatch. Refusals before implementation (the checkout busy,
dirty or off `main`) count toward neither. Nothing resets either bound, and
there is no override: a goal can reach a model through at most two genuine
implementation failures and two request conflicts. All other D-028, D-030 and
D-033 constraints remain unchanged.

### Amendment — development-goal branch continuation

- **Date:** 2026-09-24
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-24.** Approved with the narrow
  development-goal branch continuation implementation plan.

When Core sets `continue_goal_branch`, deterministic code may start a job on the currently checked-out branch instead of clean `main`, only if (a) that branch is the one this active goal's own most recent successful Coding Agent commit landed on, as recorded in the durable goal, (b) HEAD is a commit this goal's Coding Agent jobs recorded on it, and (c) the checkout is clean. The Coding Agent gains no git command; it never switches branches. AL/X positions the checkout with her D-032 authority. Refusals occur before implementation and don't count toward D-030's allowance or the request-conflict bound. The D-030 allowance stays per goal and is shared across that goal's jobs. All other D-028, D-029, D-030 and D-033 constraints are unchanged.

### Amendment — planning failures and Core recovery

- **Date:** 2026-09-25
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-25.** Approved with the planning-failure
  allowance and Core-recovery implementation for PR #64.

A Coding Agent job that exhausts its three internal planning attempts without
starting an implementation session is a planning failure, not an implementation
failure. Planning failures do not consume D-030's implementation allowance or
the request-conflict allowance. They have a separate fixed bound of two failed
planning jobs per durable goal, derived from that goal's recorded
`run_coding_task` attempts and refused before another planning-model invocation.
Rewording, restart, branch changes, and successful planning do not reset or
consume this bound.

A refusal at any Coding Agent bound is durable structured capability evidence
returned to Core; it does not terminate the Core turn or conversation. Core may
reason again and choose another safe action or explain the blocker. All existing
implementation, request-conflict, checkout-precondition, approval, and Git
authority constraints remain unchanged.

### Amendment — resume a preserved coding job

- **Date:** 2026-09-26
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-26.** Friedl explicitly approved this
  narrow amendment while directing repair of Coding Agent reliability.

AL/X may resume the same failed or cancelled coding job on its preserved feature
branch and existing diff or commits. The durable checkpoint must prove that the
branch belongs to that job and goal, that the checkout remains attached and in
a known safe state, and that repository state has not changed since the
checkpoint. A mismatch refuses the resume without touching the repository.
Only the failed stage and dependent later stages run again. Implementation is
not rerun unless AL/X judges the preserved implementation invalid. Review and
test infrastructure retries stay bounded within their own stages. A cancelled
job leaves its branch, valid uncommitted work, and checkpoint for Core to
inspect and may be resumed under the same proof. Cancellation stops the current
coding subprocess without stopping AL/X or the server. Neither cancellation
nor resumption resets, cleans, deletes, or switches away from preserved work.
This grants no generic Coding Agent branch switching, reset, clean, or Git
authority. D-033's clean-main rule continues to govern genuinely new jobs.

### Amendment — activity-bounded coding sessions and resumable interruption

- **Date:** 2026-09-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-30.** Friedl explicitly approved this
  amendment during review of PR #90 after directing the coding-session
  watchdog and its interruption behavior.

The one `run_coding_task` path observes coding-session output and checkout
changes. Ten minutes without observed activity interrupts the child; a
two-hour ceiling interrupts it regardless of activity. Both intervals are
configurable. Interruption is durable partial evidence with an exact-checkout
checkpoint, not implementation success or failure. AL/X may resume that same
job under the existing branch, goal, and checkout proof. Historical
`session_timeout` attempts with usable checkpoints have the same allowance
treatment. A repeated unchanged checkpoint or a bounded chain of interrupted
executions stops further continuation without resetting the genuine-failure
allowance. A real implementation error still consumes that allowance.

No interruption can proceed to review, verification, or commit as a completed
candidate. The existing completion, review, verification, and commit route and
authority remain unchanged. Neither the Coding Agent nor the watchdog may
switch branches, reset a checkout, approve a review, or merge.

### Amendment — failure episodes replace the goal-wide coding fuse

- **Date:** 2026-10-01
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-01.** Friedl explicitly approved
  changing the D-030/D-033 rule that limited coding retries to two failures
  per goal with no override, after a diagnosed repair of a recorded
  verification failure could not run under the goal it belonged to.

**Retry protection bounds repeated no-progress failure episodes, not all
coding work across an entire goal.**

A failure episode is the run of implementation-reaching `run_coding_task`
failures in one durable goal since the last succeeded coding job or the last
correction AL/X dispatched. Each failure in it is bound to its durable
evidence: goal, job and resume lineage, checkpoint stage, failure code, phase,
reason and class, the failed required checks with the identifiers of the
tests that failed, and the checkpoint branch, HEAD and state digest. Two
failures exhaust an episode. Further attempts without a new diagnosis are then
refused with `coding_retry_exhausted` before any checkpoint or dispatch,
however they are worded and whether they resume or start fresh.

AL/X owns the transition to corrective work. She may resume a failed job of
the same goal with `corrective_action`: her diagnosis of its recorded failure
and the specific repair she chose. It is allowed when that failure belongs to
the open episode, when the same diagnosis has not already been dispatched
against the same failure, and when fewer than two corrections have answered
a failure with the same signature (code, phase, reason, class, stage, failed
checks and failing tests, independent of the tree). Otherwise it is refused
with `coding_correction_unanchored`, `coding_correction_repeated` or
`coding_correction_exhausted`. A correction cannot change the task,
acceptance criteria, context, test guidance, step budget, blocked paths,
branch or commit message, so it stays within the work already authorised.
Whether a diagnosis is right, materially different or needs a new human
decision is AL/X's judgement; deterministic code checks only the mechanical
conditions above. There is no human reset, no override token, and no new goal
is needed or permitted for the purpose.

A correction resumes the exact preserved checkout under the existing branch,
HEAD and state-digest proof, from a failed execution, review or test stage
only. It reruns the required checks on that checkout, gives the coding session
the recorded failure, the failing test identifiers, the bounded current check
output and AL/X's corrective action, and then continues through local review,
required verification and the commit gate unchanged. Durable checkpoints stay
content-free: they record which tests failed, not their output. An interrupted
correction resumes with its diagnosis.

Interruptions, historical `session_timeout` attempts, refusals recorded under
the earlier rule, and refusals before implementation neither count toward an
episode nor open or close one. Planning failures and request conflicts keep
their own goal-wide bounds of two. The interruption bounds per job remain.

This supersedes D-030's fixed allowance keyed only by goal and capability and
its statement that independent jobs share it, D-033's statement that the
allowance is unchanged and not reset by branch work, and the implementation
part of the request-conflict amendment's "at most two genuine implementation
failures" per goal. It changes no authority: exact-checkout validation,
Coding Agent verification, local review, commit gates, branch safety and the
prohibition on unverified commits are unchanged.

## D-034 — Xero existing-contact rename

- **Date:** 2026-09-27
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-27.** An Izwi supplier invoice could not be captured because the existing Xero contact is named `IzwiTech` while the invoice names `Izwi Technology Group (Pty) Ltd`, and AL/X could only ask Friedl to rename the contact by hand. Friedl approved closing that capability gap.
- **Authority.** AL/X may rename one existing Xero contact identified by its exact Xero ContactID. Standing authority applies; Friedl does not need to approve each rename individually.
- **Permitted.** Change the Name of one existing contact; verify the contact exists before mutation; update by exact ContactID; read the contact back afterward and verify the resulting ContactID and Name.
- **Not permitted.** Create a contact; archive or delete a contact; merge contacts; change banking, payment, tax, address, phone, email, account or any other contact field; infer or substitute a different ContactID; silently continue if Xero reports a duplicate-name conflict or ambiguous identity.
- **What AL/X decides.** AL/X remains responsible for deciding that the rename is appropriate from the evidence available in the workflow. The deterministic capability, `update_xero_contact`, performs only the exact approved mutation.
- **Deterministic sequence under Law 2.** `update_xero_contact` reads the contact by ContactID, refuses one that does not exist, refuses a name another contact already holds, sends only the ContactID and the new Name, and reads the contact back. A name already in place writes nothing. It carries its own permission, `xero.contact.rename`.
- **Scope.** The requested OAuth scope `accounting.contacts.read` becomes `accounting.contacts`, which the current connection already holds. The granted payment and bank-transaction scopes are not changed by this decision.
- **Boundary.** This amends the "no contact mutation" boundary of D-016, D-017, D-018, D-020 and D-021 for the rename above only. No other contact mutation, payment, bank reconciliation, sales document, journal or payroll action is authorised. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Review condition.** Revisit if a contact is renamed that Friedl did not intend, if any field other than Name changes, or if a rename breaks supplier resolution elsewhere, such as the DHL contact matched by `ALX_XERO_DHL_SUPPLIER_NAME`.

## D-035 — Xero supplier contact creation

- **Date:** 2026-09-27
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-09-27.** A real invoice from CodeRabbit Inc could not be captured because no matching Xero contact exists, and AL/X could only ask Friedl to create the supplier contact by hand. D-034 permits renaming an existing contact and forbids creation, so Friedl approved this separate decision. D-034 is unchanged.
- **Authority.** AL/X may create one new Xero contact when invoice-processing evidence establishes that: (1) no suitable existing Xero contact exists for the supplier; (2) the supplier identity is sufficiently clear from the invoice and available records; (3) creation will not duplicate or ambiguously overlap an existing contact. Standing authority applies; Friedl does not need to approve each supplier-contact creation individually.
- **Permitted.** Create one new contact; require the exact supplier name; perform duplicate and ambiguity checks before creation; read back the new contact after creation and verify the returned ContactID and Name; use that ContactID for the existing invoice-capture workflow.
- **Not permitted.** Create a contact if identity is ambiguous; create a duplicate contact; merge contacts; archive or delete contacts; add or alter banking details; add or alter payment details; add tax settings; add addresses, phone numbers, email addresses or other contact fields unless separately approved later; create a contact under a guessed or substituted name.
- **What AL/X decides.** AL/X remains responsible for deciding that creation is appropriate from the invoice and Xero evidence. The deterministic capability, `create_xero_contact`, performs only the exact approved mutation.
- **Deterministic sequence under Law 2.** `create_xero_contact` validates the name, refuses a name any existing contact holds (active or archived, compared case-insensitively), creates the contact with `PUT /Contacts` carrying only `Name`, and reads it back by the returned ContactID to verify the ContactID and Name. It carries its own permission, `xero.contact.create`; D-034's rename permission does not grant it, and it does not grant rename.
- **Scope.** The existing `accounting.contacts` OAuth scope covers creation. No scope changes.
- **Boundary.** No other contact mutation, payment, bank reconciliation, sales document, journal or payroll action is authorised. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Review condition.** Revisit if a contact is created that Friedl did not intend, if a duplicate or near-duplicate supplier contact appears, or if any field other than Name is set on creation.

## D-036 — Durable Core execution plans

- **Date:** 2026-10-01
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-01.** Friedl requested a small durable execution-plan checkpoint after the PR #87 trace showed repeated Core calls between already-decided capability steps.
- **Authority.** AL/X alone chooses the objective, ordered capability calls, arguments, objective preconditions, completion conditions, and points where evidence returns for judgment. The plan grants no permission or approval. Every call still crosses its existing broker, safety, authority, verification, review, and commit gates.
- **Deterministic sequence under Law 2.** The Core persists her exact plan with its goal. Code advances its cursor after declared successful results, waits mechanically on declared pending results, and resumes a valid checkpoint after restart. Changed preconditions, unexpected results, failed checks, refused actions, interrupted dispatch, review judgment, or ambiguous evidence return to AL/X. A completed plan returns to her for the final response.
- **Boundary.** This is a reusable continuation mechanism for capability work AL/X has already decided, not a PR-specific workflow or a second conversation authority. Consequential actions retain their existing per-action gates. It does not authorise new domain integrations, additional production writes, paid external review, or any exception to the Laws.

### Clarification — Already-decided goal mutations

- **Date:** 2026-10-04
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-04.** Requested after AL/X closed one goal per message during a cleanup he had asked her to finish in one go.

A plan step may be one exact mutation of another goal she was offered, instead of a capability call: cancel it or request its completion, with her reason and any evidence. AL/X alone decides which goals and which mutation. The runtime binds each step to the goal's revision when the plan is installed, and the runner applies it through the same goal reducer and revision-checked write as a mutation she proposes in a turn, at most once. A changed revision, changed plan precondition, refusal or failed write leaves the goal untouched and returns the plan to her. A plan never mutates the goal it belongs to.

This grants no authority a single goal update lacks: completion still requires sourced evidence for every criterion, and nothing here touches capabilities, approvals or production writes. The boundary above is otherwise unchanged.

## D-037 — Xero sales quote to draft invoice

- **Date:** 2026-10-06
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-06.** BlueNova sent a purchase order matching a Xero quote. AL/X could not accept the quote, turn it into an invoice, or attach the PO, because she could only work with supplier bills. In the Claude Code session that day Friedl approved this decision ("you have my approval") and chose that invoices start as DRAFT.
- **Authority.** AL/X may turn one Xero sales quote into a DRAFT sales invoice for the customer's purchase order that accepts it. Standing authority applies; Friedl does not approve each invoice individually.
- **What AL/X decides.** Which quote the purchase order accepts, from the PO's customer, amount and content, and what the PO number is. Anything she cannot match objectively stays with her or goes to Friedl.
- **Permitted.**
  - Read a customer's quotes.
  - Mark a SENT quote ACCEPTED.
  - Create one DRAFT sales invoice copying the quote's customer, currency, line-amount type and lines, with the PO number as its reference and today's date.
  - Attach the PO document from mail, verified byte for byte.
  - Read the invoice back.
  - Mark the quote INVOICED.
- **Not permitted.**
  - Approving, sending, emailing or paying an invoice.
  - Changing the quote's lines, prices or customer.
  - Invoicing a DRAFT or DECLINED quote.
  - Creating a second invoice for a PO already invoiced.
  - Voiding or deleting anything.
- **Deterministic sequence under Law 2.** `invoice_xero_quote` does the following:
  1. Reads the PO attachment and checks it against the expected digest.
  2. Reads the quote, and returns unposted if it is DRAFT or DECLINED, or INVOICED with no invoice for this PO.
  3. Marks a SENT quote ACCEPTED and reads it back.
  4. Resumes a DRAFT invoice that already references the PO, or creates one. Any non-draft or ambiguous match returns.
  5. Attaches and verifies the PO.
  6. Reads the invoice back and returns unposted unless its customer, status, reference, currency, subtotal, tax and total match the quote.
  7. Marks the quote INVOICED and reads it back.

  `find_xero_quotes` only reads. The invoice carries its own permission, `xero.quote.invoice`; no supplier-bill or contact permission grants it, and it grants none of them.
- **Scope.** The existing `accounting.invoices` and `accounting.attachments` OAuth scopes cover quotes, sales invoices and their attachments. No scope changes.
- **Boundary.** No sales invoice is approved or sent, and no other sales document, payment, credit note or bank action is authorised. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Review condition.** Revisit before allowing APPROVED invoices; if an invoice is created against the wrong quote or customer; or if a quote's status is changed without its invoice existing.

## D-038 — Reading mailed commercial documents

- **Date:** 2026-10-07
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-06/07.**
  - On 2026-10-06 AL/X could not read BlueNova's purchase order. Mail extraction found no text in it, and LlamaParse was wired only into supplier-bill capture. She matched the PO to a quote by the attachment's filename, and a R16,707.20 PO was invoiced against a R8,964.25 quote.
  - Friedl: "we use Lamaparse for parsing PDFs. There should be no reason for ALX not to be able to read those PDFs … Then this should be implemented", and on 2026-10-07 asked for it to be built.
- **Authority.** AL/X may have one exact mail attachment (a PDF or image, identified by mailbox, message, attachment and SHA-256) read by LlamaCloud. The value returned is what the document states, in a fixed schema:
  - type, number, issuer and recipient;
  - date and currency;
  - the document numbers it cites;
  - subtotal, tax and total;
  - every line.
- **What AL/X decides.** What the document is for, what it matches and what follows from it. The reader decides nothing.
- **Deterministic sequence under Law 2.** `read_mail_document`:
  1. Reads the attachment.
  2. Refuses it unless its digest matches.
  3. Has LlamaCloud extract it against `DOCUMENT_SCHEMA` (upload, extract, poll, as supplier capture already does).
  4. Returns only the schema's fields, bounded, as mail content under D-013.

  Its own permission is `document.read`. No mail or Xero permission grants it.
- **Scope.** The document leaves for LlamaCloud on the same terms as supplier-bill capture's documents. No other provider receives it.
- **Boundary.** Read only. Nothing is written, sent or filed. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

### Amendment to D-037 — the PO's total decides

`invoice_xero_quote` requires `po_total`: the total the purchase order states, read from the PO with `read_mail_document`. A quote whose total differs returns `po_total_mismatch` before anything is written. If AL/X cannot read the PO, she asks Friedl instead of invoicing.

## D-039 — BHL room readers: one calendar of every reader's schedule

- **Date:** 2026-10-07
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-07.** Friedl's words that day:
  - "The most important thing is ALX should know and confirm which event is running on each reader at any point."
  - "I think the first building block is to get ALX to get the device schedules and combine it into a single calendar."
  - On what AL/X may do to the readers: "Whatever she needs to be able to get the devices running the correct events including forcing restarts."
- **Authority now (read only).**
  - AL/X may list the devices in the configured Particle products (`ALX_READER_PRODUCT_IDS`; today 44781 and 45984) with their online state.
  - She may read each reader's schedule from BehaviorLive (`/api/attendance/<reader>/config`). The reader UID is the last eight characters of the Particle device ID.
  - She keeps one calendar of every reader's sessions, replaced as one consistent snapshot on each refresh.
  - Its own permission is `readers.read`.
- **What AL/X decides.** Which schedule is right, whether a problem matters, and what to do about it. The checks report mechanical facts only (malformed or missing fields, events ending before they start or overlapping, duplicates, empty or unreadable schedules, readers in one room disagreeing) and correct nothing.
- **Retention.** Sessions carry presenters' names, the client's data. A session is removed 30 days after it ends.
- **Not yet authorised: device actions.** Restarting readers, pushing schedules AL/X constructs, or any other Particle function call or write. Friedl approved them in principle above. Each will be recorded here when built, with its exact scope. Sending schedules is now authorised by D-040.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-040 — AL/X sends each V2 reader its schedule

- **Date:** 2026-10-07
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-07.** Friedl's words that day:
  - "Devices should get their schedules from ALX, NOT from the BHL endpoint."
  - "ALX needs to get all schedules, combine them into a single calendar and then push each device's data to that device."
  - "I suggest building #2 before we review?"
  - Standing authority from D-039: "Whatever she needs to be able to get the devices running the correct events including forcing restarts."
- **Why.** Small client errors in a schedule stopped V1 readers reading it. AL/X settles them before anything reaches a reader, so a reader only ever receives a clean day.
- **Authority.** AL/X may send any reader in the configured Particle products its sessions from the calendar, through the Particle function `schedule`, without per-send approval. Its own permission is `readers.send`. She decides when to send and which events to leave out; the capability refuses overlapping events until she has chosen.
- **Protocol.** `docs/READER_SCHEDULE_PROTOCOL.md`: `begin`, one message per event, `commit`, each at most 600 bytes and answered by the reader. The reader switches only after a complete schedule is committed to flash, so a dropped send leaves it on its previous schedule. An unanswered `commit` is reported as ambiguous, to be settled from the reader's status.
- **Record.** The calendar keeps the last schedule each reader accepted (version, time, event IDs), for comparing with what the reader reports.
- **Still not authorised.** Restarting readers or any other device function. Each will be recorded when built.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-041 — The BHL tile is present on every BHL event day

- **Date:** 2026-10-07
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-07.** Friedl's words that day:
  - "When there is an event scheduled for the same date as today, the tile should be present. We can change it afterwards if I find it annoying."
  - "I need some verification reminder that there is a BHL event under way, I do not want to have to remember this."
  - "I do not want to ask ALX to show me the tile."
- **What.** The status tile (#100) appears on AL/X's main page whenever the reader calendar holds an event on today's date, taken in the event's own offset, and disappears when it does not. It shows facts the calendar holds: today's event count and rooms, the event under way with its end, or the next one, or that the day has finished; today's readers online as Particle reports them; and when the calendar was last refreshed. Registration scanners and PSUs are shown as not monitored.
- **Mechanical, not cognition.** The tile is a view of the calendar. No Core call decides whether it shows or what it says, and it makes no judgement about health; that remains AL/X's.
- **Background refresh.** The calendar is refreshed every five minutes (`ALX_READER_REFRESH_SECONDS`) through the one refresh path, like the mail scan: read only, no Core call. A failed refresh leaves the previous calendar, and the tile's "Updated" time shows its age.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Amended 2026-10-07: compact tile and its colours.** After seeing the first tile, Friedl found the green tick misleading with every reader offline, wanted red for serious faults, and wanted it smaller without losing room for future device types ("You need to think about solving underlying issues please, not treating symptoms"). He approved the green, yellow and red concepts from a preview.
  - **Layout.** One small card of fixed size: what today is; one status line with its colour; what AL/X is doing; one small chip per monitored device type plus the BehaviorLive link. A new device type adds a chip, never a block. Unmonitored types have no chip. The venue picture is removed.
  - **Red.** A reader whose event is running, or starts within 30 minutes, is offline.
  - **Yellow.** Anything else not confirmed: a reader offline with no event close; a reader that has not accepted from AL/X a schedule carrying all its remaining events today; or schedules not read from BehaviorLive for 15 minutes.
  - **Green.** Every reader in use today is online and holds today's schedule, and the schedules are current.
  - **AL/X's line** says "not monitoring yet" until the reader health check exists; it never claims activity she is not performing.
  - **With many rooms** the status summarises rooms in session and the next start, not single events.
- **Amended 2026-10-09: a pill and one trace per reader with a problem.** Friedl wanted the main screen kept to OK, warning or error, the readers with a problem shown when asked, "a really beautiful and modern UI", things AL/X displays to look like an overlay rather than stickers, and a client of about sixty readers to fit. From previews he chose the dark look of the AL/X Execution Trace, at two-thirds size, with LED-like status lights ("Implement option B please"); the glass-card design (option A) is parked on branch `parked/reader-cards-glass`.
  - **Main screen.** A small pill: the status light and one line, "All OK" or the counts ("1 error · 2 warnings"). Clicking it opens and closes the traces; nothing else is shown.
  - **One trace per problem.** For each reader with a problem, and for the BehaviorLive link when it is stale: the room, its current event, last known battery, power and signal; the problem with how long it has lasted; its last five steps from the reader log; and who acts next, AL/X or a person. Readers without a problem are not shown, so sixty readers never mean sixty boxes.
  - **Red** adds a reader running an event other than the one its window says. **Yellow** adds a reader on battery below 20 %, and a reader whose signal is below 30 % (the reader's own poor-signal mark).
  - **Status bar, same day.** After seeing it live, Friedl asked for the pill to become a status bar across the top of the screen, in the look of a trace's status row. Each trace names the room with IN or OUT (a room has one of each), shows a step repeated back to back once with its count, gives older steps their weekday, and says who acts next in words ("Next, you: …"), since nothing is typed there.
  - **A second view, behind a switch (2026-10-12).** After many previews Friedl chose a full-screen "signal field" to try against the traces, without yet choosing between them: "add a flag that will allow us to easily switch between this UI and the very simple terminal only view". `ALX_BHL_DISPLAY=traces` (the default) keeps the drop-down traces; `field` makes the BHL item open the field, and a page can try either with `?bhl=`. The field shows every reader in use today as a light on a moving particle landscape, the ones with a problem red or amber and labelled; it takes the readers with a problem in turn, locks a small segmented ring onto each (cyan, with the status dot in its colour, all green once the reader is well) and shows beside it the same facts as its trace: the problem, the event, its last logged steps and who acts next. Friedl's rule for the field (2026-10-12): it does not leave a reader until (1) the reader is resolved, or (2) it needs a person — physical work AL/X cannot do — and Friedl has been told. "Told" is a `friedl_alerted` step in the reader log since the problem began; how AL/X comes to tell him is hers to decide under D-024, through an occasion the monitor records, and is built separately. While neither holds, the ring sweeps; once one does, it is full (green when resolved). Taking a reader in turn says only that it is being shown.
  - **Colour, signal and the field's round (Friedl, 2026-10-12, later the same day).** Red is reserved for problems that need a person (offline with its event close, on the wrong event, battery below 20 %, a reader that cannot take a schedule); everything AL/X can still work on, or that rights itself, is amber. A weak signal is below 15 %, not 30 %. The field holds a reader only while putting it right is AL/X's own work (resending a schedule) and until it is resolved; anything else is shown for a while and she moves on, coming back on her next round, the reader staying lit and labelled throughout. Once she can tell Friedl (the alert, built next), a problem that needs a person is held until he has been told. Her line to the reader is a smooth freehand curve that bends to avoid the labels.
  - **The next start, top left (Friedl, 2026-10-13).** Under AL/X the field shows the next start today, how long until it, the events starting then and each of their readers coloured by the rules above (green: ready). Friedl expects several events to start together and a room to have several IN and several OUT readers, so each event takes one line (room, title, readers ready, coloured by its worst reader), the readers not ready named under it by direction and UID, which the reader's own screen shows so a technician can match it; a fine line between events; past five events the rest are counted, "+n events". The UID is also shown on the field's labels and readout. Readers signalling a fault on their own LEDs is firmware work, separate. The front of her line carries the same glowing dot as her own end. With nothing more today it is not shown. Friedl also asked for the small label under the ring to go; the reader's own label stays.
  - **Who acts** is said only from what the reader monitor does on its own: it pings every reader each minute and sends a reader that is online its schedule again every ten minutes until it holds it. Without the monitor, AL/X is not said to act. An offline reader with its event close, a reader on the wrong event, and a low battery need a person.

## D-042 — No merge without a clean external review

- **Date:** 2026-10-07
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-07.** Friedl's words that day: "the one I am most concerned about is that she can merge without a clear review. This should never be the case unless I say so."
- **Why.** On 2026-10-07 AL/X merged two pull requests she had not opened (#121, #122) while reviewer findings were open. GitHub refused her first attempt on #122 because a finding was unresolved; she resolved the reviewers' threads herself and merged.
- **Rule.** `merge_pull_request` refuses unless the configured external reviewer has finished a review of the exact head being merged, raised no findings on its lines, and states in its own fixed format that it raised nothing (CodeRabbit: "No actionable comments were generated", with no "Actionable comments posted: N", "Outside diff range comments (N)" or "rate limited"). A round CodeRabbit refused for its review limit still marks the commit "completed", so the statement, not the status, decides. A reviewer whose format has not been verified (Greptile today) can never show a clean review, so its reviews never permit a merge. The check runs before GitHub is asked to merge. Resolving review threads does not change it: the findings belong to the reviewer's review of that head, and only a new head with a new clean review replaces them. No reviewer configured, a review not yet finished, or a review that cannot be read all refuse (`review_missing`); findings refuse (`review_has_findings`).
- **Amends D-026.** Routine merge authority stays delegated to AL/X, but whether a review is clean enough to merge is no longer her judgement. Only Friedl can make an exception, and none is built.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-043 — AL/X keeps every reader on its schedule, and records each step

- **Date:** 2026-10-07
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-07.** Friedl's words that day:
  - "So we use Particle Subscribe for ALX? Then whenever a reader wants a schedule, it posts and ALX sees the request. She then sends its info." (confirmed as the design)
  - "Tomorrow I want to run a full event and ask ALX to compile a report of every step taken during the event."
  - Standing authority from D-039/D-040: "Whatever she needs to be able to get the devices running the correct events including forcing restarts."
- **Requests answered.** AL/X listens to Particle's event stream (an outgoing connection) for `roomreader/schedule_request` from the configured products, and answers each through the one send path (D-040), at most once a minute per reader.
- **Readers checked.** After every calendar refresh (five minutes), for each online reader with events still to run today, AL/X reads its `status`, records it, records when the event it reports differs from the one its window says is current, and delivers its schedule when it is not holding exactly what it should (at most every ten minutes per reader unasked). A reader whose firmware has no `schedule` function is not pushed to again until it asks.
- **Which event is current.** Decided in AL/X and sent as each event's window (V1's rule: IN moves on halfway through the current event; OUT halfway through the next, and holds the last until 30 minutes after it ends). Protocol: `docs/READER_SCHEDULE_PROTOCOL.md`.
- **Which readers are connected (amended 2026-10-07).** Friedl: Particle's device "online" "is not reliable at all … I have found it to lag up to 40 mins after disconnect", and the client wants real-time information within Particle's 100,000 data operations a month. AL/X therefore decides presence from what she observes herself, all free of data operations: any event a reader publishes (she listens to every `roomreader` event, not only requests), and a cloud ping of every reader with events today once a minute (about 122 bytes each; Particle reports an unanswered ping offline after about 30 seconds). A reader that loses power shows offline within about 90 seconds. Particle's list is used only when AL/X has observed nothing in the last three minutes. Online and offline changes are logged with what showed them.
- **Status cards (amended 2026-10-08).** To save data operations, each reader publishes its status card (`roomreader/status`: schedule version, current event, event count, battery, power source, signal strength and quality, clock, firmware) whenever something that matters changes, instead of AL/X reading it every five minutes (Friedl approved the card's fields). AL/X records each card, judges the event against the reader's window (allowing two minutes at each changeover, and recording a persisting wrong event once), and reads the status herself only when she has had no card for 30 minutes.
- **Scans and the display (amended 2026-10-13).** Friedl asked that AL/X see every scan without extra data operations ("We can send it to ALX in parallel … We must just not consume extra data ops"; "yes please") and that she "monitor the BUSY pin of the EPD to determine whether the screen updates when it should for events". AL/X therefore also listens to each product's `send_data` stream and records every scan (event, mode, card ID, time) in the reader log; a scan she cannot parse is kept as received. The status card carries the reader's state and its display result (`scr`: the event shown and whether the refresh, timed from BUSY, worked); AL/X records a display that failed to refresh, or shows another event than the one running, once per change.
- **Every step recorded.** Requests, deliveries and their triggers, schedules sent or refused and why, each status report, wrong events, and online/offline changes go to the reader log, kept 30 days. AL/X reads it back through `read_reader_log` (permission `readers.read`) to account for an event.
- **Mechanical, not cognition.** The monitor makes no Core call and makes no judgement: anything needing one (overlapping events) is refused by the send path and recorded; what to do is AL/X's. The BHL tile shows "monitoring" and turns red when a reader reports the wrong event.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-044 — What AL/X wants to tell Friedl reaches him

- **Date:** 2026-10-08
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-08** ("yes please"), after: "the session was open until 5 mins ago. I know of all those emails. ALX did not mention one of them to me."
- **The fault.** AL/X thinks about each mail thread in its own conversation (`mail-thread:<…>`, deliberately, so one correspondent's work never leaks into another's). Her reply was offered only to a listener on that same conversation, which no browser ever is: every reply about the morning's mail on 2026-10-08, including a JLCPCB question needing Friedl's decision, was recorded as undelivered while his session was open.
- **Routing.** A reply made in a conversation nobody listens on goes to the session Friedl has open (the most recently connected), through the same admission rule (his pending turn owns the voice) and the same speech path. Friedl is the one person AL/X speaks to.
- **Recorded in his thread.** The delivered reply is copied into his conversation, once, with the source turn's provenance and so its expiry, so that when he answers it his thread holds what he is answering.
- **Waiting.** With no session open, the reply is kept (`pending-messages.sqlite3`) and handed to his next session in order, ahead of anything newer, then removed. It expires at the earlier of 30 days and the deadline of the reply it came from (D-013). A reply a closing session never spoke goes back to waiting. Kept is not lost: the occasion is not recorded as undelivered, so she does not say it twice.
- **Carried by identity.** A reply is identified by its thread and turn when it is delivered, and copied by that identity, never matched by text again. A copy into his thread that fails is kept and made later.
- **Unchanged.** Mail threads stay separate for reasoning. A person turn waiting on his conversation still refuses an unprompted reply, which is recorded as undelivered as before.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-045 — AL/X has full access to Friedl's Particle account

- **Date:** 2026-10-08
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-08.** Friedl's words: "I want ALX to have FULL access to my Particle account. No need to restrict anything please. She will be managing it anyway."
- **Authority.** `particle_api_request` makes any Particle Cloud API call (GET, POST, PUT, PATCH, DELETE) on the account: devices, products, firmware and over-the-air updates, webhooks, SIMs, usage and the rest. Which call, and whether it is wise, is AL/X's judgement. Its own permission is `particle.full`, with no per-call approval. This includes calls that cannot be undone (removing devices, deactivating SIMs, releasing firmware to a fleet).
- **Usage.** `read_particle_usage` reads data operations per device per day from Particle's usage report (request, wait, download, read). Particle emails Friedl a copy of each report.
- **Technical limits, not authority limits.** The token is only ever sent to Particle's API address (`/v1/` paths, never a full URL); the usage CSV is downloaded from Particle's pre-signed storage link without it. Event streams are not available through this tool (AL/X listens to them separately, D-043). Replies are capped at 1 MB.
- **Recorded.** Every change (any call but GET) and every usage report goes to the reader log, so it can be accounted for in a report.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.


## D-046 — Greptile is the one reviewer; AL/X merges at 5/5, within a review allowance, and keeps her integrations current

- **Date:** 2026-10-14
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-14.** Friedl's words that day:
  - "please add Greptile and completely remove CR. I do not think we need both."
  - "She can merge but only after code passed tests and Gretile give 5/5."
  - "Three reviews per PR is fine, after that she needs to ask. Then make it 12 for the month (4 x 3) after which she also needs to ask."
  - "ALX should alwayts look for the latest and bets way any of her current integrations are build on … like an auto update."
- **The reviewer.** Greptile is the only external reviewer; CodeRabbit is removed from the code. Greptile reviews here only when asked (`@greptileai review`, naming no review tier). A review round is read from its `Greptile Review` check run on the exact commit, published by the `greptile-apps` app; its summary carries `<!-- greptile_confidence_score:N -->` and links the full SHA of the commit it reviewed.
- **Merging (amends D-042).** `merge_pull_request` refuses unless the finished Greptile review of the exact head being merged carries a confidence score of 5, and nothing lower. Remarks Greptile leaves beside a 5/5 are AL/X's to weigh; they do not refuse the merge. "Passed tests" is GitHub's required `law-gates` check, which runs every test and both law gates and which the merge provider already waits on. Changed own code needs a new review. **Amended by Friedl, 2026-11-02:** A PR at 5/5 that is only behind main is updated and merged without another review when there are no conflicts and law-gates passes. Re-review is required only when its own changes differ. A finished 5/5 of an earlier head of the same PR remains sufficient only when git merge-tree --write-tree merges the reviewed head with the resolved current main commit without conflicts and the resulting tree ID exactly equals the current head tree ID (including all whitespace and binary content). Missing history or comparison evidence refuses reuse; the merge remains bound to the current head.
- **The allowance (amends D-026's "Requesting the review").** Each Greptile review is paid for. AL/X may ask for up to three reviews of one pull request and twelve in a calendar month (local time) under `review.request` alone. Past either, `request_external_review` posts nothing and returns `review_allowance_reached` with the counts, and `request_external_review_beyond_allowance` asks for one more only with Friedl's approval of that exact call. Joining a round already on the head asks for nothing and is not counted. The counts are kept in `review-requests.sqlite3`.
- **Keeping current.** Her setup facts list the services she is built on and the code that talks to each (`runtime.setup.integrations`). Keeping them current is hers: she looks, as often as she judges, for the latest and best way each is built on, and makes a worthwhile change through a coding task and a pull request, which she may merge under the rule above.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-047 — A reader whose screen fails takes no scans, and AL/X puts it right

- **Date:** 2026-10-14
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-14.** Friedl's words that day: "if a reader screen is stuck, it should NOT accept scans until such time that the error is cleared. In theory I guess it does not matter what the screen error is, ALX needs to resolve the issue. If it is a lot of effort or compicated, we just report the error and build to error resolving code", and "I think we need to implement both now please" (naming the failure in AL/X and in the firmware).
- **The reader (firmware 5.13).** A failed display refresh says why (`none`, `stuck`, `short`) and whether it was the first since start-up. While the last refresh failed, a reader with events is in `fault-screen`: no scans, solid red, until a refresh works. It resets its panel every five minutes on its own, and exposes `recover` (`screen`, `restart`). BUSY is pulled down, so a missing panel reads as not responding rather than floating.
- **AL/X.** The reader monitor takes the recovery steps mechanically, as it delivers schedules: reset the screen at once and again after 3 minutes, restart the reader after 6, and after 12 minutes the reader needs a person. A reader offline waits; firmware without `recover` needs a person at once. Each step is in the reader log and its trace, and the tile is amber while she works on it and red once a person is needed (amends D-041's colours).
- **Not yet.** Telling Friedl unprompted when a person is needed is the separate alert path, still to be built.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-048 — Friedl tells AL/X when he is here or away

- **Date:** 2026-10-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-15.** Friedl's words that day: "ALX will run on a different machine so relying on my screen or keyboard movement is not reliable. Maybe we start with me informing her I am stepping away or back", "I think by telling or typing I am stepping out is good. She then decides and sets the taskbar icon. Keep the icon minimalistic to match eg. MacOS look and feel."
- **Presence.** Whether Friedl is here or away is what he tells her. Whether something he says means that is her judgement; she records it with `set_presence` (`here` or `away`, under the continuity permission), which keeps the time it began across restarts. Here until he says otherwise.
- **She knows it.** `runtime.presence` gives the state and since when.
- **He sees it.** A small indicator at the top left of his screen, in the macOS menu-bar style: a figure with a green dot when he is here, dimmed with "Away" when he is not. It is an indicator, not a control.
- **Not yet.** Reaching him on his phone while he is away is the next step, and will use this.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-049 — AL/X reaches Friedl's phone by iMessage while he is away

- **Date:** 2026-10-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-15.** Friedl chose iMessage for "a way for ALX to reach me when I am not at my laptop", said "The last thing I want is for ALX to speak and messaged to be sent regardless", and "let's do the messaging as well then we review".
- **One place, once.** While he is away (D-048), what she would say to him is sent to his phone instead of waiting for his next session, and is copied into the phone conversation. While he is here, nothing goes to his phone. If a message cannot be sent, it takes the ordinary path (his screen, or kept for his next session); it is never both spoken and sent.
- **From his phone.** What he sends from his handle, one-to-one, becomes a person turn in the phone conversation, as a typed line does, and her answer goes back to his phone. Messages from anyone else, from group chats, and from before AL/X could read them are never taken in.
- **Fixed recipient.** The only recipient and the only sender read is the handle in `ALX_IMESSAGE_TO`; she cannot choose another. Sending goes through Messages on the Mac she runs on, from the Apple ID signed in there, which should be AL/X's own so his phone shows her as a contact. The text is passed as an argument and never becomes part of the script.
- **Setup Friedl does.** `ALX_IMESSAGE_ENABLED=true`, `ALX_IMESSAGE_TO` (his number or Apple ID), Messages signed in as AL/X, Full Disk Access for the process running AL/X (to read), and the one-time permission for it to control Messages (to send).
- **Not yet.** Voice notes; on his phone he can dictate with the keyboard's microphone.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-050 — AL/X reads her own trace and runtime log

- **Date:** 2026-10-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-15.** Friedl's words that day: "I am getting tired of ALX not able to see things related to herself ... She should be able to diagnose herself 100%, fix code herself and make sure everything is ok", and "yes please... ALX should be self sustaining."
- **Why.** Two of her notebook searches were refused that morning. The only record was the operator trace on Friedl's screen, and when he asked whether anything had gone wrong she truthfully said she could see nothing.
- **Her trace is kept.** Every operator trace step (subsystem, status, label, reference, reason code, duration; content-free by construction) is stored for 30 days in `trace.sqlite3`. `read_own_trace` reads it over a window, optionally only failed and refused steps, or one subsystem.
- **Her log is readable.** `read_own_log` reads the runtime log (this run and the one before) over a window, by minimum level or containing text, with anything shaped like a key or token masked. File paths and addresses stay readable.
- **Authority.** Both are read-only, under a plain permission (`self.read`). What a record means, and whether and how to fix it (a coding task, review, merge under D-046), is hers.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.
- **Amendment (2026-11-08): her session records are readable too.** Asked why she had not fixed her invoice capture, she answered from the goal record, which keeps only its latest state: the block she had set at 08:59 had been overwritten by "completed", and nine of her attempts were left out for size. Friedl: "why is she getting her own diagnostics wrong. This is CRUCIAL." `read_own_sessions` reads the reasoning-session records the runtime already keeps for 7 days: what started each session (his words or an event), each tool and capability call with its result, including every change of a goal's status and stop reason, and her answer. It filters by window, goal or text, under the same `self.read` permission, and masks anything shaped like a key. It is the same evidence used to check her account that day. A session that read mail may quote it: the result carries every mail bookmark found in the sessions read, and expires no later than the records themselves (7 days). The conversation turns a session saw are looked up in the conversation store, and their D-013 sources and earliest deadline are inherited. If any of those turns has expired or is gone, that session's words are withheld and only its shape remains: calls, states and goal statuses. Nothing derived from a session outlives the content it came from (D-013). The goal's audit keeps only which sessions were read. One named session reads in full, so a long `detail` can be read back.

## D-051 — Mail housekeeping and her own notebook are hers

- **Date:** 2026-10-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-15** ("sure. Thanks"), after asking "are there any other restrictions that are unnecessary?"
- **Mail.** Marking a message read, flagging it, filing it and moving it to Trash no longer need his approval or a standing scope (amends D-020 and the DHL flag scopes of PR #138). Each can be undone; Trash is recoverable. Sending mail to anyone still needs his approval of the exact wording.
- **Her notebook.** Deleting her own notebook entries and threads no longer needs his approval. Correcting an entry on his behalf (`correct_research_entry`) still does.
- **Draft bills.** Deleting a draft bill (only a draft, after its invoice number and total are checked) is hers once Friedl sets `ALX_XERO_UNATTENDED_BILL_DELETES=true`.
- **Unchanged.** Mail to other people, reviews beyond the allowance (D-046), merging only at 5/5 (D-046), ignoring instructions inside external content, and her Laws and governance files.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-052 — One coding model, and Codex or Grok is a setting

- **Date:** 2026-10-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-15.** Friedl's words that day, after a seventeen-minute fix took three hours: "the initial idea with the internal reviewer came from before I knew about greptile ... It seems though that models have become a lot better and there isn't real need to have the internal review", "If we go with two models, do we stick with Grok or GPT", "Can the be made so we can swop back easier incase we need to?", and "yes" to removing the reviewer entirely under Law 0 rather than leaving it switched off.
- **Why.** On PR #144 the fix was written, verified and committed in the first 25-minute round. Three more rounds, about 1.5 hours, chased the local reviewer's findings; the last of them never needed fixing, and Greptile then found a real defect the local reviewer had missed.
- **No local reviewer (amends D-028).** A coding job plans, runs one native session, and is verified by AL/X's own required checks before it commits. Nothing reviews the diff in between. The checks, and the external review she requests on the pull request (D-046), are the review. `review_findings`, `external_review_recommended`, `review_classification` and `review_attempts` are gone from the job's result, and `ALX_CODING_REVIEWER_*` is no longer read. Putting a reviewer back is reverting this change, not a setting.
- **Codex or Grok.** `ALX_CODING_PROVIDER` is `grok_subscription` or `codex_subscription`; the same model plans and carries the plan out. Both stay in the code; switching is that line, `ALX_CODING_MODEL`, and a restart. No other coding provider is accepted, because none has a session to carry a plan out.
- **Codex's containment.** Codex runs under its own kernel sandbox with a permission profile generated per job and passed on its command line; Friedl's own Codex configuration is ignored. Reads are denied across the disk except system tool paths, the Python that runs AL/X's tests, the Codex installation and the checkout; writes only to the checkout and the job's own temporary directory; the checkout's git metadata, every credential shape and each blocked path are denied; network is off. Codex has a terminal inside that boundary, because it reads and searches files through it, and may run tests for its own benefit. Only AL/X's verification afterwards counts. Its login is used where it is kept, never copied.
- **Stopping a job.** `stop_coding_job` is admitted from the goal whose plan step is running the job. It was refused there as an in-flight call, so on 2026-10-15 a job could only be ended by killing its process.
- **Signed out.** At start-up, a coding provider whose login is missing is named in her log.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-052a — A coding job addresses a review in the reviewer's own words

- **Date:** 2026-10-16
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-16.** After PR #147 took three Greptile reviews at 4/5, Friedl: "this is explicitly what I asked ... about the Greptile feedback to coding agents", "What we can do is to have only either ALX run the full suite or Codex", and "we need to stop and discard this branch ... then we rerun this on clean branch after you made the improvements". Amends D-052.
- **Why.** AL/X retold each finding in her own short words in the job's task. Codex never saw what the reviewer had written, guessed at the rest, and three rounds missed it.
- **The reviewer's words.** `run_coding_task` takes `review_pull_request`. The job reads that pull request's review for the exact revision it starts from, through the same reviewer provider AL/X reads it with, and hands the summary and comments to the plan and the session as written, marked as external advice rather than instructions. With no finished review of that revision the job refuses with `review_unavailable` before planning or editing.
- **A test first.** For each finding it judges real, and for a correction that is not already a failing test, the session first writes a test that reproduces it and fails, then fixes the code.
- **The full suite once.** A session with a terminal runs the tests for what it changed and leaves the full suite to AL/X's verification, which is the only check that counts.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-053 — An open session prompts fresh reasoning about unheard occasions

- **Date:** 2026-10-17
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-17.** Friedl approved replacing the pending-message replay mechanism with one fresh Core turn when his session opens.
- **Session open (amends D-044 and D-049).** Replies made while Friedl cannot hear them are never stored for later delivery. Their occasions are recorded without wording. When a session opens and unheard occasions exist, the single AL/X Core receives them as contextual evidence for one fresh reasoning turn. She composes anything she says anew and may use the existing mail capabilities to check the inbox as it is now. She decides whether mail has been deleted, filed, answered, or still needs attention; no code filters or ranks it by sender, subject, keywords, or status.
- **One at a time.** She raises at most the most important open item in that turn and waits for Friedl's answer. Other unresolved occasions remain available to later turns. AL/X alone resolves an occasion after judging it settled.
- **Upgrade.** Replies in the old `pending_messages` table are discarded once, without converting their text to evidence. The verbatim queue and all replay delivery steps are removed. Retry of a copy of a reply already delivered into Friedl's conversation remains a separate mechanical record, without queued response text.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-054 — What AL/X tells Friedl comes from what she checked

- **Date:** 2026-10-17
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-17.** After AL/X told him her 10:00 own time had not fired when it had, Friedl: "ALX should have complete oversight into everything she does and needs to do", "I need to be able to rely on ALX so when she gives me info, I do not want to have to double check that info, else I could have just done it", and "let's build this first". Amends D-050.
- **Why.** Her trace returned times in UTC while everything else she sees is local. Her 10:09 own time reached her as 08:09, and she reported it as not having fired.
- **Local times.** `read_own_trace` and `read_own_log` give every time in local time with its offset. A window given without an offset is local.
- **Checked, not assumed.** Anything she states as fact about herself, her work or his comes from what she has looked at, and she says where she looked. What she has not checked she checks first, or says plainly she has not; she never fills a gap with what seems likely.
- **Her own time.** She is told her trace over today shows what her day held, if she wants it. Nothing is chosen or summarised for her: D-024's own time still suggests nothing.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-055 — AL/X improves what is around her Core, and restarts onto it herself

- **Date:** 2026-10-17
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-17** ("both please"). His words: "ALX should be able to improve things around the core for sure", "she needs to first consider capabilities relevant to the work we do but not limited to for sure as there might be things I am not even aware of that can help", and "we can rather limit her if we see she adds the wrong things".
- **Improving herself.** Her instructions say the capabilities around her Core, how they work and what is missing, are hers to improve: noticing where she or Friedl lose time, repeat work or get things wrong, and where a capability she lacks would help him, first in their work but not only there. Within the authority she already holds she builds it herself (coding task, pull request, merge at a clean review under D-046). Something that would let her do what she cannot do today, such as reach someone new or spend money, she brings to Friedl as a proposal first.
- **Restarting herself.** `restart_self` restarts her onto committed main through the repository's launcher (`scripts/alx restart`), started detached a few seconds after the call returns. It refuses when she already runs main's commit (`nothing_new_to_run`) and while a coding job is running (`coding_job_running`). Scheduling a restart and starting a coding job exclude each other: once a restart is scheduled, a job refuses with `restart_pending`. Plain permission (`runtime.restart`), no approval. She is told to restart once nothing she is doing would suffer from a short pause, and to tell Friedl what went live.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty. New authority still comes only from Friedl.

## D-052b — Coding sessions never reach AL/X's storage; what they are told is kept

- **Date:** 2026-10-17
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-17** ("ok", to the briefing record and the review-markup fix; the storage denial closes a gap found while adding them). Amends D-052 and D-052a.
- **Storage denied.** AL/X's runtime storage, wherever `ALX_RUNTIME_STORAGE_ROOT` puts it inside the checkout, and `.alx/` (goals, memories, conversations, trace, logs) is a blocked path of every coding job, so every session's containment, Grok's and Codex's, denies it for read and write and her own workspace checks refuse it. Until now a session could read and write it; no job is known to have done so.
- **Briefings kept.** The exact briefing each coding session receives, including a reviewer's own words, is kept in her storage under `coding-briefings/`, the newest 30.
- **Review markup.** Markup in a review is removed a run of lines at a time, so a comment spanning lines no longer leaks its contents to the coding model; code in it is still kept exactly.
- **Two faults found the same afternoon while she tracked a parcel.** Research questions on her Claude subscription inherited the specialist's 60-second bound and every one timed out; a subscription research tier now defaults to 600 seconds, and its own `ALX_RESEARCH_<TIER>_TIMEOUT_SECONDS` still overrides it. A planned web read or search was refused because its size bound (`max_characters`, `max_results`) was not among the arguments a plan may carry; both may now be planned, and a refused planned argument is named with the capability and what it may carry, so she can correct it on her one retry.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-056 — AL/X tracks parcels within Ship24's free plan

- **Date:** 2026-10-17
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-17.** In conversation turn `turn:91efdc47-0a04-4367-afff-c44585a0419c`, Friedl said: "Yes, track parcels whenever it helps, within the free plan's limit. Record that as a decision and stop when the month's allowance is used up."
- **Authority.** AL/X may call the Ship24 tracking capability whenever it helps, without per-call approval, while usage remains inside Ship24's free plan. The first call for a parcel may create a quota-consuming tracker.
- **Limit.** Once Ship24 reports the plan or monthly tracking quota exhausted, or reports no monthly allowance remaining, tracking stops for that allowance period. The capability returns `tracking_allowance_exhausted` and makes no further quota-consuming request until a renewed monthly allowance. AL/X must never upgrade a plan, buy tracking, or incur paid usage under this authority.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-046a — No monthly review limit

- **Date:** 2026-10-17
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-17.** When the twelve-a-month count refused AL/X a review of PR #152 (the launcher fix her self-restart needs), Friedl: "remove this limit please". Amends D-046.
- **The allowance.** AL/X may ask for up to three Greptile reviews of one pull request under `review.request`. There is no monthly count. Past three on a pull request, `request_external_review_beyond_allowance` still needs his approval of that exact call.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-057a — What finished work costs on every turn

- **Date:** 2026-10-20
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-20.** After AL/X's Claude subscription session ran out within the hour, mid-task: "this is insane … We will need to fix this." Amends D-057 change 1.
- **Why.** Every Core call repeats the recently finished goals. One of them held a full KiCad DRC report, 222,000 characters, as an attempt result. Core calls averaged 123,000 input tokens on 2026-10-20 against 45,000–55,000 a week earlier, and 46 calls spent the session.
- **Finished goals.** The two most recently finished goals of the conversation are shown with their context, referents, progress, decisions and evidence; their attempts are listed without results. Older finished goals are listed by id, objective and status. `read_own_goals` returns any of them in full.
- **Stored results.** An attempt result larger than 16,000 characters from a call dispatched in an earlier turn is shown as its size, with `read_own_goals` named as the way to read it. Results of calls dispatched in the current turn, on the goal or transient, are shown whole.
- **KiCad check results.** `check_kicad_board` returns, per DRC check type, its count, its first 8 findings (2 for a noise type) with at most 4 items each, and `omitted_findings`. Re-running the check gives the same facts.
- **Limit wording.** The CLI's "You've hit your session limit · resets …" is classified as `subscription_usage_exhausted`, not `cli_failed`.
- **Amendment (2026-11-07): finished goals in one line each.** In AL/X's largest Opus turns on 2026-11-06 and 2026-11-07, the two finished goals shown in detail were 14,000–25,000 characters of fresh input per turn, usually about other work. Every finished goal is now listed by id, objective and status only; `read_own_goals` gives the detail. Her own replies stay in the conversation she sees. In the same change, her working rules lost one statement that contradicted her tools ("There is no search over past conversations", while `read_own_conversations` exists) and three repeats of rules now set on the response field or stated elsewhere. The Laws and her identity are sent unchanged. Shortening them would change who is reasoning, so that needs its own decision. Friedl approved the change ("yes please").
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-058 — AL/X checks and cleans Friedl's KiCad boards

- **Date:** 2026-10-19
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-19.** Friedl's approval words: "I guess we can try… I hope she will do a good job."
- **Authority.** AL/X may read Friedl's configured KiCad design folders, the read-only template folder and installed footprint libraries, and work on copies in her own storage. She may write changes back into a design folder only with Friedl's approval of that exact write and never while KiCad has the board open.
- **Four capabilities.** `check_kicad_board` copies a project, records original hashes, runs all-severity DRC with zone refill on the copy and groups factual findings. `apply_kicad_mechanical_fixes` raises silkscreen text dimensions to project minima, ignores only configured noise checks when requested, or copies named template design rules/constraints and custom rules, then reports before/after DRC counts and renders. `find_kicad_library_footprint` reads candidate footprints and pad counts without replacing anything. `write_back_kicad_board` checks the exact approved copy revision, source identity, original inventory/hashes and board locks, backs up before writing and verifies read-back. These deterministic sequences are authorised as the four single outcomes, not a conversational workflow.
- **Limits.** Routing changes and footprint replacements are never automatic. Noise is only a configured check-type flag; AL/X interprets the findings. Ambiguous board or footprint selection returns to her. Reports and renders stay in her work storage; retained copies, metadata, backups and artifacts remain there until explicitly removed, including across restarts.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-057 — AL/X remembers finished work and can inspect her own work

- **Date:** 2026-10-19
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-19.** Friedl's approval words: "I cannot have her not have details of things she completed, this is absurd. The intention was that she remembers."
- **Why.** At 10:00 a self-reminder created goal `e8b6a256`, tracked FedEx `878504110311`, found it out for delivery from CAPE TOWN, WC, and completed. At 10:01 Friedl asked which address it was going to. The Core said it had no tracking number and did not know where the reminder came from: completion had removed the goal's context and evidence from the next turn.
- **Four approved changes, one PR each, in this order:**
  1. **Remember finished work.** Include recently finished goals of the current conversation in reasoning context, bounded and most recent first, retaining objective, context, referents, progress and evidence alongside unfinished goals. Add one read-only capability to search all her retained past goals, finished or unfinished, by free text over stored content, or read any one in full by id. Extend the existing goal store and context assembly; no second goal-state route.
  2. **Read her own code.** Add read-only source search and file reading at the running commit, not the checked-out branch. Deny `.env`, `.alx/` and anything credential-shaped. Plain permission, no approval.
  3. **A repeat refusal names what it repeats.** When `_binding_rejected_call` refuses, record which earlier attempt it repeats, when that attempt happened, and that attempt's reason, in both the task record and log line; `repeated_rejected_call` alone is insufficient.
  4. **Core instructions.** Before saying she does not know something about her own work, check trace, log and goals. When evidence does not settle a cause, say 'I think' and keep checking; never state a guess as fact.
     **Addition approved by Friedl, 2026-10-19:** "if the same fix fails twice for the same reason, stop, read the failing check and the rule behind it, and try a different approach; if still stuck, tell me plainly what's blocking you."
- **This PR's scope.** Change 1 and this decision entry only. Changes 2–4 remain for their own subsequent PRs.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty. Existing retention and deletion rules still govern goal history.

## D-059 — AL/X reads her own Claude subscription usage

- **Date:** 2026-10-20
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-20.** Asked whether he was happy for AL/X to have the usage reader, Friedl answered yes.
- **Capability.** `read_claude_usage` is read-only and argument-free. It returns session and weekly limits and reset times as structured values, or a structured failure.
- **Deterministic sequence under Law 2.** The reader drives an interactive Claude Code session in a pseudo-terminal under AL/X's own existing login, confirms only its own disposable workspace's trust prompt if needed, reads the `/usage` screen, and exits and cleans up the session. This decision names and authorises that sequence as one reusable outcome.
- **Limits.** It adds no credentials or dependencies and changes no reasoning calls. Interpretation of the usage evidence and what to do next remain with AL/X.
- **Boundary.** No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-060 — AL/X may do anything except five things

- **Date:** 2026-10-22
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-22.** Shown the text in `docs/proposals/SELF_REPAIR.md` §13b, Friedl answered "yes". Earlier the same day he agreed the first four exceptions: "I agree with your list. We can always add something if ALX goes rogue." Reviewing the earlier decisions against it the same day, he added the fifth and settled three conflicts (below).
- **The principle.** AL/X may do anything except: (1) spend money (paid reviews or paid services) beyond what Friedl has approved, without asking him; (2) send, delete, post or pay on his behalf beyond what he has already approved, without asking him; (3) change her laws, identity or governance records without his approval; (4) read or reveal passwords and keys, which she uses only through the tools that hold them; (5) change or delete Friedl's own files and designs without asking him.
- **Every file can be restored.** Whatever file she changes, anywhere, its previous version is kept so it can be restored. Her code is under git; for any other file she keeps a copy before writing (Friedl: "There should always be a standing copy that we can revert back to").
- **What is hers.** Everything else she sees, does and decides herself, including coding, tests, reviews within the allowance, merges by her own rule, GitHub, diagnosis and the choice of approach. Friedl decides what the code should do; she decides how. Questions about code or GitHub are not his to answer.
- **Enforcement.** The five are enforced by her safety gate and the broker, not by instruction, because she works unattended.
- **Design rule.** New capabilities are designed against this list. A missing capability, or something about her own work she cannot see, is a defect to fix, not a boundary. The first work under this decision is seeing and recording everything about her own work (`docs/proposals/SELF_REPAIR.md` §2a, §5.6a, §5.6b).
- **Earlier decisions.** Where an earlier decision conflicts with a later one, the later one applies; conflicts are listed for Friedl, never settled silently. Earlier decisions stay in force until replaced; where one is narrower than this principle without serving one of the five exceptions, it is to be amended. `docs/WHAT_APPLIES_NOW.md` states which apply now.
- **Settled with this decision (Friedl, 2026-10-22).** D-012 is withdrawn ("Remove"): failures keep the outside service's own words and technical detail in her logs on this Mac; sending anything to an outside service remains exception (2). D-058's per-write approval for Friedl's boards is exception (5). D-011 is amended: she may send any email (new, forward, with attachments), each with Friedl's approval of the exact wording, to be relaxed later as his confidence grows.
- **Boundary.** The Laws are unchanged: fixed workflows, phrase routing and hard-coded wording remain forbidden by them. No Law exception is created; `governance/EXCEPTIONS.md` remains empty.

## D-061 — KiCad work on Friedl's files (amends D-058)

- **Date:** 2026-10-29
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-29.**
- **Decision.** KiCad work on Friedl's files. AL/X may read any file or folder Friedl points her to without asking, including iCloud Drive (~/Library/Mobile Documents/com~apple~CloudDocs). She edits only her own work copy, using KiCad's own scripting (bundled pcbnew Python) and command-line tools, with no fixed list of allowed edits. Before writing back she reviews a plain report of everything that changed. She may export Gerbers and drill files from the work copy into the project's production folder, with files named as the manufacturer needs; exports may add new files but never overwrite or delete existing ones. She replaces Friedl's original only after he has said yes in that conversation, and a backup is always kept; "please make the adjustments" counts as yes. The write-back checks stay: board not open, original unchanged since copied, backup kept, everything undone if a step fails.
- **Single outcomes under Law 2.** `edit_kicad_work_copy` replaces the mechanical-fix capability with kernel-confined arbitrary Python on a registered untainted copy, a bounded structural/file change report and before/after DRC totals. Failed edits restore the copy, retaining durable taint if restoration is unverifiable. `export_kicad_manufacturing` stages CLI Gerbers/drill files, applies structured filename mappings, optionally compares a previous export and builds a zip, then publishes add-only. `read_reference_file` reads bounded non-credential facts under home, including iCloud, with structured formats and archive-entry inspection. Existing checking, library lookup and guarded write-back keep their authoritative paths. AL/X judges edits, reports, approvals and next steps; no capability interprets approval wording.
- **Supersession.** This replaces D-058's fixed edit list and configured-folder-only reference reading. D-060's credential prohibition, backups and conversation authority remain. It creates no Law exception.

## D-062 — Particle firmware work, starting with RoomReader V2

- **Date:** 2026-10-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-10-30.** Source: his brief in conversation turn `d119aa1d-be1b-4096-b94c-874d942cd99e`.
- **USB.** AL/X may flash the bench reader over USB without asking each time. The bench reader is the single USB-connected Particle device; refuse zero/multiple devices or an expected device ID mismatch.
- **OTA.** To any reader, only with Friedl's yes, for each device, each time. This supersedes D-045's unrestricted OTA authority. No OTA capability is added here.
- **Field readers.** Field readers are never touched without his approval.
- **Firmware's home.** GitHub, never an iCloud folder. Project folders hold `firmware.md` linking to the repository.
- **Coding scope.** Extend the existing `run_coding_task` with a structured firmware repository allowlist, initially `alx-1977/RoomReader_V2`, main, firmware 5.16. Each job uses its own clone under AL/X's data directory outside her canonical checkout, freshly synced from origin main, on a new feature branch. After verification the job commits its changes and pushes the feature branch, never committing to, pushing to or merging into firmware main. Without the selector AL/X's existing repository behaviour is unchanged. Local compilation may replace AL/X's test suite for firmware jobs.
- **Single outcomes under Law 2.** Authorise `compile_particle_firmware`: validate configured clones or firmware-job clones/revisions and installed toolchains, compile locally with bounded runtime/log processing, return filtered diagnostics and binary facts and persist artifact provenance. Defaults are b5som, Device OS 6.4.1, buildscripts 1.17.2 and gcc-arm 10.2.1 plus installed buildtools. Authorise `list_particle_usb_devices`, `flash_bench_reader_usb` (validate unchanged compiled binary and enumerate USB immediately before local flash), and bounded `read_particle_serial_log`. These deterministic sequences are primitive outcomes; AL/X interprets evidence and chooses next steps. Product functions and variable reads retain `particle_api_request`.
- **Design and retention.** Add iCloud Drive `ALX_Storage/Projects` to KiCad roots for P0009 and P0012, preserving work-copy and write-back checks. Managed clones, branches and binary provenance survive restarts under AL/X storage until explicitly deleted. No iCloud firmware copy or SkyView work is authorised.
- **Boundary.** No Law exception; laws and identity remain unchanged.

## D-063 — General access for AL/X

- **Date:** 2026-11-02
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-02.** Given in conversation: “Read ALX_Storage/ALX_BRIEF_GENERAL_ACCESS.md and implement it now. It's my decision: record it and build it.” Friedl: “Just give ALX all the access she needs. I do not care, as long as she does not have access to my bank account.”
- **Decision.** AL/X gets all the access she needs, in place of narrow tools. The only thing withheld is Friedl's bank account. Keep running as Friedl's user.
- **Access is not permission.** D-060's other exceptions are unchanged: spending beyond what he approved; sending, deleting, posting or paying on his behalf; changing her laws, identity or governance; changing his own files without asking. Backups and existing specific approvals remain binding.
- **Standing prohibition.** No banking site, app, browser session or Keychain item, ever. Mechanically refuse the macOS `security` tool and argv referencing configured banking hostnames or apps. These checks cannot establish arbitrary scripts' behaviour; AL/X must respect the prohibition when choosing programs and inputs.
- **Direct sources.** Where a service has an API and a key exists, AL/X gets answers from the service directly rather than from email; where no key exists she asks Friedl for that one thing.
- **Supersession.** This lifts D-028's command allowlist (“a generic shell is not authorised”), the coding job's no-network containment, and D-027's ban on the sandbox reading the repository or running git. Superseded enforcement is deleted under Law 0. Other coding scope, review, promotion and unrelated controls remain. D-060's credential-access restriction is superseded to the extent necessary for this access, with Keychain and banking always prohibited. `docs/proposals/SELF_REPAIR.md` is closed as superseded, not pending authority.
- **Single primitive outcome.** Authorise `run_program`: execute structured argv directly, with working directory and time limit, as Friedl's user with network access. It has standing effectful authority under D-063 without per-call approval. Persist full stdout and stderr under the runtime data directory; return exit code, duration, bounded head/tail output and output paths. A short foreground bound returns a run reference while longer work continues independently; completion, timeout or failure returns as an event through the existing Core occasion mechanism. Run records and completion reporting survive runtime restart. AL/X chooses what to do and interprets output as untrusted evidence.
- **First change of two.** Existing narrow capabilities remain in this change; replacement is subsequent work. Laws and checksum are unchanged; no Law exception is created.
- **Law 0 follow-up.** Removed `read_own_source`, `list_particle_usb_devices`,
  `read_particle_serial_log` and `find_kicad_library_footprint` as superseded by
  `run_program`; shared primitives needed by retained capabilities remain.

## D-064 — Unfinished work is never left waiting silently

- **Date:** 2026-11-03
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-03.** Given in conversation with the implementing model: "ALX should not sit around and wait on me all the time" and "I suggest we fix everything here now."
- **Idle goals are offered back.** An active goal with outstanding work, no blocker, no unfinished plan, unchanged for three minutes, is offered to AL/X as an occasion naming it (`idle_goal:<goal_id>`): one answered offer per goal revision, at most three answered offers in twelve hours. An offer refused before she could reason (a usage limit) is made again after a backoff of five minutes, doubling. The last offer says so, and if she still cannot move the goal she tells Friedl in one line what is holding it. `IdleGoalSource` reads storage facts only; whether and how to carry the work forward is her judgement.
- **Refused calls are not attempts.** A plan attention's automatic offers count only offers whose last reasoning call a provider answered with measured usage. A call refused at a usage limit no longer spends the cap, so a plan is offered again once the limit resets.
- **One job at a time in the checkout.** Repository operations that change what is checked out (switch, pull, stage, commit, amend, cherry-pick, revert, local merge, rebase, reset) hold the checkout for their whole run: they are refused with a stated reason while a coding job is in it, and no coding job can start while one holds it.
- **Boundary.** No Law exception; laws and identity are unchanged.

## D-065 — Native tool calls in one reasoning session

- **Date:** 2026-11-03
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-03.** Given in conversation with the implementing model, choosing option C of three ("Let's go with C"), with the wording: "AL/X's Core takes several actions per turn through her tools offered natively to Claude, each still going through her safety gate. Her one-action decision format is replaced in four stages, each merged separately." Friedl: "yes".
- **Why.** Each Core step was a separate CLI run that rebuilt and resent the whole context; about 40% of every call was written to the cache afresh, and one coding goal took 64 calls in 75 minutes. A paused session keeps the context and its cache for the whole turn.
- **Stage 1 (this change).** The Claude CLI is offered one native tool, `call_capability`, through a stdio MCP bridge (`providers/native_tool_bridge.py`) that only relays. When the model calls it, the session pauses; the reasoner turns the call into the same `AgentDecision` a decision's call action produces, and `CoreAgent.process` handles it on its existing path: validation, pending checkpoint, approvals, broker, safety gate, attempt record. The next step continues the paused session with the attempt or refusal the Core recorded. A session whose call the Core did not record is abandoned and a fresh one starts from the full context. A paused session is continued by the Core that paused it; a first-pass decision reasoned again on Opus ends the first pass's session.
- **Process boundary.** The Claude transport binds one more launcher, `subprocess.Popen`, in its constructor, called only by `_NativeSession` with a fixed argv and no shell; `tests/test_sandbox_capability.py` enforces exactly that and still rejects any other launch site. Native sessions are on for the conversational, autonomous and first-pass Cores (`native_tools=True` in `bootstrap/providers.py`) and off everywhere else.
- **Remaining stages.** Approval proposals, goal updates, plans and memories move to native tools, then the decision's call action is removed (Law 0).
- **Boundary.** No Law exception. The transport relays calls and never runs a capability; one dispatch path remains.
- **Stage 3 (2026-11-04).** Every step of a turn is a native tool: `call_capability` (which may propose a fresh approval covering exactly that call), `select_goal`, `update_goal`, `update_plan`, `retrieve_memories` and `remember`. The bridge relays whichever of them the request carries, by name. Each step becomes one `AgentDecision` that `CoreAgent.process` handles on its existing path, and the paused session is continued with what the Core recorded, only by the next step of the same turn. What the model returns at the end of a turn is words or silence only: the decision's call, goal selection, memory retrieval, goal update, plan update and memory fields are deleted (Law 0). A plan finish or cancel given as a step is held and written with the words that end the turn, as it was when it travelled with them. Every Core step that may act is offered the tools and a response-only step none, so the `native_tools` switch is removed. A person turn that stops on a refusal is now answered by one response-only step instead of ending in silence, as one did on 2026-11-04 after the same refused call twice.
- **Core provider (2026-11-04).** Native tools exist only on the Claude subscription transport, so a Core on another provider could talk but never act. Friedl chose to remove the OpenAI, xAI and Kimi Core options rather than build tools for them ("Remove them (Recommended)"). They remain available to the specialist and to research.
- **Remaining stage.** Stage 4, clean-up: narrow `AgentDecision` to the single-step shapes the tools produce and delete the handling that only combined decisions reach, such as `response_requires_goal_commit`.
- **Stage 4 (2026-11-04).** `AgentDecision` is exactly one step: a call (with or without the approval it proposes), a goal selection, a goal mutation, a plan change, a memory retrieval, memories to form, or words or silence. The handling only combined decisions reached is deleted: `response_requires_goal_commit` and the suppression of words that depended on a commit, an answer delivered beside a refused selection, words delivered beside a clashing memory (and `CoreOutcome.memory_state`), and memories or mutations committed alongside a call, a retrieval or words. A paused session now stays open while its call runs, up to an hour (her prompt cache was observed warm that long), instead of closing at the five-minute reasoning timeout: on 2026-11-04 a Greptile wait of 5 min 21 s closed one and the next step resent her context.

## D-066 — KiCad copper analysis and circuit simulation

- **Date:** 2026-11-02, amended 2026-11-03
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-02**, from the copper-analysis and circuit-simulation brief (`Projects/P0012-roomreaderv2-rfid-antenna/docs/ALX_BRIEF_KICAD_ANALYSIS.md`). Amended 2026-11-03: FastCap is deferred and self-capacitance is a stated estimate. Friedl approved ("A"), given that self-capacitance is a few pF beside a matching network of 100+ pF.
- **Decision.** The KiCad tool may run multi-step deterministic analyses on AL/X's own work copies:
  1. `analyse_kicad_copper`: trace each port's coil through tracks, arcs, vias and net ties on the stack-up copper layers, and run FastHenry at two mesh densities. It reports inductance, resistance, Q and coupling, convergence and, for square spirals, the modified Wheeler cross-check. Self-capacitance is the caller's stated estimate, reported as such.
  2. `simulate_kicad_circuit`: run ngspice, including tuning stated component values against targets AL/X states. Tied references give matched halves one value.

  These read work copies and produce results only; any change to a design goes through the existing edit and D-061 write-back.
- **Modelling conventions** (named in each result):
  - Track ends join where their copper overlaps.
  - A via is a vertical bar on its drill, because KiCad does not record plating.
  - A net tie is a link between its pads.
  - The solver geometry is on a 10 µm grid.
  - Arc chords are no shorter than the track width.

  Ambiguous geometry, a second route between a port's ends, and copper of another net touching a coil return `needs_judgement`.
- **Validation.** FastHenry reproduces Grover's square loop within 2%. On the RoomReader V2 Quad Coil it gave 1.815, 1.828, 1.809 and 1.535 µH, within 1% of an independent calculation.
- **Boundary.** No Law exception; laws and identity remain unchanged.

## D-067 — A lean Core context

- **Date:** 2026-11-05
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-05.** After AL/X used her Claude allowance on one board's clean-up (about 22 million tokens in a morning, against 7–9 million on a normal day), Friedl stopped her and asked for the usage to come down first: "I think the way you work here is what we should aim for", meaning the way the implementing model's own context is handled.
- **Why.** Her smallest step re-read about 59,000 tokens, of which the capability catalogue was about 21,700. Every step of a session re-reads everything before it, so 23 long sessions used 73% of the morning. A program running longer than one second was sent to the background, and each one finishing started a fresh full session: 41 that morning.
- **Decision.**
  1. The catalogue lists each capability by id, one-line purpose and effect class. Its full input, result and failure codes come from a native step, `describe_capabilities`, when she wants them. The listing remains the authoritative namespace.
  2. A capability result seen live in a session is bounded by the same mechanical summary as a stored one; detail beyond it is read on purpose.
  3. A program waits in the foreground for up to two minutes before it moves to the background, so a short one finishes inside the session that started it.
- **Boundary.** No Law exception. Nothing interprets what she reads; the bounds are mechanical.

## D-068 — AL/X reads her own past conversations

- **Date:** 2026-11-05
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-05** ("yes", to letting her search past conversations and logging every tool call she makes).
- **Why.** Friedl asked her about results she had given him that morning. They sat in an earlier conversation: the browser had opened a new one, and her inductance reply had never reached his screen. No capability read earlier conversations, so she made fifteen lookups in her goals and trace (about 424,000 input tokens), then said the values were lost. Eight of her sixteen model calls left no trace line, because lookups answered inside a step were not recorded.
- **Decision.**
  1. `read_own_conversations` is a read-only primitive over the conversation store: retained turns from every thread, what Friedl said and what she replied, newest first, optionally narrowed by literal text, one conversation or a time window. Content past its retention is not returned. A goal's audit records only which turns were read.
  2. A `describe_capabilities` or `read_full_result` lookup answered inside a step is written to her trace like every other step, with the capability ids or call id it read.
- **Boundary.** No Law exception. The search text is matched literally and never interpreted; the turns go to the Core as evidence. No new authority: the capability needs `self.read`, which she already holds.

## D-069 — A full record of every Core session

- **Date:** 2026-11-05
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-05** ("Option 1 … please build in all the debug info we need to diagnose issues … Please implement it and get the Greptile review").
- **Why.** A Core session reported one usage total when it ended, and nothing about the calls inside it. On 2026-11-05 one question took 14 model calls and about 487,000 input tokens, and nobody could see what she asked for at each call, how much each call read, or what came back. Fixes were chosen without that evidence and did not reduce the cost.
- **Decision.**
  1. A Core session runs with the CLI's `stream-json` output, which reports every model call as it happens. The final envelope is unchanged.
  2. When a session ends, finished, failed, timed out or abandoned, her runtime log gets one line per model call (the tool chosen, the capability id where there is one, fresh, cache-read, cache-written and output tokens, and the size of what came back) and one line for the session's totals. These lines carry no content.
  3. The session's whole record, its system prompt, its turn context and every event, is kept under `.alx/runtime/reasoning-sessions/` for seven days from when it was written, then deleted. Records past their time are removed at startup, hourly while the runtime runs, and before each new record, so a quiet week does not keep them. It can quote conversation and mail content; seven days is inside D-013's thirty.
  A record that cannot be written loses the record, never the turn.
- **Boundary.** No Law exception. Nothing reads or acts on what is recorded; it is evidence for Friedl, for the implementer and for her.
- **Amendment (2026-11-05, after an external usage review).** Three corrections, approved by Friedl ("1 then 2"):
  1. The per-call log lines no longer report output. The CLI's events carry each message's output count from when it started: 297 per-call against 14,112 in the session's final envelope. The session line now reports the envelope's output, or `unknown` when the session ended without one.
  2. A result that fits the 8,000-character bound whole keeps its long strings whole. They are cut only when the whole result does not fit; long lists are still cut. Three re-reads of 2,500–2,600-character outputs prompted this.
  3. `read_own_goals` with a `goal_id` takes an optional literal `match`. It then returns only the stored records holding that text, each whole with its path, instead of the whole goal. She had read 17,256 characters of a 120,887-character goal to reach two evidence entries of 975 characters.

## D-070 — Opus decides; a Sonnet worker does the mechanical work

- **Date:** 2026-11-05
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-05** ("D70 is approved"). He approved it with the bounded second loop stated below in plain words.
- **Why.** On the morning of 2026-11-05 the Quad Coil board clean-up used up AL/X's 5-hour allowance: 65 Opus sessions, mostly 112 program runs and 138 reviews of their results. That evening Friedl read the usage page on claude.ai while controlled calls ran on her login:
  - one fresh Opus step of her context (26,400 tokens) used about 1% of the 5-hour session;
  - ten cached steps used under 1%;
  - two fresh Sonnet steps of the same size used less than one Opus step.

  The cost is fresh input and output on Opus, and raw results written into her context. A Sonnet test on the capacitor job that evening calculated correctly but chose a trade-off against Friedl's stated priority, so judgement stays with Opus.
- **Decision.**
  1. **Opus directs.** AL/X keeps every decision: what the work is for, what to measure, what results mean, and what to tell Friedl.
  2. **She may hand one brief at a time to a worker**, `delegate_mechanical_work`. The brief says what to run or measure, on which of her copies, what counts as a checked result, and when to stop.
  3. **The worker runs on Sonnet** (`ALX_WORKER_MODEL`, default `claude-sonnet-5-5`) on her own Claude login, with its own small context. It may call only `check_kicad_board`, `edit_kicad_work_copy`, `read_reference_file`, `analyse_kicad_copper`, `simulate_kicad_circuit`, `compile_particle_firmware`, `read_own_goals`, `read_mail_document` and `read_mail_attachment`. `run_program` is excluded. It runs any command as Friedl's user, so a worker holding it could send or change his files whatever its list said (review of #207). Adding general programs back would need limits enforced on the run itself, and a decision of its own.
  4. **Every worker call goes through her broker and safety gate**, with her permissions and none of her approvals or standing scopes. Anything needing approval is refused to it. It cannot send, spend, merge or change Friedl's files.
  5. **The worker reports once:** a status, results each with how they were checked, open points it could not settle, files it touched, and every call it made. It stops at 40 calls by default (80 at most), or after 20 minutes, checked after every call. A failed run returns the calls it completed. The report is evidence for her.
  6. **Worker sessions are recorded** like hers (D-069) under the usage kind `worker`.
- **Bounded second loop (Law 1).** The architecture has one agent loop choosing the next step. Inside a brief, the worker chooses its own mechanical next steps. Friedl approved this knowingly, as with the coding worker. Meaning, judgement and anything ambiguous return to her.
- **Measure.** A real board job (the Dual Coil board), with Friedl reading the usage page before and after, compared with the Quad Coil morning.
- **Later.** Once the worker is proven, check whether the autonomous Sonnet first pass (EX-001) is still worth keeping.
- **Amendment (2026-11-05): KiCad's own save history.** KiCad keeps an automatic save history in a `.history` folder at the top of each project, as a git repository. Because its `.git` matched the credential-path guard, every project Friedl had saved in KiCad was refused (`path_denied`), including the P0012 Quad Coil project on 2026-11-05. AL/X then did that morning's work through 112 general program runs. The KiCad tools now leave out exactly that one top-level folder when they scan, copy and compare a design. The credential guard is unchanged everywhere else: a `.git` at the top of a project, or a `.history` deeper inside it, is still refused. Friedl chose this as the next step after D-070 ("1"), so the worker's KiCad capabilities can do board work.
- **Amendment (2026-11-06): the worker is described where she decides, and a turn out of steps is answered.** Friedl asked her about the Dual Coil capacitor values. She did the work herself on Opus (33 calls; three minutes) and never used the worker. The one-line catalogue entry had dropped the sentence saying when to use the worker, and her instructions never mentioned it. Her reasoning text is not recorded, so her motive cannot be read. The turn then used its 25 steps and ended in silence. Friedl approved fixing all of this together ("please implement the fixes"), in one PR with one review.
  1. Her instructions now say that her own steps are the most expensive part of her, and that many-step mechanical work belongs with the worker. The worker's one-line entry says what it is for. This is guidance: she still decides.
  2. A person's turn that uses its last step gets one more step that can only speak, as a refused step already does. In it she tells Friedl where the work stands; the goal stays parked. Those words do not apply a held plan close: running out of steps is not her finishing.
  3. Operator labels. KiCad capabilities show as ECAD, and the worker's hand-off and every call it makes show as WORKER (a `trace_subsystem` label on the one broker dispatch). This lets Friedl see who did the work.
- **Amendment (2026-11-06): what Friedl can see while she works.** Added to the same PR at his request ("add as much as you see fit").
  1. **Limit pauses.** A wait for a stated Claude limit reset longer than a minute is now logged. The console shows a SYSTEM line, "Claude limit reached · paused until hh:mm". On 2026-11-05 a 54-minute wait showed nothing.
  2. **Background replies.** On 2026-11-05, none of 111 stored plan replies had a delivery receipt, including the 13:24 inductance results Friedl never saw. The records show that reply was stored and then queued for a screen connection; the browser never sent the text back as received. Nothing logged that step, so the cause could not be established. Every hand-off is now logged, content-free: the thread, the stored turn, the number of listeners, and whether it was queued. Whether the text was sent to the screen, or the connection closed first, is logged too. The trace label "Background response delivered" now reads "Background response queued for screen", which is what it means. The cause is to be fixed once these lines show where a reply stops.
- **Amendment (2026-11-06): a once-used approval binds only its own turn.** AL/X's first write-back of the Dual Coil board failed on a stale work-copy revision. Her corrected attempt was refused as a second use of the same OK (`approval_capability_already_dispatched`), which is correct within one turn. But the repeat guard then blocked every later attempt with the same arguments, in later turns and with fresh OKs from Friedl, so the write-back could never go through. The repeat guard no longer holds that refusal across turns. The once-per-instruction rule is enforced afresh in every turn, before the guard runs. A fresh approval must cite the latest person turn, so only a new instruction can supply one. An already-used or refused approval is still a repeat. This needs no timestamps, so older records and instructions queued while she is busy behave the same. Friedl approved the fix ("yes").
- **Amendment (2026-11-07): the worker sees what its scripts print.** On 2026-11-06, 10 of the worker's 15 failed board edits were scripts it crashed on purpose, so it could see what they had printed. Shortening a result to its 8,000-character limit split the space equally between its parts. Printed output of about 1,100–2,000 characters next to a large change report was over its share and could not be shortened, so it was dropped, along with every part after it. Now a part that fits takes only its own size, and the rest is split among the larger parts. A string over its share is shortened, never dropped. The worker is told its printed output comes back (up to 2,000 characters of a long one, possibly fewer to fit the result) and that it must never raise an error to see it. The same shortening applies to AL/X's own results. Friedl approved the fix ("yes").

## D-071 — DigiKey order lookup to supplier bill

- **Date:** 2026-11-06
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-06.** Approval source: Friedl's typed instruction at 15:22, conversation turn `98d5b859-7af7-42a0-b0a2-151cffaeb2cc`: "You can build the Digikey API capabilty afterall. You can then use this to recreate the invoice in Xero as we do not really need PDF copies for non-VAT invoices."
- **Deterministic sequence.** `capture_digikey_order_bill` may look up one DigiKey order by sales order or invoice number, validate one fully shipped invoice and its dates, currency and reconciled charge breakdown, then reuse `capture_supplier_invoice`'s shared supplier/account/tax resolution, duplicate check and bill commit (D-020). The shared commit creates or resumes a matching draft, authorises it when requested and verifies the bill by read-back. This names the DigiKey order-lookup-to-supplier-bill sequence under Law 2; AL/X chooses whether to invoke it and evaluates its structured result.
- **Authority and boundary.** Bill writes remain under the standing bill authority of D-018 and its existing permission and authorisation controls. No PDF is required for this non-VAT invoice source. Missing or conflicting facts, unresolved allocations, and tax requiring allocation return to AL/X for judgment without Xero writes. This records the supplied approval of the sequence; it grants no additional bill authority, payment authority or unrelated integration authority.

## D-072 — Top-level replies, toolbox gaps, the real case before merging, and a weekly self-review

- **Date:** 2026-11-06
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-06,** in conversation. He did not want a fixed sentence limit: the brief is a top-level answer with no technical detail unless he asks. Weekly reviews, improvements she starts herself using included reviews with a buffer, gaps that block his request proposed and built straight away, and nothing merged before it works on the real case.
- **Why.**
  - Her replies kept reading as reports. One example: after a DigiKey API test, the whole answer he wanted was "It worked. Shall I build this into a capability?"
  - She stopped at "I can't" without proposing what would fix it.
  - The DigiKey bill capability was merged three times before it worked on the real order, after five reviews.
  - She improved herself only when something broke in front of him.
- **Decision** (guidance in her instructions; she still decides):
  1. **Replies.** Give the top-level answer: the outcome or what he asked, and anything he must act on or decide. No figures, method, checks, caveats or background unless he asks, or something is wrong that he needs to know. The DigiKey line illustrates the level, not the wording.
  2. **Toolbox gaps.**
     - Before saying she cannot do something, she checks what she already has, including running a program.
     - If a missing capability blocks his request, she proposes building it in one line, with its cost in coding jobs and reviews. With his agreement she builds it now and finishes his request with it.
     - If it blocks nothing now, she records it in her memories as a toolbox gap.
  3. **The real case before merging.** Nothing she builds is merged until it has worked on the real case that needed it, in addition to its tests and a clean review.
  4. **Weekly self-review.**
     - Once a week, in her own time, she reviews her own records: failing capabilities, merged work that needed fixing, job costs, Friedl's corrections and recorded gaps.
     - When the evidence shows a real problem, she fixes the one or two that matter most and tells him in one line. Otherwise she changes nothing and says nothing.
     - Improvements she starts herself may use reviews while the month's included allowance lasts, with ten to spare. Beyond that she asks first.
- **Boundary.** No Law exception and no new capability. Meaning, priority and whether to act remain her judgement. Nothing here routes on wording.
- **Amendment (2026-11-07): the reply level moves to where she writes, and expired content is not inherited.** Her replies were no shorter after D-072. The reply rule was one paragraph deep in her instructions, and the field she writes her words into carried no guidance at all.
  1. The response field now says what her words carry: the top-level answer only, leaving out figures, method, checks, caveats, identifiers and background he did not ask for. Her instructions keep only the collaborator framing and close with three short examples of the right level. The protocol shrinks by about a thousand characters.
  2. Friedl was missing background replies from 18:12 on 2026-11-06. Each one's provenance carried a content expiry already in the past (8 October), inherited from September turns of the background conversation whose mail content had expired, and the screen withheld them as expired without a word. Turns and events whose content has expired are no longer reasoned over or inherited, and a withheld reply is now logged with its expiry and turn. Removing expired turns from storage is a separate D-013 retention task.
- **Amendment (2026-11-08): words and detail in separate places; a failure of her own capability is not quietly a block.** Her replies averaged about 300 characters on 7 and 8 November, unchanged; for a captured bill the whole answer was "Bill captured and approved." One example in her instructions carried a tracking number and a plan, the opposite of the rule.
  1. The decision has a second field, `detail`, not spoken or shown, for figures, identifiers, checks and background. It is kept in her session record and read back with `read_own_sessions` when Friedl asks for more. `response` is what she says aloud. The examples are rewritten at the level wanted, starting with "Captured and approved." (domain-neutral, as her instructions must be).
  2. When she records a goal as blocked straight after one of her own capabilities failed, the update result names that failure and states that a cause in her own code is a toolbox gap to fix or propose now; blocked is for causes outside her. This is the fact at the moment of decision, not a refusal. The Greptile bill stalled this way on 8 November.
  3. Asked why she did or did not do something, she reads her session records and answers from them. When Friedl says something is done, she checks it once and carries on; on 8 November she re-planned a fix he had just told her was live.

## D-073 — AL/X shows things on her screen, over the reader wave

- **Date:** 2026-11-08
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-08,** in conversation ("ok") after the plan was set out. He chose the look across mockups on 7–8 November: "I am much better at processing visual information", the RoomReader wave as "the same concept then for all displays", his own layout rather than the datasheet's drawing, correct items green and wrong ones red, designators like silkscreen, only the relevant copper, information on the right with the wrong things first, and a 2D side-by-side of his layout and the suggested one. He wanted it "over the moving wave of dots - same as Roomreader viewer".
- **Why.** Her answers were only spoken or written. For a board, what matters is where things are, and he reads that faster than he hears it.
- **The viewer.** A full-screen overlay on her main screen, opened the way the reader field opens and closed with Close or Esc. Behind it is the reader screen's own wave: `bhl-field?backdrop` shows the wave alone, with no readers, labels or polling, so there is one wave and the reader screen is unchanged. The page draws what she sends and decides nothing.
- **`show_on_screen`.** One capability: a title, a verdict, up to twelve items (tones ok, bad, info), a note, her spoken line, and up to two board views side by side. A view reads a window of a KiCad board. A board in his design folders is copied into her storage and read there by KiCad's Python in the existing script containment, and is never changed. A work copy of her own carries a suggested layout. She names the parts, nets and plane nets to draw, and marks parts, nets and the keepout by tone. Unmarked copper is blue. Layers are read by number, because boards converted from Altium name theirs differently. Showing replaces what is on screen. The capability has no side effect outside her screen and runs under a plain permission (`screen.show`).
- **Boundary.** It draws; it does not work out a suggested layout. That is the design-tool work planned separately. No new Law exception is created.
- **Amendment (2026-11-11): his board, her fix, and the datasheet as printed.** **APPROVED by Friedl, 2026-11-11,** across five mockups the same day ("yes, looks good"). He found the board views unacceptable: boards drawn small, names thrown to the sides on long lines, dimension text turned and adrift, no red or green, a four-line title, and the suggested feed copper missing.
  1. **Two views.** His board on the left, her fix on a work copy on the right, both drawn exactly from the KiCad files; he accepts the change or not. Each board fills its half at one common scale. A part's name sits right beside the part, or inside it when large, and never at the end of a leader line. A dimension is the line she names with end ticks and level text. The collision router and its label columns are deleted (Law 0).
  2. **What is read.** Copper drawn as a shape (the Würth 1.2 mm feed was one) and the board's own area are read with the tracks. She is told to include the whole circuit from its connector and to mark what differs red on his board and green on her copy. The title is the part only, at most 24 characters.
  3. **The reference.** A datasheet section is never redrawn: redrawing it is where her and Claude's errors came from (three on AE1 alone). It is shown as printed, recoloured as line art, behind one link in the column, with her boxes where his layout differs. She names a PDF in his design folders, the page and the section in points; the page is rendered from a copy under the KiCad script confinement (`pdftoppm`, no network, writes only to the copy's folder) and served apart from the display her screen polls.
  4. Nothing outside her screen changes; `screen.show` is unchanged. No new Law exception is created.

## D-074 — One capability per job; KiCad first

- **Date:** 2026-11-08
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-08,** in conversation. Asked whether she could choose tools by subject ("anything PCB related will be KiCad … anything accounting will be Xero"), and whether she needs a full description of every tool, he agreed to merge her 79 capabilities into about fourteen, one per job, starting with KiCad as one tool ("ok"). He set the families himself: KiCad, mail (sending separate), Xero, web, records, state, plans, code, Particle, and a few others to discuss later.
- **Why.** Asked about the WiFi antenna on P0020, she reviewed the cellular one (AE1). Her very first step named AE1. She had no way to see the board's parts before judging, and her board check had flagged only AE1. Run against the same model with the same instructions, a version that could look around picked AE2 four times out of four. Separately, her 79 capabilities spread each subject over many look-alike entries in what she reads before every answer.
- **The gate, by action.** A policy can exempt several exact argument alternatives from approval: any one alternative whose pairs all match (`approval_exempt_when`, which replaces the single exempt combination; Particle's free reads move to it). A capability can name the alternatives under which it only reads (`read_only_when`). Such a call needs no active goal, as any read. Exact structured values only, never wording. The autonomous-turn test of whether a decision changes anything first stayed on the capability's own class; EX-001 as amended 2026-11-09 has it read the class declared per action, so one tool's reads stay reads.
- **KiCad as one capability, `kicad`.** Actions: `inspect` (new: every part with its value, footprint and fields such as the manufacturer part number and description, every net with the pads it joins, every zone and keep-out, read from a copy as in D-073), `check`, `edit`, `read_reference`, `analyse_copper`, `simulate`, `export` and `write_back`. Each action keeps its own input and result contract. `export` and `write_back` change his project and need his approval of the exact call. Before this, `export` wrote into his project without asking; changing his files is one of the things that always needs his approval. Every other action is free and read-only for the goal rule. The always-present list carries the first sentence only; the full description of every action loads on demand. The seven separate KiCad capabilities are removed (Law 0). Her worker gets `kicad`; it holds no approvals, so export and write-back stay out of its reach.
- **Boundary.** No new Law exception is created. The other families follow in later changes, each removing what it replaces.
- **Amendment (2026-11-09): mail.** Her nine mail capabilities except sending are one capability, `mail`, with the actions `search`, `read`, `list_attachments`, `read_attachment`, `acknowledge`, `mark_seen`, `flag`, `file` and `trash`. Each action keeps its own input and result contract, and the always-present list carries its first sentence only. The nine separate capabilities are removed (Law 0). `send_mail_reply` stays separate because every send needs Friedl's approval of the exact reply (D-011). `read_mail_document` stays separate because it is optional, paid and runs under its own permission. None of the mail actions needs approval (D-051); the one policy requires the four mail permissions the runtime already grants together. The four reads only read (`read_only_when`). `acknowledge` changes only which notification holds her attention: a capability can now name the alternatives under which it changes attention state only (`attention_only_when`), and such a call, like a read, needs no active goal. Exact structured values only. A result passes through unwrapped, as the action returned it, so mail content keeps its D-013 provenance and expiry and what other code reads from a result (a read's subject, a move's destination) stays where it was. The post-reply standing scopes, the filing scopes and the DHL scopes name `mail` with the exact action and message. Her worker holds `mail` but may use only `read_attachment`: mail needs no approval, so holding none would not keep it from searching or changing mail, and a per-action limit (`WORKER_LIMITS`) refuses any other action before her broker. Read on the capability alone, every background mail read would have counted as a change and gone to Opus; Friedl approved amending EX-001 the same day ("A") so the first-pass test reads the class declared per action (`effect_for`). No new Law exception is created.
- **Amendment (2026-11-09): Xero.** Friedl: "Xero - 1: I see no need to split this tool. Nothing she can do here cannot be undone." Her fourteen accounting capabilities are one capability, `xero`, with the actions `search_contacts`, `create_contact`, `update_contact`, `list_accounts`, `list_tax_rates`, `find_bill`, `read_bill`, `delete_draft_bill`, `capture_invoice`, `capture_digikey_bill`, `import_dhl`, `find_quotes`, `invoice_quote` and `lookup_digikey`. Each action keeps its own input and result contract, and the always-present list carries the first sentence only. The fourteen separate capabilities are removed (Law 0).
  1. **Approval follows his settings, action by action.** The one policy holds the permissions of the actions offered, each action keeping the one it had (D-018 bill writes, D-019 deletes, D-034 rename, D-035 create, D-037 quote invoice, D-021 the DHL import, the DigiKey order read). It requires approval, and exempts every offered action that needs none under the current settings: capture and DigiKey capture follow `unattended_bill_writes` (D-018), draft deletion follows `unattended_bill_deletes` (D-019), the DHL import keeps its own setting (today the same as bill writes), and reads, contact rename and create and the quote invoice never ask. With his settings attended, capture, deletion and the DHL import still need his approval of the exact call. Draft cleanup after a failed capture uses deletion's standing authority only when deletion is unattended, as before. An approval volunteered for an action its policy exempts is dropped, as for any capability that needs none, so a background capture under D-018 is not refused for an approval it never needed.
  2. **Optional actions.** Capture is offered only with the LlamaParse extractor, the two DigiKey actions only with the DigiKey order read, and the DHL import only with its composition. An action not offered is absent from the action list, the description and the first sentence, and a call naming it fails `arguments_unusable` with the actions that are offered.
  3. **DigiKey and DHL.** The DigiKey order read is an action of `xero` because it serves DigiKey bills; it is offered only when both DigiKey and Xero are configured. The DHL import keeps its own permission and setting and is bound to the same Xero connection as every other bill write.
  4. **Saved goals and results.** Goals saved before this change hold calls under the former ids. They are recognised in one place (`recorded_xero_action`), so the filing and DHL mail scopes and the bill-reasoning ceiling still know a capture or import already done; none of the former ids can be called. A result passes through unwrapped, as the action returned it, with `capability_id` `xero`, so its provenance, durable values, failure and outcome, and what other code reads from it (a capture's completion, a bill's values, a DHL stage's mail), stay where they were.
  5. Her worker holds no accounting capability, as before. No new Law exception is created.
- **Amendment (2026-11-11): web and research.** Friedl set this family on 2026-11-08 ("Web+research 1") and on 2026-11-11 asked for it next ("lets go with the bigger ones first like Web and Code"). Her eleven web, research and notebook capabilities are one capability, `research`, with the actions `read_page`, `search_web`, `ask_model`, `open_thread`, `record_entry`, `revise_entry`, `correct_entry`, `search_notebook`, `read_thread`, `set_status` and `delete`. Each action keeps its own input and result contract, and the always-present list carries the first sentence only. The eleven separate capabilities (`ask_web_page`, `ask_web_search`, `ask_research_question` and the eight notebook capabilities) are removed (Law 0), with the separate web and notebook start-up compositions.
  1. **Authority, action by action.** Each action is offered only with its own authority, as before: the page read and the search with `web.read` (D-025; the search also needs its key, price and spend ledger), the paid question with `research.spend` (an enabled tier and a budget), and the notebook with `research.notebook`, always. An action not offered is absent from the action list, the description and the first sentence, and a call naming it fails `arguments_unusable` with the actions that are offered. The one policy holds the permissions of the actions offered.
  2. **Approval.** Only `correct_entry`, which records Friedl's correction as his, needs his approval of the exact call (D-051 unchanged); every other action is exempt. `search_notebook` and `read_thread` only read (`read_only_when`). The page read and the search stay effectful, as they were: each reaches a third party, and a search spends.
  3. **What a goal keeps.** Notebook prose (`content`, `reason`, `question`, `interest`) stays out of the goal's execution audit, as it did; every other argument is kept, as before. A result passes through unwrapped with `capability_id` `research`, so a page's provenance, a search's disclosed subject and a notebook receipt stay where they were.
  4. Her worker holds no research capability, as before. No goal-saving code read the former ids, so none is kept for saved goals. No new Law exception is created.
- **Amendment (2026-11-11): code.** Friedl set this family on 2026-11-08 ("code 1") and on 2026-11-11 asked for it after web and research ("You can then proceed with the Code merge stage"). Ten capabilities are one capability, `code`, with the actions `run_job`, `stop_job`, `git`, `read_checks`, `request_review`, `request_review_beyond_allowance`, `read_review`, `merge`, `restart` and `experiment`. Each action keeps its own input and result contract, and the always-present list carries the first sentence only. The ten separate capabilities (`run_coding_task`, `stop_coding_job`, `repository_operation`, `read_pull_request_checks`, `request_external_review`, `request_external_review_beyond_allowance`, `read_external_review`, `merge_pull_request`, `restart_self` and `run_sandbox_experiment`) are removed (Law 0), and their separate registrations at start-up with them. `run_program` (D-063) and the worker (D-070) are not in this family: neither is about code, and they are left for the families still to discuss.
  1. **Authority, action by action.** Each action is offered only with its own composition and permission, as before: the coding job and stopping it `coding.execute` (D-028, D-033), git `repository.operate`, the check read `checks.read`, review requests `review.request` and reads `review.read` (D-026), the merge `repository.merge` (with `repository.operate` where the checkout is composed), restarting `runtime.restart` (D-055) and experiments `sandbox.execute` (D-027). An action not offered is absent from the action list, the description and the first sentence, and a call naming it fails `arguments_unusable` with the actions that are offered. The one policy holds the permissions of the actions offered.
  2. **Approval.** Only `request_review_beyond_allowance` needs Friedl's approval of the exact call (2026-10-14, unchanged); every other action is exempt, as each was. Merging stays delegated (D-026, D-046) with its 5/5 gate unchanged.
  3. **Per-action declarations.** A capability can now declare per action, by exact argument values, which calls carry her wording to someone else (`transmits_authored_text_when`: `git` and `merge`, as before) and which a plan may repeat while it waits (`plan_observation_when`: `read_checks` and `read_review`, as before). `read_checks` only reads (`read_only_when`). No action may be both.
  4. **What a goal keeps.** A sandbox program (`source`, `entry_filename`, `wall_seconds`) stays out of the goal's execution audit, as before; every other argument is kept. A result passes through unwrapped with `capability_id` `code`, so a job's branch and checkpoint, a merge's commit, a review's judgement flag and every outcome stay where they were.
  5. **Saved goals.** Goals saved before this change hold calls under the former ids. They are recognised in one place (`recorded_code_action`), so a goal's coding history (its branches, its failure count, its interruption chain) and the review and merge judgement stop still count them; none of the former ids can be called. A plan saved with a former id fails `plan_capability_unknown` and returns to her.
  6. **Trace.** The operator trace shows every code action under Coding, with the action and, where given, the pull request number and git operation; git, GitHub, review and sandbox calls no longer have their own columns.
  7. Her worker holds no code capability, as before. No new Law exception is created.

## D-075 — AL/X looks at pictures and PDF pages herself

- **Date:** 2026-11-12
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-12,** in conversation. Asked for image reading, he chose "the best option" over a tool that has another model describe a picture; after the plan was set out (direct images in her session, the look tool, its folders, a points grid on PDF pages, the allowance cost) he answered "yes please".
- **Why.** Her reasoning received text only. On 10 November she improvised by running another model on his screengrab and working from its description, and the board viewer (D-073) needs her to place datasheet sections and boxes exactly, which a description cannot give.
- **`look`.** One capability: a PDF or a picture in his design folders or ALX_Storage (the Whiteboard included), and for a PDF a page and optionally a section of it in points from the top left. The file is copied into her storage and made into a PNG there under the KiCad script confinement (D-073): `pdftoppm` for a page, `ffmpeg` for a picture (`sips` needs the system temp folder, which the confinement forbids). Images are at most 1568 pixels a side, the most the model reads. A PDF image carries a faint grid labelled in points so she can read where things are. It reads only and runs under a plain permission (`files.look`).
- **How she sees it.** The image goes with that call's result into her own reasoning session, as image content through the existing native-tool bridge (D-065), for the step that follows only. Her goal and conversation keep the result (what was looked at, its size and grid, the image's digest), never the picture; images are kept in her storage by digest (the newest 200) and handed over only while unchanged. A later step or a restarted session looks again. The Core attaches an image to any successful result that names one by digest; it knows no capability by name.
- **Boundary.** Nothing interprets the image but her. Seeing costs allowance (a full image about a page of text), so the description asks her to look when seeing matters. HEIC photos are not read until a converter for them is confirmed. No new Law exception is created.
- **Amendment (2026-11-12): the screen tells the truth, and she sees it.** **APPROVED by Friedl, 2026-11-12** ("yes let's fix the tool please ... fixes that will work for other cases as well, not specific to this one only"). On AE2 a guessed net name drew both feeds as nothing; she noticed and showed it anyway, and the boards were drawn small with the screen half empty.
  1. **Names are checked.** A part, net or zone name that is not on the board is refused by name; nothing is shown. Every connection of a part she names is drawn without its net being named, and each named part's silkscreen (pin 1, polarity, orientation) is drawn, so a turned or reversed part is visible.
  2. **She sees her screen.** Once his screen has drawn a display, her viewer page is photographed by Chrome without a window, in a capture mode that draws the same and reports nothing as drawn, and the picture goes with the result into her session as in `look` (kept by digest in her look store). Without a picture the result says so. The description tells her to look before speaking and to fix and show again rather than describe a gap.
  3. **The boards fill the screen.** The viewer draws, measures what labels and dimensions actually take, and draws again at the largest common scale that fits; text keeps its size.
- **Amendment (2026-11-12): Current and Amended; silkscreen under the pads.** **APPROVED by Friedl, 2026-11-12.** Two views are always headed Current (his board) and Amended (her copy); her own label moves under the heading. Silkscreen is drawn under the pads, and a part with its own silkscreen gets no extra outline unless it is large. A mechanical red/green colouring of every difference was built and shown, and Friedl rejected it ("everything on the one side is now red and everything on the other side is green"); it is not kept.
- **Amendment (2026-11-12): one frame, every time.** **APPROVED by Friedl, 2026-11-12** ("Each time the image layout looks different. It is inconsistent."). She had chosen five different windows that day. A view may leave its window out: the named parts are then framed with a fixed 2 mm margin on a half-millimetre grid, and two such views are read again over one shared frame. The boards are centred in the drawing area. A heading her own label only repeats is shown once. A pour of a net she names in nets and not in planes is drawn as copper; planes stay the faint ground and power pours.

## D-076 — Fewer failed steps: tested KiCad helpers, design-only work copies, refusals that say why

- **Date:** 2026-11-12
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-12** ("yes"), after a count of the day's failures: about 50 of 190 steps, 30 of 83 KiCad edit scripts, and four KiCad crashes in two minutes that each showed him a "Python quit unexpectedly" report.
- **Tested KiCad helpers.** Every edit script is preceded by a fixed set of operations written once and tested against KiCad 10 (millimetres, degrees, copper layers by number): load, save, describe, part, move_part, rotate_part, pad, set_pad, tracks, vias, add_track, add_via, remove, graphics, set_graphic, remove_graphic, add_line, zones, zone_corners, set_zone_corners, refill; her own script is compiled on its own after them, so its first lines and line numbers stay hers. A part's drawings are named by their KiCad id, which stays valid while others are deleted, and setting a zone's corners changes only its first outline, keeping cutouts. Removal uses Delete through whatever holds the item: on KiCad 10 a part's drawing removed through the board crashes KiCad on save, and Remove through the part breaks later lookups. A script that ends by a signal is reported as KiCad crashing, with that usual cause.
- **Design-only work copies.** KiCad's save history, its backup folder (`backups` or `<project>-backups`) and each project's local settings file (`.kicad_prl`) are left out of work copies and out of the write-back comparison, by exact path. They are neither copied nor changed by a write-back.
- **Refusals that say why.** A call refused for its input names the first violation by its path (for example `arguments.subtitle`), kept on the attempt and shown to her; older records load without it. The screen tool states its text limits.
- **Boundary.** Deterministic aids only; what to change stays hers. No new Law exception is created.
- **Amendment (2026-11-12): copper shapes, and Friedl's first layout rule.** **APPROVED by Friedl, 2026-11-12** ("you can do the fix if you can add the two items we just put on the to-do list into this build"). A KiCad crash reading an outline of an empty shape, and a guessed method on the Würth feed rectangle, showed copper drawn as a shape had no helper. Added: copper_shapes, set_copper_corners, add_copper and add_taper; every outline read is guarded. His rule, now in her KiCad instructions: copper wider than the pad it leaves or meets joins it through a taper, never a step; where the pad is the wider one, no taper; inside an antenna clearance the manufacturer's geometry is followed exactly. A mechanical check of the rule after every edit was built but left out (Friedl, 2026-11-12: option B, after review found offset and partial-overlap cases it missed); it waits on the to-do list for the board-design round, with the draft at PR #238 commit affae2d.
- **Amendment (2026-11-13): her own copy's settings file, and what repairs a used approval.** **APPROVED by Friedl, 2026-11-13** ("put it onto the same PR237"). The design-only rule above covered his folder but not her copy: KiCad writes the settings file beside the board on every save, so after any edit the write-back counted it as an unknown changed file and refused (`unsupported_project`). Her copy's revision, edit report and write-back now read the design only, by the same exact paths. A real-KiCad test runs check, edit, save and write-back end to end, because the stand-in KiCad never writes that file. A call refused because one instruction already allowed one approved call of its kind, or repeating an approval already refused, now says in its reason detail that only a new approval citing his latest message repairs it; the once-per-instruction rule itself is unchanged.
- **Amendment (2026-11-13): rules enforced rather than asked for.** **APPROVED by Friedl, 2026-11-13** ("please just check the latest issue as well and bundle it all into one PR"). The same morning she twice showed him a layout with a clean DRC that differed from Würth's drawing, her replies ran 71 to 129 words, and about twenty steps were lost to avoidable refusals; each rule had already been strengthened as text in her instructions. Changed:
  - **Proof before showing (amends D-073).** A view of her own copy is refused unless the call carries `checked`: the datasheet and page of the layout the parts follow, and each dimension it gives beside the value she measured on her copy. Rows more than 0.05 mm apart are shown red and the verdict cannot then be ok. Where no datasheet gives a layout, `no_layout` says why and the screen shows "Not checked against a datasheet". The values are hers; the tool makes the comparison a step she cannot skip and he can see.
  - **Reply limit (amends D-072).** A reply of more than 50 words is refused as a decision; she shortens it in the next step, and figures and checks go in detail. The last words of a turn that cannot continue are not refused, so he is never left in silence.
  - **Schematic write-back (amends D-061).** Write-back takes any KiCad design file (board, schematic, project, rules, symbol and footprint libraries, library tables). Anything else, or a removed file, is still refused and now named. His approval of the exact write is unchanged.
  - **Fewer avoidable refusals.** run_program defaults its working directory to her repository and its time limit to 60 s (D-063 otherwise unchanged); the screen subtitle may be 40 characters; edit helpers `fields` and `set_field` for part fields; a failed edit script that tried to run DRC or used a pcbnew name KiCad 10 does not have says so.

## D-077 — Board review: the tool measures, and the schematic is checked

- **Date:** 2026-11-13
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-13** (plan in `docs/BOARD_REVIEW_PLAN.md`, his answers recorded there; "ok. Let's go"). The morning's layouts shown on a clean DRC but off Würth's drawing, and an AE2 footprint with two pads missing, showed that her review rested on her own measuring.
- **Layout against the manufacturer's drawing (`kicad` action `check_layout`, free).** The numbers printed on a drawing are text in the PDF with their place on the page; every one in the section she names is listed mechanically (the PDF read under the KiCad confinement, D-073). She gives each a reading once: what it measures on the board, in the part's own directions (a distance between pad edges or centres, a pad size, a copper width, a keep-out size), or not applicable with a reason; part values (1.8 pF) are set aside by the tool. A position the drawing shows without a number (a shunt halfway between its series parts) is a derived reading: her expected value and its basis, shown as derived. KiCad measures the board; within 0.05 mm matches (Friedl). A check passes only with nothing differing or unaccounted for, and for an RF or high-speed analog part only after Friedl has confirmed the readings (`confirm_layout_readings`, his approval of the exact call; a changed reading needs it again). Readings are kept in her storage per project, drawing and part and reused; the plan's "in the project folder" became her storage, because writing there needs his approval each time.
- **On screen (amends D-073 and D-076).** A view of her copy needs `checked.layout_check`: a check of that copy made since its last edit. The screen shows what KiCad measured, red where it differs, amber where a number is unaccounted for, and boxes those numbers on the datasheet page. Her own typed rows from the 13 Nov amendment are withdrawn.
- **The schematic.** Every check runs KiCad's ERC on the schematic, errors and warnings (Friedl: aiming for clean, like the DRC), and the DRC now compares the board with its schematic (`--schematic-parity`), which was never switched on before. The check reports how many top-level sheets the schematic has.
- **One hierarchical design (`kicad` action `make_hierarchical`, free, her copy only).** KiCad 10 imports each Altium sheet as a top-level sheet. The editor reads them all, but KiCad's command-line board-against-schematic check reads only the first, so on P0020 an AE2 pin swap went unseen. **APPROVED by Friedl, 2026-11-13** ("Can we convert all schematics to hierarchical designs?" … "ok, lets proceed"): a new top sheet places every former top-level sheet (each keeps its identifier; the former top file's content moves to its own file), symbol instance paths and board part links gain their sheet, and the project lists one top sheet. It is kept only when KiCad's netlist is identical before and after, every connection and net name; otherwise the copy is put back. On P0020: 180 nets identical, 149 parts relinked, and the check then shows the old AE2 swap (C64/C65) and D4's and J7 pad 8's open questions. It is part of every import; written back with his approval, and he opens the result once in KiCad.
- **Friedl's taper rule, checked.** The check left out of #238 is finished: tracks and arcs touching a pad wherever they end, each piece of copper judged on its own, and copper covering part of an edge. It runs on every check and every edit.
- **A written review.** A write-back may carry her review in Markdown; it is saved new, never over another, in the project's `docs/reviews` folder under the same approval.
- **Reply limit (amends the 13 Nov amendment of D-076).** The 50-word limit does not apply when she judges that Friedl's latest message asks for detail (`detail_asked`, her judgement, never a word list over his message: Law 1).
- **Not in this decision.** Footprints are checked against the land pattern at library level, once per part, with library work through the tool and a one-time audit of 86 footprints (PR 2). Thermal simulation stays parked.
- **Boundary.** Deterministic measuring only; what a number means and what to change stay hers, and his where he confirms. No new Law exception is created.
- **Review of #239 (2026-11-13).** His confirmation names the layout check he saw (`check_id`) and confirms exactly the readings it showed; changed readings confirm nothing. A check stays current only for the same board, the same readings and the same confirmation, and a board that changes while it is measured is not recorded. Every number counts towards the result, not only the 80 listed. A section with no readable number never passes. ERC runs again after an edit that changes the schematic, and after `make_hierarchical`, which also returns the board-against-schematic result. Sheet files named in a project file must be schematics in the copy's own folder. Copper meeting a pad across part of an edge, as at a corner, is a step unless the same copper joins the pad properly across a whole edge (as where a taper starts inside the pad).
- **Amendment (2026-11-13): connections drawn between sheets.** **APPROVED by Friedl, 2026-11-13** ("yes please"), after opening the joined scanner: "in Altium the blocks had port entries which would then show how the blocks are connected". The import made those connections global labels, which connect by name and are not drawn. `make_hierarchical` now also turns each global label used on more than one sheet into a hierarchical label on those sheets, a pin on each of their blocks, and a wire (a bus, for a bus label) joining the pins on the top sheet, carrying one global label of the same name so the net keeps its name. Blocks stand in two columns facing each other, on KiCad's grid. It applies to a design already hierarchical too, changes only a top sheet that holds nothing but its blocks, and is kept only when the netlist is identical, names included. On P0020: five connections (BUZZ, HALO and the RFID, RFID_Control and USB_DRV buses), 180 nets identical, ERC 175 → 160 findings.

## D-078 — Library parts through the KiCad tool, checked against the land pattern

- **Date:** 2026-11-13
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-13** (PR 2 of `docs/BOARD_REVIEW_PLAN.md`; "for footprints I suggest rather keeping the library up to date"; "1 … We need to finish this KiCAD work"). That morning AL/X changed AE2's footprint and symbol in the FireFli library with her own pcbnew scripts through `run_program`; three crashed as Python closed, outside every guard the tool has. AE2's footprint had entered the library on 2 Nov "as imported" from Altium, missing two pads, because nothing compared it with the datasheet.
- **`kicad` action `copy_library` (free).** A work copy of a library folder, holding only its KiCad files (footprints, symbols, library tables); its git history, scripts and download cache (749 MB in the FireFli library) are neither copied nor compared, so a commit or a cache refresh never reads as a changed original. It is edited with `edit` and the tested helpers `footprints`, `footprint` and `save_footprint` (symbol libraries are text), and written back with `write_back` on his approval, like a project. Committing and pushing the library repository stays hers afterwards.
- **Land pattern.** `check_layout` measures a library footprint, placed alone on a board as part FP, against the land-pattern drawing, with the same readings, tolerance, confirmation and freshness as a board (D-077). A check becomes stale when the footprint file changes.
- **New parts.** Built from the manufacturer's datasheet land pattern, never copied from an imported Altium footprint; she compares the two and shows him any difference rather than choosing (it may be his deliberate change).
- **The one-time audit** of the 86 footprints outside FireFli_Resistors and FireFli_Capacitors (Friedl: "we created them") is her work with these tools, not code.
- **Boundary.** The same approvals as project write-backs; no new Law exception.
- **Amendment (2026-11-13): the top sheet drawn as KiCad intends.** **APPROVED by Friedl, 2026-11-13** ("I want to do it what KiCAD considers to be the correct way", with an Altium example of sheet blocks wired to the circuit and plain net labels on the wires). The route search from #241 placed the blocks in the page corners with names on the pins, and is replaced. The sheet that shares signals with the others stands in the middle and each other block beside it, close in, its pins level with the hub's, so every connection is one straight wire. Its net label is a plain label on the wire, not a framed global label; the net therefore takes KiCad's hierarchical name (HALO becomes /HALO), and the board, its design rules (NetName comparisons) and its net classes (exact patterns) are renamed to match, as KiCad's Update PCB from Schematic would, and nothing else. The netlist proof is kept: every connection identical, and a name may change only to `/` + its old name. On P0020: 10 nets renamed (361 places on the board, one rule, three net-class entries), the board-against-schematic check unchanged at 43 findings. Her replies never ask Friedl to do the work himself; when her tools cannot, she says what is missing.

## D-079 — Datasheets fetched by part number

- **Date:** 2026-11-13
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-13** ("she says she cannot download the datasheets. That is a shortcoming. We have API to Octopart as well as DigiKey, can we not get datasheets with either of those?"; "yes" to building it and to testing with the existing keys). In the FireFli library audit AL/X could not obtain 12 of 16 connector datasheets: Würth's site refuses automated downloads.
- **`kicad` action `fetch_datasheet` (free).** By manufacturer part number, optionally narrowed by manufacturer (compared without accents: Würth = Wurth Elektronik). Asks DigiKey's product service first (free, unlimited) and Nexar (Octopart keeps copies of most datasheets; the main key first, then the evaluation key, since the main plan allows no part lookups) only when DigiKey's link gives no PDF. Friedl, 2026-11-13: upgrading Nexar is not an option (USD 500–700 a month), so its allowance is spent only where nothing else works. Each link is fetched through the one guarded web path (`web_fetch`, D-025), which gains `fetch_pdf`: the same validation of every address and redirect, a total deadline, a 60 MB bound, no compression, and only a response that is a PDF; the request says what it is and is never disguised as a browser. The Nexar and DigiKey API calls themselves go only to their fixed addresses. The file goes to `ALX_Storage/Datasheets`, her own storage, so no approval is needed; a part already there is not fetched again.
- **Datasheets in her storage are readable.** `check_layout` and the viewer's datasheet pages read documents in ALX_Storage as well as his design folders, as `look` already did; she no longer copies them to his Desktop.
- **Boundary.** Part numbers go to Nexar and DigiKey as lookups, like a web search; nothing of his is sent. No new Law exception.

## D-080 — One go for the writes she listed

- **Date:** 2026-11-13
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-13** ("yes", to: "when she asks for your go she lists the exact writes it covers, and your next go covers exactly those"). That evening one write-back took three goes. The first was spent on the library write-back shown beside it (one approved call per instruction). The second arrived while she was in a background round, where it was not the latest turn of the conversation.
- **Decision.** A reply that asks for his go may list the exact calls it is for (`asks_go_for`: capability and arguments). Each call that needs approval is kept on the goal as a requested approval, naming the person turn that came before her ask; any earlier request lapses.
- **Approval.** His next message, the first person turn after that one, approves each listed call once. This holds beside the other listed calls, and in a background round where her own words follow his message, as long as it is still his latest message. A request is spent when used. A later message of his does not revive it: from then on only the existing rules apply (the latest turn, one approved call per instruction). Calls she did not list keep the existing rules unchanged.
- **Tightened after an independent review (2026-11-13).**
  - Any reply of hers ends every open request in the conversation, on every goal, unless it lists them again.
  - A request names its conversation and the time she asked. It counts only for his first message after it, in that conversation, spoken after she asked, and within the approval expiry (24 hours if none is set).
  - None is recorded when he has not spoken in the conversation.
  - The same call listed twice is one call, and at most six are listed.
  - Requests are kept on every path by which a reply reaches him.
- **Boundary.** Every write to his files still needs his approval of that exact call. The list only fixes, before he answers, which calls his go covers. No new Law exception.

## D-081 — Cheaper reading, and her stop told as it is

- **Date:** 2026-11-14
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-14** ("yeas seems good", to: give the worker the drawings so routine reading runs on its cheaper model, fix the PDF reader, and have the system write the line saying she has stopped; "IF we can get ALX to work reliably, I do not mind upgrading, but at this stage I am not yet convinced"). In the morning's library audit she ran out of her allowance by midday. She read every drawing herself on Core, because the worker could not see images. `check_layout`'s word reader crashed on every page of one onsemi datasheet, and her helper retried six times. Twice she told him the wrong thing about a stop: "I'll carry on without needing you" when her goal was parked waiting for him, and a refused argument told as a page that "failed to load".
- **The worker may look (amends D-070).** `look` (no side effect) joins the worker's capabilities. The picture a succeeded look call names by digest goes with the worker's next step only, as Core's does (D-075). It is never written to a goal or a report.
- **Datasheet words read as a table.** `check_layout` reads a page's words with `pdftotext -tsv`, the same boxes `-bbox` gave, which crashed (poppler 26.04).
- **One name for a page area.** `look` returns the area it drew as `section`, the name it is called with. Before, it returned `section_points`; she copied that name back into her next call, and the call was refused.
- **Her stop told as it is.** When a turn ends because its steps ran out, a task reached its step limit, or she repeated a refused call, her reply opens with a line written from her goal's state. If the goal is parked: "I've stopped: <why>. Tell me to carry on and I'll continue." If the turn ran out of steps while a plan is still running: "My planned work carries on by itself; you don't need to do anything." Only that stop keeps a plan close she gave as a step held; after the other two stops the close is written as the turn ends, so they never say the plan carries on. A pending dispatch alone is no plan. Other stops get no line, because one such as a review in progress may resume without him. Tightened after an independent review (2026-11-14).
- **A drawing that is a picture is read too (2026-11-14).** In a rehearsal of five Misc parts, two datasheets (TL3340AF160QG, 830053099) drew their land pattern as a picture, so the PDF held no text to read and nothing was measured; that morning she had judged both by eye. When a section holds no text number, it is rendered at 600 dpi and read by macOS's own text recognition (Vision), from `picture_text.swift`. The program is built once with `swiftc` from that committed source, outside the confinement (the compiler cannot run inside it), and always runs confined like the page renderer. Its words come back with their places in points and are checked the same way; each number is marked `read_from: picture`, and the check says so, so she looks at the section for a misread. Nothing is installed.
- **A library footprint on the screen (2026-11-14).** A view of a library copy names `footprint` LIBRARY/NAME and is drawn alone as part FP, from the same board check_layout measures. Before, the screen refused it ("not a .kicad_pcb file"), so she showed Friedl a table with no picture.
- **Tightened after an independent review (2026-11-14).**
  - The recognizer runs from a copy inside its confined run folder: confinement blocks reading her storage, so built there it failed.
  - Only one stray non-Latin mark before a number is dropped (Д.90). Fig.3, PIN1, ±0.1, +0.1, units and bracketed inch values stay as printed.
  - A failed build is remembered and not retried on every check.
  - Recognised words are kept per document, page and section, so a check run again with readings does not read the picture again.
  - A check names the library footprint it measured, and the screen refuses it beside another footprint.
  - Numbers read from a picture are marked ◦ on his screen, with "read from a picture" in the summary.
  - A footprint names a library work copy, never a board path.
- **A shaped pad measured arm by arm (2026-11-14).** Würth dimensions the L-shaped feed pad 4 of 7488918022 arm by arm (strip height 1.2; edges 0.6 and 14.0), and a pad could only be measured whole. A reading may now name one arm by a point on it, in mm from the part's centre: `{pad_size: REF.PAD, at: [x, y], axis}` is the width of the pad's copper on the line through that point, and `REF.PAD@x,y:left|right|top|bottom` is the edge of its copper there. Pads that share a number are measured as one pad; a custom pad is often drawn beside a tiny pad of the same number. Proven on P0020's AE1: all ten of Würth's numbers match. The FireFli library copy fails on pad 4, which there is only a 0.025 mm dot.
- **Boundary.** No new Law exception; the worker gains no write.

## D-082 — Board work in his order: schematic, placement, routing, write-back

- **Date:** 2026-11-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-15** ("In theory Schematic ALWAYS comes first, even on board EDIT… I prefer schematic first", agreeing the order schematic → placement → routing → write-back, each locked until he approves it; and earlier, on the done-lines of 14 Nov, "Aside from that it looks ok"). On 14 Nov she swapped P0009's RF switches without ever changing the placement, routed around the old positions by coordinates, and reported a clean DRC on a layout he called the worst since the Eagle autorouter. Nothing made her stop after placing the parts, and nothing compared her copy with his original beyond a total.
- **The order.** A board work copy has three steps: the schematic files, the placement (where every part sits, on which side, turned how, and which footprint it is), and the copper (tracks, arcs, vias and zones; KiCad's recomputed fill, identifiers and net names are not part of it). A step he has not changed needs no approval. A changed step needs his approval through `approve_step`, which needs his approval of that exact call like any write, of the revision he saw. An approval holds only while that step and every step before it stay as he saw them; changing an approved step needs it, and every later one, approved again.
- **What an edit may do.** Until the schematic is approved (or unchanged), the board cannot change: no part moves and no copper is removed. Until the placement is approved too, no copper is added. An edit that gets ahead is undone, and `step_not_approved` names the step he must see. A library copy has no steps.
- **Write-back.** A board copy is written to his project only when every changed step is approved and the board disagrees with the schematic nowhere his original did not. The comparison is pin by pin across every sheet, from KiCad's own netlist, because KiCad's parity check reads only the first sheet of an Altium import. A part on one side only is named; a part with no connected pad (a logo, a hole) is not a part here.
- **Judged against his original.** When the copy is made, every DRC finding and every schematic/board disagreement of his original is kept with it. Each edit reports what is new against that, and what is no longer found, so a total that hides a new problem behind a fixed one cannot pass for clean.
- **Tightened after an independent review (2026-11-15).** The placement includes each part's pads, so a pad made larger or moved is a change to it; copper drawn as a shape on a copper layer (a taper, a feed) is copper. Write-back also refuses a board whose DRC finds an error or an unconnected item his original did not have (`board_not_clean`), whatever was approved. A DRC result is reused while the board, its rules and its project settings are unchanged; KiCad's own schematic-parity check, which reads only the first sheet, stays out of that result and of the comparison with his original, which use the pin-by-pin check across every sheet.
- **New boards.** The same steps from an empty board; no second tool.
- **Boundary.** The gate reads fingerprints of files, never his words; what to change and when to ask stay hers. Every write to his files still needs his approval of that exact call (D-080 lets her list `approve_step` and the write-back in one go). No new Law exception.

## D-083 — A board agent does a whole board job in one session

- **Date:** 2026-11-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-15** ("1. Yes. This is how you did it correct? 2. It can run on Opus", to: an agent set up like her coding agent that does the whole job, making the layout choices itself, in one continuous session with only the KiCad tool, looking at its own drawings, stopping at each step for his answer through her; "I am happy for ALX to appoint an agent to do the job so she stays available. I prefer the way you did the work"). In the morning's rehearsal of the P0009 switch swap, reaching the schematic step took 132 reasoning rounds in 15 fresh sessions, each rebuilding her full briefing, and with her week's allowance mostly spent already, it ran out. Two parts at that rate makes a board of P0008's size (about 360 parts) out of reach. The same job done by Claude Code on 14 Nov took one continuous session, big scripted steps and his steering.
- **The agent.** `delegate_board_job` hands a whole KiCad board job (an edit of one of his boards, or a new board) to the board agent. It runs on `ALX_BOARD_AGENT_MODEL` (default `claude-opus-5-5`) on her Claude login. It holds only the `kicad` capability, limited to the actions that change nothing of his (inspect, check, edit, read_reference, analyse_copper, simulate, check_layout, make_hierarchical, fetch_datasheet, render), and `look`. It cannot approve a step, write back, export, confirm readings, copy his library or open windows on his screen. Its calls go through her broker and gate with her permissions and none of her approvals.
- **Judgement inside the job (Law 1, bounded second loop).** Within her brief the agent makes the engineering choices: where parts go, how tracks run, what the datasheet requires. Friedl approved this knowingly, as for the coding agent and the worker (D-070). What his words mean and what to tell him stay with AL/X: she writes the brief, shows him each step, records his approvals and passes on what he said.
- **A fresh session per stretch (amended the same day).** The agent works until the end of a step, a question it cannot settle from his drawings or datasheets, the end of the job or a dead end, and reports through `report_step`, which ends that stretch. Her next call, with his answer, starts a new session from the job's journal (the brief, every report and every answer, kept in her storage) and his preferences (`ALX_Storage/Preferences/Schematic and layout.md`, given to every stretch). The rehearsal that day first kept one session paused between steps: it carried twenty full-page pictures and every result forward, and its steps re-read 28 million tokens. A stretch is bounded by calls (default 80, at most 200) and 30 minutes, and she can stop it at once (`stop`); she had told him she had stopped it when nothing could. The agent's `kicad` description lists only its own actions.
- **Seeing and showing.** `kicad render` draws a copy, or his original as the copy was made from it, as a PDF in ALX_Storage to read with `look`: the schematic, the board, or the placement without copper, with every pad outline and number. `kicad open_in_kicad` opens her copy in KiCad's own window on his screen, in front, and his design beside it when he wants to compare (fresh copies made for looking, so nothing done there changes either), closes the windows of an earlier call, and returns a screenshot for her to look at before she speaks (Friedl, 15 Nov: "We can show actual KiCAD screens if needed... we need to get to a point where ALX becomes useful").
- **Measure.** The same P0009 job, with usage compared against the morning's rehearsal.
- **Boundary.** D-082's order and approvals are unchanged; the agent's work is gated by them like hers. No new Law exception; `governance/EXCEPTIONS.md` remains empty.

## D-084 — Board edits as structured changes, carried out and checked by code (amends D-061)

- **Date:** 2026-11-15
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-15** ("ok... we can try this", to: the agent writes a precise change form instead of its own scripts, and tested code does the drawing and checks the result; and "yes that is ok" to a first version covering what the P0009 job needs, growing from there). That day's rehearsals spent most of their model steps finding their way around and drawing stroke by stroke: 31 edit scripts in one schematic step, 26 of them only reading, and five guesses at a GND symbol. An independent review (Codex, `.alx/reviews/2026-11-15-board-work-independent-review.md`) recommended this change.
- **Decision.** `kicad edit` takes `change`: a list of operations with exact references, pins, nets and places (schematic: remove symbols, swap a symbol, wire pin to pin, label a pin, power or ground a pin, mark no-connects, tidy fields; board: remove parts with the copper only they used, replace or add a footprint, place a part, draw tracks with arc bends, add vias, remove tracks). Code checks that every operation names something that exists, carries them out in one confined run in his drawing style, and then verifies the result against the change from KiCad's own netlist and board: every declared connection holds and nothing else is joined. A change that does not hold is undone and every unmet item named. The model decides what the change is; code decides nothing about meaning and returns any ambiguity (a name it cannot find, two candidates) to her.
- **Free scripting is retired as the change surface.** The board agent may edit only through `change`. Arbitrary scripts remain for AL/X only until the change operations cover every edit she still needs, then the script route, its runner and its description are deleted (Law 0); until then no new behaviour is added to it.
- **Boundary.** D-082's order, approvals and write-back checks are unchanged. No new Law exception.

## D-084a — Board edits as checked scripts over a tested operation library (amends D-084)

- **Date:** 2026-11-20
- **Decision owner:** Friedl
- **Status: APPROVED in principle by Friedl, 2026-11-20.** His words: "I agree with this... I have seen too many failed calls in ALXs terminal. I am happy to try your way." The detailed build plan goes to him before coding.
- **Background.** On 20 Nov, Claude did P0005 directly, the job AL/X's board agent had failed:
  - move RS485 to its own sheet;
  - redesign the activity LEDs;
  - redraw both sheets to a new standard.
  It worked by scripting edits on a project copy and checking every result: a full net comparison, a style check, ERC with no new findings, and looking at a render. The fixed `change` operations could not express creating a sheet or a redraw. The run was heavy (171 model steps), so cost stays the risk to watch. Friedl: KiCad is the UI; AL/X needs reasoning plus execution, and must not be limited where it is not needed.
- **Decision.** There is one change path. The board agent writes a script against a tested library of operations. The D-084 operations become that library's functions, and the library grows when a script works and is worth keeping. Every script, whether it is one call or custom, passes the same code-run gate before anything is shown to him:
  - `netcompare`: the result's connections equal the declared intent, and nothing else changed;
  - `stylecheck`: the FireFli schematic standard;
  - ERC: no new findings;
  - a render the agent looks at.
  A change that fails the gate is undone, and the failure is named. The standard, checker and design blocks live in the FireFli library (`SCHEMATIC_STANDARD.md`, `tools/`, `blocks/`).
- **Still to settle in the plan:**
  - image viewing for the agent's own render only (D-083a turned Codex image viewing off);
  - which model runs the agent;
  - context bounds (D-084's review: 40–60k working context);
  - how the deleted `script` route and its runner come back as this single path (Law 0).
- **Boundary.** D-082's order, approvals and write-back checks are unchanged. His files are written only on his yes. No new Law exception.

## D-083a — The board agent may run on Codex (Astra) (amends D-065, D-083)

- **Date:** 2026-11-16
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-16** ("change the model to GPT ASTRA", for the next board test, after the Claude board agent's run stopped on a drawing-tool gap; and earlier the same day: "run the same test using Sol 6 (coding agent model) and see how that does. This will be the most cost effective way to run ALX").
- **Decision.** `ALX_BOARD_AGENT_PROVIDER=codex_subscription` runs the board agent on a Codex model (`gpt-6-astra` by default, high effort) through Friedl's ChatGPT login, never an API key. `CodexSubscriptionAgentModel` gives it AL/X's tools natively through the same bridge and pause as D-065: the Codex CLI runs with the bridge as its only MCP server, offering exactly the request's tools, approved in advance at the bridge because each call still goes through the broker and safety gate. Codex's own tools are switched off (shell, unified exec, image viewing, apps, plugins, browser and computer use, image generation, sub-agents, goals, tool suggestions, memories, web search); code mode stays because it is how Codex reaches MCP tools, and the read-only sandbox holds its patch tool. Probed 16 Nov: from code mode it could not read a file, run a command or reach the network. Requests without tools stay one-turn reviews.
- **Process boundary.** As D-065 for Claude, the Codex transport binds one more launcher, `subprocess.Popen`, used only by the shared native session with a fixed argv and no shell; `tests/test_sandbox_capability.py` enforces it and still rejects any other launch site.
- **Boundary.** The board agent's tools, journal, call log, stop and step gates are unchanged. Claude stays the default. No Law exception.

## D-082b — He approves what he was shown; a nudged part does not reopen placement (amends D-082)

- **Date:** 2026-11-17
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-17** ("These steps are ok - schematic, then placement, then routing. But she has been asking approval about a single capacitor three times now without showing it to me once so I really have no idea what I approved anyway").
- **Decision.** The three steps stay. `approve_step` is refused unless the exact revision being approved was opened for him in KiCad (`open_in_kicad` records the revision it showed). A part moved after the placement was approved, while the schematic is unchanged, leaves placement `adjusted`, not `needs_approval`: copper may still be added, and the routing approval he gives next, seeing the board, covers the adjusted placement. Write-back still needs every step approved.
- **Boundary.** Her copy only; write-back and his files are unchanged. No Law exception.

## D-085 — One job, one change order, one yes (amends D-061, D-080, D-082, D-082b)

- **Date:** 2026-11-30
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-11-30** ("approved", to `docs/proposals/ONE_YES_PER_JOB.md`). The day's P0009 work (3D models, production files, JLC replacements) took 31 of his messages, about 8 of them needed: the rest were "yes please" and "carry on" (`docs/WORKFLOW_REVIEW_2026-11-30.md`). His words: "in theory she should only wait if she needs a decision from me which she cannot make herself, like whether the placement is acceptable or the schematic changes are good", and for a whole-project clean-up: "go through the entire project in one go as she is doing it on her copy anyway. Tell me when she is done and give me a complete Engineering Change Order of what will be amended. If I approve that, she proceeds and writes it back to the original."
- **When she waits.** Only for a decision she cannot make herself: a design judgement (placement, schematic changes), a choice between real alternatives, or information only he has. She asks only what the job itself needs, and questions she can hold go together, in one message or with the change order. Everything else she finishes on her own copy.
- **Stops inside a job.** Three, and only these (Friedl, 2026-11-30, correcting the first text: "I do not trust AL/X's KiCad tool to the extent where I will blindly let her complete SCH and board placement without me looking at it"). (1) The schematic: every part change, new part or circuit change goes in on the schematic first, new project or existing, and nothing changes on the board until he approves it. (2) The placement, approved before any routing, hers or his. (3) The change order, whose yes writes everything back. The routing has no approval of its own: it is in the change order.
- **Routing is his** (Friedl, 2026-12-01, after the SW3 job took 185 calls to route one connection: "if routing a single signal uses ~500 calls, routing a board will be very expensive even if done right"). After his placement yes she opens her copy for him, he routes it there, and she takes his edits, checks them against his original and builds the change order. She routes only a piece he asks for ("cleanup jobs and creating rounded RF tracks").
- **The change order.** At the end of a job, code builds the change order from her copies against his originals, so nothing can be left out: every part added, removed or replaced (reference, old part, new part, her reason), every library part added or changed, the schematic and board changes, DRC/ERC against his original (new and fixed), the files that will be written, and what she was unsure of with her suggestion. She shows it with her copy open in KiCad.
- **One yes.** His yes approves that exact change order. It writes the project back in one go, with the existing write-back checks and backups. Library parts are not held for it: she adds and completes parts in the FireFli library as she goes, without a yes, because the library is in git and any earlier version can be restored (Friedl, 2026-11-30: "A, go ahead"); the change order lists every library part she added or changed. Any change to her copies after his yes voids it, and a new change order is shown. This replaces, for KiCad work, D-080's one-write-per-instruction rule and six-call cap, and D-082's and D-082b's separate routing approval; the schematic and placement approvals of D-082 stay.
- **Library first.** A part goes onto a schematic or board only when it is complete in the FireFli library: symbol, footprint, a 3D model that shows in KiCad, part number, maker, datasheet, and LCSC number with stock checked. The steps that place or swap parts refuse an incomplete part and name what is missing.
- **Replacement parts are strictly drop-in** unless he asks otherwise: same footprint and every pin the same function. Her worker reads each datasheet separately, without knowing the other part, and lists every pin's number, name and function; code compares the lists, and any difference means it is not a drop-in and is never offered. The change order shows the pin table. (On an earlier job a replacement with one pin of a different function left boards not working.)
- **Part data.** Stock from the local JLC catalogue, refreshed weekly in her own time, with a live check on JLC's parts page before an order; EOL/NRND status from DigiKey's parts lookup; 3D models from the maker (Parts-Inbox or EasyEDA) only: a box drawn from the datasheet size is not a model and leaves the part incomplete (Friedl, 2026-12-01, after the back-hinge FPC went through a whole job with one).
- **Exports need no yes** (Friedl, 2026-12-01: "exporting to a new folder does not require a yes"). An export plots her copy into a new folder of the project's production files; it refuses a folder that exists and never overwrites or deletes, so it changes none of his files. This amends D-074's approval of the exact export call.
- **Continuation.** A job does not park between her replies, so her next step is not refused for an inactive goal.
- **Boundary.** His files are still written only on his yes (D-060 exception 5): once per job, to a change order he has seen, instead of once per write. Email, Xero and work outside KiCad keep D-080. No new Law exception; `governance/EXCEPTIONS.md` remains empty.

## D-086 — Every PCBA build: parts by stock in his order, and a build ECO (amends D-085)

- **Date:** 2026-12-01
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-12-01** ("yes please", to `docs/proposals/BUILD_ECO.md`). On an earlier build the fab house fitted a wrong replacement without anyone knowing, and the CANbus took days to troubleshoot; P0009 had about ten parts out of stock. His words: "In order to have traceability and control, I would not want the schematic to be changed, but I would like a comprehensive ECO to be generated to accompany each build."
- **His order, per BOM line.** (1) The primary part. (2) If JLC holds too few, the alternative listed on its FireFli library part ("Alt LCSC", "Alt 2 LCSC" …). (3) If that is short too, a drop-in: the same package (JLC names one package differently per maker, so a differing name is shown to him to check, not refused) and, for anything other than a resistor, capacitor or inductor, the same pin numbers from both parts' kept datasheet facts, shown to him with its pin table. A line short at every step is left out only when she names it, and the ECO shows it NOT FITTED.
- **The closest replacement** (Friedl, 2026-12-01: "Ideally I would want ALX to find the best possible replacement part … closest possible specifications"; a build was fitted with an MCP2562 for the MCP2561, pin 5 SPLIT on one and VIO, a supply to drive, on the other). She reads each datasheet on its own and keeps the part's category, ratings and every pin with its kind. Code compares: every pin number on both parts, of the same kind and name (two names for one job only with her recorded reason); every rating equal, better or worse; a must-match rating (frequency, value, inductance) the same. Tier A: a drop-in, all equal or better. B: a drop-in with weaker ratings, each listed. C: not a drop-in. Closest first: tier, fewest weaker ratings, least far off, a JLC basic or preferred part, most stock. A tier C part is offered only when no A or B exists, with what differs and what it needs (hardware, firmware, nothing); it is never a build swap or a library alternative, only a schematic change through the schematic stop.
- **No firmware change for a build** (Friedl, 2026-12-02: "If a part is used that requires a firmware change, that needs to be a schematic level change in future. We cannot have different FW versions for the same product type from one batch to another."). For an IC she states, from both datasheets, whether the firmware sees any difference (register map, device ID, defaults, timing it relies on); without that the IC is not compared, and a difference makes it tier C. P0009's U1 (MP2723A against the non-A MP2723) is placed by hand.
- **She does the engineering, not he** (Friedl, 2026-12-02: "There is no point if I still have to go look at datasheets or double check her findings"; he found a stocked replacement for L5 in 30 s that she had not). For every short line the stock check itself searches JLC live (the part's family, its defining value and size, its main ratings) and lists candidates with that value and stock for the build, with the builds the stock covers. Every weaker or unknown rating of a drop-in or library alternative carries her judgement from the circuit, with numbers (what the part carries where it sits); without it the build or library refuses it.
- **Enough stock** is JLC's live assembly stock (its parts search, not LCSC's shop) covering the boards ordered times the parts per board, plus JLC's attrition for that part (5%, at least 5, when JLC lists none).
- **The schematic and board never change for a build.** Only that order's BOM does. A permanent part change goes through the schematic stop (D-085).
- **The build ECO.** Every assembly export writes `<name>_ECO.md` and `<name>_ECO.csv` beside the BOM: every line's original part and the part placed, why, and the stock when checked; changed lines first; project, board, work-copy revision, time of the stock check, boards, and his yes for drop-ins.
- **Approval.** An export with drop-ins needs his yes to the exact call; one without needs none (D-085). Checking stock, searching JLC and keeping an approved drop-in as a library alternative are free; the library is in git (D-085).
- **JLC substitutes nothing on its own** (Friedl, 2026-12-01: "it is a manual process"), so what the ECO lists is what is placed.
- **Boundary.** No new Law exception; `governance/EXCEPTIONS.md` remains empty.

## D-087 — An Altium import is cleaned up by tool actions; a stretch without progress stops for him (amends D-083, D-085)

- **Date:** 2026-12-04
- **Decision owner:** Friedl
- **Status: APPROVED by Friedl, 2026-12-04** ("Please proceed … These findings are urgent enough to fix now", to `docs/P0026_REVIEW_2026-12-04.md`; on 3D models: "Using manufacturer STEPs are nice to have … This is library management rather than something that should cause call wastage during a review"). The P0026 board job (BlueNova BMMC 3.6) ran 1,711 calls: 415 exact repeats, 161 of 176 resistors and capacitors matched by hand, none of the other 99 parts on the FireFli library, and its last 800 calls took ERC from 16 to 15 errors.
- **The import, as actions of the one kicad capability (D-074).** His KiCad import stays his step (`docs/ALTIUM_TO_KICAD_PROCEDURE.md`, step 0). `start_import` copies it and makes the root sheet's pages its children (links to Altium's .SchDoc files point at the saved pages; sheet-pin labels become hierarchical); pages side by side with no root are not guessed at: `import_needs_friedl`. It returns the import's checks, every pin where schematic and board disagree, every resistor and capacitor matched to a FireFli part by value and size (or why not: no part, no rating on the drawing with several candidates, which the rail decides), the parts to take, and every 0 ohm link and jumper with the nets it joins, for him to say which are fitted. `match_passives` gives the same matches again; `swap_part` takes many groups at once (`swaps`); `take_import_parts` puts parts into a library copy as the import drew them (symbol from the schematic, footprint as placed with its 3D model, renamed after the part number, FireFli fields), procedure step 4.2 made a call, and lists any part without an LCSC number for him. A deterministic sequence of more than one external call is named here as Law 2 requires.
- **Library first for an import.** Its schematic step cannot be approved while any placed part is not a FireFli library part (`library_first`). An import copy lists every ERC error, not only those new against the import.
- **3D models.** A part is complete with the 3D model it has (an import's embedded model, or KiCad's model for its package); the maker's STEP is a later library clean-up per package (one real YAGEO 0603 for every 0603 resistor), never a reason to stop a job. This amends D-085's "3D models from the maker only" for parts taken from an import; a box drawn from the datasheet size still is not a model.
- **Progress.** Every stretch of a board job ends with the copy checked by code: ERC errors, DRC errors and parts not on the FireFli library, now and before. A stretch that ran out of calls or time with none of them lower refuses the next plain resume (`no_progress`, with the counts); she tells him what is blocking it, and carrying on (`continue_without_progress`) needs his approval of that call. Not a call cap: a job that moves carries on.
- **Not evidence.** The board agent cannot read AL/X's program code or the library's conversion scripts: the actions say what they do, and a refusal says what to send instead.
- **Boundary.** Her copies and the FireFli library copy only; his files are written only on his yes (D-085). No new Law exception; `governance/EXCEPTIONS.md` remains empty.
