# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

Version 2.2.0, in preparation.

### Added
- `games/catalog/restaurant.z4` (Release 12, serial 261226): The Restaurant at the End of the Universe with Act II, five chapters
  after the Act I ending, scored out of 54. Version 4 builds only. The file is 262,144 bytes, the whole version 4 limit.
  `make validate-v4` plays both acts to the 54-point ending, with a save and restore on the way, and
  `target/console/tests/test_v4term_restaurant.py` plays Act II in the full-screen player on a pseudo-terminal and checks the
  screen: a title card (centred, bold and underlined, waiting for a key), the two-row status area, and a
  form with the text scrolling under it. A script run flattens the upper window, so only this test sees those.
- The Restaurant test scripts are complete walkthroughs, so they are now stored as compressed, base64-encoded `games/scripts/restaurant-*.spoiler`
  files, which the test tools decode as they read. `games/scripts/spoiler.py` shows, decodes and encodes them. This stops anyone reading a
  solution by accident; it is not secrecy.
- `zvibe_minimal` saves and restores (it could not before): `save` writes `<story>.sav` beside the story, named as the console
  player names it, so either player restores the other's save; a missing, damaged or unwritable file is refused with a message
  and the game goes on; a game's RESTART works too. It grows by 4.8 KB (31,616 to 36,392 bytes). Test:
  `target/console/tests/test_minimal_save.sh` (part of `make test-integration`). The minimal player's API object used to be built
  with save/restore forced off while the player itself was built with it on, so the result codes did not agree in V4 builds.
- SAM E51: `make multi`, one firmware with a menu over up to nine games of version 3 or 4, and one generator for it
  (`games/build_games.py same51`, from `games/registry.json` or `--story [Name=]file`; `--only id,id` picks registry games
  including the version 4 ones, which live outside the catalog). The board's button returns to the menu from any story, also
  one waiting for a key or a line. Verified on the board with the five Infocom V4 stories, and with V3 games (Czech included)
  beside V4 games.
- SAM E51 (V4 and menu firmware): saves that survive an interrupted save (`save_store.c`): one area per game and a write-ahead
  scratch, a save read back before it is reported, an interrupted copy finished at the next start, records with sequence number,
  CRCs and a story tag. Tested on the host against a model of the SmartEEPROM with a power cut before every page commit, and on the
  board with a test hook that stops the board inside a save. A single-game V4 firmware has an 8 KB save area (it had 16 KB).
  Saves of earlier firmware are ignored once.
- SAM E51: `smarteeprom.c` (the SmartEEPROM as a byte store, shared by the V3 firmware, which includes it into its own file so
  the V3 image stays byte for byte as it was), the flash limit as the linker's region (`FLASH_LIMIT`, 0xF4000), a config stamp
  so that a changed story buffer or setting rebuilds what depends on it, and the generated table and makefile fragment sharing
  a generation id the Makefile checks.
- Board tests `test_multi.py`, `test_multi_mixed.py`, `test_save_power_cut.py` and `test_button.py` (the last two need a build
  with `EXTRA_CFLAGS=-DSAVE_TEST_HOOKS=1`), host tests `tests/host/test_save_store.c` and `games/tests/test_same51_builder.py`.
- A restart in the V4 firmware (SAM E51) measures the terminal again, as the Arty player does.
- Arty S7-50 (RISC-V) version 4 firmware: `make flash-test V4=1 STORY=<file.z4>` in
  `target/riscv/serv_zvibe/boards/arty_s7_50/sw`. A V4 player on the screen layer with saves packed against
  the story (story identity and CRC-32), sized for the story: `make ram-kb` / `make ram-budget` say how much
  SoC RAM it needs, and the SoC's RAM is now a bitstream parameter (`ARTY_RAM_KB`, default 32, unchanged).
  Host-tested, and run on the board: Czech V4 gate, the small V4 test stories (keys, lines, split screen,
  save and restore across a power cycle, story identity) on the 32 KB design, and *Bureaucracy* r160 on a
  64 KB design (r116 played through, with save and restore). V3 firmware was byte-identical to before this slice (the object-0 fix above then added 44 bytes).
- Arty S7-50: the bitstream builds with Vivado 2026.2 (project flow works again, timing met, Czech V4 gate passed on the
  board). The constraints now set `INTERNAL_VREF 0.675` for bank 34: the 100 MHz clock pin is SSTL135 and the board gives
  no reference at the VREF pin; Vivado 2025.1 supplied one on its own, 2026.2 does not, and without it the clock input
  is dead (no LED, no UART).
- Arty S7-50: post-route physical optimization when timing is not met after routing (both Vivado scripts); the 128 KB
  design was 9 ps short without it. Board tests `test_v4_bureaucracy.py` (Bureaucracy r116, 64 KB) and
  `test_v4_big_stories.py` (Trinity r15 and A Mind Forever Voyaging r77, 128 KB), all passing with Vivado 2026.2;
  `test_v4_stories.py` takes `ARTY_BITSTREAM=<file.bit>` to test a bitstream before it is in flash.
- `make build-nonproject` in the Arty `fpga/` directory: the same bitstream by Vivado's non-project flow,
  for hosts where the project flow crashes after synthesis (Vivado 2025.1, kernel 7.0).
- Board tests `test_v4_czech.py` and `test_v4_stories.py` (`boards/arty_s7_50/tests`).
- The RISC-V link fails if `.data` and `.bss` leave less than 2 KB for the stack.

### Changed
- SAM E51: a plain `make` is always the single-game firmware; the menu is `make multi`. It used to switch to the menu when a
  generated `game_registry.c` was lying around. `make multi` replaces the V3-only multi-game firmware and `./build_games.py same51
  && make`; the old `zvibe_same51_multi.c` and `tools/v4_games_to_c.py` are gone.
- SAM E51 V4 and menu firmware: the terminal-size probe no longer swallows what the player typed ahead, and a stream of digits can
  no longer overflow it; a command may be as long as the story's text buffer takes (it was cut at 79 characters); a restore says why
  it failed (no save, damaged, another story, unavailable).

### Fixed
- The console and minimal players stop when their input runs out. If the last line read was blank, or there was no input at
  all, they read empty lines for ever and a redirected output file grew without limit. Test:
  `target/console/tests/test_end_of_input.sh` (part of `make test-integration`).
- A save file with a wild program counter or base pointer is refused by the core's restore (the base pointer indexes the stack
  unchecked, so a hand-edited save could reach outside it); the frames on the stack are still trusted. The console and minimal
  players wrote one byte past their save-file-name buffer for a story path of exactly the buffer's length ending in `.z3`
  (found with AddressSanitizer); a path too long gets no save file name. The minimal player writes a save through a temporary
  file and renames it, so a failed write keeps the previous save, and refuses a save file over 1 MB before reading it.
- RISC-V flash saves (Arty and MAX10, V3 and V4): a power cut during a save left the newest slot with its header and
  partial data, and a restore then failed although the save before it was intact. The reader now checks each slot's CRC-16 and
  falls back to the next newest, and the next save goes to the damaged slot instead of erasing the good one.
  A sequence number past 2^24 (a header cut short) is ignored, a ring with no whole slot reads as damaged (the V3 player
  has no checksum of its own), and `flash_save_exists()` means a whole save exists. Verified on the MAX10 with Quartus 25.1
  (`tests/test_save_restore.py`) and on the host.
- Arty build: a RAM-size query or a dry run of `sw/Makefile` no longer deletes the flash image (the documented `program-flash`
  flow did), plain `make` in `fpga/` builds the bitstream, a flash image given to `program-complete` is not rebuilt, a build
  with negative setup slack stops, and a failed build leaves no older bitstream to be programmed.
- SAM E51 save store: the first save of a story that replaced another in its slot could be stranded by a power cut (recovery
  compared story tags and refused to finish the copy; it now goes by sequence number), and a save right after a refused one
  could put the only whole copy at risk (every save now first finishes a copy still pending in the scratch). The menu's size
  probe put back only the byte that broke the answer, so an arrow key typed ahead arrived as a stray letter; it now puts back
  the whole sequence. Found in review; each has a host or board test.
- Object 0 ("no object") is now accepted by every object opcode, in V3 and V4: `put_prop` on object 0 or on a
  property the object lacks is ignored (it halted), `insert_obj` and `remove_obj` with object 0 are ignored (they
  read and wrote through a null pointer: a segmentation fault on a host, silent corruption of RAM address 0 on
  the RISC-V), `get_parent`, `get_sibling` and `get_child` return 0, and `jin` reads its branch for object 0
  (it did not, so the branch bytes ran as code). Found when *Bureaucracy* hung on the Arty at `take mail`, after
  giving a stamp away: the game sets property 31 of object 0. Frotz ignores these the same way. Costs 44 bytes
  of flash on the RISC-V V3 firmware.
- A fatal interpreter error on an embedded target (`ZVIBE_FREESTANDING`) used to spin silently, which looks like a
  hung board; it now prints "The interpreter stopped on a fatal error. Reset the board." first.

## [2.1.0] - 2026-11-05

### Added
- Z-machine version 4 support, selected at build time with `ZVIBE_ENABLE_V4=1`
  (default off: V3-only builds are unchanged in behavior and size). Covers the V4
  object, property and dictionary layouts, the V4 opcodes (`call_1s`, `call_2s`,
  `call_vs2`, `read_char`, `scan_table`, `erase_window`/`erase_line`, cursor,
  text style, buffering, output stream 3), V4 save and restore results, and the
  header fields a V4 story reads. See `docs/V4_DESIGN.md`.
- Web terminal: V4 stories play with their own screen when built with `ZVIBE_ENABLE_V4=1`:
  `screen` frames carry the ANSI screen layer's bytes and `zterm.js` draws them; `read_char`
  is a `key` message; `.z4` discovery, larger story and save buffers.
- An ANSI/VT100 screen layer (`src/screen`) and a public screen interface
  (`zvibe_screen_ops.h`, `zvibe_set_screen`) for split windows, cursor addressing and styles.
- The console plays V4 stories full-screen on a terminal.
- SAM E51 V4 firmware (`make v4`): terminal input ring, key decoding, and saves
  packed against the story so that saves larger than the SmartEEPROM fit.
- Czech V4 conformance gate, and V4 test stories with hardware test scripts.

### Changed
- The opcode dispatch tables are `const`: a V3-only build is about 150 bytes smaller in
  flash and 390 bytes smaller in RAM on the SAM E51 (`scripts/core_size.sh` measures it).
  Apart from the dictionary fix below, a V3-only build contains no V4 code.
- The interpreter stack is configurable with `ZVIBE_STACK_WORDS`; `restore` refuses a save
  made with a larger stack instead of copying past it.
- `make validate-v4` and the webterm tests run in CI; `make test-integration` skips the
  optional downloaded games when they are not present.

### Fixed
- SAM E51 saves (V3 and V4): the SmartEEPROM does not persist a single-byte store, nor zero words
  at the end of a write over older non-zero data, so a save written after an earlier, larger one
  could come back after a reset with its last bytes wrong (the old checksum covered only the last
  32 bytes and mostly hid it). A save is now written as whole words, padded with ones, in one
  flush, and ends with a non-zero marker word.
- SAM E51 saves: the stored checksum is now a CRC-32 (the old one covered only the last 32
  bytes, so a damaged save could be accepted; saves made by an older firmware are ignored once),
  and a V4 save records the story's release, serial and checksum, so another release of the
  story refuses it instead of loading it against the wrong memory. Escape no longer swallows the
  next key on the SAM E51, and a terminal wider than 255 columns no longer becomes one column wide.
  A V3 build after a V4 build no longer reuses the V4 story array.
- Console V4 player: a save over 64 KB can be restored; abort, Ctrl-backslash and hangup restore the
  terminal; Ctrl-Z and `fg` keep working; an unfinished escape sequence no longer blocks or eats
  the next key. A V3-only console no longer links the screen layer.
- Web terminal: the game list no longer overflows its buffer or breaks on file names with quotes;
  the command a player typed is part of the replay on reconnect; typing stops where the story's
  text buffer ends (`max`) and a prompt that fills the row takes no input.
- A routine header claiming more than 127 locals overflowed the stack: the loop counter
  in `op_call` was a signed byte. A global variable outside memory no longer causes a write
  through a null pointer, and a local variable in the main routine is refused instead of
  reading before the stack. The `random` opcode no longer overflows a signed integer (same
  sequence). `scripts/fuzz_story.c` finds the remaining out-of-bounds reads on corrupt
  stories; they are listed in `docs/V4_DESIGN.md` and `SECURITY.md`.
- Three bugs that V3 had as well as V4: a character outside the alphabets (such as `@`)
  was dropped when a word was encoded for the dictionary, and a shift past the length limit
  displaced a later letter; an empty dictionary made the lookup read far past its end; and
  `print_obj` of an object with no short name ran on into the next property. The fixes cost
  about 60 bytes of flash on the SAM E51 (200 on RISC-V).
- Czech Z-machine test suite attribution and license. It was described as public
  domain and credited to another author; the upstream Czech v0.8 distribution
  says Copyright (C) 2003 Amir Karger, free to use, distribute and modify with
  the license and notice preserved. `THIRD_PARTY_NOTICES.md` and `NOTICE` now carry
  the real notice, `games/catalog/CZECH-NOTICE.txt` and `CZECH-README.txt` travel
  with the story files, and every public-domain claim was corrected.

## [2.0.0] - 2026-06-22

### Added

**Web terminal target (`target/webterm`)**
- Platform-agnostic Z-machine web terminal for any WiFi-capable embedded device
- `webterm_session`: session state machine (IDLE → RUNNING → PAUSED), Z-machine I/O
  callbacks, output buffering, history ring buffer, input queue — 17/17 tests passing
- `webterm_platform.h`: three-callback contract a hardware target must implement
  (send frame, save state, restore state)
- `PROTOCOL.md`: WebSocket JSON message specification
- POSIX reference server (`target/webterm/platform/posix/`) for full browser testing
  on a laptop before touching hardware
- Host-runnable test suite with mock platform (`target/webterm/tests/`)

**Intel MAX10 08 Evaluation Board (primary RISC-V target)**
- XIP-only boot verified on hardware: reset PC = 0x80000100, no bootloader copy step
- UART + UFM XIP confirmed functional end-to-end (Plundered Hearts, Zork I)
- Runtime UFM erase/write/verify proven on hardware (Feb 2026)
- SAVE/RESTORE commands functional with wear-leveling slot rotation
- Automated hardware test: `boards/max10_08_eval/tests/test_uart.py` replays 232-command script
- One-command programming: `make program-complete` (~11 s, fully automated)
- Dynamic flash layout: `build_flash.py` + shared `zvibe_flash_lib.py`; 126KB game capacity
- ZVGM TOC v2: 16-byte header + 80-byte per-game entry with `saves_offset`/`save_slot_count`
- `~reset~` control command for deterministic test-script restarts

**Arty S7-50 — QSPI cache**
- 4KB BRAM direct-mapped cache for QSPI XIP reads (Feb 2026)
- 2.7× median speedup over uncached XIP (0.546 s vs 1.481 s, Plundered Hearts 232-command run)
- Cache module: `common/rtl/qspi/qspi_cache_bram.sv`

**RTL modernization**
- All active RTL and testbench files converted from Verilog to idiomatic SystemVerilog
- `wire`/`reg` → `logic`; `always @` → `always_ff`/`always_comb`; FSMs use `typedef enum`
- Stale superseded files deleted: `max10_ufm_xip.v`, `wb_to_avalon_mm.v`, `ufm_wb_bridge*.v`, `qspi_cache.v`
- UFM controller consolidated: `max10_ufm_unified.sv` replaces three separate files

**Simulation and verification infrastructure**
- Tier-based regression runner: `run_regression.sh` / `make sim-tier1` / `make sim-questa`
- All testbenches emit canonical `PASS: <name>` / `FAIL: <name>` lines for CI
- Cycle-based watchdog in every testbench replaces time-based `#N` timeouts
- Per-test log capture to `regression_logs/`; 5/5 Tier 1 Verilator tests pass

**SAM E51 Curiosity Nano**
- Delta compression for save/restore — saves only changed bytes (typically 500–2000 bytes vs 14KB+ full saves), ported from RISC-V target
- Per-game save slots in SmartEEPROM (8 × 2KB), each game's save is independent
- Games beyond slot limit shown as `[no save]` in menu with clear error messages
- Fix XC32 v4.60 linker crash on Linux when TMPDIR is unset

## [1.0.0] - 2025-01-23

### Added

**Multi-Target Support**
- Console target for Linux, macOS, and Windows desktop systems
- Windows cross-compilation support via MinGW from WSL2
- SAM E51 Curiosity Nano (ARM Cortex-M4) embedded target
- RISC-V FPGA target (SERV CPU on Digilent Arty S7-50)

**Core Interpreter**
- Z-machine Version 3 interpreter with split memory architecture
- 85-95% RAM reduction compared to traditional implementations
- Read-only static memory accessed in place from flash/ROM
- Support for 128KB story files on microcontrollers with 2-14KB dynamic RAM

**Persistent Storage**
- Save/restore functionality with delta compression
- Flash-based persistent saves on RISC-V target
- Wear leveling system for flash endurance (16 sectors, 240 save slots)
- CRC32 integrity checking for saved games
- Multiple save slots per game (3 user-visible slots, 8 games supported)

**Multi-Game Support**
- Unified game registry system with metadata
- Multi-game firmware for embedded targets
- Game selection menu for RISC-V and SAM E51 platforms
- Automatic game catalog management via `get_games.py`
- Support for up to 8 games on RISC-V FPGA (flash capacity limited)

**RISC-V FPGA Implementation**
- SERV bit-serial RISC-V CPU (RV32I, ~200 LUTs)
- 166.66 MHz system clock via MMCM (timing margin: +2.5ns WNS)
- 32KB BRAM for data and stack
- QSPI flash XIP (Execute-In-Place) controller with continuous read mode
- Custom QSPI write controller for persistent saves
- UART peripheral (115200 baud, 64-byte FIFOs)
- Multi-board architecture with Arty S7-50 support
- Single-game and multi-game build modes

**Build System**
- Unified build system: `games/build_games.py` for all targets
- Target-specific builders: `games/game_builder/same51.py`
- Multi-target validation: `make validate`
- Automated dependency tracking in FPGA builds
- Cross-platform support (Linux, macOS, Windows/WSL2)

**Testing**
- Czech Z-machine test suite integration (368 tests; freely redistributable, Copyright (C) 2003 Amir Karger)
- 119 unit tests for memory subsystem
- Hardware validation suite for RISC-V FPGA
- Automated UART testing with latency metrics
- Simulation testbenches (Verilator and Vivado xsim)
- Multi-hour simulation support with timeout management

**Documentation**
- 16 comprehensive documentation files (2,380+ lines)
- Doxygen API documentation with groups and examples
- Target-specific build and deployment guides
- Architecture documentation with memory layout diagrams
- Troubleshooting guide for common issues
- Story file sourcing and licensing guide

### Technical Details

**Memory Architecture**
- Split memory model: dynamic (RAM) and static (ROM/flash)
- Unified API: `zmem_read_byte()`, `zmem_write_byte()`, `zmem_get_ptr()`
- Conditional compilation for minimal builds (`ZVIBE_MINIMAL_FEATURES`)
- Thread-safety: single-threaded design (no locks required)

**RISC-V System-on-Chip**
- Memory map: RAM (0x00000000), peripherals (0x40000000), flash XIP (0x80100000)
- Flash layout: bitstream (0x000000), firmware (0x100000), games (0x110000+)
- Boot flow: 8-byte stub in RAM jumps to flash XIP region
- Power-on reset: automatic 256-cycle reset pulse
- Resource usage: 539 LUTs (1.65%), 566 registers (0.87%), 8.5 BRAM tiles (11.33%)

**QSPI Flash Controller**
- Continuous read mode: 2.4x performance improvement over command mode
- Commands: QIOR (0xEB), WREN (0x06), SE (0x20), PP (0x02), RDSR (0x05)
- Dual controller architecture: separate XIP (read) and write controllers
- Pin multiplexer for read/write arbitration
- Quad I/O mode for fast reads, single I/O for writes

**Performance**
- SERV CPU: ~5 MIPS effective at 166.66 MHz (32 cycles per instruction typical)
- QSPI read: ~68 cycles per read in continuous mode (vs ~164 cycles command mode)
- UART I/O: human-limited interactive performance
- Save compression: 8-24x reduction (typical Zork save: 500-1500 bytes vs 12KB full)

### Dependencies

**Console Target**
- gcc or clang (C99 compiler)
- make (GNU Make or compatible)
- python3 (for test framework, optional)

**Windows Target**
- mingw-w64 (cross-compiler)
- WSL2 or native Linux build environment

**SAM E51 Target**
- arm-none-eabi-gcc (ARM embedded toolchain)
- Microchip Studio or compatible (optional, for debug)

**RISC-V Target**
- riscv64-unknown-elf-gcc or riscv32-unknown-elf-gcc (RV32I support)
- Vivado 2024.x or 2025.1 (Xilinx/AMD FPGA tools)
- Verilator 5.042+ (for simulation)
- Python 3 with requests (for game management)

### Known Limitations

**Z-machine Support**
- Version 3 only (Zork I/II/III, Deadline, Planetfall, etc.)
- No support for Version 4+ features (timed input, colors, mouse)
- No Blorb format support (graphics, sounds)
- Status line limited to text mode

**Hardware Requirements**
- RISC-V target requires Vivado license and Arty S7-50 FPGA
- SAM E51 target requires Curiosity Nano development board
- Flash write endurance: ~100,000 erase cycles per sector (wear leveling extends lifespan)

**Story File Limitations**
- Maximum story file size: 128KB (Z-machine V3 limit)
- Dynamic memory limited by target RAM (console: unlimited, embedded: 2-14KB for v3 stories)
- Multi-game mode: up to 8 games on RISC-V (flash capacity constraint)

### License

ZVibe is licensed under the BSD-3-Clause license (permissive, commercial-friendly).

Based on mojozork by Ryan C. Gordon.

Third-party components:
- SERV CPU by Olof Kindgren (ISC License)
- Servile wrapper by Olof Kindgren (Apache-2.0)
- UART cores by Alex Forencich (MIT License)

See LICENSE and target/riscv/serv_zvibe/LICENSE for details.

### Contributors

- Martin R. Raumann (primary developer)
- Ryan C. Gordon (mojozork original implementation)

[2.1.0]: https://github.com/emuck/zvibe/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/emuck/zvibe/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/emuck/zvibe/releases/tag/v1.0.0
