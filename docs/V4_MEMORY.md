# V4 Memory Analysis by Target

How a V4 story would fit on each current target, where it does not, and what
would have to change. Companion to [V4_DESIGN.md](V4_DESIGN.md). Check any
story against these budgets with:

```
scripts/zinfo.py story.z4 [more stories]
```

## What V4 changes for memory

| | V3 | V4 | Effect |
|---|---|---|---|
| Story size limit | 128 KB | 256 KB | Storage: flash/XIP (read in place) |
| Dynamic + static limit | 64 KB | 64 KB | Same ceiling; real V4 games sit higher than typical V3 |
| Dynamic memory (RAM) | 8.5 KB for Restaurant | unknown, see below | The binding constraint on the 32 KB targets |
| Object entry | 9 B | 14 B | Dynamic memory grows with object count |
| Operands per instruction | 4 | 8 | +16 B of state |
| Screen state | none | about 184 B (`zscreen`) | +0.2 KB RAM |
| Z-machine stack | 512 words | assumed 1024 words (unverified need) | +1 KB RAM (see below) |
| Code | 27 KB | +3-5 KB estimated | Flash only |

The story's read-only part (static memory, code, text, dictionary) is read in
place from flash and costs no RAM. Only **dynamic memory** is copied into RAM.

### How the interpreter uses RAM today

- The shared buffer (`ZVIBE_MEMORY_BUFFER_SIZE`, default 16 KB) holds **only
  dynamic memory** (`ram_size = staticmem_addr`, `zvibe_memory.c:101`).
- The Z-machine stack is **not** in that buffer. It is `stack_mem[512]` inside
  `zState` (`zvibe.h:223`). Several comments and `ARCHITECTURE.md` say the
  buffer holds the stack too; that is inaccurate.
- The load check at `zvibe_core.c:475` still reserves 1 KB of the buffer for a
  stack that is not there, so it rejects a story whose dynamic memory is
  between 15 and 16 KB for no reason. Worth fixing when the buffer size is made
  per-target.
- Total RAM for a story is therefore `dynamic + interpreter state`, where the
  state is about 3.7 KB on RISC-V (measured: `.bss` 20,100 B minus the 16 KB
  buffer).

## Story sizes: what is known and what is not

- Version 4 stories can be up to 256 KB, and the Digital Antiquarian describes
  *A Mind Forever Voyaging* and *Trinity* as both pegged to that limit
  ([source](https://www.filfre.net/2019/11/new-tricks-for-an-old-z-machine-part-3-a-renaissance-is-nigh/)).
  Treat those two as roughly 256 KB.
- The canonical V4 set is *AMFV*, *Bureaucracy*, *Nord and Bert*, and *Trinity*
  ([standards appendix](https://inform-fiction.org/zmachine/standards/z1point1/appf.html)).
- **No source found for the dynamic-memory size of any of them**, and no
  verified file size for *Bureaucracy* or *Nord and Bert*. The standard only
  bounds dynamic memory at 64 KB. Do not size hardware from guesses: run
  `scripts/zinfo.py` on the real story files (the dynamic size is the
  big-endian word at header offset 0x0E).
- Test material that is available: the Czech conformance suite builds as V4
  (`czech.z4`, 11 KB, dynamic 2.3 KB; frotz runs 386 tests, 0 failed) and is
  the right first gate for the core.

## Per-target verdict

Budgets are from the linker scripts, `FPGA.md`, `registry.json`, the save
configs and the measured firmware sizes in `CODE_SIZE_ANALYSIS.md`.

| Target | RAM | Story storage | Saves | V4 outlook |
|---|---|---|---|---|
| console, windows | host memory; buffer is a build-time constant (default 16 KB) | filesystem | files | Fine. Raise the default buffer to 64 KB for V4 builds. |
| SAME51 | 256 KB SRAM, 18.3 KB `.bss` today | 1 MB flash, 786,432 B available for games | SmartEEPROM 16 KB | Fits any V4 story. One real issue: saves (below). |
| Arty S7-50 | 32 KB BRAM today, 12.1 KB free after `.bss` | 16 MB QSPI, 8 MB for games | 4 slots of 64 KB | Flash fits everything. RAM is the limit unless the BRAM is enlarged. |
| MAX10 08 Eval | 32 KB today, 31 of 46 M9K blocks used | **172 KB UFM total**, shared with firmware and saves | 2 KB slots | Only small V4 stories fit. |

### SAME51

- **RAM:** no concern. A 64 KB buffer costs 48 KB of 256 KB.
- **Flash:** 786,432 B available holds three maximum-size V4 stories.
- **Saves, single-game firmware:** the V3 build still writes a **full** save
  through a 16 KB buffer, so a story with more than about 15 KB of dynamic memory
  cannot save there. The V4 build (`make v4`) instead packs the save blob against the
  story in flash (`delta_pack`, `save_delta.c`) and stores only the changed bytes, so
  a 21 KB save works (hardware-tested with a 21 KB test story). A game that changes
  more than about 16 KB still fails to save, cleanly, keeping the previous save.
  The static buffers for this cost about 50 KB of RAM (85 KB `.bss` in total with
  the default 32 KB story buffer).

### Arty S7-50 (RISC-V)

- **Flash:** no concern. The V4 firmware is 41 KB of code against 28.7 KB for V3 (it runs in
  place from QSPI; the flash layout adapts to the firmware size).
- **RAM is a bitstream parameter.** The SoC's RAM is `servant_zvibe_arty_s7_50 #(RAM_KB)`
  (32 by default, a power of two); the S7-50 has about 337 KB of block RAM and the SoC uses
  8.5 tiles. A V4 build that needs more than 32 KB needs a bitstream built with more
  (`ARTY_RAM_KB`, see [the build guide](../target/riscv/serv_zvibe/docs/build.md#version-4-stories)).
  The firmware is linked for the same size (`--defsym=__ram_size`), and the link fails if
  `.data` and `.bss` leave less than 2 KB for the stack.
- **What the V4 player needs** (`common/sw/ram_budget.py`): the story's dynamic memory plus the
  core's 1 KB reserve as the story buffer; a second buffer of the same size for the core's save
  data (dynamic memory and stack, packed against the story afterwards); the packed save (16 KB,
  or the story buffer if smaller); about 4 KB of interpreter, menu and flash state; the screen
  layer; and 4 KB for the stack (the linker insists on 2 KB; stack depth is not measured).

  | Story | Dynamic memory | Needs | `.bss` (measured) |
  |---|---|---|---|
  | Czech V4 gate (`czech.z4`) | 2.3 KB | **32 KB** (today's bitstream) | 15.4 KB |
  | `generic` r6 | 3.6 KB | **32 KB** (today's bitstream) | 18.5 KB |
  | *Nord and Bert* | 14.9 KB | 64 KB | 53.1 KB |
  | *Bureaucracy* | 18.2 KB | 64 KB | 60.0 KB |
  | *A Mind Forever Voyaging* | 31.7 KB | 128 KB | 86.6 KB |
  | *Trinity* | 37.7 KB | 128 KB | 98.9 KB |

  So the small V4 stories run on the bitstream that is on the board today; the large ones need
  a rebuild with `ARTY_RAM_KB=64` or `128`. **Checked on the board:** Czech and the small test
  stories on the 32 KB design, and *Bureaucracy* r160 on a 64 KB design (timing met, +0.043 ns;
  17.5 of 75 block RAM tiles). 128 KB (*Trinity*, *AMFV*) and the stack depth are not measured
  yet: see [V4_DESIGN.md](V4_DESIGN.md) (RISC-V slice).
- **Saves:** 64 KB flash slots. The save is `[story identity][packed save][CRC-32]`; the flash
  save layer does not check its own CRC on read, so the V4 save carries one.

### MAX10 08 Eval (RISC-V)

- **Flash is the hard limit.** The UFM is 176,128 B in total
  (`0x80000000-0x8002AFFF`) and holds the ZVIF header, firmware (about 27 KB),
  the game, and all save slots. With four 2 KB slots a game can be about
  137 KiB (140,000 B). *AMFV* and *Trinity* (about 256 KB) cannot fit at all.
  Whether *Bureaucracy* and *Nord and Bert* fit is unknown until their sizes
  are checked.
- **RAM:** the same 32 KB as Arty. It could grow by roughly 15 M9K blocks
  (about 15 KB) before the device is full, to a ceiling near 47 KB, minus any
  cache or FIFO use. Not checked against the Quartus report.
- **Saves:** fixed 2 KB slots (`flash_save_config.h`). A delta save is a header,
  the used stack, and the changed dynamic bytes, and it must fit in 2,036 B.
  Restaurant fits. A V4 story that changes more state between start and save
  may not.
- **Outlook:** a limited V4 target: small stories such as `czech.z4`; Bureaucracy
  runs on the SAM E51 with `V4_RAM` 32 KB and packed saves.

## Cross-cutting issues

1. **Stack size.** The Z-machine stack is 512 words by default (`ZVIBE_STACK_WORDS`, now a per-build setting).
   A larger stack (1024 words was assumed for the estimates above) may be
   needed by deeply recursive V4 games, but this was not verified against the
   standard or a reference interpreter, and whether the Infocom V4 titles need
   more than 512 words is unmeasured. Override it per target (`-DZVIBE_STACK_WORDS=1024`) so the 32 KB
   targets can stay at 512 until a real story proves otherwise.
2. **Per-target buffer size.** `ZVIBE_MEMORY_BUFFER_SIZE` is a single 16 KB
   default. It must become an explicit per-target setting.
3. **Delta saves everywhere.** Full saves cap dynamic memory at the save
   buffer size. Done for the SAME51 single-game V4 firmware (`delta_pack`). Still to
   do: check delta sizes against the 2 KB MAX10 slot.
4. **Speed, not size.** The SERV core runs about 5 MIPS. *AMFV* runs a
   heavy simulation; an Arty latency of 0.5 s median on V3 (see
   `CODE_SIZE_ANALYSIS.md`) may not carry over. This was not measured and is a
   separate risk from memory.

## What to measure to replace the estimates

| Unknown | How |
|---|---|
| Dynamic and file size of each real V4 story | `scripts/zinfo.py` on the files |
| C stack high-water on RISC-V | fill the stack region with a pattern at boot and scan after a long session |
| Z-machine stack depth V4 games reach | log the peak `stack_ptr` in a build with diagnostics enabled |
| V4 code and state growth | build the V4 core for SAME51 and RISC-V and compare `size` output |
| MAX10 RAM headroom | read the Quartus fitter report for free M9K blocks |
| Delta save size under V4 play | log `delta_encode` output sizes through a long session |
