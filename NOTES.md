# Technical notes - Typing-E Keikaku (PS2, SLPS-20094)

Artdink 2001 (Gainax licence). First survey 2026-12-20 (Claude app, tools/survey/), verified and extended
2026-12-20/21 in Claude Code.

## Disc
- CD-ROM, one MODE2/2352 track, 14,459 sectors, 34,007,568 bytes. **Exact Redump match** (libretro's copy of the
  Redump PS2 dat, version 2026.11.14; redump.org refused connections): "TVware Jouhou Kakumei Series - Shin Seiki
  Evangelion - Typing E Keikaku (Japan)", CRC32 5ED6B6E5, MD5 5bf2ec1045193f9d4aa09704292ff1bd,
  SHA-1 a12d6813a25bea6a9132162142aceabf0cbfbde0.
- SYSTEM.CNF: BOOT2 = cdrom0:\SLPS_200.94;1, VER 1.03, NTSC. Files in work/disc (tools/ps2/disc_extract.py).
- PCSX2 2.8.2 (our copy) boots the .bin directly; it REFUSES the .cue ("Unable to identify the ISO image type").

## Program SLPS_200.94
- .text 0x100000 (file 0x1000) .. ; .data 0x1AE000 (file 0xAF000); .rodata 0x1F3D00 (file 0xF4D00);
  .sdata 0x1FDA00 (file 0xFEA00); .bss 0x200B00. $gp = 0x2058F0. No symbols.
- Ghidra project out/ghidra/typinge.gpr, export out/ghidra/export (decomp.c, functions.tsv, strings.tsv);
  out/fn.py ADDR prints one function from decomp.c. The Ghidra .bat files must be started through a path
  WITHOUT parentheses (the folder name's "(Japan)" breaks them): a junction
  %TEMP%\claude\...\scratchpad\te -> project folder was used.
- Only plain Japanese in the program: the title and the 1,012-entry glyph table (u16 Shift-JIS, little endian,
  at 0x1F7690 = file 0xF8690; FUN_00151408 maps Shift-JIS -> index for the KANJI.AGI system font).

## Archives (.PAC) - tools/pac.py
- u32 count, then 20-byte records (u32 offset, u32 size, char name[12]). ET_M 64 members, ET_S 32, ET_Q 2;
  ET_M/ET0M.BIN (lesson lists) has the same index but plain members, packed back to back (no alignment).
- The program loads ET_M.PAC whole at 0xD91D40 and ET_S.PAC at 0x195EA10 (FUN_00101658); a member is found by
  name (FUN_00109f20) and unpacked by FUN_00109d90 = run-length: byte b < 0x80: b literal bytes follow;
  b >= 0x80: next byte repeated b & 0x7F times. Our packer (pac.rle) is ~23% smaller than the original's.
- Unpacked member = u32 count, count x (u32 offset, u32 size), pictures. Picture (tools/pics.py): 0x30 header
  (0x0E = 0x13 PSMT8, u16 width 0x18, u16 height 0x1A, u32 palette offset 0x1C), 8-bit pixels, 256-colour
  RGBA palette (CSM1 order, alpha 0x80 = opaque). Pictures are 256 px wide strips; a member's strips side by
  side form one atlas (screen layouts are drawn from sprite tables in .data, e.g. 0x1C0D40).
- 272 pictures: work/png/<archive>/<member>_<n>.png, contact sheets work/sheets/*.png. Japanese text in
  pictures is the bulk of the translation (menus, buttons, help/info texts, lecture text, results panels,
  memory-card messages, speech balloons drawn VERTICALLY). Inventory ET_M_09-23: work/inventory_ET_M_09-23.md.
- ET_S/ET0S001.BIN = the lesson font picture (3 strips): Latin part 24 glyphs per row (digits, A-Z, - ; : / , .
  plus a teal copy for typed letters), then kana and ~900 kanji in 16-per-row cells.

## Lesson lists (ET_M/ET0M.BIN) - tools/lesson.py
- 27 members, entries 0-terminated (a 0x10-0x12 byte takes the next byte with it). Lesson code: 0x18 space,
  0x20-0x29 digits, 0x2A-0x43 A-Z, 0x44-0x49 - ; : / , . , 0x5E-0xE6 kana, 0x10-0x12 + byte = kanji cells.
- Members (work/et0m_decoded.txt): 010-013 Lesson 1 Level 1 finger drills (Latin), 014-016 Lesson 1 Level 2
  Steps 1-3 (ENGLISH words, numbers, symbols - already English), 017-019 Lesson 1 Level 3 (kana -> romaji),
  then per lesson N = 2..7: 0N0 Level 1 = English words (already English), 0N1/0N2 Level 2/3 = Japanese
  words: single kana entries, or pairs (display with kanji, kana reading).
- How the target is made: level type DAT_001FDB04 (0 = Level 1, 1 = Level 2, 2 = Level 3, 3 = lecture).
  Level 1: the entry itself is typed. Other levels: FUN_0014c900 turns the kana reading into romaji with the
  table of 256 string pointers at 0x1CE588 (mode 0) / +0x400 (alternative spellings chosen in OPTION: SHI,
  CHI, TSU, FU, JI, X..), then ASCII - 0x17 back to lesson code (' ' -> 0x18, '-' -> 0x44); kana pairs
  (ち+ゃ ...) are first merged by the table at 0x1CF188.
- **English in every level: tools/elfpatch.py "passthrough"** rewrites the table strings for codes 0x20-0x49
  (were KYA .. PYO, empty for , .) to the single character code + 0x17, so the conversion gives each Latin code
  back unchanged. Tested in PCSX2 (captures/t/z*.png): Lesson 2 Level 2 showed "ANGEL" and counted it typed.
- The program picks entries by index up to a FIXED count per level (e.g. 74 for ET0M021): an English list must
  keep the original's number of entries (fewer -> missing ones read as entry 0).
- Display: one-byte Latin codes use the Latin glyph rows (glyph = code + 0x10); no lower case, no ' ? ! in the
  typing font. Apostrophe cannot be a typing target (0x27 - 0x17 = 0x10 is the 2-byte prefix).
- 0x18 = typed space; 0x1C = display-only space (its table entry is empty: shown, not typed).
- Loading: FUN_0010a898 reads the whole ET0M.BIN once at start-up (originally to 0x1CDF238, only 0x5400
  bytes before the next buffer at 0x1CE4638); FUN_0010a8e0 copies ONE list into 0x1AE980 (2000 bytes, next
  data 0x1AF150) and indexes its entries at 0x1AE4D0. elfpatch.move_lessons loads it at 0x1CD6000 instead
  (ET_S.PAC area 0x195EA10-0x1CDEA10, read whole by FUN_00153aa8 at start-up; original ET_S ends 0x1CD4494).
- Centring: Lesson 4 signs (FUN_0011a148, 0x11C614/0x11C71C) and Lesson 5 bar (FUN_001215d0, 0x12217C/
  0x12233C) use x -= 12 * characters (24 px glyphs); English glyphs are 16 px -> elfpatch.centre_latin uses 8.
- Screen room for English (seen): Lesson 1 Level 3 panel ~26 letters, Lesson 5 bar ~13, Lesson 6 box ~14.

## Disc rebuilding - tools/ps2/binpatch.py
- A file must fit the sectors up to the next file; if it outgrows them it is moved to the unused sectors after
  the last file (SYSTEM.CNF ends at 14308; 14309-14458 are blank padding inside the volume) and its directory
  record gets the new LBA. ET0M.BIN now lives at sector 14310. All size checks run before anything is written.

## Sprite rectangle tables (program .data)
- u16 (x, y, w, h) in atlas coordinates (atlas = a picture member's 256-px strips side by side;
  work/atlas/<ARCH>/<MEMBER>.png). Dialog ET2S003 at 0x1BCD40; info pages ET8S002 0x1C0340 (23 phrase pieces,
  then layout records rect index, x, y as u32), ET8S003 0x1C05B8, 004 0x1C0678, 005 0x1C0760, 006 0x1C0820,
  007 0x1C0970, 008 0x1C0AD0. ET1M002 (Lesson 1 lecture + step cards) 0x1C19F0, 59 pieces, then layout
  records (piece, x, y, 0). work/rects.py W H minrun scans for such tables (768x512 scan listed many more:
  0x1C1F96.., 0x1C39BE.., 0x1C501E.., 0x1C79AE.. look like the Lesson 2-7 equivalents).
- tools/pieces.py re-letters such piece pictures and rewrites their table (layout records untouched).
- Lesson 1 screens: score panel + Quit + LECTURE START/END + finger legend = ET1M001 (pictures.json);
  results screen = ET1M003; lecture = ET1M002 (pieces). Lecture pages wait for the voice clip to end.
- Lesson menu pointer positions (game coords): lessons 1-6 (80,276) (160,332) (240,276) (320,332)
  (400,276) (480,332); in a lesson menu: Lecture (539,270), Level 2 (500,323), Level 3 (452,436);
  Level 3 Step 1 label (56,77).

## Voices - tools/voices.py
- ET_V/EVA.IPA: "HEAD" (data at 0x800, 128 slots), "OFFT" records from 0x30 (u32 offset, u32 size, 0, 0);
  113 clips, headerless mono PS2 ADPCM at **22050 Hz** (checked with Whisper: 44100 garbles). Names from the
  pointer list at 0x1CE288 (ET0V001-011, ET1V001-044, ET2V..ET8V): the record number = list index.
  ET1V001 = Maya introducing Lesson 1 (41 s). WAVs: work/audio/voices/NNN_NAME.wav.
- ET_W/SE.BIN: sound effects bank ("EVA_SE.VH/VB"); ET_D/EVA.BD/HD/SQ: music.

## PCSX2 automation - tools/game.py
- Private copy captures/pcsx2 (from Oh My Goddess's copy), PINE 28140, hidden desktop "eva_typinge_capture",
  USB1 = "hidkbd" (PCSX2's USB keyboard): key messages posted to the window reach the game as USB keys.
  Proven: typing "HUFF NUB GRUBBY" in Lesson 1 Level 2 Step 1 counted 15 characters, 0 mistakes.
- The game is pointer-driven: pointer x,y (640x480) at 0x1CF2778 / 0x1CF277C (write via PINE: step point:X:Y);
  Return or Circle clicks (Cross does not). The pointer drifts left by itself in PCSX2.
- Save states hold the old program: test a new disc from a cold boot (macro "menu": title -> New Registration
  -> format card -> default name -> lesson menu). Loading a state also briefly unplugs the memory card.
- Buttons react only on their left/centre part (click the middle of the label).

## Voice on/off and balloons (2026-12-21)
- Byte 0x1AF2D0 = voice on (OPTION "Voice"), 0x1AF2D1 = music. Every check of it: tools/survey/voiceflag_sites.py
  -> work/voiceflag_sites.txt (88 sites; code "lui v0,0x1b / lb v0,-0xd30(v0) / bnez|beqz v0").
- FUN_0014ba58(voice, ms) plays a voice clip if the voice is on, else starts a ms timer; the lesson's
  "finished" handler (DAT_001fdad4 = 100/0x65/0x66.. selects which) then hides the balloon and moves on.
- Balloon sprites per lesson: L2 FUN_00113680 sprites 0xC/0xF/0x12 (hide FUN_001160b8); L3 FUN_00119428 ->
  0x91/0x92 (hide FUN_00119118, always); L4 FUN_001204b8 0xB6/0xB7 (hide FUN_00120a20); L6 FUN_001282b8 -> 0x91
  (hide FUN_00127848, always). L5 (FUN_001215d0) has no balloon: voice off -> a different flow (state 0x19..).
  Other families not yet studied: FUN_00111bc0 (Lesson 1?) FUN_0014ae20 windows; sprite 0x89 in
  0x12c5d8-0x13a1c0 (FUN_0010ccb0(0x89, .. 0x1c2930)); 0x8d in 0x142208/0x142cb8.
- elfpatch.balloons_with_voice nops the bnez at each BALLOON_SITES address. Seen in PCSX2 with voice on:
  L2 start + clear (captures/p36), L3/L4/L6 start (p37), L4 balloon hides when the voice ends.

## Test automation - tools/game.py (2026-12-21)
- auto:ADDR:STRIDE:N[:S[:ZADDR]] types the current target read from memory. Lesson 2: index DAT_001fdb90
  (re-rolled at random until an unused word, so wait until it holds still), entries single (stride 4).
  Lesson 2 round state 0x1AFFF8 (0x63 typing, 0xB.. end), mistypes counter 0x1B0014.
- Other lessons keep the index in a local (stack) variable: L3 FUN_001162f8 line 7141 (iStack_74, pairs), etc.
- dump:ADDR:LEN:NAME reads memory over PINE (slow, ~50 KB/s).
- Letters must not be bound in PCSX2 (DECISIONS #22). After loading a save state, input did not reach the game.
- Sprites (for a future subtitle sprite): 256 records of 0x28 bytes at 0x1B04D0. +0 flags (0x40 = shown;
  FUN_0010c5a8 show / FUN_0010c658 hide), +2 picture slot (byte), +6 draw order (u16), +8/+A x/y, +0x10 rect ptr
  (rect table + layout piece*8), +0x14 layout ptr, +0x1C rect table, +0x20 layout table. Set by
  FUN_0010ccb0(sprite, flags, slot, order, x, y, rects, layouts, frame). Drawn every frame by the loop in
  FUN_00106xxx (line ~3486: FUN_00106588(1, order, sprite)) for each shown sprite with a rect.
- Voice clips: FUN_0014b700(file, n) loads clip n (n < 0x16; handles at 0x1CE46F8), FUN_0014ba58(n, ms)
  plays it (busy flag = 32-bit word 0x1CE450 + 4n, cleared when it ends), FUN_0014b870(n) unloads. File names are
  strings in .data (e.g. 0x1F5540 "ET1V036.BIN"; Lesson 1 result comments ET1V022-044, loaded per lesson
  FUN_0012d670 by accuracy and DAT_001fdb08).

## Voice subtitles - tools/subs.py (2026-12-21)
- Window manager: 32 windows at 0x1CE4900 (0x20 bytes: callback, x, y, w, h floats, +0x14 draw flag, +0x18 frame);
  FUN_001504a8 calls every callback with 3 (update) then, if +0x14, with 4 (draw) each frame. The root window
  (FUN_0014f8c0(0x1015C8) in FUN_00101658) runs the whole game on 3 and ignores 4: our sub_root wraps it.
- System font (debug menus): KANJI.AGI / KANJIH.AGI loaded to VRAM at start-up (FUN_00151bf8(1)); printer
  FUN_001528e0(text) at cursor FUN_00151db0(x, y) inside margins FUN_00151fb0 / FUN_00152030 (floats in f12/f13,
  relative to the current window); size FUN_001520b0(0..2) = 20x40 / 24x48 / 28x56, half-width glyph = w/2 x h/2
  from an 8x16 cell (FUN_001512e8 table 0x1F72B8); colours 0x1F7240 (index 7 = white); ESC codes and \n handled
  (FUN_00151850). Letters have an opaque black cell, so a black box behind looks seamless. Advance was w/1.5,
  patched to w/2 (0x152524, 0x152554) - only the system font uses it.
- Flat rectangle: FUN_0014f230 begin, FUN_00175988(r,g,b,a), FUN_001759a8(x0,y0,x1,y1,z) (z 0xFFFF to be in
  front), FUN_00175230 draw, FUN_0014f278 end (as the window frame FUN_0014f720).
- Voice slots (22): FUN_0014b368 loads by name: 0x1CE46F8[n] = clip index (ET_V list = voices.tsv order),
  0x1CE47A8[n] = 0x14 for ET_V clips; FUN_0014ba58 (the only voice player) sets the busy WORD 0x1CE450+4n.
- Memory: .bss ends 0x1D00230; SetupHeap arg 0x10006C/0x100074, malloc-arena size 0x1000D8/0x1000DC, sbrk break
  word 0x1F3558. The heap is used only for small file loads (AGI pictures/fonts, FUN_00153738). ELF debug
  sections (file 0x101A84..end, ~75 KB) are never loaded: our block is stored there as a third PT_LOAD.
- Timing: tools/subtimes.py -> script/subtimes.tsv (anchors script/subanchors.tsv, Whisper large-v3 word times
  work/asr/large-v3/*.json, pauses from the WAVs).
