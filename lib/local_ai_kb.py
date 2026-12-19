"""Shared cross-platform config, knowledge retrieval, SQLite, and llama.cpp helpers."""

from datetime import date, datetime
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
import urllib.parse
import urllib.request

KNOWLEDGE_DIR = os.path.expanduser(
    os.environ.get("AI_KNOWLEDGE_DIR") or "~/.config/ai-knowledge"
)
SERVER_JSON = os.path.join(KNOWLEDGE_DIR, "server.json")
SERVICE_JSON = os.path.expanduser("~/.config/llama.cpp/service.json")
CACHE_DB = os.path.expanduser("~/.cache/aisearch/index.sqlite")
AI_HISTORY_DB = os.path.expanduser(
    os.environ.get("AI_HISTORY_DB") or "~/.cache/ai/history.sqlite"
)
AI_HISTORY_TTL_SECONDS = 86400
SQIDS_DEFAULT_ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
AI_SQIDS_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
SQIDS_MIN_LENGTH_LIMIT = 255
SQIDS_SHORT_BLOCKLIST = frozenset({
    "ass", "fuk", "fck", "sex", "cum", "tit", "dik", "cnt", "wtf", "fag",
    "kkk", "nig", "poo", "pus", "sht", "anus", "arse", "clit", "cock", "cunt",
    "damn", "dick", "fuck", "hell", "jizz", "milf", "nazi", "piss", "porn",
    "rape", "shit", "slut", "twat",
})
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
DEFAULT_NOTES_DIR = os.path.expanduser("~/obsidian/thoughts")

CURATED_TOOLS = (
    "rg", "fd", "fzf", "jq", "btop", "nvim", "git", "gh", "docker", "podman",
    "brew", "apt", "pacman", "yay", "paru", "dnf", "wl-copy", "pbcopy", "xsel",
    "xclip", "ffmpeg", "yt-dlp", "pdftotext", "pandoc", "tesseract", "curl",
    "wget", "rsync", "tmux", "uv", "bun", "mise", "llama", "ai", "aicmd",
    "aisearch", "aitag", "aihelp", "ailearn", "ainote", "opencode", "opencode-local",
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

AI_CONTEXT_MODES = ("auto", "laya", "minimal", "always", "off")
AI_CONTEXT_TOOLS: dict[str, dict[str, str]] = {
    "workspace": {
        "question": "Does this question depend on the user's current folder, project files, code repository, or git status?",
    },
    "system": {
        "question": "Does this question depend on the user's computer, OS, hardware, CPU, RAM, disk space, battery, or installed CLI tools?",
    },
    "person": {
        "question": "Does this question depend on personal details, location, preferences, background, family, job, or lifestyle of the person asking?",
    },
}

_WORKSPACE_CONTEXT_RE = re.compile(
    r"\b(?:git|branch|commits?|diff|staged|repo(?:sitory)?|folder|director(?:y|ies)|cwd|pwd|workspace|projects?|codebase|makefile|package\.json)\b"
    r"|\b(?:files?\s+(?:here|in\s+this)|this\s+(?:repo|folder|dir|directory|project)|what(?:'s|\s+is)\s+(?:here|in\s+here))\b",
    re.IGNORECASE,
)
_SYSTEM_CONTEXT_RE = re.compile(
    r"\b(?:ram|memory|cpu|cores?|load|disk|storage|space\s+left|battery|charg(?:e|ing)|uptime|distro|kernel|arch(?:itecture)?|machine|laptop|desktop|hardware|installed\s+tools?|package\s+manager|operating\s+system)\b",
    re.IGNORECASE,
)
_PERSON_CONTEXT_RE = re.compile(
    r"\b(?:about\s+me|who\s+am\s+i|where\s+do\s+i\s+live|(?:near|around|for|recommend)\s+me|what\s+do\s+you\s+know\s+about\s+me)\b"
    r"|\bmy\s+(?:name|age|birthday|wife|husband|spouse|partner|family|kids?|pets?|car|home|house|city|town|location|address|job|work|career|role|preferences?|style|setup|workflow|hobb(?:y|ies)|favorites?|projects?|profile)\b",
    re.IGNORECASE,
)
_SENSITIVE_PROFILE_TAGS = frozenset({"credentials", "ssn"})
_SENSITIVE_NAME_RE = re.compile(r"(credential|password|secret|ssn|token|apikey)", re.IGNORECASE)


def load_server_config() -> dict:
    cfg = {
        "llama_service_args": list(DEFAULT_LLAMA_SERVICE_ARGS),
        "default_folders": list(DEFAULT_FOLDERS),
        "notes_dir": DEFAULT_NOTES_DIR,
        "ai_context_mode": "auto",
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
        notes_val = data.get("notes_dir") or data.get("obsidian_dir")
        if isinstance(notes_val, str) and notes_val.strip():
            cfg["notes_dir"] = os.path.expanduser(notes_val.strip())
        ctx_mode = data.get("ai_context_mode")
        if isinstance(ctx_mode, str) and ctx_mode.strip():
            cfg["ai_context_mode"] = ctx_mode.strip().lower()
    except (OSError, ValueError, TypeError):
        pass
    return cfg


def configured_models_max(cfg: dict | None = None) -> int | None:
    """Return configured --models-max integer from server args, or None if unset."""
    args = (cfg or load_server_config()).get("llama_service_args") or []
    i = 0
    while i < len(args):
        arg = str(args[i])
        val = None
        if arg == "--models-max" and i + 1 < len(args):
            val = str(args[i + 1])
            i += 2
        elif arg.startswith("--models-max="):
            val = arg.split("=", 1)[1]
            i += 1
        else:
            i += 1
        if val is not None:
            try:
                return int(val)
            except ValueError:
                return None
    return None


def get_notes_dir(override: str | None = None) -> str:
    if override and str(override).strip():
        return os.path.expanduser(str(override).strip())
    env_dir = os.environ.get("AI_OBSIDIAN_DIR") or os.environ.get("AI_NOTES_DIR")
    if env_dir and env_dir.strip():
        return os.path.expanduser(env_dir.strip())
    return os.path.expanduser(str(load_server_config().get("notes_dir") or DEFAULT_NOTES_DIR))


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
    if allow_remote is None:
        allow_remote = os.environ.get("LOCAL_AI_ALLOW_REMOTE") == "1"
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--host":
            if i + 1 >= len(args):
                raise ValueError("--host requires a value")
            validate_host(args[i + 1], allow_remote=allow_remote)
            i += 2
            continue
        if arg.startswith("--host="):
            validate_host(arg.split("=", 1)[1], allow_remote=allow_remote)
        i += 1
    if not allow_remote:
        env_host = os.environ.get("LLAMA_ARG_HOST", "").strip()
        if env_host:
            validate_host(env_host, allow_remote=False)


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            "Redirects are disabled for local llama.cpp requests",
            headers,
            fp,
        )


def urlopen_local(req, timeout: float = 120.0, allow_remote: bool | None = None):
    """Open a llama.cpp HTTP request, enforcing loopback, scheme, proxy, and redirect rules."""
    if allow_remote is None:
        allow_remote = os.environ.get("LOCAL_AI_ALLOW_REMOTE") == "1"
    url = req.full_url if isinstance(req, urllib.request.Request) else str(req)
    parsed = urllib.parse.urlparse(url)
    allowed_schemes = ("http", "https") if allow_remote else ("http",)
    if parsed.scheme.lower() not in allowed_schemes:
        raise ValueError(f"Refusing unsupported URL scheme '{parsed.scheme}'")
    validate_host(parsed.hostname or "", allow_remote=allow_remote)
    if allow_remote:
        opener = urllib.request.build_opener()
    else:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirectHandler())
    return opener.open(req, timeout=timeout)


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
        with urlopen_local(req, timeout=timeout) as resp:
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
    allow_remote = os.environ.get("LOCAL_AI_ALLOW_REMOTE") == "1"
    try:
        base_url = read_service_base_url(allow_remote=allow_remote)
        service_args = list(load_server_config()["llama_service_args"])
        validate_service_args(service_args, allow_remote=allow_remote)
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

    start_args = list(service_args)
    if not allow_remote and not any(a == "--host" or a.startswith("--host=") for a in start_args):
        start_args = ["--host", DEFAULT_HOST, *start_args]

    print("Starting llama.cpp server...", file=sys.stderr, flush=True)
    proc = subprocess.run(
        [llama_bin, "service", "start", *start_args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )

    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        try:
            base_url = read_service_base_url(allow_remote=allow_remote)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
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


class SystemOneError(Exception):
    """Raised when a /v1/systemone call fails."""


def call_systemone(
    base_url: str,
    model_id: str,
    state: str,
    questions: dict,
    timeout: int = 120,
) -> dict:
    """POST a decision-model request to /v1/systemone and return parsed JSON."""
    payload = {
        "model": model_id,
        "state": state,
        "questions": questions,
    }
    req = urllib.request.Request(
        f"{base_url}/v1/systemone",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen_local(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace").strip()
        raise SystemOneError(f"HTTP {e.code}: {body}") from e
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
        raise SystemOneError(str(e)) from e


def classify_two_stage_laya(
    base_url: str,
    model_id: str,
    state: str,
    groups: dict[str, str],
    tags: dict[str, str],
    tag_groups: dict[str, str],
    group_prefix: str = "Is this about",
    tag_prefix: str = "Is this about",
    extra_questions: dict[str, dict] | None = None,
    flat_cutoff: int = 8,
    timeout: int = 120,
) -> dict:
    """Route Laya noul scoring through groups first when the tag set is large."""
    group_by_lower = {g.lower(): g for g in groups}
    tag_groups_lower = {k.lower(): v.lower() for k, v in tag_groups.items()}

    by_group: dict[str, list[str]] = {g: [] for g in groups}
    orphan_tags: list[str] = []
    for t in tags:
        raw_grp = tag_groups.get(t) or tag_groups_lower.get(t.lower()) or ""
        canon_grp = group_by_lower.get(raw_grp.lower())
        if canon_grp is not None:
            by_group[canon_grp].append(t)
        else:
            orphan_tags.append(t)

    active_groups = [g for g in groups if by_group.get(g)]
    extras = extra_questions or {}

    if len(tags) <= flat_cutoff or len(active_groups) <= 1:
        questions: dict[str, dict] = {
            f"t__{t}": {"type": "noul", "instructions": f"{tag_prefix} {desc}?"}
            for t, desc in tags.items()
        }
        questions.update(extras)
        resp = call_systemone(base_url, model_id, state, questions, timeout=timeout) if questions else {}
        answers = resp.get("answers") or {}
        tag_scores = {
            t: float((answers.get(f"t__{t}") or {}).get("noul") or 0.0)
            for t in tags
        }
        group_scores = {
            g: max((tag_scores[t] for t in by_group[g]), default=0.0)
            for g in active_groups
        }
        return {
            "group_scores": group_scores,
            "selected_groups": active_groups,
            "tag_scores": tag_scores,
            "extra_answers": {k: answers.get(k) for k in extras},
        }

    q1: dict[str, dict] = {
        f"g__{g}": {"type": "noul", "instructions": f"{group_prefix} {groups[g]}?"}
        for g in active_groups
    }
    q1.update(extras)
    resp1 = call_systemone(base_url, model_id, state, q1, timeout=timeout)
    ans1 = resp1.get("answers") or {}
    group_scores = {
        g: float((ans1.get(f"g__{g}") or {}).get("noul") or 0.0)
        for g in active_groups
    }
    extra_answers = {k: ans1.get(k) for k in extras}

    ranked_g = sorted(group_scores.items(), key=lambda x: x[1], reverse=True)
    selected_groups = [ranked_g[0][0]]
    if len(ranked_g) >= 2 and (ranked_g[1][1] >= 0.35 or ranked_g[0][1] < 0.65):
        selected_groups.append(ranked_g[1][0])
    if len(ranked_g) >= 3 and ranked_g[2][1] >= 0.50:
        selected_groups.append(ranked_g[2][0])

    cand_tags = list(
        dict.fromkeys([t for g in selected_groups for t in by_group[g]] + orphan_tags)
    )
    q2: dict[str, dict] = {
        f"t__{t}": {"type": "noul", "instructions": f"{tag_prefix} {tags[t]}?"}
        for t in cand_tags
    }
    resp2 = call_systemone(base_url, model_id, state, q2, timeout=timeout) if q2 else {}
    ans2 = resp2.get("answers") or {}
    tag_scores = {
        t: float((ans2.get(f"t__{t}") or {}).get("noul") or 0.0)
        for t in cand_tags
    }
    return {
        "group_scores": group_scores,
        "selected_groups": selected_groups,
        "tag_scores": tag_scores,
        "extra_answers": extra_answers,
    }


def select_multi_tags(
    tag_scores: dict[str, float],
    group_scores: dict[str, float],
    tag_groups: dict[str, str],
    primary_threshold: float = 0.55,
    secondary_threshold: float = 0.60,
    max_delta: float = 0.20,
    max_tags: int = 3,
    min_secondary_group_conf: float = 0.35,
) -> list[dict]:
    """Select primary + relevant secondary tags while filtering low-confidence fallback-group noise."""
    hits = sorted(
        [(t, float(s)) for t, s in tag_scores.items() if float(s) >= primary_threshold],
        key=lambda item: item[1],
        reverse=True,
    )
    if not hits:
        return []

    tag_groups_lower = {k.lower(): v.lower() for k, v in tag_groups.items()}
    group_scores_lower = {k.lower(): float(v) for k, v in group_scores.items()}

    top_tag, top_score = hits[0]
    primary_grp = tag_groups_lower.get(top_tag.lower(), "")
    primary_grp_strong = group_scores_lower.get(primary_grp, 0.0) >= min_secondary_group_conf

    selected = [{"tag": top_tag, "score": round(top_score, 4)}]
    for tag, score in hits[1:]:
        if len(selected) >= max_tags:
            break
        if score < secondary_threshold or (top_score - score) > max_delta:
            continue
        grp = tag_groups_lower.get(tag.lower(), "")
        if (
            primary_grp_strong
            and grp
            and grp != primary_grp
            and group_scores_lower.get(grp, 0.0) < min_secondary_group_conf
        ):
            continue
        selected.append({"tag": tag, "score": round(score, 4)})
    return selected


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


def _unquote_yaml_scalar(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        inner = val[1:-1]
        if val[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        else:
            inner = inner.replace("''", "'")
        return inner
    return val


def parse_frontmatter(text: str) -> tuple[dict, str]:
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        return {}, text
    end_idx = normalized.find("\n---\n", 4)
    if end_idx == -1:
        if normalized.endswith("\n---"):
            end_idx = len(normalized) - 4
            body = ""
        else:
            return {}, text
    else:
        body = normalized[end_idx + 5 :]

    raw_yaml = normalized[4:end_idx]
    meta: dict = {}
    cur_list_key: str | None = None

    for line in raw_yaml.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        list_m = re.match(r"^\s*-\s+(.+)$", line)
        if list_m and cur_list_key is not None:
            item = _unquote_yaml_scalar(list_m.group(1))
            if item:
                meta[cur_list_key].append(item)
            continue

        kv_m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if kv_m:
            key = kv_m.group(1).strip()
            raw_val = kv_m.group(2).strip()
            if not raw_val:
                meta[key] = []
                cur_list_key = key
            elif raw_val.startswith("[") and raw_val.endswith("]"):
                inner = raw_val[1:-1].strip()
                items = [
                    _unquote_yaml_scalar(part)
                    for part in inner.split(",")
                    if part.strip()
                ]
                meta[key] = [x for x in items if x]
                cur_list_key = None
            else:
                meta[key] = _unquote_yaml_scalar(raw_val)
                cur_list_key = None
        else:
            cur_list_key = None

    return meta, body


def _normalize_tag(raw: str) -> str:
    tag = raw.strip().lstrip("#").lower()
    tag = re.sub(r"[\s_]+", "-", tag)
    tag = re.sub(r"[^a-z0-9.-]", "", tag)
    tag = re.sub(r"-{2,}", "-", tag).strip("-")
    return tag


def extract_frontmatter_tags(text: str) -> list[str]:
    meta, _ = parse_frontmatter(text)
    raw_tags = meta.get("tags")
    if not raw_tags:
        return []
    if isinstance(raw_tags, str):
        candidates = [p for p in re.split(r"[,\s]+", raw_tags) if p.strip()]
    elif isinstance(raw_tags, list):
        candidates = [str(x) for x in raw_tags]
    else:
        return []

    seen: set[str] = set()
    result: list[str] = []
    for cand in candidates:
        t = _normalize_tag(cand)
        if t and t not in seen:
            seen.add(t)
            result.append(t)
    return result


def extract_wikilinks(text: str) -> list[str]:
    cleaned = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    seen: set[str] = set()
    links: list[str] = []
    for m in re.finditer(r"\[\[([^\[\]]+)\]\]", cleaned):
        raw = m.group(1).split("|", 1)[0].split("#", 1)[0].strip()
        if raw.lower().endswith(".md"):
            raw = raw[:-3].strip()
        if raw and raw not in seen:
            seen.add(raw)
            links.append(raw)
    return links


def _token_variants(query: str) -> list[tuple[str, ...]]:
    base_tokens = _query_tokens(query)
    groups: list[tuple[str, ...]] = []
    for tok in base_tokens:
        variants = [tok]
        if len(tok) >= 4 and tok.endswith("s") and not tok.endswith("ss"):
            variants.append(tok[:-1])
        groups.append(tuple(variants))
    return groups


def _word_set(text: str) -> set[str]:
    out: set[str] = set()
    for tok in re.findall(r"[a-z0-9_-]+", text.lower()):
        out.add(tok)
        if "-" in tok or "_" in tok:
            for sub in re.split(r"[-_]+", tok):
                if len(sub) >= 2:
                    out.add(sub)
    return out


def load_obsidian_notes(
    query: str,
    vault_dir: str | None = None,
    max_notes: int = 3,
    max_chars: int = 1400,
    include_linked: bool = True,
) -> tuple[str, list[str]]:
    resolved_vault = get_notes_dir(vault_dir)
    if not os.path.isdir(resolved_vault):
        return "", []

    token_groups = _token_variants(query)
    if not token_groups:
        return "", []

    notes: list[dict] = []
    stem_map: dict[str, dict] = {}
    for root, dirs, files in os.walk(resolved_vault):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for fname in sorted(files):
            if fname.startswith(".") or not fname.lower().endswith(".md"):
                continue
            abs_p = os.path.join(root, fname)
            rel_p = os.path.relpath(abs_p, resolved_vault)
            try:
                st = os.stat(abs_p)
                with open(abs_p, "r", encoding="utf-8", errors="replace") as f:
                    raw = f.read()
            except OSError:
                continue

            meta, body = parse_frontmatter(raw)
            stem = os.path.splitext(fname)[0]
            title = str(meta.get("title") or stem)
            tags = extract_frontmatter_tags(raw)
            summary = str(meta.get("summary") or "")
            updated = str(
                meta.get("updated")
                or meta.get("created")
                or date.fromtimestamp(st.st_mtime).isoformat()
            ).strip()
            as_of = str(meta.get("as_of") or "").strip()
            expires = str(meta.get("expires") or "").strip()
            expiry_reason = str(meta.get("expiry_reason") or "").strip()
            headings = " ".join(
                ln.lstrip("#").strip()
                for ln in body.splitlines()
                if re.match(r"^#{1,3}\s+", ln)
            )

            bold_keys = " ".join(re.findall(r"\*\*([^*:\n]{2,40}):?\*\*", body))
            t1_words = _word_set(f"{stem} {title} {' '.join(tags)}")
            t_key_words = _word_set(bold_keys)
            t2_words = _word_set(f"{summary} {headings}")
            t3_words = _word_set(body)

            score = 0
            for variants in token_groups:
                if any(v in t1_words for v in variants):
                    score += 5
                elif any(v in t_key_words for v in variants):
                    score += 4
                elif any(v in t2_words for v in variants):
                    score += 3
                elif any(v in t3_words for v in variants):
                    score += 2

            entry = {
                "rel": rel_p,
                "abs": abs_p,
                "stem": stem,
                "title": title,
                "tags": tags,
                "summary": summary,
                "updated": updated,
                "as_of": as_of,
                "expires": expires,
                "expiry_reason": expiry_reason,
                "body": body.strip(),
                "raw": raw,
                "mtime": st.st_mtime,
                "score": score,
            }
            notes.append(entry)
            stem_map[stem.lower()] = entry

    min_score = 2 if len(token_groups) == 1 else 3
    matched = [n for n in notes if n["score"] >= min_score]
    if not matched:
        return "", []

    matched.sort(key=lambda n: (n["score"], n["mtime"]), reverse=True)
    selected = matched[:max_notes]

    parts: list[str] = []
    used_rels: list[str] = []
    selected_stems = {n["stem"].lower() for n in selected}
    remaining = max_chars

    per_note_budget = max(280, remaining // len(selected))
    for note in selected:
        if remaining <= 0:
            break
        meta_bits = []
        if note.get("as_of"):
            meta_bits.append(f"as_of: {note['as_of']}")
        if note.get("updated"):
            meta_bits.append(f"updated: {note['updated']}")
        if note.get("expires"):
            meta_bits.append(f"expires: {note['expires']}")
        if note["tags"]:
            meta_bits.append(f"tags: {', '.join(note['tags'])}")
        meta_str = f" [{', '.join(meta_bits)}]" if meta_bits else ""
        header = f"--- {note['rel']}{meta_str} ---\n"
        if note.get("expires") and note.get("expiry_reason"):
            header += f"Expiry note: {note['expiry_reason']}\n"
        body_clean = re.sub(r"\n{3,}", "\n\n", note["body"]).strip()
        avail = min(per_note_budget, remaining) - len(header)
        if avail <= 40:
            break
        snippet = body_clean[:avail].strip()
        parts.append(header + snippet)
        used_rels.append(note["rel"])
        remaining -= len(header) + len(snippet) + 2

    if include_linked and remaining > 200:
        linked_added = 0
        for note in selected:
            if linked_added >= 2 or remaining <= 120:
                break
            for target in extract_wikilinks(note["raw"]):
                if linked_added >= 2 or remaining <= 120:
                    break
                target_stem = os.path.basename(target).lower()
                if target_stem in selected_stems:
                    continue
                linked_note = stem_map.get(target_stem)
                if not linked_note:
                    continue
                selected_stems.add(target_stem)
                tags_str = f" [tags: {', '.join(linked_note['tags'])}]" if linked_note["tags"] else ""
                header = f"--- {linked_note['rel']} (linked){tags_str} ---\n"
                body_clean = re.sub(r"\n{3,}", "\n\n", linked_note["body"]).strip()
                avail = min(280, remaining) - len(header)
                if avail <= 40:
                    continue
                snippet = body_clean[:avail].strip()
                parts.append(header + snippet)
                used_rels.append(linked_note["rel"])
                remaining -= len(header) + len(snippet) + 2
                linked_added += 1

    return "\n\n".join(parts).strip(), used_rels


class Sqids:
    """Pure-Python stdlib-only implementation of the Sqids spec (https://sqids.org/)."""

    _MAX_INT = (1 << 63) - 1

    def __init__(
        self,
        alphabet: str = SQIDS_DEFAULT_ALPHABET,
        min_length: int = 0,
        blocklist: set[str] | frozenset[str] | list[str] | None = None,
    ) -> None:
        if not isinstance(alphabet, str) or any(ord(ch) > 127 for ch in alphabet):
            raise ValueError("Alphabet cannot contain multibyte characters")
        if len(alphabet) < 3:
            raise ValueError("Alphabet length must be at least 3")
        if len(set(alphabet)) != len(alphabet):
            raise ValueError("Alphabet must contain unique characters")
        if isinstance(min_length, bool) or not isinstance(min_length, int) or not (0 <= min_length <= SQIDS_MIN_LENGTH_LIMIT):
            raise ValueError(f"Minimum length has to be between 0 and {SQIDS_MIN_LENGTH_LIMIT}")

        alphabet_lower_chars = set(alphabet.lower())
        raw_blocklist = SQIDS_SHORT_BLOCKLIST if blocklist is None else blocklist
        filtered: list[str] = []
        for word in raw_blocklist:
            w = str(word).lower()
            if len(w) >= 3 and set(w).issubset(alphabet_lower_chars):
                filtered.append(w)

        self.alphabet = self._shuffle(alphabet)
        self.min_length = min_length
        self.blocklist = tuple(sorted(set(filtered)))

    @staticmethod
    def _shuffle(alphabet: str) -> str:
        chars = list(alphabet)
        i = 0
        j = len(chars) - 1
        while j > 0:
            r = (i * j + ord(chars[i]) + ord(chars[j])) % len(chars)
            chars[i], chars[r] = chars[r], chars[i]
            i += 1
            j -= 1
        return "".join(chars)

    @staticmethod
    def _to_id(num: int, alphabet: str) -> str:
        chars: list[str] = []
        base = len(alphabet)
        n = num
        while True:
            chars.append(alphabet[n % base])
            n //= base
            if n == 0:
                break
        chars.reverse()
        return "".join(chars)

    @staticmethod
    def _to_number(id_str: str, alphabet: str) -> int:
        base = len(alphabet)
        n = 0
        for ch in id_str:
            n = n * base + alphabet.index(ch)
        return n

    def _is_blocked_id(self, id_str: str) -> bool:
        lower = id_str.lower()
        for word in self.blocklist:
            if len(word) <= len(lower):
                if len(lower) <= 3 or len(word) <= 3:
                    if lower == word:
                        return True
                elif any(ch.isdigit() for ch in word):
                    if lower.startswith(word) or lower.endswith(word):
                        return True
                elif word in lower:
                    return True
        return False

    def encode(self, numbers: list[int]) -> str:
        if not numbers:
            return ""
        for n in numbers:
            if isinstance(n, bool) or not isinstance(n, int) or n < 0 or n > self._MAX_INT:
                raise ValueError(f"Encoding supports integers between 0 and {self._MAX_INT}")
        return self._encode_numbers(numbers, 0)

    def _encode_numbers(self, numbers: list[int], increment: int = 0) -> str:
        if increment > len(self.alphabet):
            raise ValueError("Reached max attempts to re-generate the ID")

        offset = len(numbers)
        for i, v in enumerate(numbers):
            offset += ord(self.alphabet[v % len(self.alphabet)]) + i
        offset = (offset + increment) % len(self.alphabet)

        alphabet = self.alphabet[offset:] + self.alphabet[:offset]
        prefix = alphabet[0]
        alphabet = alphabet[::-1]

        ret = [prefix]
        for i, num in enumerate(numbers):
            ret.append(self._to_id(num, alphabet[1:]))
            if i < len(numbers) - 1:
                ret.append(alphabet[0])
                alphabet = self._shuffle(alphabet)

        id_str = "".join(ret)
        if self.min_length > len(id_str):
            id_str += alphabet[0]
            while self.min_length > len(id_str):
                alphabet = self._shuffle(alphabet)
                id_str += alphabet[: min(self.min_length - len(id_str), len(alphabet))]

        if self._is_blocked_id(id_str):
            return self._encode_numbers(numbers, increment + 1)
        return id_str

    def decode(self, id_str: str) -> list[int]:
        if not id_str:
            return []
        alphabet_chars = set(self.alphabet)
        if any(ch not in alphabet_chars for ch in id_str):
            return []

        prefix = id_str[0]
        offset = self.alphabet.index(prefix)
        alphabet = (self.alphabet[offset:] + self.alphabet[:offset])[::-1]

        rem = id_str[1:]
        ret: list[int] = []
        while rem:
            sep = alphabet[0]
            chunks = rem.split(sep)
            if not chunks[0]:
                return ret
            ret.append(self._to_number(chunks[0], alphabet[1:]))
            if len(chunks) > 1:
                alphabet = self._shuffle(alphabet)
            rem = sep.join(chunks[1:])
        return ret


AI_SQIDS = Sqids(alphabet=AI_SQIDS_ALPHABET, min_length=3, blocklist=SQIDS_SHORT_BLOCKLIST)


def encode_ai_sqid(row_id: int) -> str:
    return AI_SQIDS.encode([row_id])


def _resolve_history_db(db_path: str | None = None) -> str:
    return os.path.expanduser(db_path) if db_path else AI_HISTORY_DB


def open_history_db(db_path: str | None = None) -> sqlite3.Connection:
    path = _resolve_history_db(db_path)
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, mode=0o700, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sqid TEXT UNIQUE,
            parent_sqid TEXT,
            prompt TEXT NOT NULL,
            answer TEXT NOT NULL,
            model TEXT NOT NULL DEFAULT '',
            created_at REAL NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_ai_history_created_at ON ai_history(created_at)"
    )
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return conn


def prune_ai_history(
    now: float | None = None,
    ttl_seconds: int = AI_HISTORY_TTL_SECONDS,
    db_path: str | None = None,
) -> int:
    path = _resolve_history_db(db_path)
    if not os.path.isfile(path):
        return 0
    cutoff = (time.time() if now is None else float(now)) - ttl_seconds
    conn = open_history_db(path)
    try:
        cur = conn.execute("DELETE FROM ai_history WHERE created_at < ?", (cutoff,))
        conn.commit()
        return cur.rowcount or 0
    finally:
        conn.close()


def save_ai_history(
    prompt: str,
    answer: str,
    model: str = "",
    parent_sqid: str | None = None,
    now: float | None = None,
    db_path: str | None = None,
) -> str:
    ts = time.time() if now is None else float(now)
    parent = parent_sqid.strip().lower() if parent_sqid else None
    conn = open_history_db(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO ai_history (sqid, parent_sqid, prompt, answer, model, created_at)
            VALUES (NULL, ?, ?, ?, ?, ?)
            """,
            (parent, prompt, answer, model, ts),
        )
        row_id = int(cur.lastrowid)
        sqid = encode_ai_sqid(row_id)
        conn.execute("UPDATE ai_history SET sqid = ? WHERE id = ?", (sqid, row_id))
        conn.commit()
        return sqid
    finally:
        conn.close()


def _truncate_text(text: str, limit: int) -> str:
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    if limit <= 3:
        return text[:limit]
    return text[: limit - 3] + "..."


def get_ai_history_chain(
    sqid: str,
    max_turns: int = 12,
    max_chars: int = 12000,
    db_path: str | None = None,
) -> list[dict] | None:
    target = sqid.strip().lower()
    if not target:
        return None
    path = _resolve_history_db(db_path)
    if not os.path.isfile(path):
        return None

    conn = open_history_db(path)
    try:
        chain_rev: list[dict] = []
        seen: set[str] = set()
        cur_id: str | None = target
        while cur_id and len(chain_rev) < max_turns and cur_id not in seen:
            seen.add(cur_id)
            row = conn.execute(
                """
                SELECT sqid, parent_sqid, prompt, answer, model, created_at
                FROM ai_history
                WHERE sqid = ?
                """,
                (cur_id,),
            ).fetchone()
            if not row:
                break
            entry = {
                "sqid": row[0],
                "parent_sqid": row[1],
                "prompt": row[2],
                "answer": row[3],
                "model": row[4],
                "created_at": float(row[5]),
            }
            chain_rev.append(entry)
            cur_id = row[1].strip().lower() if row[1] else None
    finally:
        conn.close()

    if not chain_rev:
        return None

    selected_rev: list[dict] = []
    used_chars = 0
    for idx, entry in enumerate(chain_rev):
        turn_len = len(entry["prompt"]) + len(entry["answer"])
        if idx == 0:
            if turn_len > max_chars:
                p_budget = max(1, max_chars // 3)
                a_budget = max(1, max_chars - min(len(entry["prompt"]), p_budget))
                trimmed = dict(entry)
                trimmed["prompt"] = _truncate_text(entry["prompt"], p_budget)
                trimmed["answer"] = _truncate_text(entry["answer"], a_budget)
                selected_rev.append(trimmed)
                used_chars = len(trimmed["prompt"]) + len(trimmed["answer"])
            else:
                selected_rev.append(entry)
                used_chars = turn_len
            continue
        if used_chars + turn_len > max_chars:
            break
        selected_rev.append(entry)
        used_chars += turn_len

    selected_rev.reverse()
    return selected_rev


def list_ai_history(limit: int = 20, db_path: str | None = None) -> list[dict]:
    path = _resolve_history_db(db_path)
    if not os.path.isfile(path):
        return []
    conn = open_history_db(path)
    try:
        rows = conn.execute(
            """
            SELECT sqid, parent_sqid, prompt, answer, model, created_at
            FROM ai_history
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            {
                "sqid": row[0],
                "parent_sqid": row[1],
                "prompt": row[2],
                "answer": row[3],
                "model": row[4],
                "created_at": float(row[5]),
            }
            for row in rows
        ]
    finally:
        conn.close()


def _shorten_home(path: str) -> str:
    abs_p = os.path.abspath(path)
    home = os.path.abspath(os.path.expanduser("~"))
    if abs_p == home:
        return "~"
    prefix = home.rstrip(os.sep) + os.sep
    if abs_p.startswith(prefix):
        return "~/" + abs_p[len(prefix):]
    return abs_p


def detect_timezone_name() -> str:
    """Return local IANA timezone name when discoverable, else empty string."""
    tz_env = (os.environ.get("TZ") or "").strip().lstrip(":")
    if "/" in tz_env:
        return tz_env
    try:
        if os.path.exists("/etc/localtime"):
            resolved = os.path.realpath("/etc/localtime")
            marker = "zoneinfo/"
            idx = resolved.find(marker)
            if idx != -1:
                zone = resolved[idx + len(marker):].strip("/")
                if zone:
                    return zone
    except OSError:
        pass
    return ""


def collect_datetime_context(now: datetime | None = None) -> str:
    """Format local weekday, date, time, UTC offset, and optional IANA timezone."""
    cur = now if now is not None else datetime.now().astimezone()
    if cur.tzinfo is None:
        cur = cur.astimezone()
    offset = cur.utcoffset()
    offset_str = ""
    if offset is not None:
        total_mins = int(offset.total_seconds() // 60)
        sign = "+" if total_mins >= 0 else "-"
        total_mins = abs(total_mins)
        offset_str = f"UTC{sign}{total_mins // 60:02d}:{total_mins % 60:02d}"
    tz_abbr = (cur.tzname() or "").strip()
    tz_iana = detect_timezone_name()
    tz_details = [x for x in (offset_str, tz_iana) if x]
    suffix = f" ({', '.join(tz_details)})" if tz_details else ""
    abbr_part = f" {tz_abbr}" if tz_abbr else ""
    return f"{cur.strftime('%A, %Y-%m-%d %H:%M')}{abbr_part}{suffix}"


def collect_minimal_context(cwd: str | None = None, now: datetime | None = None) -> str:
    """Return a compact 1-line runtime context header (clock, OS, shell, CWD)."""
    target_cwd = cwd or os.getcwd()
    shell_name = os.path.basename(os.environ.get("SHELL") or "/bin/sh")
    return (
        f"Now: {collect_datetime_context(now)} | "
        f"OS: {detect_os()} | "
        f"Shell: {shell_name} | "
        f"CWD: {_shorten_home(target_cwd)}"
    )


def _run_git_brief(target: str, args: list[str]) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", target, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            text=True,
            timeout=1.5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def collect_workspace_context(cwd: str | None = None, max_chars: int = 360) -> str:
    """Return brief git + folder context for cwd."""
    target = os.path.abspath(cwd or os.getcwd())
    parts: list[str] = []

    if shutil.which("git"):
        top = _run_git_brief(target, ["rev-parse", "--show-toplevel"])
        if top is not None and top.strip():
            repo_name = os.path.basename(top.strip()) or top.strip()
            branch_out = _run_git_brief(target, ["rev-parse", "--abbrev-ref", "HEAD"])
            branch = (branch_out or "").strip()
            if branch == "HEAD" or not branch:
                short_out = _run_git_brief(target, ["rev-parse", "--short", "HEAD"])
                branch = (short_out or "").strip() or "detached"
            status_out = _run_git_brief(target, ["status", "--porcelain"])
            if status_out is None:
                git_summary = f"Git: {repo_name} ({branch})"
            else:
                lines = [ln for ln in status_out.splitlines() if ln.strip()]
                if not lines:
                    git_summary = f"Git: {repo_name} ({branch}, clean)"
                else:
                    untracked = sum(1 for ln in lines if ln.startswith("??"))
                    modified = len(lines) - untracked
                    counts = []
                    if modified:
                        counts.append(f"{modified} modified")
                    if untracked:
                        counts.append(f"{untracked} untracked")
                    changed_paths = [ln[3:].strip() for ln in lines[:3] if len(ln) > 3]
                    sample = f" [{', '.join(changed_paths)}]" if changed_paths else ""
                    git_summary = f"Git: {repo_name} ({branch}, {', '.join(counts)}){sample}"
            parts.append(git_summary)

    cwd_ctx = detect_cwd_context(target, max_chars=220)
    if cwd_ctx:
        parts.append(cwd_ctx)

    return _truncate_text(" | ".join(parts), max_chars)


def collect_system_context(cwd: str | None = None, max_chars: int = 320) -> str:
    """Return brief host OS, CPU, memory, disk, and battery snapshot."""
    target = os.path.abspath(cwd or os.getcwd())
    parts: list[str] = [f"OS: {detect_os()} ({platform.machine() or 'unknown'})"]

    cpus = os.cpu_count()
    cpu_bit = f"CPU: {cpus} cores" if cpus else ""
    if hasattr(os, "getloadavg"):
        try:
            load1 = os.getloadavg()[0]
            cpu_bit = f"{cpu_bit}, load {load1:.2f}" if cpu_bit else f"Load: {load1:.2f}"
        except OSError:
            pass
    if cpu_bit:
        parts.append(cpu_bit)

    try:
        if os.path.isfile("/proc/meminfo"):
            mem_kb: dict[str, int] = {}
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith(("MemTotal:", "MemAvailable:")):
                        k, rest = line.split(":", 1)
                        val = rest.strip().split()[0]
                        mem_kb[k] = int(val)
            if mem_kb.get("MemTotal"):
                tot_gb = mem_kb["MemTotal"] / (1024 * 1024)
                if "MemAvailable" in mem_kb:
                    avail_gb = mem_kb["MemAvailable"] / (1024 * 1024)
                    parts.append(f"RAM: {avail_gb:.1f}/{tot_gb:.1f} GiB free")
                else:
                    parts.append(f"RAM: {tot_gb:.1f} GiB")
    except (OSError, ValueError, IndexError):
        pass

    try:
        du = shutil.disk_usage(target)
        free_gb = du.free / (1024 ** 3)
        tot_gb = du.total / (1024 ** 3)
        parts.append(f"Disk: {free_gb:.1f}/{tot_gb:.1f} GiB free")
    except OSError:
        pass

    try:
        bat_dirs = sorted(glob.glob("/sys/class/power_supply/BAT*"))
        if bat_dirs:
            cap_p = os.path.join(bat_dirs[0], "capacity")
            stat_p = os.path.join(bat_dirs[0], "status")
            if os.path.isfile(cap_p):
                with open(cap_p, "r", encoding="utf-8") as f:
                    cap = f.read().strip()
                bat_status = ""
                if os.path.isfile(stat_p):
                    with open(stat_p, "r", encoding="utf-8") as f:
                        bat_status = f.read().strip()
                if cap:
                    parts.append(f"Battery: {cap}% ({bat_status})" if bat_status else f"Battery: {cap}%")
    except OSError:
        pass

    return _truncate_text(" | ".join(parts), max_chars)


def _condense_markdown(text: str, limit: int) -> str:
    _, body = parse_frontmatter(text)
    cleaned = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    cleaned = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", cleaned)
    cleaned = re.sub(r"\[\[([^\]]+)\]\]", r"\1", cleaned)
    lines: list[str] = []
    for raw_ln in cleaned.splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        ln = re.sub(r"^#{1,6}\s+", "", ln)
        ln = re.sub(r"^[-*]\s+", "", ln)
        ln = re.sub(r"\*\*([^*]+)\*\*", r"\1", ln)
        ln = re.sub(r"\s+", " ", ln).strip()
        if ln:
            lines.append(ln)
    return _truncate_text("; ".join(lines), limit)


def collect_person_context(max_chars: int = 420, vault_dir: str | None = None) -> str:
    """Return brief non-sensitive personal profile context from knowledge dir and notes."""
    parts: list[str] = []
    remaining = max_chars

    profile_md = os.path.join(KNOWLEDGE_DIR, "profile.md")
    if os.path.isfile(profile_md) and remaining > 40:
        try:
            with open(profile_md, "r", encoding="utf-8", errors="replace") as f:
                condensed = _condense_markdown(f.read(), min(220, remaining))
            if condensed:
                parts.append(condensed)
                remaining -= len(condensed) + 3
        except OSError:
            pass

    resolved_vault = get_notes_dir(vault_dir)
    if os.path.isdir(resolved_vault) and remaining > 60:
        candidates: list[tuple[int, float, str, dict, str]] = []
        for root, dirs, files in os.walk(resolved_vault):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for fname in sorted(files):
                if fname.startswith(".") or not fname.lower().endswith(".md"):
                    continue
                if _SENSITIVE_NAME_RE.search(fname):
                    continue
                abs_p = os.path.join(root, fname)
                stem = os.path.splitext(fname)[0].lower()
                try:
                    st = os.stat(abs_p)
                    with open(abs_p, "r", encoding="utf-8", errors="replace") as f:
                        raw = f.read()
                except OSError:
                    continue
                tags = set(extract_frontmatter_tags(raw))
                if tags & _SENSITIVE_PROFILE_TAGS:
                    continue
                is_profile_stem = stem in {"profile", "about", "about-me", "me"}
                if not is_profile_stem and "profile" not in tags:
                    continue
                meta, _ = parse_frontmatter(raw)
                candidates.append((1 if is_profile_stem else 0, st.st_mtime, fname, meta, raw))

        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        for _, _, fname, meta, raw in candidates[:2]:
            if remaining <= 60:
                break
            meta_bits = []
            for key in ("as_of", "updated", "expires"):
                val = str(meta.get(key) or "").strip()
                if val:
                    meta_bits.append(f"{key}: {val}")
            summary = str(meta.get("summary") or "").strip()
            snippet = _condense_markdown(raw, min(220, remaining))
            if summary and summary.lower() not in snippet.lower():
                snippet = _truncate_text(f"{summary}; {snippet}" if snippet else summary, min(220, remaining))
            if snippet:
                prefix = f"[{', '.join(meta_bits)}] " if meta_bits else ""
                entry = f"{prefix}{snippet}"
                parts.append(entry)
                remaining -= len(entry) + 3

    ways_md = os.path.join(KNOWLEDGE_DIR, "ways-of-work.md")
    if os.path.isfile(ways_md) and remaining > 80:
        try:
            with open(ways_md, "r", encoding="utf-8", errors="replace") as f:
                ways = _condense_markdown(f.read(), min(140, remaining))
            if ways:
                parts.append(f"Prefs: {ways}")
        except OSError:
            pass

    return _truncate_text(" | ".join(parts), max_chars)


def collect_context_tool(tool_name: str, cwd: str | None = None, vault_dir: str | None = None) -> str:
    """Collect read-only situational context for the named tool."""
    if tool_name == "workspace":
        return collect_workspace_context(cwd=cwd)
    if tool_name == "system":
        return collect_system_context(cwd=cwd)
    if tool_name == "person":
        return collect_person_context(vault_dir=vault_dir)
    return ""


def find_decision_model(models: list[dict], override: str | None = None) -> tuple[str, dict | None]:
    """Find a Laya decision model from server models without exiting if absent."""
    dec_override = override or os.environ.get("LLAMA_DECISION_MODEL")
    if dec_override:
        for m in models:
            if m.get("id") == dec_override:
                return dec_override, m
        return dec_override, None
    for m in models:
        arch = m.get("architecture") or {}
        if "decisions" in (arch.get("output_modalities") or []):
            return m["id"], m
    return "", None


def should_use_laya_for_context(
    mode: str,
    models: list[dict],
    cfg: dict | None = None,
    dec_override: str | None = None,
) -> tuple[bool, str, dict | None]:
    """Decide whether to route context tools via Laya or zero-swap heuristics."""
    dec_model, dec_info = find_decision_model(models, override=dec_override)
    if not dec_model:
        return False, "", None
    if mode == "laya":
        return True, dec_model, dec_info
    if mode == "auto":
        models_max = configured_models_max(cfg)
        dec_loaded = ((dec_info or {}).get("status") or {}).get("value") == "loaded"
        if models_max == 1 and not dec_loaded:
            return False, dec_model, dec_info
        return True, dec_model, dec_info
    return False, dec_model, dec_info


def route_context_tools_heuristic(prompt: str, allow_person: bool = True) -> list[str]:
    """Select situational context tools using fast zero-LLM regex matching."""
    selected: list[str] = []
    if _WORKSPACE_CONTEXT_RE.search(prompt):
        selected.append("workspace")
    if _SYSTEM_CONTEXT_RE.search(prompt):
        selected.append("system")
    if allow_person and _PERSON_CONTEXT_RE.search(prompt):
        selected.append("person")
    return selected


def route_context_tools_laya(
    base_url: str,
    model_id: str,
    prompt: str,
    candidate_tools: tuple[str, ...] = ("workspace", "system", "person"),
    threshold: float = 0.50,
    timeout: int = 30,
) -> list[tuple[str, float]]:
    """Score which situational context tools are needed via a single batched /v1/systemone call."""
    questions = {
        f"ctx__{name}": {"type": "noul", "instructions": AI_CONTEXT_TOOLS[name]["question"]}
        for name in candidate_tools
        if name in AI_CONTEXT_TOOLS
    }
    if not questions:
        return []

    norm = normalize_for_decision(prompt, filename="", max_chars=900)
    if len(norm) < 3:
        norm = prompt.strip()[:900]

    resp = call_systemone(base_url, model_id, norm, questions, timeout=timeout)
    answers = resp.get("answers") or {}
    hits: list[tuple[str, float]] = []
    for name in candidate_tools:
        if name not in AI_CONTEXT_TOOLS:
            continue
        score = float((answers.get(f"ctx__{name}") or {}).get("noul") or 0.0)
        if score >= threshold:
            hits.append((name, round(score, 2)))
    hits.sort(key=lambda item: item[1], reverse=True)
    return hits
