"""Start the local server from the downloadable macOS app."""
import os
from pathlib import Path

import server

if __name__ == "__main__":
    search_paths = [*os.get_exec_path(), str(Path.home() / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin"]
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys(search_paths))
    server.main()
