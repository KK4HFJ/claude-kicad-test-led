# claude-kicad-test-led

A USB-C powered LED test board, designed by Claude Code driving KiCad 10, and built by PCBWay.
It's the first board from the video
**[I Tried to Get Claude to Design AND Order a Real PCB](https://www.youtube.com/watch?v=nDWQfE13XBI)**
by Steve Spence, KK4HFJ. Write-up: <https://kk4hfj.com/blog/claude-kicad-pcb>

![PCBWay's assembled sample board](photos/pcbway-sample-top.jpg)

## The prompt that set up the pipeline

**[`ai-pcb-pipeline-instructions.md`](ai-pcb-pipeline-instructions.md)** is the file to give your own AI coding agent
(Claude Code or similar). Tell it:

> Read this file and help me set up this pipeline step by step. Verify each step before moving on.

It installs and checks KiCad 10, the KiCad MCP server, Freerouting (with the right Java), the parts MCP servers and
Claude in Chrome. It also holds the project rules file (CLAUDE.md), the workflow, the engineer's notebook template, and
the lessons from this board. It's the same file as the free download on [kk4hfj.com](https://kk4hfj.com/?p=downloads).

The board itself started from one prompt:

> Create a KiCad project called test-led with a USB-C connector, a 1k resistor and an LED, then run ERC.

## The board

20 × 15 mm, 2 layers, 1.6 mm, lead-free HASL. VBUS → R1 → D1 → GND, plus the two CC pull-downs a USB-C source
needs before it will turn on 5 V.

| Ref | Value | LCSC | MPN | Notes |
|---|---|---|---|---|
| J1 | USB-C 6-pin, power only | C456012 | SHOU HAN TYPE-C 6P | Converted footprint fixed by hand (see notebook) |
| R1 | 1 kΩ 0603 | C21190 | UNI-ROYAL 0603WAF1001T5E | LED current limit |
| R2, R3 | 5.1 kΩ 0603 | C23186 | UNI-ROYAL 0603WAF5101T5E | CC1/CC2 pull-downs |
| D1 | Red LED 0603 | C2286 | KENTO KT-0603R | Pad 1 = cathode = GND |

ERC 0, DRC 0 errors. Routed by Freerouting 2.5.0 (14 tracks, 7 vias, tented).

## What Claude caught, and what it missed

- **The USB-C pull-downs.** The first schematic passed ERC but would have stayed dark on a C-to-C cable. Claude Code
  flagged it unprompted and added R2/R3.
- **A 3D model that lied.** The converted USB-C model sat 0.8 mm out of place and 1 mm above the board, so the 3D view
  showed the connector crowding R1. Claude Code wrote a body-clearance checker that measures the real STEP models,
  found the bad offset, and fixed it. Real closest gap: 1.78 mm. The copper was never wrong.
- **What it can't do:** accept terms, pay, or get past a fab account restriction. Those stayed with the human.

## Files

| Path | What |
|---|---|
| `ai-pcb-pipeline-instructions.md` | The setup prompt for your AI agent |
| `NOTEBOOK.md` | Claude Code's engineer's notebook for this board (public copy) |
| `hardware/test-led.kicad_*` | KiCad 10 project: schematic, board, project file |
| `hardware/libraries/` | Project-local USB-C symbol, fixed footprint and 3D model, registered via `${KIPRJMOD}` |
| `hardware/pcbway/` | The files PCBWay built from: Gerber zip (with drill maps), BOM by MPN, centroid |
| `hardware/jlc/` | The JLCPCB set: Gerber zip, BOM with LCSC numbers, CPL (never ordered, see notebook) |
| `hardware/3d-check/` | The four renders from the 3D-body clearance check |
| `hardware/drc-report.rpt` | Final DRC: 0 errors, 2 accepted silkscreen-at-edge warnings |
| `tools/body_clearance.py` | Claude Code's 3D-body clearance checker: `python tools/body_clearance.py hardware/test-led.kicad_pcb` |
| `photos/` | PCBWay's photos of the first assembled sample, sent for approval on 1 Dec 2026 |

![3D-body clearance check render](hardware/3d-check/iso-front.png)

## License

The design files, instructions, notebook, script and photos are CC BY 4.0. The USB-C symbol, footprint and 3D model
were converted from the LCSC/EasyEDA library and keep that library's terms. No warranty: review every design yourself
before you order.
