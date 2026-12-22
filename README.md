# StreamDeck Emkytods

A home-made software Stream Deck for Windows, written in Python (CustomTkinter).

## Features

- Button grid with folders, profiles and global hotkeys
- Action chains with conditions, loops and automatic triggers
- Keyboard and mouse macro recorder (stop with F9)
- Reusable custom actions
- Interface in French and English

## Installation

Requires Windows and Python 3.

Open a terminal and go to the folder where you put the project:

```
cd "C:\path\to\streamdeck-emkytods"
py -m pip install -r requirements.txt
run_streamdeck.bat
```

In PowerShell, type `.\run_streamdeck.bat` instead of `run_streamdeck.bat`.

Screen text detection also needs Tesseract OCR.

## Build an executable

From the project folder:

```
cd "C:\path\to\streamdeck-emkytods"
creer_exe.bat
```

In PowerShell, type `.\creer_exe.bat`.

The executable is created in the project folder, with a shortcut on the desktop. Keep the exe
there (your data is next to it, in `data/`) and move only the shortcut.

## Touch screen

If touching the small screen moves the pointer on another screen, run this command and follow
the setup (it is a Windows setting, done once):

```
control /name Microsoft.TabletPCSettings
```

## Your data

Settings are stored in the `data/` folder next to the program. It is ignored by git.

## Safety

A profile can run programs and commands. Only import profiles you trust.
