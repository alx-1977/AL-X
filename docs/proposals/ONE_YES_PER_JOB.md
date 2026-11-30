# One job, one change order, one yes

Proposal for Friedl, 30 Nov 2026. Draft of decision D-085, which amends D-061, D-080, D-082 and D-082b. Nothing is built yet.

## The principle

AL/X stops and waits only when she needs a decision she cannot make herself:

- a design judgement, such as whether the placement is acceptable or the schematic changes are good;
- a choice between real alternatives, such as two replacement parts with different trade-offs;
- information only you have, such as how many boards, or a file she cannot download.

Everything else she finishes on her own copy without asking.

## How a job runs

1. **No questions just to get started.** You say what the job needs. She asks only for something this job actually can't go ahead without. For example, the number of boards matters for an order, not for a clean-up. Questions she can save up go together, either in one message or with the change order, not one at a time.
2. **The work: done whole, on her copy.** Example: an Altium import with non-stock and EOL parts. She goes through the whole project:
   - finds replacements;
   - completes each part in the library first (see below);
   - swaps the parts in;
   - checks the result.
3. **Two stops inside the job, then the change order.** (Corrected by Friedl, 30 Nov: he doesn't yet trust the KiCad tool to finish the schematic and placement unseen.)
   - **Schematic first.** Every part change, new part or circuit change goes in on the schematic first, new project or existing. She shows it; nothing changes on the board until you approve it.
   - **Placement.** She places, shows you, and nothing is routed (by her or you) until you approve it.
4. **End: the change order.** She produces a complete Engineering Change Order (ECO) and opens her copy in KiCad. The list of changes is built by code from her copy compared with your original, so nothing can be left out. It lists:
   - every part added, removed or replaced: reference, old part → new part, and her reason;
   - every library part added or changed;
   - schematic and board changes;
   - DRC/ERC compared with your original: what's new and what's fixed;
   - exactly which files will be written;
   - what she was unsure of, with her suggestion for each.
5. **One yes.** Your yes approves the whole change order. She then writes the project back in one go, with backups as now. Library parts don't wait for this yes: she adds them as she goes (the library is in git, so any version can be restored), and the change order lists them.
   - If anything in her copy changes after you said yes, the yes no longer applies and she shows you a new change order.
   - If you say no, or want changes, she updates her copy and shows you a new change order.

## Library first

A part may only go onto a schematic or board once it is complete in the FireFli library:

- symbol and footprint;
- a 3D model that actually shows in KiCad;
- part number, maker and datasheet;
- LCSC number, with JLC stock checked.

The step that places or swaps parts refuses an incomplete part and says what's missing. That check is in code, so it doesn't depend on her remembering.

## Replacement parts: strictly drop-in

- **The rule.** A replacement must use the same footprint and have every pin doing the same function, unless you ask otherwise. A part that fails this is never offered.
- **How it's checked.** Her worker reads each datasheet separately, without knowing which part it's being compared with, and lists every pin's number, name and function. Code compares the two lists. Any difference means the part is not a drop-in.
- **In the change order.** Each replacement shows its pin-by-pin table.

## Where part data comes from

- **Stock.** She reads the local JLC parts list, which she updates every week in her own time. Before an order, she checks stock live on JLC's own parts page.
- **EOL / NRND status.** This comes from DigiKey, through the parts lookup on the existing login. It hasn't been tried yet.
- **3D models**, best first:
  1. the manufacturer's own model, from Parts-Inbox or EasyEDA (JLC's own parts library), checked for fit;
  2. otherwise one drawn from the base part for its package. Today that covers resistors and capacitors; SOT, SOIC, QFN and others get added;
  3. what's still missing comes to you as one list at the end of the job.

## What stays the same

- She only ever works on her own copies, and your originals are backed up before any write.
- The write-back checks stay:
  - your file isn't open;
  - your file hasn't changed since she copied it;
  - nothing new is wrong compared with your original.
- Your files are still only written after you say yes. You're asked once per job instead of once per write.
- Email, Xero and anything else outside KiCad: no change.

## What changes in the code (for reference)

- A change-order step, built by code from her copies compared with your originals. Your yes is tied to that exact change order.
- Write-back takes one approved change order and writes all of its project files. This replaces the one-write-per-yes limit for KiCad and the six-write cap.
- The schematic and placement stops stay; the routing has no yes of its own and goes in the change order.
- The place and swap steps check that a part is complete.
- A job no longer "parks" after each reply, so she doesn't need a "carry on" to start her next action.

## Later

- **The change-order screen.** One row per change, each with approve or change. It will start from your sketch.

## Question for you

Approve this as decision D-085?
