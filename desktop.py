"""Start the local server from the downloadable Brevity app."""
import os
from pathlib import Path
import sys

import updater


def app_server(folder):
    if folder is None:
        import server
        return server

    sys.path.insert(0, str(folder))
    try:
        import server
        return server
    except (ImportError, OSError, SyntaxError):
        sys.path.remove(str(folder))
        for name in ("server", "connections", "figures", "local_ai", "materials"):
            module = sys.modules.get(name)
            if module is not None and Path(getattr(module, "__file__", "/")).is_relative_to(folder):
                del sys.modules[name]
        import server
        return server


def main():
    search_paths = [*os.get_exec_path(), str(Path.home() / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin"]
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys(search_paths))
    bundled_app = getattr(sys, "frozen", False) or os.environ.get("BREVITY_PORTABLE") == "1"
    candidate = None
    if bundled_app:
        bundled_path = Path(__file__).with_name(updater.VERSION)
        bundled = updater.version(bundled_path.read_text()) if bundled_path.is_file() else None
        bundled = bundled or (0, 0, 0)
        destination = Path(os.environ.get("PRACTICE_HOME", "~/.practice")).expanduser().resolve() / "updates"
        _, candidate = updater.newest_local(destination, bundled)
        if not os.environ.get("BREVITY_DISABLE_UPDATES"):
            updater.background_updates(destination, bundled)
    app_server(candidate).main()


if __name__ == "__main__":
    main()
