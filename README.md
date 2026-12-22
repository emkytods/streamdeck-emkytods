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

```
py -m pip install -r requirements.txt
run_streamdeck.bat
```

Screen text detection also needs Tesseract OCR.

## Build an executable

```
py build_exe.py main.py
```

## Your data

Settings are stored next to the program (`streamdeck_config.json`, `actions_perso.json`).
They are listed in `.gitignore` and are not published.

## Safety

A profile can run programs and commands. Only import profiles you trust.
