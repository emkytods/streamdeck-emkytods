"""StreamDeck Emkytods entry point."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from streamdeck import StreamDeckApp


def main():
    app = StreamDeckApp()
    app.mainloop()


if __name__ == "__main__":
    main()
