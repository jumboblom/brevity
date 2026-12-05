import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading


class ConnectionError(Exception):
    pass


def executable(provider):
    command = {"claude": "claude", "codex": "codex"}[provider]
    candidates = [shutil.which(command), Path.home() / ".local" / "bin" / command]
    if provider == "codex":
        candidates.append(Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"))
    return next((str(path) for path in candidates if path and Path(path).is_file()), None)


def account_env(provider):
    env = dict(os.environ)
    keys = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN") if provider == "claude" else (
        "OPENAI_API_KEY", "CODEX_API_KEY", "CODEX_ACCESS_TOKEN", "OPENAI_BASE_URL", "CODEX_THREAD_ID",
    )
    for key in keys:
        env.pop(key, None)
    if provider == "claude":
        env.pop("CLAUDECODE", None)
    return env


_pending = {}
_lock = threading.Lock()


def status(provider):
    cli = executable(provider)
    if not cli:
        return "missing"
    with _lock:
        process = _pending.get(provider)
        if process and process.poll() is None:
            return "pending"
    args = ["auth", "status", "--json"] if provider == "claude" else ["login", "status"]
    try:
        result = subprocess.run([cli, *args], env=account_env(provider), cwd=tempfile.gettempdir(),
                                capture_output=True, text=True, errors="replace", timeout=8)
        if provider == "claude":
            return "connected" if json.loads(result.stdout).get("loggedIn") else "disconnected"
        return "connected" if result.returncode == 0 and "chatgpt" in (result.stdout + result.stderr).lower() else "disconnected"
    except (OSError, ValueError, subprocess.SubprocessError):
        return "unavailable"


def start_login(provider):
    cli = executable(provider)
    if not cli:
        raise ConnectionError("Install the official CLI first, then refresh the connection status.")
    args = ["auth", "login", "--claudeai"] if provider == "claude" else ["login"]
    with _lock:
        process = _pending.get(provider)
        if process and process.poll() is None:
            return
        try:
            process = subprocess.Popen([cli, *args], env=account_env(provider), cwd=tempfile.gettempdir(),
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as error:
            raise ConnectionError("Could not start sign-in. Open the official CLI to sign in.") from error
        _pending[provider] = process
    def expire():
        if process.poll() is None:
            process.terminate()
    timer = threading.Timer(300, expire)
    timer.daemon = True
    timer.start()


def codex_generate(system, prompt, timeout):
    cli = executable("codex")
    if not cli or status("codex") != "connected":
        raise ConnectionError("Connect your ChatGPT account through Codex under Options → Sign in.")
    with tempfile.TemporaryDirectory(prefix="brevity-codex-") as folder:
        answer = Path(folder) / "answer.json"
        cmd = [
            cli, "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral",
            "--sandbox", "read-only", "--skip-git-repo-check",
            "-c", "approval_policy=\"never\"", "-c", "web_search=\"disabled\"",
            "-c", "features.shell_tool=false", "-c", "features.view_image=false",
            "-c", "features.hooks=false", "-c", "mcp_servers={}",
            "-c", "developer_instructions=" + json.dumps(system, ensure_ascii=False),
            "--output-last-message", str(answer), "-",
        ]
        try:
            result = subprocess.run(cmd, input=prompt, cwd=folder, env=account_env("codex"),
                                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
            if result.returncode == 0 and answer.is_file():
                return answer.read_text(encoding="utf-8")
        except subprocess.TimeoutExpired as error:
            raise ConnectionError("Codex took too long to answer. Try again.") from error
        except OSError as error:
            raise ConnectionError("Could not run local Codex.") from error
    raise ConnectionError("Codex could not generate questions. Check your account or update the official Codex CLI.")
