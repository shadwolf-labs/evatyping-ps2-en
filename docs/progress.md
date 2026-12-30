# Progress

## 2026-12-21 (night) - clean-up (user: "clean up any unneeded files but leave the patched version")
- Deleted (all can be rebuilt with the README's build steps): captures (screenshots, savestates of old discs)
  except captures/pcsx2, out/ (Ghidra), work/ disc, pac, atlas, audio, png, sheets, previews, the v1.0 patch.
- Kept: original .bin/.cue, test_j.bin/.cue (= v1.01), work/release (v1.01 patch), work/asr (Whisper output),
  script/ (xlsx, pics), tools, docs, captures/pcsx2 (to launch the game). Project folder 918 MB -> 242 MB.
- To work on it again: redo README "Building from source" steps 2-3 (work/disc, work/pac, work/atlas).

## 2026-12-21 (night) - v1.01 RELEASED
- Lesson 7 bonus screen logo in English (DECISIONS #30). Picture checked by extracting it from the rebuilt
  test_j.bin; title, lesson menu and Lesson 1 (subtitles) seen in PCSX2 on the new disc (captures/rel/v101_*).
- work/release/Evangelion.Typing-E.Keikaku.English.v1.01.xdelta (16,586,094 bytes; patched .bin CRC32
  858F894E), README updated, pushed, GitHub release v1.01 published.
Known unfinished (told to the user): real-PS2 check; Lesson 7 can't be reached in testing (PC CD-ROM); Lesson
  4/6 end-of-round balloons not seen in the emulator; small Japanese marks kept (警告, 外, 危/安, scenery signs);
  lessons capitals only (user's decision); review queue REVIEW_LOG.md not reviewed by the user.

## 2026-12-21 (night) - v1.0 RELEASED
- The user said "publish as v1.0". tools/release.py (vcdiff.py from Oh My Goddess) made
  work/release/Evangelion.Typing-E.Keikaku.English.v1.0.xdelta (16,642,147 bytes) + README.txt; applying it to
  the Redump .bin gives test_j.bin exactly (CRC32 EB4B1F13). A clean build from the repository files alone
  (D:, deleted afterwards) gave a byte-identical test_j.bin.
- README.md with screenshots (screenshots/), .gitignore (no game data; script/pics and the xlsx excluded),
  personal folder paths in CLAUDE.md / GLOSSARY.md made relative. Git initialised, committed as shadwolf-labs,
  pushed to https://github.com/shadwolf-labs/evatyping-ps2-en, release v1.0 published with the patch.
- Keep: the original .bin/.cue, test_j.bin (= the patched release disc), work/release, script/ (incl. xlsx, pics).

## 2026-12-21 (evening) - English title logo
Finished
- User saw the title in PCSX2 and asked for the logo in English (DECISIONS #29): TYPING and PROJECT redrawn in the
  logo's style (tools/titlelogo.py), series logo kept. test_j.bin rebuilt; title seen in PCSX2 (captures/p26/title_b.png).
- Launching the game for the user: our PCSX2 copy, visible, sound on (OutputMuted false), `-batch -fastboot -- <full
  path to test_j.bin>` (the .cue is refused). Muted again afterwards for the hidden runs.
- Repo address from the user: https://github.com/shadwolf-labs/evatyping-ps2-en (CLAUDE.md, PLAN.md updated;
  nothing pushed - git waits until the translation is finished).
Next
- (done in v1.01) The same Typing E logo on the Lesson 7 bonus screen.

## 2026-12-21 (later) - real voice subtitles, script workbook
Finished
- **Subtitles for every voiced line without on-screen text** (86 clips; title call left out, DECISIONS #28; DECISIONS #24-26, tools/subs.py,
  NOTES.md "Voice subtitles"). The game's own (debug-menu) text printer draws them on a black box at the bottom,
  two rows at most, changing line where the speaker pauses (tools/subtimes.py: Whisper word times + pauses,
  script/subanchors.tsv -> script/subtimes.tsv). Clips that have a speech balloon get none.
  Seen in PCSX2 (captures/s2): Maya's welcome after New Player, Lesson 1 introduction (all 9 lines in turn),
  Lecture pages, Lesson 2 introduction (balloon lines without a duplicate subtitle), Lesson 5 introduction,
  Lesson 5 end talk ("Idiot! What are you doing?!", "I'm sorry..."), Maya's results comments (Lessons 3, 5),
  Lesson 6 MAGI announcements (moved to the top band: DECISIONS #27), Lesson 3 end balloon (Gendo, voice on),
  Lesson 1 Level 1 Step 1 played to the end (typed from the list in order) -> results comment subtitled.
- Lesson 6 run to its losing end in PCSX2 (captures/s2/p*): countdown subtitle, alert, results screen with the
  English certificate and FAILED stamp (until now seen in previews only) and Maya's comment subtitled.
- script/TypingE_script.xlsx (tools/script_xlsx.py): Voices, Pictures (original lettering as an image beside
  the English), Pieces, Balloons, Lessons.
Learned
- Voice busy flags are 32-bit words (0x1CE450 + 4n), not bytes. All voices play through FUN_0014ba58.
- The ELF's debug sections (~75 KB, never loaded) give room for new code without growing the file on disc.
Didn't work
- First timing (by English line length) was up to 3 s early: replaced by Japanese anchors + Whisper word times.
Next
- Not yet seen in the emulator (same code path as the ones seen): Lesson 4/6 end-of-round balloons (the Lesson 6
  self-destruct ending shows the alert, not a balloon).
- Review queue for the user: REVIEW_LOG.md. test_j.bin is current (all of the above).
- Lesson 5 timer: no Japanese mark there (only a tiny decoration) - nothing to do.
- Repo name from the user; review by the user (REVIEW_LOG.md); real-PS2 check; release only when the user says.

## 2026-12-21 - all lessons in English, lesson menu and info pages
Finished
- **Every lesson level is now English** (18 lists made by tools/make_lessons.py, DECISIONS #9-11). Seen in
  the game: Lesson 1 Level 3 sentences, Lesson 2 Level 2 (typed letters counted), Lessons 3, 4, 5 and 6
  Level 2 (captures/p8, p10, p11, p12). Lessons 4 and 5 needed the centring fix; Lesson 5 and 6 words are
  kept short enough for their boxes.
- The lesson file outgrew its place in memory and on the disc: moved (DECISIONS #10); the build now
  checks every limit before writing the test disc (and writes nothing if one fails).
- Pictures in English and seen in game: lesson menu (titles, help text, Total Score / Key Score / Back),
  lesson titles, info pages of Lessons 2-6, the red "Menu" buttons.
- Lesson 1 info pages (ET8S002) and Lesson 1 lecture + step cards (ET1M002, 59 pieces) in English:
  tools/pieces.py letters the pieces, packs them into a fresh picture and rewrites the rectangle table in
  the program (seen in game: captures/p13 info pages, captures/p15 lecture pages).
- Lesson 1 typing screen (ET1M001): Typed / Misses / Time / Accuracy, Quit buttons, LECTURE START / END
  captions, finger legend; Lesson 1 results screen (ET1M003): Results Report, Total Typed, Mistypes, Time
  Taken, Worst 5 Keys, Next / Retry / Menu (all states). Typing screen seen in game (captures/p14).
- Results screens of Lessons 2-5 (ET2M005, ET3M009, ET4M011, ET5M006; Lesson 2 = Lesson 1's layout).
  Seen in preview pictures only (reaching them needs a finished level).
- Lesson 2: "LEFT 20" question counter (ET2M003, seen in game, captures/p16); Misato's 7 speech balloons
  (ET2M004, tools/balloons.py: erases inside the balloon outline only, stacked English lines) - preview only,
  they show at the end of a round.
- Lesson 3: captions TRAINING OVER / SHUTDOWN (ET3M004), Misato's and Gendo's 7 balloons (ET3M006).
  Lesson 4: "LEFT n" on the glass counter (ET4M003; seen in game, captures/p18), Asuka's 3 balloons
  (ET4M008-010). picedit got an erase mode "dark" (refills only the letters, keeps shading).
- Lesson 5 intro UNIT-01/UNIT-02 (ET5M005). Lesson 6: MOTION / RESOLUTION headings (ET6M001), VOTING /
  APPROVED / REJECTED (ET6M002) - seen in game (captures/p19); Ritsuko/Maya's 7 balloons (ET6M005).
- Lesson 6 results (ET6M006): labels, buttons, the certificate relettered in English (CERTIFICATE / Word
  Processing Exam, Grade 1 / Tokyo-3 standard ...), new FAILED stamp (tools/stamp.py). Lesson 7 (Bonus)
  screen pieces (ET7M019): Accuracy, Time Left, Results Report, buttons, "Press ×, Esc or right-click to
  close the results panel." Preview only (Lesson 7 needs the PC CD-ROM swapped in; Lesson 6 results need a
  finished level).
- Voice script: script/voices.tsv - all 113 clips, Japanese (consensus of Whisper large-v3, large-v2 and
  anime-whisper, one model at a time) and English subtitles.
Learned
- Lists are copied one at a time into a 2000-byte buffer; the whole file is loaded once at start-up.
- English letters are 16 px wide in the lesson font (Japanese 24 px).
Didn't work
- First build with the English lists stopped: the lesson file no longer fit (fixed as above).
Next
- Left in Japanese on purpose: Lesson 6 alert 警告 (DECISIONS #17); scenery in Lesson 7 illustrations
  (shop sign 近江屋, 足元注意 sign) and the Typing Project E logo (logo art is kept, as on the title).
- Lesson 3 timer mark 外 (external power) kept (DECISIONS #23); check whether the Lesson 5 timer mark is the same.
- Play a level to the end (20 words) to see a results screen and balloons in game: game.py would need to
  read the current word from memory to type it.
- Total Score / Key Score screens and the Quit/Menu bar: English, seen working in PCSX2 (captures/p21, p22).
  All results screens (Lessons 1-7) and Lesson 7 screen pieces are done (previews; need a finished round
  to see in game). Trial-version badge 体験版 left alone (never shown on this disc).
- User decisions 2026-12-21 done (DECISIONS #20): capitals kept; "Section Chief Ono"; OPTION screens in
  English (seen in PCSX2, captures/p23, p24: Input Setup, Romaji Chart, Sound On/Off; 有/無 -> tick/cross);
  title credit moved up into the safe area (seen, captures/p25/t.png). Repo name: user will give it later.
- game.py can now play a Lesson 2 round to the end (auto step). Seen in PCSX2: results screen CLEAR and
  FAULT, PERFECT BONUS, Misato's balloons (captures/p31, p34, p35, p36).
- Voice subtitles: the game's own balloons now also show while the voice plays (DECISIONS #21) - Lessons 2,
  3, 4, 6; seen in PCSX2 for L2 start+clear, L3/L4/L6 start (p36, p37). The end-of-round balloons of L3/L4/L6
  use the same code but were not reached in the emulator yet (their word index is a local variable).
- Still without text when spoken: Lesson 5 talk scene, Shinji's comments on the Lesson 1 results screens (with
  the voice off the game shows only one generic message, so the balloon trick does not fit), Maya's welcome
  (ET0V), lecture voices (check whether they read the page text aloud), info-page voices (ET8V).
  Plan for these ("real" subtitles): render each line as a picture strip (as for the balloons) and show it as
  an extra sprite while the voice plays - needs a picture that is in memory at that time with free atlas
  room, a free sprite slot and a rectangle-table entry, plus a hook where FUN_0014ba58 starts the voice.
  First step: find how FUN_0010ccb0 picks its picture ("1, 0xE" = loaded slot?) and which slots are free.
- Subtitles for the voices with no on-screen text (needs new drawing code in the program).
- Lesson 7 (Bonus) needs the PC CD-ROM "Typing Project E" swapped in, so it can't be reached in testing;
  its lists and pictures are English anyway.

## 2026-12-20/21 - milestone 1 done, English lessons proven, picture tools, first pictures in English
Finished
- Disc = exact Redump match. Everything extracted (work/disc); Ghidra analysis + export (out/ghidra).
- Formats cracked (NOTES.md): PAC archives + their run-length packing, pictures (8-bit + palette; 272 of them),
  lesson lists (ET0M.BIN) and their letter codes, voice bank EVA.IPA (113 clips, 22050 Hz).
- Private PCSX2 with an emulated USB keyboard: typing in the game proven (15 letters typed, 0 mistakes).
- **English lessons: possible and cheap.** A data-only patch makes every level accept letters; tested in
  Lesson 2 Level 2 (was Japanese): the game showed ANGEL and counted it typed (captures/t/z*.png).
  Limits: capitals, digits and - ; : / , . only (no lower case, no ' ? !); each list keeps its entry count.
  Lists to write: Lesson 1 Level 3 (3 lists) and Levels 2-3 of Lessons 2-7 (12 lists), 34-164 entries each.
  The Level 1 lists and Lesson 1 Levels 1-2 are already English.
- Build: tools/build.py makes test_j.bin (program patch, lesson lists, edited pictures).
- Picture tools: tools/pics.py atlas/from_atlas (exact round trip), tools/picedit.py (English lettering from
  script/pictures.json). Done and seen in the game: all memory-card messages and dialogs (ET2S003), the
  start-up memory-card screens (ET_Q), the title menu, "TV Tokyo" and the title credit
  "Translation by shadwolf-labs" (captures/p2/d.png, captures/p3/hover.png).
- Voices: all 113 clips as WAV (work/audio/voices), heard by Whisper large-v3 (work/asr/large-v3_all.txt);
  anime-whisper running for the consensus.
Learned
- Picture coordinates: the screen is the 640x480 picture shown 1.25x in our 800x600 screenshots.
- Dialog windows are shown smaller than drawn; 15 px lettering stays readable.
Didn't work
- PCSX2 2.8.2 refuses the .cue: boot the .bin.
- A lesson list shorter than the original breaks the level (the counts are in the program): keep the counts.
Next
- More pictures: lesson menu, info texts, option screens, results, lecture text, speech balloons.
- Voices: compare large-v3 with anime-whisper, decide which clips need subtitles (most have on-screen
  balloons?) and how to show them.
- Write the English lesson lists (15 lists).
For the user to decide (nothing blocks the work)
- Lower-case lessons would need new letters drawn into the game font and program changes - capitals only for
  now (DECISIONS #3). OK?
- The OPTION screen's romaji spelling choices (SHI/SI, TSU/TU ...) mean nothing for English lessons: relabel
  them, or leave them as they are?
- The title credit sits on the bottom copyright line like the original text (may be near the edge on old TVs).
- Repo name (proposed github.com/shadwolf-labs/typinge-ps2-en).
