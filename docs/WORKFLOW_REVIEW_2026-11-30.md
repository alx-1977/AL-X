# Workflow review: how a job runs from start to finish

30 Nov 2026. Five real jobs, traced through AL/X's own records and the code.

## The jobs

| Job | Your messages | Needed you | Her steps |
|---|---|---|---|
| P0009 3D models → production files (30 Nov) | 31 | ~8 | ~180 |
| P0009 JLC replacement parts (30 Nov) | 5 | 3 | 58 |
| P0009 B-SoM → M-SoM change (27 Nov, closed) | 47 | ~20 | 163 + 913 by the board agent |
| Crisp Fiber bill, Blue Nova PO (25 Nov) | 6 | 2 | ~20, two jobs still stuck |
| Exporter folder fix, a coding job (30 Nov) | 2 | 2 | 48 min, no help needed |

**"Needed you"** counts messages where you gave her real information or made a real decision. The rest were "yes please", "carry on", explaining what she meant, or chasing her.

## What already works

- **Coding jobs** ran end to end. After your one yes, she made the change, had it reviewed twice, fixed the finding, merged it and restarted.
- **Where a tool fits the job, she is fast.** The production export took 3 steps, and billing a normal invoice took 3.
- **She hands big checks to her worker.** For example, the datasheet checks for the JLC replacements went to the worker.

## Where it breaks: five gaps that show up in every kind of job

### 1. Every write needs its own yes

- One yes allows one write per turn. Writing the library is one write and writing the board is another, so each needs a separate yes. If she asks for your go and you don't answer within 10 minutes, the request lapses and she has to ask again.
- For the 3D models that came to 8 yeses for 4 parts. The M-SoM job had 14.
- What it should be: **one job, shown to you once, one yes**, and that yes covers every write the job makes.

### 2. She stops when she doesn't need to

- She gets 8 steps per turn. After that she says "Out of steps, say carry on."
- After each reply the job is "parked". Her next action is then refused until she reopens the job, which costs another turn. On 27 Nov this happened 28 times.
- That is where most of your "carry on" messages come from.

### 3. Missing basic tools, so she improvises

When a tool has no step for the job, she writes small throwaway programs instead. That is slow, expensive, and nothing is kept for next time.

- **3D models:** about 67 throwaway programs. Nothing in her tools handles 3D models.
- **JLC stock search:** 39. Her part search only knows the library, plus resistors and capacitors.
- **Reading BOMs and spreadsheets:** 54 on the M-SoM job.
- **Xero:** she cannot attach a document to an existing sales invoice, so the Blue Nova PO couldn't be done.

### 4. The tools don't share what they know

- **File locations:** the exporter saved next to the KiCad file, not in your manufacturing folder. That is fixed now. She also told you a folder path instead of opening the folder.
- **Checking the result:** she checks a picture she rendered herself, but you check in KiCad. On U3 they disagreed, and this had happened before.
- **Board agent to AL/X:** what the board agent reads, she reads again herself.
- **Worker to AL/X:** she had to dig the worker's results out of its log.
- **Missing facts:** JLC's 5-board minimum for assembly, and "R" meaning ZAR on invoices, aren't recorded anywhere she looks.

### 5. The order of the work and "done" aren't tied to what you check

- **Asked too late:** she exported first and then found L1's missing LCSC number. She asked how many boards you were ordering halfway through the job.
- **Asked one at a time:** decisions and file requests came as separate questions, not as one list.
- **Not finished where you look:** she only put the results in your spreadsheet after you asked. She closed the exporter fix without doing a real export to prove it.
- **Stuck jobs with no owner:** the two jobs from 25 Nov (the "R" currency fix and the Blue Nova PO) are still stuck. Coding can't start unless the code is on main. The Crisp Fiber invoice sat in the queue without being raised with you.

## Proposed order of fixes (for your decision)

1. **Approvals and continuation (gaps 1 and 2).** This saves the most messages, and it is in the core loop, so every tool gains from it. It changes approval rules that you approved earlier, so I'd bring you the exact rule change first.
2. **Missing tools (gap 3):** fitting 3D models, JLC stock search, reading and writing BOMs and spreadsheets, attaching to Xero sales invoices, and "R" meaning ZAR.
3. **Shared facts and locations (gap 4):** one place for project layout, supplier rules and part facts, which the board agent, the worker and AL/X all read.
4. **Order of work and stuck jobs (gap 5):**
   - check everything before exporting;
   - ask for everything at the start;
   - put results where you work;
   - prove the result in KiCad, not in her own render;
   - give stuck jobs an owner and a next date.

Each item would be one batched PR. Nothing has been changed yet.
