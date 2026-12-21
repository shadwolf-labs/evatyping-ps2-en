#!/usr/bin/env python3
"""
Prepare a private, portable PCSX2 for automation. Game-independent.

The copy lives in captures/pcsx2 (ignored by git): the PCSX2 program folder
copied from the user's install, plus `portable.txt` (so PCSX2 keeps its
settings, memory cards and save states inside that folder) and a `bios`
folder. This tool writes that copy's settings file, inis/PCSX2.ini. The
user's own PCSX2 and its settings are never touched.

Settings written (PCSX2 fills in defaults for everything else):
  - BIOS, memory cards, save states, snapshots, videos: inside the copy
  - no setup wizard, no shutdown confirmation, no update checks, main
    window hidden while a game runs, no pausing when the window loses focus
  - PINE remote control on (memory read/write, save states) on PORT
  - a USB keyboard (PCSX2 "hidkbd") in USB port 1: the host keyboard
    events PCSX2 receives are passed to the game as USB key presses
  - controllers ignored; the PS2 pad mapped to keyboard keys (KEYS below)
    so automation can press buttons by posting key messages to the window
  - sound muted on the speakers (OutputMuted); PCSX2's own video+audio
    capture enabled for recordings
  - save states written uncompressed (plain ZIP), so tools can read the
    PS2's memory from them (eeMemory.bin, vu1MicroMem.bin, GS.bin, ...)

Usage: pcsx2_setup.py PCSX2_DIR BIOS_FILE_NAME [--port N]
"""
import os
import sys

PORT = 28140  # Typing-E Keikaku. Not OMG 28133, Gunbuster 28132, Harlock 28130, Road Warrior 28131, Headhunter 28123, Yamato 28125-28128, Gatchaman 28129, other Eva games 28141-28147

# This game is played on a USB keyboard (hidkbd), so no letter, digit or typing punctuation may be bound to a
# pad button or hotkey: typed words would also press pad buttons, and P paused the emulator, O toggled the
# speed limit, V started video recording (2026-12-21). Pad buttons sit on F-keys; the only hotkey is F8.

# PS2 pad button -> keyboard key name (as PCSX2 writes them)
KEYS = {
    "Up": "Up", "Down": "Down", "Left": "Left", "Right": "Right",
    "Cross": "F1", "Circle": "F2", "Square": "F3", "Triangle": "F4",
    "Start": "Return", "Select": "Backspace",
    "L1": "F5", "R1": "F6", "L2": "F7", "R2": "F9", "L3": "F10", "R3": "F11",
}

TEMPLATE = """[UI]
SettingsVersion = 1
SetupWizardIncomplete = false
ConfirmShutdown = false
InhibitScreensaver = false
StartPaused = false
PauseOnFocusLoss = false
StartFullscreen = false
HideMainWindowWhenRunning = true
RenderToSeparateWindow = true

[Folders]
Bios = bios
MemoryCards = memcards
Savestates = sstates
Snapshots = snaps
Videos = videos
Logs = logs
Cheats = cheats
Patches = patches
Cache = cache

[Filenames]
BIOS = {bios}

[EmuCore]
EnablePINE = true
PINESlot = {port}
EnableFastBoot = true
EnableCheats = false
SavestateCompressionType = 0
SavestateCompressionRatio = 0

[EmuCore/GS]
Renderer = -1
upscale_multiplier = 1
OsdShowMessages = false
OsdShowIndicators = false
EnableVideoCapture = true
EnableAudioCapture = true
CaptureContainer = mp4
VideoCaptureAutoResolution = true

[SPU2/Output]
OutputMuted = true

[InputSources]
Keyboard = true
Mouse = false
SDL = false
DInput = false
XInput = false

[Pad1]
Type = DualShock2
{pad}

[Pad2]
Type = None

[USB1]
Type = hidkbd

[Hotkeys]
Screenshot = Keyboard/F8

[AutoUpdater]
CheckAtStartup = false

[Achievements]
Enabled = false
"""


def write_settings(pcsx2_dir, bios, port=PORT):
    if not os.path.exists(os.path.join(pcsx2_dir, "pcsx2-qt.exe")):
        raise SystemExit(f"{pcsx2_dir}: pcsx2-qt.exe not found")
    if not os.path.exists(os.path.join(pcsx2_dir, "bios", bios)):
        raise SystemExit(f"{pcsx2_dir}/bios/{bios} not found")
    open(os.path.join(pcsx2_dir, "portable.txt"), "a").close()
    pad = "\n".join(f"{button} = Keyboard/{key}" for button, key in KEYS.items())
    os.makedirs(os.path.join(pcsx2_dir, "inis"), exist_ok=True)
    path = os.path.join(pcsx2_dir, "inis", "PCSX2.ini")
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(TEMPLATE.format(bios=bios, port=port, pad=pad))
    return path


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        print(__doc__)
        return 2
    port = int(argv[argv.index("--port") + 1]) if "--port" in argv else PORT
    print("Wrote", write_settings(argv[0], argv[1], port))
    return 0


if __name__ == "__main__":
    sys.exit(main())
