# test-led engineer's notebook

Claude Code keeps this file in the project folder and reads it first whenever a session starts, because it forgets
everything between sessions. This is the public copy; private paths and account details are removed.

USB-C powered LED test board. 20 × 15 mm, 2 layers, KiCad 10.

## Current state

- **Design:** done. ERC 0. DRC 0 errors, 0 unconnected, schematic parity clean. 2 accepted warnings (J1's silkscreen
  outline crosses the board edge, because the connector overhangs it).
- **Order:** PCBWay, 5 assembled boards. Quote $34.00 + parts. Ordered 2026-11-22. Sample board photos approved 2026-12-01.
- **Not ordered from JLCPCB:** account restricted for trade-compliance review (see the 2026-11-15 entry).

## Circuit

| Ref | Value | LCSC | MPN | Tier at JLC | Notes |
|---|---|---|---|---|---|
| J1 | USB-C 6P power-only | C456012 | SHOU HAN TYPE-C 6P | Extended | Project-library footprint, fixed |
| R1 | 1k 0603 | C21190 | UNI-ROYAL 0603WAF1001T5E | Basic | LED current limit |
| R2, R3 | 5.1k 0603 | C23186 | UNI-ROYAL 0603WAF5101T5E | Basic | CC1/CC2 pull-downs |
| D1 | Red LED 0603 | C2286 | KENTO KT-0603R | Basic | Pad 1 = cathode = GND (left) |

Nets: VBUS, GND, /CC1, /CC2, /LED_A. GND pour on B.Cu.

## Layout

- J1 at (10, 11.07), rotation 0. Opening faces the bottom edge; front ~0.57 mm past it.
- 14 tracks, 7 vias (0.3 mm drill), routed by Freerouting 2.5.0 and imported via SES. Vias tented.
- J1 reference label moved to (3, 11.5) so it no longer overlaps R3.

## Log

### 2026-11-15

- **Project created** by Claude Code through the KiCad MCP, from the prompt "Create a KiCad project called test-led
  with a USB-C connector, a 1k resistor and an LED, then run ERC." First pass: J1 VBUS → R1 1k → D1 → GND, CC1/CC2
  marked no-connect. ERC clean.
- **CC pull-downs.** Without 5.1k pull-downs on CC1/CC2, a USB-C source won't enable VBUS, so a C-to-C cable wouldn't
  light the LED. Added R2, R3 5.1k to GND and removed the no-connect markers. ERC clean.
- **First layout, hand-routed** (no Freerouting yet): 20 × 15 mm, VBUS 0.4 mm on top with a bottom-layer jumper between
  the two VBUS pins, CC 0.25 mm, full B.Cu GND pour. DRC clean. Later replaced by the Freerouting route.
- **Freerouting.** Installed Freerouting 2.5.0 + Java 25 (2.2.0 and later need Java 25). Test-routed a scratch copy
  3 times with identical results (13 segments, 7 vias), DRC clean, then imported the SES into the real board.
- **Zone refill.** DRC's refill isn't saved, so zones are refilled and saved before every export.
- **JLC MCP setup.** `jlc-mcp` doesn't exist on npm; the package is `@jlcpcb/mcp@0.5.0`. It defaults to KiCad 9 paths,
  so always pass `project_path`.
- **Parts.** Basic parts found for R1, R2/R3 and D1. JLC has no Basic or Preferred USB-C at all, so J1 is Extended
  C456012 (most stock).
- **J1 footprint fix.** The converted footprint had its shield pads numbered 7 instead of SH, and "custom" pads built on
  0.01 mm anchors. Redrawn as plain oval 1.1 × 1.9 mm pads with 0.6 × 1.3 mm slots. ERC/DRC clean.
- **JLC upload.** All 4 BOM lines matched; placement preview correct (D1 the right way round, J1 opening at the edge).
  The account then showed an "Account Restriction Notice": orders can't be paid, account to close on 2027-01-14.
  Likely trigger (a corporate VPN exit in Dallas with an overseas time zone) is unconfirmed. Not worked around.
- **PCBWay.** Exported Gerbers, a BOM by manufacturer part number, and a centroid (lower-left origin, mm). Quote:
  PCB $5 + assembly $29, shipping discounted to $0, so $34.00 + parts. Claude in Chrome uploaded the files; the human
  accepted the export/IP notice and paid.
- **3D-body clearance check.** Measured each part's 3D body from its STEP model, placed on the board, and rendered
  4 views with `kicad-cli pcb render`.
  - Found J1's converted 3D model misplaced: 0.8 mm too far into the board and floating 1 mm up, so its shell legs
    didn't line up with the footprint's slots. Footprint, pads and Gerbers were right; only the 3D view was wrong.
    Fixed the model offset from (0, -1.1, 1) to (0, -1.9, 0).
  - That misplaced model is why an earlier 3D review saw J1 crowding R1.
  - Result: closest bodies J1–R1 1.78 mm, R2–R3 2.20 mm, D1–R1 2.40 mm, J1–R2/R3 3.47 mm; no overlaps. Tallest part J1
    3.22 mm. **Pass.** Manufacturing files unaffected.
- **Turntable render** for the video: `kicad-cli pcb render --quality high`, 150 frames, about 13 minutes, 0 failures.

### 2026-11-22

- **PCBWay order placed.** Part substitutions approved: footprint- and value-compatible alternatives are fine.

### 2026-12-01

- **PCBWay sample approval.** PCBWay sent 8 photos of the first assembled board. Checked soldering, polarity and
  orientation: R2/R3 marked 512 (5.1k), R1 marked 01B (EIA-96, 1.00k), D1 cathode to GND, J1 flat with all four shell
  tabs soldered. Approved; assembly and shipping continue.

## Open items

- Boards arrive: plug into a C-to-C cable and confirm the LED lights.
