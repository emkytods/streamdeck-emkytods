# Quick architecture

`main.py` stays at the root; all other modules are in `src/`, the icon in `assets/`, the tests in
`tests/` and the personal files in `data/` (ignored by git, see `NOTES.md`).

- `main.py`: thin entry point of the application.
- `streamdeck.py`: main CustomTkinter window, screen assembly and calls to the modules.
- `app_windows.py`: separate windows of the large class (execution log, profile
  management and settings).
- `app_data_helpers.py`: data rules used by the main application.
- `app_layout.py`: grid, zoom and small screen calculations.
- `folders.py`: folder structure, navigation and tree operations.
- `macro_flow.py`: state and logic of macros/blocks.
- `triggers.py`: logic of the automatic triggers.
- `recorder.py`: turns captured events into steps.
- `recorder_capture.py`: Windows capture of keys and mouse.
- `user_actions.py` / `user_actions_dialog.py`: reusable custom actions (logic / windows).
- `logs.py`: log export.
- `tests/`: unit tests with no Windows GUI dependency.

Business modules must stay free of Tkinter when possible. CustomTkinter modules can use these
helpers, but testable rules must not be duplicated in callbacks.

## State of the refactoring

- Purely computational rules have been split into dedicated modules covered by tests.
- `streamdeck.py` remains the main window and still contains the large `open_button_editor`
  CustomTkinter dialog and the interface assembly.
- `app_windows.py` already contains the execution log and profile management windows.
- This extraction is deliberately incremental: moving these large dialogs would be a structural
  change to validate with the application open on Windows.
- The current tests do not start the graphical interface and do not replace manual validation of
  windows, hotkeys, triggers and files on Windows.

## Not to be confused

- `*_helpers.py` modules should contain simple, testable rules as much as possible, not hidden
  Tkinter dependencies.
- `streamdeck.py` remains the owner of widgets, callbacks, Tk threads, dialogs and
  interface-related saves.
- Personal files live in `data/`, ignored by git, and must never be committed.
