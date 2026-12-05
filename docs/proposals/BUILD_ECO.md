# Stock check and build ECO for every PCBA order

Proposal for Friedl, 1 Dec 2026. Approved 1 Dec ("yes please"); recorded as D-086.

## Why

On a recent build the fab house swapped a part without telling us. It was the wrong part, and it took days to find out why the CANbus didn't work. For P0009, about 10 parts are out of stock at JLC. AL/X should sort out stock before the order goes in, and every build should come with a record of exactly what was fitted.

## The rules

- **Your schematic and board never change for a build.** Only that order's BOM changes. Any permanent change to a part goes through the normal schematic stop.
- **For each part, in this order:**
  1. **The primary part**, if JLC has enough in stock.
  2. **The alternative part listed for it in the FireFli library**, if the primary is short and the alternative has enough. You chose it already, so it needs no yes.
  3. **A drop-in part found by search**, if neither of those has enough. It must have the same footprint and every pin doing the same job, checked against both datasheets. You see these parts together and say yes once before any files are made.
- **Enough stock** means the number of boards you're ordering times the number per board, plus JLC's spare parts. She asks how many boards if you didn't say.
- **Stock is checked live** on LCSC when the files are built, not taken from her saved catalogue.
- **A part with no stock at any step** is left out of the BOM and listed in the ECO in red, so it is never fitted by surprise.

## The build ECO

Each export with a BOM gets one ECO document, saved in the same folder as the production files and named after them (for example `P0009_JLC_v4_ECO.pdf`). It lists every part on the board:

| Designators | Original part (MPN, maker, LCSC) | Part placed (MPN, maker, LCSC) | Why | Stock when checked |
|---|---|---|---|---|

Rows where the placed part differs from the original come first and are marked. The ECO also states:

- the project and board revision;
- the date and time of the stock check;
- the number of boards;
- your yes for any step-3 part;
- the parts left out.

JLC doesn't swap parts on its own; a substitution is a manual step on the order (Friedl, 1 Dec). So when every BOM line is in stock, what the ECO lists is what gets placed.

## What she keeps

- **Library alternatives.** A step-3 part you approve is added to that part's alternatives in the FireFli library, so the next order finds it at step 2.
- **Build history.** The ECOs stay with the project's production files, one per build.

## Also fixed

Her saved JLC catalogue is from 15 October, although it was meant to refresh weekly. It is used for searching (step 3), so the weekly refresh gets fixed as part of this work.

## First test

The next P0009 production export: about 10 parts are out of stock.
