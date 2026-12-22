"""Turns a program into an .exe, depending on its extension.

Started by the "Convert to .exe" button in its own console.
Uses only the standard library."""

import glob
import os
import shutil
import subprocess
import sys
import tempfile

SUPPORTED = (".py", ".pyw", ".ps1", ".bat", ".cmd", ".cs", ".csproj")
GUI_HINTS = ("import tkinter", "from tkinter", "customtkinter", "PyQt", "PySide")


def find_python():
    """The python.exe to use (the application itself may be an .exe)."""
    if not getattr(sys, "frozen", False):
        return os.path.join(os.path.dirname(sys.executable),
                            os.path.basename(sys.executable).replace("pythonw", "python"))
    python = shutil.which("py") or shutil.which("python")
    if not python:
        raise RuntimeError("Python est introuvable : installe-le pour convertir en .exe.")
    return python


def open_builder(source=""):
    """Opens the conversion in a new console, without blocking the application."""
    folder = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    command = [find_python(), os.path.join(folder, "build_exe.py")]
    source = os.path.expandvars(str(source or "").strip().strip('"'))
    if source:
        command.append(source)
    subprocess.Popen(command, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    return "Conversion en .exe ouverte"


def exe_name(source):
    """main.py gives an exe named after the folder, otherwise after the file."""
    name = os.path.splitext(os.path.basename(source))[0]
    if name.lower() in ("main", "__main__", "app"):
        return os.path.basename(os.path.dirname(source)) or name
    return name


def _src_folder(folder):
    """A project like this one keeps its modules in src/."""
    source = os.path.join(folder, "src")
    return source if os.path.isdir(source) else folder


def _read(path):
    with open(path, encoding="utf-8", errors="ignore") as handle:
        return handle.read()


def pyinstaller_command(python, source, work, name=None):
    """PyInstaller command; the exe is placed next to the source."""
    folder = os.path.dirname(source)
    modules = _src_folder(folder)
    files = glob.glob(os.path.join(glob.escape(modules), "*.py"))
    if modules != folder:
        files.append(source)
    code = "".join(_read(path) for path in files if os.path.basename(path) != "build_exe.py")
    command = [python, "-m", "PyInstaller", "--onefile", "--noconfirm",
               "--name", name or exe_name(source), "--distpath", folder,
               "--workpath", work, "--specpath", work, "--paths", modules]
    # The translation modules are imported by name at run time: PyInstaller cannot see them.
    for path in sorted(glob.glob(os.path.join(glob.escape(modules), "i18n_*.py"))):
        command += ["--hidden-import", os.path.splitext(os.path.basename(path))[0]]
    icon = os.path.join(folder, "assets", "icon.ico")
    if os.path.isfile(icon):
        command += ["--icon", icon]
    if source.lower().endswith(".pyw") or any(hint in code for hint in GUI_HINTS):
        command.append("--noconsole")
    if "customtkinter" in code:
        command += ["--collect-all", "customtkinter"]
    builder = os.path.join(modules, "build_exe.py")
    if os.path.isfile(builder):  # the Stream Deck needs this script next to it
        command += ["--add-data", builder + os.pathsep + "."]
    return command + [source]


def ensure_pyinstaller(python):
    check = subprocess.run([python, "-c", "import PyInstaller"], capture_output=True)
    if check.returncode:
        if input("PyInstaller manque. L'installer ? (o/n) ").strip().lower() != "o":
            raise RuntimeError("Conversion annulée.")
        subprocess.run([python, "-m", "pip", "install", "pyinstaller"], check=True)


def build_python(source, work):
    python = find_python()
    ensure_pyinstaller(python)
    subprocess.run(pyinstaller_command(python, source, work), check=True)


def build_batch(source, work):
    """A .bat cannot be compiled: it is wrapped in a small Python launcher."""
    python = find_python()
    ensure_pyinstaller(python)
    wrapper = os.path.join(work, "wrapper.py")
    with open(wrapper, "w", encoding="utf-8") as handle:
        handle.write(
            "import os, subprocess, sys\n"
            f"script = os.path.join(sys._MEIPASS, {os.path.basename(source)!r})\n"
            "sys.exit(subprocess.call(['cmd', '/c', script] + sys.argv[1:]))\n")
    subprocess.run([python, "-m", "PyInstaller", "--onefile", "--noconfirm",
                    "--name", exe_name(source), "--distpath", os.path.dirname(source),
                    "--workpath", work, "--specpath", work,
                    "--add-data", source + os.pathsep + ".", wrapper], check=True)


def build_powershell(source, work):
    quote = lambda text: "'" + text.replace("'", "''") + "'"
    target = os.path.splitext(source)[0] + ".exe"
    script = (
        "$ErrorActionPreference = 'Stop'; "
        "if (-not (Get-Module -ListAvailable ps2exe)) "
        "{ Install-Module ps2exe -Scope CurrentUser }; "
        f"Invoke-ps2exe {quote(source)} {quote(target)}; "
        f"if (-not (Test-Path {quote(target)})) {{ exit 1 }}")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-Command", script], check=True)


def build_csharp(source, work):
    """Single .cs file: .NET compiler shipped with Windows."""
    compiler = os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                            "Microsoft.NET", "Framework64", "v4.0.30319", "csc.exe")
    target = os.path.splitext(source)[0] + ".exe"
    subprocess.run([compiler, "/nologo", "/out:" + target, source], check=True)


def build_csproj(source, work):
    output = os.path.join(os.path.dirname(source), "exe")
    subprocess.run(["dotnet", "publish", source, "-c", "Release", "-r", "win-x64",
                    "--self-contained", "false", "-p:PublishSingleFile=true",
                    "-o", output], check=True)


def build(source):
    source = os.path.abspath(source)
    extension = os.path.splitext(source)[1].lower()
    if not os.path.isfile(source):
        raise RuntimeError(f"Fichier introuvable : {source}")
    builders = {".py": build_python, ".pyw": build_python, ".ps1": build_powershell,
                ".bat": build_batch, ".cmd": build_batch, ".cs": build_csharp,
                ".csproj": build_csproj}
    if extension not in builders:
        raise RuntimeError(f"Extension non gérée : {extension} (gérées : {', '.join(SUPPORTED)})")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        builders[extension](source, work)


def pick_file():
    import tkinter
    from tkinter import filedialog

    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    patterns = " ".join("*" + extension for extension in SUPPORTED)
    path = filedialog.askopenfilename(title="Programme à transformer en .exe",
                                      filetypes=[("Programmes", patterns)])
    root.destroy()
    return path


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else pick_file()
    if not source:
        return
    try:
        build(source)
        print("\nTerminé ! L'exe est à côté de ton programme (dossier « exe » pour un .csproj).")
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f"\nÉchec : {error}")
    input("Entrée pour fermer...")


if __name__ == "__main__":
    main()
