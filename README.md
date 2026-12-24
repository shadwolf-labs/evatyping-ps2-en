# Neon Genesis Evangelion: Typing Project E (PlayStation 2): English Translation

This is an English fan translation of *TVware Jouhou Kakumei Series - Shinseiki Evangelion: Typing E Keikaku*
(新世紀エヴァンゲリオン タイピングE計画, Gainax 2001, SLPS-20094) for the Sony PlayStation 2, by **shadwolf-labs**.
It is a touch-typing tutor played with a USB keyboard. Maya Ibuki is your teacher at NERV, and the lessons use
the Evangelion cast: Misato cheers you on, Asuka and Rei fight with your keystrokes, and in the last lesson the
MAGI vote while the self-destruct countdown runs.

**Also known as:** Evangelion: Typing E Keikaku. **Platform:** PlayStation 2 (PS2).

The lessons now teach **English typing**: every word list is English, from home-row drills to Evangelion
terms, episode titles and short sentences.

**Current version: 1.01** (21 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![Title screen](screenshots/title.png)
![Lesson menu](screenshots/menu.png)
![Lesson 1 with Maya's spoken introduction subtitled](screenshots/lesson1.png)
![A Lesson 1 drill](screenshots/drill.png)
![Lesson 6: the MAGI and the self-destruct countdown](screenshots/lesson6.png)
![Results with Maya's comment](screenshots/results.png)

## Translated

- **Lessons**: all 18 word lists replaced with English, keeping each lesson's number of entries and about the
  same typing length, so the difficulty climbs as before. Lesson 1 Level 3, which taught romaji input, now
  teaches short English sentences.
- **Pictures**: the title logo ("TYPING E PROJECT", also on the Lesson 7 bonus screen) and title menu, memory card messages, the lesson menu and
  lesson pages, Lecture pages, typing screens and their labels, the speech balloons, results screens, the
  certificate and its FAILED stamp, Total Score, Key Score and the OPTION screens.
- **Voices**: every spoken line with no text on screen is subtitled while it plays, on a black box: Maya's
  welcome, lesson introductions and lectures, her comments on your results, the talk at the end of Lesson 5
  and the MAGI announcements. Lines that the game shows as a speech balloon have their balloon lettered in
  English, and the balloon now also appears while the voice plays.
- "Translation by shadwolf-labs" on the title screen.

Names and wording follow the ADV Films English release of the TV series: Maya Ibuki, Misato Katsuragi, Asuka
Langley Soryu, Rei Ayanami, Shinji Ikari, Ritsuko Akagi, Gendo Ikari, NERV, the MAGI, Unit-01 and Unit-02.

## Patching

The patch applies to the `.bin` of the Redump image of the game.

| Your copy (Redump) | Patch |
|---|---|
| `TVware Jouhou Kakumei Series - Shin Seiki Evangelion - Typing E Keikaku (Japan).bin` | `Evangelion.Typing-E.Keikaku.English.v1.01.xdelta` |

Apply it to the `.bin` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta
patcher, and keep the `.cue` that came with it (give the patched `.bin` the name the `.cue` expects). The
patcher refuses a file that is not the right image.

Checksums of the `.bin` before patching (Redump):

| Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|
| 34,007,568 | 5ED6B6E5 | 5bf2ec1045193f9d4aa09704292ff1bd | a12d6813a25bea6a9132162142aceabf0cbfbde0 |

The patched image is the same size as the original. For its checksums, see the release's `README.txt`.

The game needs a USB keyboard, as the original does. The patched game is meant for a real PlayStation 2, burned
to a CD or through the usual loaders.

## Known limitations

- The lessons use capital letters only. The game's typing font has no lower-case letters.
- The *Neon Genesis Evangelion* series logo on the title screen stays in Japanese, as on the English releases
  of the series.
- Kept as Japanese art: the two small 警告 ("warning") marks around the big ALERT in Lesson 6, the tiny
  "external power" mark on the Lesson 3 timer, the tiny 危/安 ("danger"/"safe") chips in Lesson 7, and
  signs in the scenery of the bonus pictures.
- The romaji charts on the OPTION screens are kept as a reference for Japanese typing.
- The voice calling out the game's title is not subtitled, because the title is on screen.
- The voice lines were transcribed by several speech recognition models, including one trained on anime, and
  their consensus was translated. A few short or noisy clips are best readings.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game. They need Python 3,
Pillow and numpy, on Windows (the lettering uses the Windows fonts Bahnschrift and Arial). This repository
contains no game data.

1. Put the Redump `.bin` in the project folder under its Redump name (see [`tools/build.py`](tools/build.py)).
2. Extract the disc files: `python -I tools/ps2/disc_extract.py "<the .bin>" work/disc`.
3. Unpack the three picture archives and make their atlases. For each of `ET_M`, `ET_S` and `ET_Q`, run
   `python -X utf8 -I tools/pac.py unpack work/disc/ET_M/ET_M.PAC work/pac/ET_M` and
   `python -X utf8 tools/pics.py atlas work/pac/ET_M work/atlas/ET_M` (with the right name each time).
4. Draw the English title logo (title screen and Lesson 7): `python -X utf8 tools/titlelogo.py`.
5. Run `python -X utf8 tools/build.py`. It builds `test_j.bin` (and `test_j.cue`).
6. Run `python -X utf8 -I tools/release.py v1.01`. It makes the patch in `work/release/`.

[`NOTES.md`](NOTES.md) lists this game's formats and addresses, and [`docs/DECISIONS.md`](docs/DECISIONS.md)
lists the translation choices.

## Credits

- Translation and hacking: shadwolf-labs.
- *Neon Genesis Evangelion* © GAINAX / Project Eva. · TV Tokyo; game © 1999 GAINAX, © 2001 GAINAX / ARTDINK
  CORPORATION.

This is an unofficial fan project, not affiliated with the rights holders. Please own the original game.

## Version history

- **1.01** (2026-12-21): the Typing E logo on the Lesson 7 bonus screen is in English too, like the title.
- **1.0** (2026-12-21): first release.
