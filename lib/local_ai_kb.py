"""Shared cross-platform config, knowledge retrieval, SQLite, and llama.cpp helpers."""

import glob
import hashlib
import ipaddress
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request

KNOWLEDGE_DIR = os.path.expanduser(
    os.environ.get("AI_KNOWLEDGE_DIR") or "~/.config/ai-knowledge"
)
SERVER_JSON = os.path.join(KNOWLEDGE_DIR, "server.json")
SERVICE_JSON = os.path.expanduser("~/.config/llama.cpp/service.json")
CACHE_DB = os.path.expanduser("~/.cache/aisearch/index.sqlite")
HF_HUB_DIR = os.path.expanduser("~/.cache/huggingface/hub")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9931

DEFAULT_LLAMA_SERVICE_ARGS = [
    "--ctx-size", "32768",
    "--batch-size", "2048",
    "--ubatch-size", "2048",
    "--flash-attn", "on",
    "--cache-type-k", "q8_0",
    "--cache-type-v", "q8_0",
]
DEFAULT_FOLDERS = [
    "~/Documents",
    "~/Downloads",
    "~/.config/ai-knowledge",
]

CURATED_TOOLS = (
    "rg", "fd", "fzf", "jq", "btop", "nvim", "git", "gh", "docker", "podman",
    "brew", "apt", "pacman", "yay", "paru", "dnf", "wl-copy", "pbcopy", "xsel",
    "xclip", "ffmpeg", "yt-dlp", "pdftotext", "pandoc", "tesseract", "curl",
    "wget", "rsync", "tmux", "uv", "bun", "mise", "llama", "ai", "aicmd",
    "aisearch", "aitag", "aihelp", "ailearn", "opencode", "opencode-local",
)

STOPWORDS = {
    "the", "what", "how", "for", "with", "and", "from", "this", "that",
    "our", "can", "you", "use", "are", "does", "into", "about", "should",
    "have", "make", "find", "list", "get", "show", "tell", "tallest",
    "where", "when", "who", "why", "which", "would", "could", "all",
    "any", "not", "but", "was", "were", "will", "your", "their", "they",
    "them", "there", "here", "then", "than", "also", "just", "like",
    "some", "more", "most", "very", "much", "many", "such", "only",
    "other", "new", "old", "big", "small", "way", "ways",
}

XATTR_TAGS_KEY = "user.xdg.tags"
_SMALL_WORDS = {"of", "the", "and", "for", "in", "on", "to", "a", "an", "at", "by", "or"}
_GENERIC_STEM_RE = re.compile(
    r"^(scan|img|image|doc|document|dsc|pxl|photo|pic|screenshot|untitled|file|page)[_\-\s0-9]*$|^[0-9a-f_-]+$",
    re.IGNORECASE,
)


def load_server_config() -> dict:
    cfg = {
        "llama_service_args": list(DEFAULT_LLAMA_SERVICE_ARGS),
        "default_folders": list(DEFAULT_FOLDERS),
    }
    if not os.path.isfile(SERVER_JSON):
        return cfg
    try:
        with open(SERVER_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data.get("llama_service_args"), list):
            cfg["llama_service_args"] = [str(x) for x in data["llama_service_args"]]
        if isinstance(data.get("default_folders"), list) and data["default_folders"]:
            cfg["default_folders"] = [str(x) for x in data["default_folders"]]
    except (OSError, ValueError, TypeError):
        pass
    return cfg


def is_loopback_host(host: str) -> bool:
    h = host.strip()
    if not h:
        return False
    if h.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(h.strip("[]")).is_loopback
    except ValueError:
        return False


def validate_host(host: str, allow_remote: bool | None = None) -> str:
    if allow_remote is None:
        allow_remote = os.environ.get("LOCAL_AI_ALLOW_REMOTE") == "1"
    h = host.strip()
    if not allow_remote and not is_loopback_host(h):
        raise ValueError(
            f"Refusing non-loopback llama.cpp host '{h}' "
            "(set LOCAL_AI_ALLOW_REMOTE=1 to override)."
        )
    return h


def validate_service_args(args: list[str], allow_remote: bool | None = None) -> None:
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--host" and i + 1 < len(args):
            validate_host(args[i + 1], allow_remote=allow_remote)
            i += 2
            continue
        if arg.startswith("--host="):
            validate_host(arg.split("=", 1)[1], allow_remote=allow_remote)
        i += 1


def read_service_base_url(allow_remote: bool | None = None) -> str:
    host = DEFAULT_HOST
    port = DEFAULT_PORT
    try:
        with open(SERVICE_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        host = str(data.get("host") or host)
        port = int(data.get("port") or port)
    except (OSError, ValueError, TypeError):
        pass
    host = validate_host(host, allow_remote=allow_remote)
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    return f"http://{host}:{port}"


def fetch_models(base_url: str, timeout: float = 2.0) -> list[dict] | None:
    req = urllib.request.Request(f"{base_url}/v1/models", method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            payload = json.loads(resp.read().decode("utf-8"))
            return payload.get("data", [])
    except (urllib.error.URLError, OSError, TimeoutError, ValueError):
        return None


def probe_server(timeout: float = 0.5) -> tuple[str, bool, list[str]]:
    try:
        base_url = read_service_base_url()
    except ValueError as e:
        return str(e), False, []
    models = fetch_models(base_url, timeout=timeout)
    if models is None:
        return base_url, False, []
    loaded = [
        m["id"]
        for m in models
        if ((m.get("status") or {}).get("value") == "loaded")
    ]
    return base_url, True, loaded


def ensure_server() -> tuple[str, list[dict]]:
    try:
        base_url = read_service_base_url()
        service_args = load_server_config()["llama_service_args"]
        validate_service_args(service_args)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    models = fetch_models(base_url, timeout=2.0)
    if models is not None:
        return base_url, models

    llama_bin = shutil.which("llama") or os.path.expanduser("~/.local/bin/llama")
    if not os.path.isfile(llama_bin):
        print("Error: 'llama' binary not found in PATH or ~/.local/bin/llama", file=sys.stderr)
        sys.exit(1)

    print("Starting llama.cpp server...", file=sys.stderr, flush=True)
    proc = subprocess.run(
        [llama_bin, "service", "start", *service_args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )

    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        base_url = read_service_base_url()
        models = fetch_models(base_url, timeout=1.5)
        if models is not None:
            return base_url, models
        time.sleep(0.25)

    err_detail = proc.stderr.strip() if proc.stderr else ""
    msg = f"Error: llama.cpp server did not become ready at {base_url}"
    if err_detail:
        msg += f": {err_detail}"
    print(msg, file=sys.stderr)
    sys.exit(1)


def cached_gguf_size(model_id: str) -> int:
    repo = model_id.split(":", 1)[0]
    quant = model_id.split(":", 1)[1].lower() if ":" in model_id else ""
    if "/" not in repo:
        return 0
    owner, name = repo.split("/", 1)
    pattern = os.path.join(HF_HUB_DIR, f"models--{owner}--{name}", "snapshots", "*", "*.gguf")
    paths = glob.glob(pattern)
    if not paths:
        return 0
    if quant:
        matched = [p for p in paths if quant in os.path.basename(p).lower()]
        if matched:
            paths = matched
    best = 0
    for path in paths:
        try:
            best = max(best, os.path.getsize(path))
        except OSError:
            pass
    return best


def pick_best_text_model(models: list[dict], override: str | None) -> tuple[str, dict | None]:
    if override:
        for m in models:
            if m.get("id") == override:
                return override, m
        return override, None

    text_models = [
        m for m in models
        if "text" in ((m.get("architecture") or {}).get("output_modalities") or ["text"])
    ]
    candidates = text_models or models
    if not candidates:
        print("Error: no models available from llama.cpp server", file=sys.stderr)
        sys.exit(1)

    def score(m: dict) -> tuple[int, int, int]:
        meta = m.get("meta") or {}
        n_params = int(meta.get("n_params") or 0)
        size = int(meta.get("size") or 0) or cached_gguf_size(m.get("id", ""))
        ctx = int(m.get("context_length") or 0)
        return (n_params, size, ctx)

    best = max(candidates, key=score)
    return best["id"], best


def pick_decision_model(models: list[dict], override: str | None) -> tuple[str, dict | None]:
    if override:
        for m in models:
            if m.get("id") == override:
                return override, m
        return override, None

    for m in models:
        arch = m.get("architecture") or {}
        if "decisions" in (arch.get("output_modalities") or []):
            return m["id"], m

    print(
        "Error: no decision model (output_modalities=['decisions']) found on llama.cpp server",
        file=sys.stderr,
    )
    sys.exit(1)


def open_index_db(readonly: bool = False) -> sqlite3.Connection:
    if readonly:
        conn = sqlite3.connect(f"file:{CACHE_DB}?mode=ro", uri=True, timeout=30.0)
        conn.execute("PRAGMA busy_timeout=30000")
        return conn

    os.makedirs(os.path.dirname(CACHE_DB), exist_ok=True)
    conn = sqlite3.connect(CACHE_DB, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS files (
            path TEXT PRIMARY KEY,
            mtime_ns INTEGER NOT NULL,
            size INTEGER NOT NULL,
            ocr_ver INTEGER NOT NULL,
            text TEXT NOT NULL,
            needs_ocr INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS file_tags (
            path TEXT PRIMARY KEY,
            mtime_ns INTEGER NOT NULL,
            size INTEGER NOT NULL,
            taxonomy_hash TEXT NOT NULL,
            group_name TEXT NOT NULL,
            group_conf REAL NOT NULL,
            tags_json TEXT NOT NULL
        )
        """
    )
    return conn


def detect_os() -> str:
    sys_name = platform.system()
    if sys_name == "Darwin":
        ver = platform.mac_ver()[0]
        return f"macOS {ver}".strip()
    if sys_name == "Linux":
        try:
            with open("/etc/os-release", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("NAME="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
        except OSError:
            pass
    return sys_name or "Unix"


def ocr_install_hint() -> str:
    if platform.system() == "Darwin":
        return "brew install tesseract"
    if shutil.which("pacman"):
        return "sudo pacman -S tesseract tesseract-data-eng"
    if shutil.which("apt"):
        return "sudo apt install tesseract-ocr"
    if shutil.which("dnf"):
        return "sudo dnf install tesseract"
    return "install tesseract"


def detect_environment() -> str:
    distro = detect_os()
    shell_name = os.path.basename(os.environ.get("SHELL") or "/bin/sh")
    installed = [tool for tool in CURATED_TOOLS if shutil.which(tool) is not None]
    tools_str = ", ".join(installed) if installed else "standard POSIX tools"
    return f"OS: {distro}. Shell: {shell_name}. Installed tools: {tools_str}."


def detect_cwd_context(cwd: str, max_chars: int = 260) -> str:
    if not os.path.isdir(cwd):
        return ""
    try:
        raw_items = sorted(x for x in os.listdir(cwd) if not x.startswith("."))
    except OSError:
        return ""

    entries: list[str] = []
    for name in raw_items[:12]:
        full = os.path.join(cwd, name)
        entries.append(f"{name}/" if os.path.isdir(full) else name)

    bits: list[str] = []
    if entries:
        bits.append("Files: " + ", ".join(entries))

    pkg_path = os.path.join(cwd, "package.json")
    if os.path.isfile(pkg_path):
        try:
            with open(pkg_path, "r", encoding="utf-8", errors="replace") as f:
                pkg = json.load(f)
            scripts = list((pkg.get("scripts") or {}).keys())[:8]
            if scripts:
                bits.append("package.json scripts: " + ", ".join(scripts))
        except (OSError, ValueError, AttributeError):
            pass

    mk_path = os.path.join(cwd, "Makefile")
    if os.path.isfile(mk_path):
        try:
            targets: list[str] = []
            with open(mk_path, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    m = re.match(r"^([a-zA-Z0-9._-]+)\s*:", line)
                    if m and not m.group(1).startswith("."):
                        targets.append(m.group(1))
                        if len(targets) >= 8:
                            break
            if targets:
                bits.append("Makefile targets: " + ", ".join(targets))
        except OSError:
            pass

    return " | ".join(bits)[:max_chars]


def _split_sections(filename: str, text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    cur_heading = filename
    cur_lines: list[str] = []

    for line in text.splitlines():
        if re.match(r"^#{1,3}\s+", line):
            if cur_lines:
                body = "\n".join(cur_lines).strip()
                if body:
                    sections.append((cur_heading, body))
            cur_heading = line.lstrip("#").strip()
            cur_lines = [line]
        else:
            cur_lines.append(line)

    if cur_lines:
        body = "\n".join(cur_lines).strip()
        if body:
            sections.append((cur_heading, body))
    return sections


def _query_tokens(query: str) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9_-]{3,}", query.lower())
    tokens: list[str] = []
    seen: set[str] = set()
    for w in words:
        if w not in STOPWORDS and w not in seen:
            seen.add(w)
            tokens.append(w)
    return tokens


def load_knowledge(
    query: str,
    always_files: tuple[str, ...] = (),
    max_always_chars: int = 900,
    max_matched_chars: int = 1200,
    include_all_summary: bool = False,
) -> str:
    if not os.path.isdir(KNOWLEDGE_DIR):
        return ""

    entries: list[tuple[str, str]] = []
    scan_dirs = [("", KNOWLEDGE_DIR)]
    tools_dir = os.path.join(KNOWLEDGE_DIR, "tools")
    if os.path.isdir(tools_dir):
        scan_dirs.append(("tools/", tools_dir))

    for prefix, dir_path in scan_dirs:
        for fname in sorted(os.listdir(dir_path)):
            if fname.startswith(".") or fname.lower() == "readme.md":
                continue
            if not fname.lower().endswith((".md", ".txt")):
                continue
            full = os.path.join(dir_path, fname)
            if not os.path.isfile(full):
                continue
            try:
                with open(full, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read().strip()
            except OSError:
                continue
            if content:
                entries.append((f"{prefix}{fname}", content))

    if not entries:
        return ""

    parts: list[str] = []
    always_set = set(always_files)
    always_budget = max_always_chars

    for fname, content in entries:
        if fname in always_set and always_budget > 0:
            chunk = content[:always_budget].strip()
            if chunk:
                parts.append(chunk)
                always_budget -= len(chunk)

    other_entries = [(f, c) for f, c in entries if f not in always_set]

    if include_all_summary:
        budget = max_matched_chars
        for fname, content in other_entries:
            if budget <= 0:
                break
            chunk = content[:budget].strip()
            if chunk:
                parts.append(chunk)
                budget -= len(chunk)
        return "\n\n".join(parts).strip()

    tokens = _query_tokens(query)
    if not tokens:
        return "\n\n".join(parts).strip()

    scored_sections: list[tuple[int, str, str]] = []
    for fname, content in other_entries:
        is_tool_card = fname.startswith("tools/")
        stem = os.path.splitext(os.path.basename(fname))[0].lower()
        fname_l = fname.lower()

        if is_tool_card and any(tok == stem for tok in tokens):
            scored_sections.append((10, fname, content))
            continue

        for heading, body in _split_sections(fname, content):
            head_l = f"{fname_l} {heading.lower()}"
            body_l = body.lower()
            score = 0
            for tok in tokens:
                if tok in head_l:
                    score += 3
                elif tok in body_l:
                    score += 1
            if score >= 2:
                scored_sections.append((score, heading, body))

    scored_sections.sort(key=lambda item: item[0], reverse=True)
    budget = max_matched_chars
    for _, _, body in scored_sections[:2]:
        if budget <= 0:
            break
        chunk = body[:budget].strip()
        if chunk:
            parts.append(chunk)
            budget -= len(chunk)

    return "\n\n".join(parts).strip()


def load_tag_taxonomy(path: str | None = None) -> tuple[dict[str, str], dict[str, str], dict[str, str], str]:
    tax_path = os.path.expanduser(path) if path else os.path.join(KNOWLEDGE_DIR, "tags.md")
    try:
        with open(tax_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError:
        return {}, {}, {}, ""

    groups: dict[str, str] = {}
    tags: dict[str, str] = {}
    tag_groups: dict[str, str] = {}
    section = ""

    for line in raw.splitlines():
        stripped = line.strip()
        if re.match(r"^#{1,3}\s+", stripped):
            head = stripped.lstrip("#").strip().lower()
            if "group" in head:
                section = "groups"
            elif "tag" in head:
                section = "tags"
            else:
                section = ""
            continue

        m = re.match(r"^-\s+`?([a-zA-Z0-9._-]+)`?(?:\s*\[([a-zA-Z0-9._-]+)\])?\s*:\s*(.+)$", stripped)
        if m and section in ("groups", "tags"):
            key = m.group(1).strip()
            parent = (m.group(2) or "").strip()
            desc = m.group(3).strip()
            if section == "groups":
                groups[key] = desc
            else:
                tags[key] = desc
                if parent:
                    tag_groups[key] = parent

    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
    return groups, tags, tag_groups, digest


def normalize_for_decision(text: str, filename: str = "", max_chars: int = 1500) -> str:
    parts: list[str] = []
    for line in text.splitlines():
        s = re.sub(r"[ \t]+", " ", line).strip()
        if not s:
            continue
        alpha = [c for c in s if c.isalpha()]
        if len(s) >= 6 and len(alpha) >= 4 and (sum(1 for c in alpha if c.isupper()) / len(alpha)) > 0.70:
            words = s.split()
            s = " ".join(
                w.lower() if (idx > 0 and w.lower() in _SMALL_WORDS) else w.capitalize()
                for idx, w in enumerate(words)
            )
        if not s.endswith((".", "!", "?", ":")):
            s += "."
        parts.append(s)

    body = " ".join(parts).strip()
    if filename:
        stem = os.path.splitext(os.path.basename(filename))[0]
        if stem and not _GENERIC_STEM_RE.match(stem):
            body = f"File: {filename}. {body}".strip()
    return body[:max_chars]


def read_xattr_tags(path: str) -> list[str]:
    if not hasattr(os, "getxattr"):
        return []
    try:
        raw = os.getxattr(path, XATTR_TAGS_KEY)
        return [t.strip() for t in raw.decode("utf-8", errors="replace").split(",") if t.strip()]
    except OSError:
        return []


def write_xattr_tags(path: str, tags: list[str]) -> bool:
    if not hasattr(os, "setxattr"):
        return False
    cleaned = [t.strip() for t in tags if t and t.strip()]
    try:
        if not cleaned:
            clear_xattr_tags(path)
            return True
        os.setxattr(path, XATTR_TAGS_KEY, ",".join(cleaned).encode("utf-8"))
        return True
    except OSError:
        return False


def clear_xattr_tags(path: str) -> bool:
    if not hasattr(os, "removexattr"):
        return False
    try:
        os.removexattr(path, XATTR_TAGS_KEY)
        return True
    except OSError:
        return False


def copy_to_clipboard(text: str) -> bool:
    for tool in (["pbcopy"], ["wl-copy"], ["xsel", "--clipboard", "--input"], ["xclip", "-selection", "clipboard"]):
        exe = shutil.which(tool[0])
        if exe:
            proc = subprocess.run([exe, *tool[1:]], input=text, text=True, check=False)
            if proc.returncode == 0:
                return True
    return False
