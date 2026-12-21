# Decisions

User decisions of 2026-12-20 are in docs/PLAN.md ("Decisions made by the user"). Decisions taken
while working unattended go here, each with how to reverse it.

1. **Private PCSX2 copy** (captures/pcsx2, from Oh My Goddess's copy, v2.8.2): PINE 28140, hidden desktop
   "eva_typinge_capture", USB port 1 = PCSX2's emulated USB keyboard ("hidkbd"). Boots test_j.bin directly
   (this PCSX2 refuses the .cue). Reverse: delete captures/pcsx2.
2. **English in every lesson level via a data-only program patch** (tools/elfpatch.py "passthrough"): the
   kana->romaji table entries for the letter/digit codes give the letter back unchanged, so a lesson list may
   hold English words in levels that were kana. No code changed. Reverse: elfpatch.apply_all returns d.
3. **English lessons are UPPER CASE only, without ' ? !** - the typing font has only capitals, digits and
   - ; : / , . (lower case would need new font art plus program changes: noted for the user). Each English list
   keeps the original's number of entries (the program's counts are fixed).
4. **Picture text is relettered in Bahnschrift** (as Oh My Goddess) - dialogs black on grey, titles yellow on
   brown, title menu orange with black edge and blue shadow; copyright line in Arial Bold like the original.
   The atlas pixels take the nearest colours of each picture's own palette. Reverse: delete the entry in
   script/pictures.json.
5. **Title menu names**: 新規登録 "New Player", データロード "Load Data", 終了 "Quit" (GLOSSARY).
6. **Title screen credit** "Translation by shadwolf-labs" on the copyright line, right of ARTDINK
   CORPORATION; "テレビ東京" -> "TV Tokyo". The copyright line sits low on the screen (as the original's):
   the user may want it higher (TV-safe area). Reverse: script/pictures.json ET_S/ET2S002 boxes 0-1.
7. **Voice clips are 22050 Hz** (ET1V001 heard by Whisper large-v3 at 22050 vs 44100: only 22050 makes sense).
8. **anime-whisper is run from Gunbuster PCE's Python environment and model files, read-only** (offline,
   loaded from its folder; nothing written there), instead of downloading a second copy onto the full C: drive.
9. **The 18 Japanese lesson lists are replaced by English made by tools/make_lessons.py**: Evangelion terms
   (English-release spellings), the series' episode titles and short lines, everyday words, and for Lesson 1
   Level 3 short sentences (with pangrams). Each English entry gets about the same TYPED length as the
   Japanese one (so difficulty climbs as before), within what each screen shows: Lesson 5 at most 13 letters,
   Lesson 6 at most 14, and each list under the program's 2000-byte list buffer. Lesson 1 Level 3 sentences
   are at most 24 letters (the original went to 37). Reverse: delete script/lessons/*.txt (or edit the pools
   in make_lessons.py and rerun; it overwrites the files).
10. **The lesson file moved** (it grew from 20.9 KB to ~30 KB): in memory from 0x1CDF238 (only 21.5 KB room)
    to 0x1CD6000, in the unused end of the area the program keeps for ET_S.PAC (above the end of even the
    original ET_S.PAC; build.py checks both limits). On the disc, binpatch moves a file that outgrew its
    sectors into the unused sectors after the last file (sector 14310; the disc keeps its size). Two
    instructions changed (elfpatch.move_lessons). Reverse: drop move_lessons from elfpatch.apply_all and keep
    the lists under 21.5 KB.
11. **Lessons 4 and 5 centre the word for 16 px English letters** instead of 24 px Japanese ones (four
    "12" constants -> 8, elfpatch.centre_latin). Seen in game: ship sign and word bar centred.
12. **Menu button** text: "Menu" (メニューへ / メニュー on the red and pink buttons).
13. **Lesson 1 Level 3 is "Sentences"** (was ローマ字入力 romaji input; its steps 50音 / 濁音... are now
    "Short sentences" / "More sentences"), since its lists are English sentences now.
14. **Lesson screen labels**: 入力文字数 Typed, ミス文字数 Misses, 時間 Time, 正解率 Accuracy, 成績結果報告
    Results Report, 総文字数 Total Typed, ミスタイプ数 Mistypes, 所要時間 Time Taken, 苦手文字ワースト5 Worst 5
    Keys, 次へ Next, リトライ Retry, 終了 Quit; the units 字 / 回 after numbers are dropped. 人差し指/中指/
    薬指/小指 Index/Middle/Ring/Little; 守備範囲 "keys" (Index finger keys). Reverse: script/pictures.json and
    tools/pieces.py.
15. **Speech balloons**: vertical Japanese balloons get short stacked English lines (horizontal), black
    Bahnschrift, inside the same balloon shape (tools/balloons.py). Misato (Lesson 2): よっしゃー All right!,
    さぁ、はりきっていこうっ Okay, let's give it our all!, がーん… Oh no..., くー！なんでなのー！ Argh! Why?!,
    なんかいやーんな感じ… This feels kinda bad..., んー、気持ちいいわぁ Mmm, this feels great!,
    楽勝、楽勝！ Piece of cake!  Question counter 残り n 問 -> "LEFT n". Reverse: remove from BALLOONS /
    pictures.json.
16. Lesson 3/4 wording: 演習終了 TRAINING OVER, 活動停止 SHUTDOWN; ナイス、アスカ！ Nice one, Asuka!,
    やったわね！ You did it!, ありがとね、レイ Thanks, Rei., 落ち着いて行くんだ、レイ Stay calm, Rei.,
    もっと周りを見ろ Look around you more., やる気がないのか Don't you want to do this?; Asuka: さあ、どっから
    でもかかってらっしゃい！ Come on, bring it on!, ま、ざっとこんなもんかしら Well, that's how it's done.,
    バカっ 何やってんのよ Idiot! What are you doing?! ("Idiot!" red like the original's バカっ).
17. **Lesson 6 alert screen keeps its two small 警告 ("warning")** above and below the huge English "ALERT":
    they sit on a see-through panel over stripes and photo that cannot be rebuilt cleanly, and ALERT says
    the same. Reverse: add ET_M/ET6M003 boxes (e.g. a solid dark panel with "WARNING").
    MAGI: 提訴 MOTION, 決議 RESOLUTION, 審議中 VOTING, 承認 APPROVED, 否決 REJECTED; 初号機/弐号機 (Lesson 5
    intro) stacked U-N-I-T-0-1 / U-N-I-T-0-2.
18. Lesson 6/7 results: 正解問題数 Correct, 解答文字数 Typed, 正解率 Accuracy, 残存時間 Time Left; the
    certificate 認定証 is relettered horizontally (the original is vertical), the issuer's name as "Section
    Chief Ono" (小野, given name hidden under the seal); 不合格 seal -> a new red FAILED stamp tilted like the
    original (tools/stamp.py). Reverse: script/pictures.json ET6M006 / ET7M019, drop stamp.render from build.
19. Left as is: ET2S004 体験版 ("trial version") badge - only used by demo discs, never on this retail disc.
    Score screens: トータルスコア Total Score, キータイプスコア Key Score, キー別評価 By Key, 指別成績 By Finger,
    暗号 CODE (next to PASSWORD), 終了 / メニューに戻る Quit / Menu.
20. User decisions 2026-12-21: (a) lessons stay in CAPITALS (no lower-case font work); (b) certificate issuer
    "Section Chief Ono" (signature 小野正勝?, last character under the seal); (c) OPTION screens translated,
    kana/romaji charts kept as reference, note "Choose your romaji style (Japanese typing only)";
    ローマ式 = "Kunrei" (the SI/TU style), ヘボン式 = "Hepburn"; 入力方式調整 Input Setup, ローマ字一覧 Romaji
    Chart, 音のON/OFF Sound On/Off, 音声 Voice, 音楽 Music, キャンセル Cancel. 無/有 marks kept (tiny, unknown use).
    (d) title credit moved up into the TV-safe area, right-aligned above the copyright line
    (ET_S/ET2S002 box 1). Reverse: script/pictures.json.
21. **Voice subtitles through the game's own balloons.** With the voice switched off (OPTION) the game shows
    each voiced line as a speech-balloon picture (already lettered in English); with the voice on it only
    plays the voice. elfpatch.balloons_with_voice makes the balloon show while the voice plays too (and it is
    hidden when the voice ends, as before). Done for Lessons 2, 3, 4, 6 (start, clear, fault lines). Uses the
    game's own art and timing, works the same on a real PS2. Reverse: remove balloons_with_voice from
    elfpatch.apply_all (or single sites from BALLOON_SITES).
22. **Private PCSX2 key bindings** (captures/pcsx2 only): pad buttons moved to F1-F11 and the hotkeys P (pause),
    O (speed), V (video capture) removed - typing those letters paused the emulator / recorded videos during
    test runs (the cause of the huge mistype counts). tools/ps2/pcsx2_setup.py; old ini in work/PCSX2.ini.bak.
23. Lesson 3 timer: the tiny 外 mark (12x12 px, ET_M/ET3M005 ~(105,98)) = the Eva's "external power"
    indicator from the series; kept as instrument art (no room for readable English), like 警告 (#17).
    Reverse: add a box for ET_M/ET3M005 in script/pictures.json.
24. **Real subtitles for every voiced line that has no text on screen** (87 clips: Maya's welcome and lesson-menu
    lines, Lesson 1 lecture / level / results comments, the lesson introductions, Lesson 5 talk, MAGI
    announcements, Maya's results comments ET8V). Drawn with the game's own system font (the debug-menu text
    printer, KANJIH.AGI) on a black box, centred, at most 2 rows, bottom of the screen inside the safe area
    (rows at y 366/392 of 448); each long clip changes line at the pause where the next sentence starts
    (Whisper word times + pauses, script/subanchors.tsv). Clips with a balloon (DECISIONS #21) get none. Code
    and text live in a new program segment above the game's data (heap start moved up 21 KB of ~2 MB; the
    heap only holds small files while they load). Shown only while the voice plays (voice off = nothing).
    Reverse: drop subs.apply from tools/build.py.
25. Lines about romaji (Maya, ET1V001/018/019/020: Level 3 was romaji input, now English sentences) are
    subtitled as spoken - the subtitle says what the voice says. Reverse/alternative: reword in
    script/voices.tsv column 3.
26. On the Lesson 1 screen the subtitle box covers the keyboard picture's bottom row while Maya speaks; each
    lecture page then waits for a click with the whole keyboard visible. Kept (no other free space; the top
    panel holds the lecture text). Reverse: ROW_Y in tools/subs.py.
27. Lesson 6 MAGI announcements (ET6V003-007, ET6V014) are heard while the player types; their subtitles sit in
    the top band (over the static MOTION / RESOLUTION headings) so the bottom INPUT WORD line stays visible.
    Seen in PCSX2 (captures/s2/j*). Reverse: TOP_CLIPS in tools/subs.py.
28. The title call (ET0V001, "Shinseiki Evangelion Typing E Keikaku") gets no subtitle: the title screen shows the
    name (logo and the original's English line NEON GENESIS EVANGELION PROJECT-E), and a subtitle there covered
    that line and the translation credit (seen, captures/s2/n*). Reverse: remove ET0V001 from NO_SUBS (tools/subs.py).
29. Title logo in English (user, 2026-12-21, option 2 of 3): タイピング -> TYPING (slanted, blue, white outline,
    black shadow) and 計画 -> PROJECT (blue-to-white, white outline) on ET_S/ET2S004, drawn by tools/titlelogo.py
    -> script/pics/ET_S/ET2S004.png; the top-left of the big E that the katakana covered is redrawn. The series
    logo (新世紀エヴァンゲリオン, ET2S002) stays Japanese, as on the English releases. Seen in PCSX2
    (captures/p26/title_b.png). Reverse: delete script/pics/ET_S/ET2S004.png and rebuild.
30. The same English logo on the Lesson 7 bonus screen (ET_M/ET7M002, user 2026-12-21): the logo there is the
    title's art at +142,+61 over a sky with a bevelled 160x104 grid; tools/titlelogo.py replaces the katakana
    and kanji with sky (filled from the surrounding sky), copies the redrawn E corner and the lettering, and
    shades the grid lines again -> script/pics/ET_M/ET7M002.png. Lesson 7 needs the PC CD-ROM, so it was
    checked by extracting the picture from the rebuilt disc. Reverse: delete that file and rebuild.
