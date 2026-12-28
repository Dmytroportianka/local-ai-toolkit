"""Shared cross-platform config, knowledge retrieval, SQLite, and llama.cpp helpers."""

import calendar
from datetime import date, datetime, timedelta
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
import tempfile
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
DEFAULT_RESOURCES: dict[str, str] = {
    "time": "time, hours, schedule, calendar availability, or long-term commitment",
    "money": "money, budget, spending, cost, fee, income, savings, or financial wealth",
    "energy": "physical energy, stamina, sleep, rest, or recovery capacity",
    "focus": "mental focus, deep attention, cognitive bandwidth, or willpower",
    "health": "physical health, fitness, nutrition, longevity, or mental well-being",
    "knowledge": "knowledge, understanding, research insights, domain expertise, or wisdom",
    "skills": "practical skills, craft, technical mastery, or hands-on capability",
    "relationships": "relationships, family bonds, friendships, trust, or community support",
    "career": "career trajectory, reputation, portfolio, achievements, or professional growth",
    "network": "professional network, contacts, mentors, collaborations, or social capital",
    "equipment": "hardware, tools, workspace, gear, software assets, or physical infrastructure",
}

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


def load_resource_taxonomy(path: str | None = None) -> dict[str, str]:
    """Load predefined resource definitions from the ## Resources section of tags.md, falling back to defaults."""
    tax_path = os.path.expanduser(path) if path else os.path.join(KNOWLEDGE_DIR, "tags.md")
    try:
        with open(tax_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError:
        return dict(DEFAULT_RESOURCES)

    resources: dict[str, str] = {}
    in_resources = False
    saw_resources_section = False

    for line in raw.splitlines():
        stripped = line.strip()
        if re.match(r"^#{1,3}\s+", stripped):
            head = stripped.lstrip("#").strip().lower()
            if "resource" in head:
                in_resources = True
                saw_resources_section = True
            else:
                in_resources = False
            continue

        if not in_resources:
            continue

        m = re.match(r"^-\s+`?([a-zA-Z0-9._-]+)`?(?:\s*\[[^\]]+\])?\s*:\s*(.+)$", stripped)
        if m:
            key = _normalize_tag(m.group(1).strip()).replace(":", "-")
            desc = m.group(2).strip()
            if key and desc:
                resources[key] = desc

    if saw_resources_section and resources:
        return resources
    return dict(DEFAULT_RESOURCES)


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
    max_groups: int = 3,
    secondary_group_threshold: float = 0.35,
    tertiary_group_threshold: float = 0.50,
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
    if max_groups >= 2 and len(ranked_g) >= 2 and (ranked_g[1][1] >= secondary_group_threshold or ranked_g[0][1] < 0.65):
        selected_groups.append(ranked_g[1][0])
    for idx in range(2, min(max_groups, len(ranked_g))):
        if ranked_g[idx][1] >= tertiary_group_threshold:
            selected_groups.append(ranked_g[idx][0])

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


def classify_resources_laya(
    base_url: str,
    model_id: str,
    state: str,
    resources: dict[str, str],
    uses_threshold: float = 0.50,
    grows_threshold: float = 0.50,
    max_per_side: int = 4,
    timeout: int = 120,
) -> dict:
    """Score which predefined resources a note/activity uses (consumes) or grows (builds)."""
    if not resources or not state or len(state.strip()) < 4:
        return {"uses": [], "grows": [], "uses_scores": {}, "grows_scores": {}}

    q_uses = {
        f"u__{res}": {
            "type": "noul",
            "instructions": f"Does this note, activity, or plan use, spend, require, or consume {desc}?",
        }
        for res, desc in resources.items()
    }
    q_grows = {
        f"g__{res}": {
            "type": "noul",
            "instructions": f"Does this note, activity, or plan grow, build, improve, or strengthen {desc}?",
        }
        for res, desc in resources.items()
    }

    resp_u = call_systemone(base_url, model_id, state, q_uses, timeout=timeout)
    resp_g = call_systemone(base_url, model_id, state, q_grows, timeout=timeout)

    ans_u = resp_u.get("answers") or {}
    ans_g = resp_g.get("answers") or {}

    uses_scores = {
        res: float((ans_u.get(f"u__{res}") or {}).get("noul") or 0.0)
        for res in resources
    }
    grows_scores = {
        res: float((ans_g.get(f"g__{res}") or {}).get("noul") or 0.0)
        for res in resources
    }

    uses_hits = sorted(
        [(r, s) for r, s in uses_scores.items() if s >= uses_threshold],
        key=lambda item: item[1],
        reverse=True,
    )[:max_per_side]
    grows_hits = sorted(
        [(r, s) for r, s in grows_scores.items() if s >= grows_threshold],
        key=lambda item: item[1],
        reverse=True,
    )[:max_per_side]

    return {
        "uses": [{"resource": r, "score": round(s, 4)} for r, s in uses_hits],
        "grows": [{"resource": r, "score": round(s, 4)} for r, s in grows_hits],
        "uses_scores": {r: round(s, 3) for r, s in uses_scores.items()},
        "grows_scores": {r: round(s, 3) for r, s in grows_scores.items()},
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
    floor = min(primary_threshold, secondary_threshold)
    hits = sorted(
        [(t, float(s)) for t, s in tag_scores.items() if float(s) >= floor],
        key=lambda item: item[1],
        reverse=True,
    )
    if not hits or hits[0][1] < primary_threshold:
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
    tag = re.sub(r"[^a-z0-9.:-]", "", tag)
    tag = re.sub(r":{2,}", ":", tag)
    tag = re.sub(r"-{2,}", "-", tag).strip("-:")
    return tag


def extract_frontmatter_list(meta: dict, key: str) -> list[str]:
    raw_val = meta.get(key)
    if not raw_val:
        return []
    if isinstance(raw_val, str):
        candidates = [p for p in re.split(r"[,\s]+", raw_val) if p.strip()]
    elif isinstance(raw_val, list):
        candidates = [str(x) for x in raw_val]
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


_MONTH_NAMES: dict[str, int] = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}
_WEEKDAY_NAMES: dict[str, int] = {
    "mon": 0, "monday": 0,
    "tue": 1, "tues": 1, "tuesday": 1,
    "wed": 2, "wednesday": 2,
    "thu": 3, "thur": 3, "thurs": 3, "thursday": 3,
    "fri": 4, "friday": 4,
    "sat": 5, "saturday": 5,
    "sun": 6, "sunday": 6,
}
_MONTH_ALT = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_WEEKDAY_ALT = (
    r"(?:mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:r(?:s(?:day)?)?)?|"
    r"fri(?:day)?|sat(?:urday)?|sun(?:day)?)"
)
_SINGLE_DATE_EXPR = (
    r"(?:"
    r"\d{4}[-/]\d{1,2}[-/]\d{1,2}"
    rf"|{_MONTH_ALT}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?(?:(?:,?\s+|\s+of\s+)\d{{4}})?"
    rf"|\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH_ALT}\.?(?:,?\s+\d{{4}})?"
    r"|end\s+of\s+(?:the\s+)?(?:week|month|year)|eow|eom|eoy"
    r"|tomorrow|today"
    rf"|(?:(?:this|next)\s+)?{_WEEKDAY_ALT}"
    r")"
)
_UNTIL_TRIGGER_RE = re.compile(
    r"\b((?:valid\s+|lasts?\s+|runs?\s+|away\s+|out\s+|here\s+|there\s+|open\s+)?"
    r"(?:untill?|till?|through|thru|up\s+to|ending(?:\s+on)?|ends(?:\s+on)?|"
    r"delete(?:\s+after|\s+on)?|expires?(?:\s+on)?)\s+(?:the\s+)?"
    rf"({_SINGLE_DATE_EXPR}))\b",
    re.IGNORECASE,
)
_DATE_RANGE_RE = re.compile(
    rf"\b(from\s+{_SINGLE_DATE_EXPR}\s+(?:to|untill?|till?|through|thru|-|–|—)\s+({_SINGLE_DATE_EXPR}))\b",
    re.IGNORECASE,
)
_SAME_MONTH_RANGE_RE = re.compile(
    rf"\b(from\s+({_MONTH_ALT})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?\s*(?:to|untill?|till?|through|thru|-|–|—)\s*(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?)\b",
    re.IGNORECASE,
)
_DURATION_FOR_RE = re.compile(
    r"\b(for\s+(?:the\s+next\s+)?((?:\d+\s*(?:days?|weeks?|months?)|(?:a|an|one)\s+(?:day|week|month))))\b",
    re.IGNORECASE,
)


def _add_months(d: date, months: int) -> date:
    total = (d.month - 1) + months
    year = d.year + total // 12
    month = (total % 12) + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def parse_date_spec(spec: str, today: date | None = None) -> date | None:
    """Parse an ISO date, relative offset (7d, 2w, 1m), weekday, or named month date."""
    if not spec or not isinstance(spec, str):
        return None
    ref = today or date.today()
    s = re.sub(r"\s+", " ", spec.strip()).strip(".,;:!?()[]{}")
    if not s:
        return None
    sl = s.lower()

    if sl == "today":
        return ref
    if sl == "tomorrow":
        return ref + timedelta(days=1)
    if sl in ("eow", "end of week", "end of the week"):
        days_to_sun = (6 - ref.weekday()) % 7
        return ref + timedelta(days=days_to_sun)
    if sl in ("eom", "end of month", "end of the month"):
        return date(ref.year, ref.month, calendar.monthrange(ref.year, ref.month)[1])
    if sl in ("eoy", "end of year", "end of the year"):
        return date(ref.year, 12, 31)

    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", sl)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None

    m = re.match(r"^\+?(\d+)\s*(d|day|days|w|wk|wks|week|weeks|m|mo|mos|month|months)$", sl)
    if m:
        n = int(m.group(1))
        if n <= 0 or n > 3650:
            return None
        unit = m.group(2)
        if unit in ("d", "day", "days"):
            return ref + timedelta(days=n)
        if unit in ("w", "wk", "wks", "week", "weeks"):
            return ref + timedelta(weeks=n)
        return _add_months(ref, n)

    m = re.match(r"^(?:a|an|one)\s+(day|week|month)$", sl)
    if m:
        unit = m.group(1)
        if unit == "day":
            return ref + timedelta(days=1)
        if unit == "week":
            return ref + timedelta(weeks=1)
        return _add_months(ref, 1)

    m = re.match(r"^(?:(this|next)\s+)?([a-z]+)$", sl)
    if m and m.group(2) in _WEEKDAY_NAMES:
        qual = m.group(1)
        target_wd = _WEEKDAY_NAMES[m.group(2)]
        days_ahead = (target_wd - ref.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        elif qual == "next" and days_ahead <= 6 and ref.weekday() < target_wd:
            days_ahead += 7
        return ref + timedelta(days=days_ahead)

    m = re.match(r"^([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:(?:,?\s+|\s+of\s+)(\d{4}))?$", sl)
    if m and m.group(1) in _MONTH_NAMES:
        month = _MONTH_NAMES[m.group(1)]
        day = int(m.group(2))
        if m.group(3):
            try:
                return date(int(m.group(3)), month, day)
            except ValueError:
                return None
        for yr in (ref.year, ref.year + 1, ref.year + 2):
            try:
                cand = date(yr, month, day)
            except ValueError:
                continue
            if cand >= ref:
                return cand
        return None

    m = re.match(r"^(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([a-z]+)\.?(?:,?\s+(\d{4}))?$", sl)
    if m and m.group(2) in _MONTH_NAMES:
        month = _MONTH_NAMES[m.group(2)]
        day = int(m.group(1))
        if m.group(3):
            try:
                return date(int(m.group(3)), month, day)
            except ValueError:
                return None
        for yr in (ref.year, ref.year + 1, ref.year + 2):
            try:
                cand = date(yr, month, day)
            except ValueError:
                continue
            if cand >= ref:
                return cand
        return None

    return None


def extract_until_date(text: str, today: date | None = None) -> tuple[str | None, str]:
    """Detect a future/current end date in natural language (e.g. 'until Jan 15', 'for 3 days')."""
    if not text or not isinstance(text, str):
        return None, ""
    ref = today or date.today()
    cleaned = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)

    for rx in (_UNTIL_TRIGGER_RE, _DATE_RANGE_RE):
        for m in rx.finditer(cleaned):
            parsed = parse_date_spec(m.group(2), today=ref)
            if parsed is not None and parsed >= ref:
                return parsed.isoformat(), m.group(1).strip()

    for m in _SAME_MONTH_RANGE_RE.finditer(cleaned):
        month_str, end_day, year_str = m.group(2), m.group(3), m.group(4)
        spec = f"{month_str} {end_day} {year_str}".strip() if year_str else f"{month_str} {end_day}"
        parsed = parse_date_spec(spec, today=ref)
        if parsed is not None and parsed >= ref:
            return parsed.isoformat(), m.group(1).strip()

    for m in _DURATION_FOR_RE.finditer(cleaned):
        parsed = parse_date_spec(m.group(2), today=ref)
        if parsed is not None and parsed >= ref:
            return parsed.isoformat(), m.group(1).strip()

    return None, ""


def is_note_delete_due(meta: dict, today: date | None = None) -> tuple[bool, str]:
    """Return (True, delete_after_iso) when frontmatter delete_after has strictly passed."""
    raw = str(meta.get("delete_after") or "").strip()
    if not raw:
        return False, ""
    try:
        due = date.fromisoformat(raw)
    except ValueError:
        return False, ""
    ref = today or date.today()
    return (ref > due), due.isoformat()


def remove_wikilink_from_markdown(markdown: str, target_stem: str) -> str:
    """Remove bullet entries referencing [[target_stem]] from the ## Related section."""
    if not markdown or not target_stem:
        return markdown
    rel_m = re.search(r"^##\s+Related\s*$", markdown, re.MULTILINE)
    if not rel_m:
        return markdown

    sec_start = rel_m.start()
    body_start = rel_m.end()
    next_sec = re.search(r"^##\s+", markdown[body_start:], re.MULTILINE)
    sec_end = body_start + next_sec.start() if next_sec else len(markdown)

    needle = target_stem.strip().lower()
    sec_lines = markdown[body_start:sec_end].splitlines()
    kept_lines: list[str] = []
    removed_any = False

    for line in sec_lines:
        if re.match(r"^\s*[-*]\s+", line):
            targets = [os.path.basename(lk).lower() for lk in extract_wikilinks(line)]
            if needle in targets:
                removed_any = True
                continue
        kept_lines.append(line)

    if not removed_any:
        return markdown

    before = markdown[:sec_start].rstrip()
    after = markdown[sec_end:].lstrip("\n")
    remaining_non_empty = [ln for ln in kept_lines if ln.strip()]

    if remaining_non_empty:
        new_sec = "## Related\n" + "\n".join(remaining_non_empty)
        if after:
            return f"{before}\n\n{new_sec}\n\n{after}".lstrip("\n")
        return f"{before}\n\n{new_sec}\n".lstrip("\n")

    if after:
        return f"{before}\n\n{after}".lstrip("\n")
    return f"{before}\n".lstrip("\n") if before else ""


def _refresh_sqlite_note(conn: sqlite3.Connection, abs_path: str, new_text: str) -> None:
    st = os.stat(abs_path)
    ocr_ver = 1 if shutil.which("tesseract") is not None else 0
    conn.execute(
        """
        INSERT INTO files (path, mtime_ns, size, ocr_ver, text, needs_ocr)
        VALUES (?, ?, ?, ?, ?, 0)
        ON CONFLICT(path) DO UPDATE SET
            mtime_ns=excluded.mtime_ns,
            size=excluded.size,
            ocr_ver=excluded.ocr_ver,
            text=excluded.text,
            needs_ocr=0
        """,
        (abs_path, st.st_mtime_ns, st.st_size, ocr_ver, new_text),
    )
    conn.execute(
        "UPDATE file_tags SET mtime_ns = ?, size = ? WHERE path = ?",
        (st.st_mtime_ns, st.st_size, abs_path),
    )


def normalize_excluded_dirs(
    exclude_dirs: list[str] | tuple[str, ...] | set[str] | None,
) -> tuple[str, ...]:
    """Normalize directory paths (both abspath and realpath) for exclusion checks."""
    if not exclude_dirs:
        return ()
    out: list[str] = []
    seen: set[str] = set()
    for raw in exclude_dirs:
        s = str(raw or "").strip()
        if not s:
            continue
        expanded = os.path.expanduser(s)
        for cand in (os.path.abspath(expanded), os.path.realpath(expanded)):
            if cand and cand not in seen:
                seen.add(cand)
                out.append(cand)
    return tuple(out)


def is_path_excluded(
    path: str,
    excluded_dirs: tuple[str, ...] | list[str] | set[str],
) -> bool:
    """Return True if path equals or lives inside any directory in excluded_dirs."""
    if not excluded_dirs:
        return False
    p_abs = os.path.abspath(path)
    p_real = os.path.realpath(path)
    for ex in excluded_dirs:
        if not ex:
            continue
        for cand in (p_abs, p_real):
            try:
                if os.path.commonpath([cand, ex]) == ex:
                    return True
            except ValueError:
                continue
    return False


def delete_note_file(
    abs_path: str,
    vault_dir: str,
    conn: sqlite3.Connection | None = None,
    clean_backlinks: bool = True,
    dry_run: bool = False,
    exclude_backlink_dirs: list[str] | tuple[str, ...] | set[str] | None = None,
) -> dict:
    """Delete a Markdown note inside vault_dir, removing SQLite index rows and ## Related backlinks."""
    vault_real = os.path.realpath(vault_dir)
    abs_real = os.path.realpath(abs_path)
    if os.path.commonpath([vault_real, abs_real]) != vault_real or abs_real == vault_real:
        raise ValueError(f"Refusing to delete path outside vault: {abs_path}")
    if not abs_path.lower().endswith(".md"):
        raise ValueError(f"Refusing to delete non-Markdown file: {abs_path}")

    rel_path = os.path.relpath(abs_path, vault_dir)
    stem = os.path.splitext(os.path.basename(abs_path))[0]
    cleaned_backlinks: list[str] = []
    if exclude_backlink_dirs is None:
        excluded_bl = normalize_excluded_dirs([resolve_learn_dir(vault_dir)])
    else:
        excluded_bl = normalize_excluded_dirs(exclude_backlink_dirs)

    own_conn = False
    db_conn = conn
    if db_conn is None and not dry_run and os.path.isfile(CACHE_DB):
        try:
            db_conn = open_index_db(readonly=False)
            own_conn = True
        except sqlite3.Error:
            db_conn = None

    try:
        if clean_backlinks and os.path.isdir(vault_dir):
            stem_l = stem.lower()
            for root, dirs, files in os.walk(vault_dir):
                if excluded_bl and is_path_excluded(root, excluded_bl):
                    dirs[:] = []
                    continue
                dirs[:] = sorted(
                    d
                    for d in dirs
                    if not d.startswith(".")
                    and not (excluded_bl and is_path_excluded(os.path.join(root, d), excluded_bl))
                )
                for fname in sorted(files):
                    if fname.startswith(".") or not fname.lower().endswith(".md"):
                        continue
                    other_abs = os.path.join(root, fname)
                    if os.path.realpath(other_abs) == abs_real:
                        continue
                    try:
                        with open(other_abs, "r", encoding="utf-8", errors="replace") as f:
                            raw = f.read()
                    except OSError:
                        continue
                    if stem_l not in [os.path.basename(lk).lower() for lk in extract_wikilinks(raw)]:
                        continue
                    updated = remove_wikilink_from_markdown(raw, stem)
                    if updated != raw:
                        other_rel = os.path.relpath(other_abs, vault_dir)
                        cleaned_backlinks.append(other_rel)
                        if not dry_run:
                            with open(other_abs, "w", encoding="utf-8") as f:
                                f.write(updated)
                            if db_conn is not None:
                                try:
                                    _refresh_sqlite_note(db_conn, other_abs, updated)
                                except sqlite3.Error:
                                    pass

        if not dry_run:
            if os.path.exists(abs_path):
                os.remove(abs_path)
            if db_conn is not None:
                try:
                    for p in {abs_path, abs_real}:
                        db_conn.execute("DELETE FROM files WHERE path = ?", (p,))
                        db_conn.execute("DELETE FROM file_tags WHERE path = ?", (p,))
                except sqlite3.Error:
                    pass
                if own_conn:
                    try:
                        db_conn.commit()
                    except sqlite3.Error:
                        pass
    finally:
        if own_conn and db_conn is not None:
            db_conn.close()

    return {
        "rel_path": rel_path,
        "abs_path": abs_path,
        "stem": stem,
        "cleaned_backlinks": cleaned_backlinks,
        "deleted": not dry_run,
    }


def prune_expired_notes(
    vault_dir: str | None = None,
    today: date | None = None,
    dry_run: bool = False,
    clean_backlinks: bool = True,
    conn: sqlite3.Connection | None = None,
    exclude_dirs: list[str] | tuple[str, ...] | set[str] | None = None,
) -> list[dict]:
    """Delete notes whose frontmatter delete_after date has strictly passed (today > delete_after)."""
    resolved_vault = get_notes_dir(vault_dir)
    if not os.path.isdir(resolved_vault):
        return []

    if exclude_dirs is None:
        excluded = normalize_excluded_dirs([resolve_learn_dir(resolved_vault)])
    else:
        excluded = normalize_excluded_dirs(exclude_dirs)

    ref = today or date.today()
    due_notes: list[dict] = []
    for root, dirs, files in os.walk(resolved_vault):
        if excluded and is_path_excluded(root, excluded):
            dirs[:] = []
            continue
        dirs[:] = sorted(
            d
            for d in dirs
            if not d.startswith(".")
            and not (excluded and is_path_excluded(os.path.join(root, d), excluded))
        )
        for fname in sorted(files):
            if fname.startswith(".") or not fname.lower().endswith(".md"):
                continue
            abs_p = os.path.join(root, fname)
            try:
                with open(abs_p, "r", encoding="utf-8", errors="replace") as f:
                    raw = f.read()
            except OSError:
                continue
            meta, _ = parse_frontmatter(raw)
            due, due_iso = is_note_delete_due(meta, today=ref)
            if due:
                stem = os.path.splitext(fname)[0]
                due_notes.append(
                    {
                        "abs_path": abs_p,
                        "rel_path": os.path.relpath(abs_p, resolved_vault),
                        "title": str(meta.get("title") or stem),
                        "delete_after": due_iso,
                    }
                )

    if not due_notes:
        return []

    due_notes.sort(key=lambda item: item["rel_path"])
    own_conn = False
    db_conn = conn
    if db_conn is None and not dry_run and os.path.isfile(CACHE_DB):
        try:
            db_conn = open_index_db(readonly=False)
            own_conn = True
        except sqlite3.Error:
            db_conn = None

    results: list[dict] = []
    try:
        for item in due_notes:
            res = delete_note_file(
                item["abs_path"],
                resolved_vault,
                conn=db_conn,
                clean_backlinks=clean_backlinks,
                dry_run=dry_run,
                exclude_backlink_dirs=excluded,
            )
            res["title"] = item["title"]
            res["delete_after"] = item["delete_after"]
            results.append(res)
        if own_conn and db_conn is not None:
            try:
                db_conn.commit()
            except sqlite3.Error:
                pass
    finally:
        if own_conn and db_conn is not None:
            db_conn.close()

    return results


def load_obsidian_notes(
    query: str,
    vault_dir: str | None = None,
    max_notes: int = 3,
    max_chars: int = 1400,
    include_linked: bool = True,
    auto_prune: bool = True,
    today: date | None = None,
) -> tuple[str, list[str]]:
    resolved_vault = get_notes_dir(vault_dir)
    if not os.path.isdir(resolved_vault):
        return "", []

    token_groups = _token_variants(query)
    if not token_groups:
        return "", []

    ref = today or date.today()
    notes: list[dict] = []
    stem_map: dict[str, dict] = {}
    has_expired_auto_delete = False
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
            due_delete, delete_after_iso = is_note_delete_due(meta, today=ref)
            if due_delete:
                has_expired_auto_delete = True
                continue

            stem = os.path.splitext(fname)[0]
            title = str(meta.get("title") or stem)
            tags = extract_frontmatter_tags(raw)
            uses_resources = extract_frontmatter_list(meta, "uses_resources")
            grows_resources = extract_frontmatter_list(meta, "grows_resources")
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
            t1_words = _word_set(
                f"{stem} {title} {' '.join(tags)} {' '.join(uses_resources)} {' '.join(grows_resources)}"
            )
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
                "uses_resources": uses_resources,
                "grows_resources": grows_resources,
                "summary": summary,
                "updated": updated,
                "as_of": as_of,
                "expires": expires,
                "delete_after": delete_after_iso,
                "expiry_reason": expiry_reason,
                "body": body.strip(),
                "raw": raw,
                "mtime": st.st_mtime,
                "score": score,
            }
            notes.append(entry)
            stem_map[stem.lower()] = entry

    if auto_prune and has_expired_auto_delete:
        try:
            prune_expired_notes(resolved_vault, today=ref, dry_run=False, clean_backlinks=True)
        except (OSError, sqlite3.Error):
            pass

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
        if note.get("delete_after"):
            meta_bits.append(f"delete_after: {note['delete_after']}")
        if note.get("uses_resources"):
            meta_bits.append(f"uses: {', '.join(note['uses_resources'])}")
        if note.get("grows_resources"):
            meta_bits.append(f"grows: {', '.join(note['grows_resources'])}")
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
                due_delete, _ = is_note_delete_due(meta)
                if due_delete:
                    continue
                candidates.append((1 if is_profile_stem else 0, st.st_mtime, fname, meta, raw))

        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        for _, _, fname, meta, raw in candidates[:2]:
            if remaining <= 60:
                break
            meta_bits = []
            for key in ("as_of", "updated", "expires", "delete_after"):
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


DEFAULT_DIARY_AFTER = "20:00"
LEARN_PASS_THRESHOLD = 0.80
SUPPORTED_LEARN_VIEWERS = ("auto", "glow", "tdf", "less", "cat")
_QUIZ_HEADING_RE = re.compile(
    r"^##\s+(?:Quiz|Test|Questions|Exercises|Tasks|Challenges|Practice)\b.*$",
    re.MULTILINE | re.IGNORECASE,
)


def get_ainote_state_path() -> str:
    return os.path.expanduser(os.environ.get("AINOTE_STATE_FILE") or "~/.cache/aisearch/ainote_state.json")


def load_ainote_state() -> dict:
    path = get_ainote_state_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_ainote_state(state: dict) -> None:
    path = get_ainote_state_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, sort_keys=True)
            f.write("\n")
    except OSError:
        pass


def parse_hhmm(raw: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", str(raw or ""))
    if not m:
        return None
    hour, minute = int(m.group(1)), int(m.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return hour, minute


def get_diary_reminder_config(state: dict | None = None) -> tuple[bool, str, tuple[int, int]]:
    st = load_ainote_state() if state is None else state
    enabled = bool(st.get("diary_enabled", True))
    raw_after = str(st.get("diary_after") or DEFAULT_DIARY_AFTER).strip()
    parsed = parse_hhmm(raw_after)
    if parsed is None:
        parsed = (20, 0)
        raw_after = DEFAULT_DIARY_AFTER
    else:
        raw_after = f"{parsed[0]:02d}:{parsed[1]:02d}"
    return enabled, raw_after, parsed


def resolve_learn_dir(vault_dir: str | None = None, explicit_learn_dir: str | None = None) -> str:
    if explicit_learn_dir:
        return os.path.expanduser(explicit_learn_dir)
    return os.path.join(get_notes_dir(vault_dir), "learn")


def _natural_sort_key(path_str: str) -> list:
    parts: list = []
    for seg in path_str.replace("\\", "/").split("/"):
        seg_key = [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", seg)]
        parts.append(seg_key)
    return parts


def _split_assessment_sections(body: str) -> tuple[str, list[str]]:
    """Separate study prose from all ## Quiz / Exercises / Tasks / Challenges sections (ignoring fences)."""
    lines = body.splitlines(keepends=True)
    study_parts: list[str] = []
    assess_sections: list[str] = []
    cur_assess: list[str] | None = None
    in_fence = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            if cur_assess is not None:
                cur_assess.append(line)
            else:
                study_parts.append(line)
            continue

        if not in_fence and re.match(r"^##\s+", line):
            if _QUIZ_HEADING_RE.match(stripped):
                if cur_assess is not None:
                    assess_sections.append("".join(cur_assess))
                cur_assess = []
                continue
            if cur_assess is not None:
                assess_sections.append("".join(cur_assess))
                cur_assess = None

        if cur_assess is not None:
            cur_assess.append(line)
        else:
            study_parts.append(line)

    if cur_assess is not None:
        assess_sections.append("".join(cur_assess))

    return "".join(study_parts), assess_sections


def strip_quiz_section(raw_md: str) -> str:
    """Return study-ready Markdown with frontmatter and all ## Quiz/Exercises/Challenges sections removed."""
    meta, body = parse_frontmatter(raw_md)
    study_body, _ = _split_assessment_sections(body)
    study_body = re.sub(r"\n{3,}", "\n\n", study_body).strip()
    title = str(meta.get("title") or "").strip()
    if title and not re.search(r"^#\s+", study_body, re.MULTILINE):
        study_body = f"# {title}\n\n{study_body}" if study_body else f"# {title}"
    return study_body.rstrip() + "\n" if study_body else ""


def _infer_entry_function(starter_code: str) -> str:
    m = re.search(
        r"\bexport\s+(?:async\s+)?(?:function\s+([A-Za-z_$][A-Za-z0-9_$]*)|(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=)",
        starter_code or "",
    )
    if m:
        return m.group(1) or m.group(2) or ""
    return ""


def parse_lesson_quiz(raw_md: str) -> list[dict]:
    """Parse ## Quiz / Exercises / Challenges sections into mcq, short, freetext, and bun code tasks."""
    _, body = parse_frontmatter(raw_md)
    _, assess_sections = _split_assessment_sections(body)
    if not assess_sections:
        return []

    questions: list[dict] = []
    current: dict | None = None

    def flush() -> None:
        nonlocal current
        if current is None:
            return
        desc = "\n".join(current["desc_lines"]).strip()
        current["description"] = desc
        explicit = (current.get("explicit_type") or "").lower()
        has_code_tests = bool(current.get("open_tests") or current.get("hidden_tests"))
        if has_code_tests or explicit == "code":
            current["type"] = "code"
            if not current.get("entry") and current.get("starter"):
                current["entry"] = _infer_entry_function(current["starter"])
            questions.append(current)
        elif explicit in ("freetext", "free-text", "open", "essay") or (
            current.get("rubric") and not current["options"]
        ):
            current["type"] = "freetext"
            questions.append(current)
        elif current["options"] and current["correct_indices"]:
            current["type"] = "mcq"
            questions.append(current)
        elif current["answer"] or current["reference"]:
            if not current["answer"]:
                current["answer"] = current["reference"]
            current["type"] = "short"
            questions.append(current)
        current = None

    for quiz_text in assess_sections:
        in_fence = False
        fence_lang = ""
        fence_role = ""
        fence_lines: list[str] = []

        for raw_line in quiz_text.splitlines():
            line = raw_line.rstrip()
            stripped = line.strip()

            if in_fence:
                if stripped == "```":
                    block = "\n".join(fence_lines).rstrip() + ("\n" if fence_lines else "")
                    if current is not None:
                        role_l = fence_role.lower()
                        lang_l = fence_lang.lower()
                        if role_l in ("starter", "template", "solution"):
                            current["starter"] = block
                            if lang_l in ("ts", "typescript", "js", "javascript"):
                                current["lang"] = "js" if lang_l in ("js", "javascript") else "ts"
                        elif role_l in ("open-tests", "open-test", "open", "tests", "test"):
                            current["open_tests"] = block
                            current["open_tests_format"] = "json" if lang_l == "json" else "bun"
                            if lang_l in ("ts", "typescript", "js", "javascript"):
                                current["lang"] = "js" if lang_l in ("js", "javascript") else "ts"
                        elif role_l in ("hidden-tests", "hidden-test", "hidden"):
                            current["hidden_tests"] = block
                            current["hidden_tests_format"] = "json" if lang_l == "json" else "bun"
                            if lang_l in ("ts", "typescript", "js", "javascript"):
                                current["lang"] = "js" if lang_l in ("js", "javascript") else "ts"
                    in_fence = False
                    fence_lang = ""
                    fence_role = ""
                    fence_lines = []
                else:
                    fence_lines.append(raw_line)
                continue

            if stripped.startswith("```"):
                info = stripped[3:].strip()
                parts = info.split()
                fence_lang = parts[0] if parts else ""
                fence_role = parts[1] if len(parts) > 1 else ""
                fence_lines = []
                in_fence = True
                continue

            if not stripped:
                continue

            q_num = re.match(r"^\s*\d+[.)]\s+(.+)$", line)
            q_head = re.match(r"^#{3,4}\s+(?:Q\d+[:.)]?\s*|\d+[.)]\s*)?(.+)$", stripped, re.IGNORECASE)
            if q_num or q_head:
                flush()
                prompt_txt = (q_num.group(1) if q_num else q_head.group(1)).strip()
                inferred_type = ""
                if re.match(r"^(?:code|coding)\s*:", prompt_txt, re.IGNORECASE):
                    inferred_type = "code"
                elif re.match(r"^(?:free[-\s]?text|open|essay)\s*:", prompt_txt, re.IGNORECASE):
                    inferred_type = "freetext"
                current = {
                    "prompt": prompt_txt,
                    "desc_lines": [],
                    "description": "",
                    "explicit_type": inferred_type,
                    "options": [],
                    "correct_indices": [],
                    "answer": "",
                    "reference": "",
                    "rubric": "",
                    "explanation": "",
                    "lang": "ts",
                    "entry": "",
                    "starter": "",
                    "open_tests": "",
                    "open_tests_format": "bun",
                    "hidden_tests": "",
                    "hidden_tests_format": "bun",
                }
                continue

            if current is None:
                continue

            opt_m = re.match(r"^\s*[-*]\s+\[([ xX])\]\s+(.+)$", line)
            if opt_m:
                is_correct = opt_m.group(1).lower() == "x"
                opt_text = opt_m.group(2).strip()
                idx = len(current["options"])
                current["options"].append(opt_text)
                if is_correct:
                    current["correct_indices"].append(idx)
                continue

            type_m = re.match(r"^\s*>?\s*(?:\*\*)?Type(?:\*\*)?\s*:\s*(.+)$", stripped, re.IGNORECASE)
            if type_m:
                current["explicit_type"] = type_m.group(1).strip().lower()
                continue

            fn_m = re.match(r"^\s*>?\s*(?:\*\*)?(?:Function|Entry)(?:\*\*)?\s*:\s*`?([A-Za-z_$][A-Za-z0-9_$]*)`?$", stripped, re.IGNORECASE)
            if fn_m:
                current["entry"] = fn_m.group(1).strip()
                continue

            rubric_m = re.match(r"^\s*>?\s*(?:\*\*)?Rubric(?:\*\*)?\s*:\s*(.+)$", stripped, re.IGNORECASE)
            if rubric_m:
                current["rubric"] = rubric_m.group(1).strip()
                continue

            ref_m = re.match(r"^\s*>?\s*(?:\*\*)?Reference(?:\*\*)?\s*:\s*(.+)$", stripped, re.IGNORECASE)
            if ref_m:
                current["reference"] = ref_m.group(1).strip()
                continue

            ans_m = re.match(r"^\s*>?\s*(?:\*\*)?Answer(?:\*\*)?\s*:\s*(.+)$", stripped, re.IGNORECASE)
            if ans_m:
                current["answer"] = ans_m.group(1).strip()
                continue

            exp_m = re.match(r"^\s*>?\s*(?:\*\*)?Explanation(?:\*\*)?\s*:\s*(.+)$", stripped, re.IGNORECASE)
            if exp_m:
                current["explanation"] = exp_m.group(1).strip()
                continue

            current["desc_lines"].append(stripped)

        flush()

    return questions


def render_quiz_markdown(questions: list[dict]) -> str:
    lines = ["## Quiz", ""]
    for idx, q in enumerate(questions, start=1):
        lines.append(f"{idx}. {q['prompt']}")
        if q.get("type") == "mcq" or q.get("options"):
            correct_set = set(q.get("correct_indices") or [])
            for o_idx, opt in enumerate(q.get("options") or []):
                mark = "x" if o_idx in correct_set else " "
                lines.append(f"   - [{mark}] {opt}")
        elif q.get("answer"):
            lines.append(f"   > Answer: {q['answer']}")
        if q.get("explanation"):
            lines.append(f"   > Explanation: {q['explanation']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def scan_learn_lessons(learn_dir: str, vault_dir: str | None = None) -> list[dict]:
    if not os.path.isdir(learn_dir):
        return []
    lessons: list[dict] = []
    for root, dirs, files in os.walk(learn_dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for fname in sorted(files):
            if fname.startswith("."):
                continue
            ext = os.path.splitext(fname)[1].lower()
            if ext not in (".md", ".pdf"):
                continue
            abs_p = os.path.join(root, fname)
            rel_p = os.path.relpath(abs_p, learn_dir).replace("\\", "/")
            topic = rel_p.split("/", 1)[0] if "/" in rel_p else ""
            vault_rel = (
                os.path.relpath(abs_p, vault_dir).replace("\\", "/")
                if vault_dir and os.path.commonpath([os.path.realpath(vault_dir), os.path.realpath(abs_p)]) == os.path.realpath(vault_dir)
                else rel_p
            )
            stem = os.path.splitext(fname)[0]
            title = stem
            raw = ""
            has_quiz = False
            if ext == ".md":
                try:
                    with open(abs_p, "r", encoding="utf-8", errors="replace") as f:
                        raw = f.read()
                except OSError:
                    continue
                meta, body = parse_frontmatter(raw)
                if meta.get("title"):
                    title = str(meta["title"]).strip()
                else:
                    h1 = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
                    if h1:
                        title = h1.group(1).strip()
                has_quiz = len(parse_lesson_quiz(raw)) > 0

            lessons.append(
                {
                    "id": 0,
                    "topic": topic,
                    "rel_path": rel_p,
                    "vault_rel_path": vault_rel,
                    "abs_path": abs_p,
                    "stem": stem,
                    "ext": ext,
                    "title": title,
                    "has_quiz": has_quiz,
                    "raw": raw,
                }
            )

    lessons.sort(key=lambda item: _natural_sort_key(item["rel_path"]))
    for idx, ls in enumerate(lessons, start=1):
        ls["id"] = idx
    return lessons


def _learn_state_key(learn_dir: str) -> str:
    return os.path.realpath(learn_dir)


def get_learn_progress(state: dict, learn_dir: str) -> dict[str, dict]:
    learn_root = state.get("learn")
    if not isinstance(learn_root, dict):
        return {}
    bucket = learn_root.get(_learn_state_key(learn_dir))
    if not isinstance(bucket, dict):
        return {}
    comp = bucket.get("completed")
    return dict(comp) if isinstance(comp, dict) else {}


def save_learn_completion(
    learn_dir: str,
    rel_path: str,
    correct: int,
    total: int,
    today: date,
) -> None:
    state = load_ainote_state()
    learn_root = state.setdefault("learn", {})
    if not isinstance(learn_root, dict):
        learn_root = {}
        state["learn"] = learn_root
    key = _learn_state_key(learn_dir)
    bucket = learn_root.setdefault(key, {})
    completed = bucket.setdefault("completed", {})
    pct = round((correct / total) * 100) if total > 0 else 100
    completed[rel_path] = {
        "passed_on": today.isoformat(),
        "score": f"{correct}/{total}",
        "pct": pct,
    }
    save_ainote_state(state)


def reset_learn_progress(learn_dir: str, rel_path: str | None = None) -> int:
    state = load_ainote_state()
    learn_root = state.get("learn")
    if not isinstance(learn_root, dict):
        return 0
    key = _learn_state_key(learn_dir)
    bucket = learn_root.get(key)
    if not isinstance(bucket, dict) or not isinstance(bucket.get("completed"), dict):
        return 0
    completed = bucket["completed"]
    if rel_path is None:
        count = len(completed)
        completed.clear()
    else:
        count = 1 if completed.pop(rel_path, None) is not None else 0
    save_ainote_state(state)
    return count


def group_lessons_by_topic(lessons: list[dict]) -> list[tuple[str, list[dict]]]:
    order: list[str] = []
    buckets: dict[str, list[dict]] = {}
    for ls in lessons:
        t = ls.get("topic") or ""
        if t not in buckets:
            buckets[t] = []
            order.append(t)
        buckets[t].append(ls)
    return [(t, buckets[t]) for t in order]


def get_next_unlocked_lesson(lessons: list[dict], completed: dict[str, dict]) -> tuple[int | None, dict | None]:
    for idx, ls in enumerate(lessons):
        if ls["rel_path"] not in completed:
            return idx, ls
    return None, None


def is_lesson_unlocked(lesson: dict, lessons: list[dict], completed: dict[str, dict]) -> tuple[bool, dict | None]:
    if lesson["rel_path"] in completed:
        return True, None
    topic = lesson.get("topic") or ""
    same_topic = [ls for ls in lessons if (ls.get("topic") or "") == topic]
    _, first_pending = get_next_unlocked_lesson(same_topic, completed)
    if first_pending is None or first_pending["rel_path"] == lesson["rel_path"]:
        return True, None
    return False, first_pending


def resolve_learn_target(target: str, lessons: list[dict]) -> tuple[str, dict | list[dict] | None]:
    raw = target.strip()
    if not raw:
        return "none", None
    if raw.isdigit():
        num = int(raw)
        if 1 <= num <= len(lessons):
            return "lesson", lessons[num - 1]
        return "none", None

    needle = raw.lstrip("/\\").replace("\\", "/").lower()
    if needle.startswith("learn/"):
        needle = needle[6:]

    # Match topic folder name first (e.g. "rust")
    topic_hits = [ls for ls in lessons if (ls.get("topic") or "").lower() == needle]
    if topic_hits:
        return "topic", topic_hits

    needle_md = needle if needle.endswith((".md", ".pdf")) else f"{needle}.md"
    for ls in lessons:
        if ls["rel_path"].lower() in (needle, needle_md):
            return "lesson", ls
    stem_needle = os.path.splitext(os.path.basename(needle))[0]
    for ls in lessons:
        if ls["stem"].lower() == stem_needle or ls["title"].lower() == needle:
            return "lesson", ls
    return "none", None


def convert_md_to_pdf(md_path: str, pdf_path: str) -> bool:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        return False
    groff = shutil.which("groff")
    if groff:
        p1 = subprocess.run([pandoc, md_path, "-t", "ms"], capture_output=True, check=False)
        if p1.returncode == 0 and p1.stdout:
            p2 = subprocess.run([groff, "-ms", "-Tpdf"], input=p1.stdout, capture_output=True, check=False)
            if p2.returncode == 0 and p2.stdout.startswith(b"%PDF"):
                with open(pdf_path, "wb") as f:
                    f.write(p2.stdout)
                return True
    p = subprocess.run([pandoc, md_path, "-o", pdf_path], capture_output=True, check=False)
    return p.returncode == 0 and os.path.isfile(pdf_path) and os.path.getsize(pdf_path) > 0


def _pick_pdf_viewer() -> tuple[str, str]:
    for cand in ("tdf", "zathura", "mupdf", "evince", "okular", "open"):
        found = shutil.which(cand)
        if found:
            return cand, found
    return "", ""


def open_lesson_in_viewer(lesson: dict, viewer: str = "auto") -> str:
    """Display lesson (without quiz answers) in glow/tdf/PDF viewer/less/cat and return backend used."""
    vw = (viewer or "auto").strip().lower()

    if lesson["ext"] == ".pdf":
        if vw in ("auto", "tdf"):
            v_name, v_bin = _pick_pdf_viewer()
            if v_bin:
                subprocess.run([v_bin, lesson["abs_path"]], check=False)
                return v_name
        pdftotext = shutil.which("pdftotext")
        if pdftotext:
            res = subprocess.run([pdftotext, lesson["abs_path"], "-"], capture_output=True, text=True, check=False)
            if res.returncode == 0 and res.stdout.strip():
                less_bin = shutil.which("less")
                if vw != "cat" and less_bin and sys.stdout.isatty():
                    subprocess.run([less_bin, "-R"], input=res.stdout, text=True, check=False)
                    return "less"
                print(res.stdout)
                return "cat"
        print(f"Lesson PDF: {lesson['abs_path']} (install 'tdf' to view PDFs in terminal)")
        return "path"

    study_md = strip_quiz_section(lesson["raw"])
    if vw == "cat":
        print(study_md, end="")
        return "cat"

    with tempfile.TemporaryDirectory(prefix="ainote_learn_") as tmp_dir:
        tmp_md = os.path.join(tmp_dir, f"{lesson['stem']}.md")
        with open(tmp_md, "w", encoding="utf-8") as f:
            f.write(study_md)

        if vw == "tdf":
            v_name, v_bin = _pick_pdf_viewer()
            tmp_pdf = os.path.join(tmp_dir, f"{lesson['stem']}.pdf")
            if v_bin and convert_md_to_pdf(tmp_md, tmp_pdf):
                subprocess.run([v_bin, tmp_pdf], check=False)
                return v_name
            print(
                "Warning: could not render Markdown to PDF for tdf (needs tdf + pandoc/groff); falling back.",
                file=sys.stderr,
            )

        glow_bin = shutil.which("glow")
        if vw in ("auto", "glow", "tdf") and glow_bin:
            subprocess.run([glow_bin, "-p", tmp_md], check=False)
            return "glow"

        less_bin = shutil.which("less")
        if less_bin and sys.stdout.isatty():
            subprocess.run([less_bin, "-R", tmp_md], check=False)
            return "less"

        print(study_md, end="")
        return "cat"


def _extract_first_json_object(raw: str) -> dict | None:
    cleaned = raw.strip()
    fence = re.match(r"^```(?:json)?\s*\n(.*?)\n```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except ValueError:
        pass
    start = cleaned.find("{")
    if start == -1:
        return None
    depth = 0
    in_str = False
    escape = False
    for idx in range(start, len(cleaned)):
        ch = cleaned[idx]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    parsed = json.loads(cleaned[start : idx + 1])
                    if isinstance(parsed, dict):
                        return parsed
                except ValueError:
                    return None
    return None


def generate_quiz_with_llm(lesson: dict, model_override: str | None = None) -> list[dict]:
    study_text = ""
    if lesson["ext"] == ".md":
        study_text = strip_quiz_section(lesson["raw"]).strip()
    else:
        pdftotext = shutil.which("pdftotext")
        if pdftotext:
            res = subprocess.run([pdftotext, lesson["abs_path"], "-"], capture_output=True, text=True, check=False)
            if res.returncode == 0:
                study_text = res.stdout.strip()

    if len(study_text) < 20:
        return []

    base_url, models = ensure_server()
    text_model, tm_info = pick_best_text_model(models, model_override)
    tm_status = ((tm_info or {}).get("status") or {}).get("value")
    if tm_info is not None and tm_status != "loaded":
        print(f"(loading {text_model}...)", file=sys.stderr, flush=True)

    system_prompt = (
        "You create concise comprehension quizzes strictly grounded in the provided lesson.\n"
        "Return ONLY valid JSON: "
        '{"questions": [{"prompt": "<question>", "options": ["<opt A>", "<opt B>", "<opt C>", "<opt D>"], '
        '"correct_index": 0, "explanation": "<1 short sentence>"}]}.\n'
        "Generate 3 to 5 multiple-choice questions testing key concepts from the lesson."
    )
    user_prompt = f"Lesson ({lesson['title']}):\n{study_text[:6000]}"
    payload = {
        "model": text_model,
        "stream": False,
        "temperature": 0.1,
        "max_tokens": 900,
        "chat_template_kwargs": {"enable_thinking": False},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    req = urllib.request.Request(
        f"{base_url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen_local(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
        print(f"Error: quiz generation request failed: {e}", file=sys.stderr)
        return []

    raw_resp = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
    parsed = _extract_first_json_object(raw_resp) or {}
    raw_qs = parsed.get("questions") or []
    if not isinstance(raw_qs, list):
        return []

    validated: list[dict] = []
    for item in raw_qs[:6]:
        if not isinstance(item, dict):
            continue
        prompt = str(item.get("prompt") or "").strip()
        options = [str(o).strip() for o in (item.get("options") or []) if str(o).strip()]
        try:
            c_idx = int(item.get("correct_index"))
        except (TypeError, ValueError):
            continue
        if not prompt or len(options) < 2 or not (0 <= c_idx < len(options)):
            continue
        validated.append(
            {
                "type": "mcq",
                "prompt": prompt,
                "options": options,
                "correct_indices": [c_idx],
                "answer": "",
                "explanation": str(item.get("explanation") or "").strip(),
            }
        )
    return validated


def grade_mcq_input(raw_answer: str, num_options: int, correct_indices: list[int]) -> bool:
    tokens = [t.strip().lower() for t in re.split(r"[\s,;]+", raw_answer.strip()) if t.strip()]
    if not tokens:
        return False
    chosen: set[int] = set()
    for tok in tokens:
        tok = tok.rstrip(".)")
        if len(tok) == 1 and "a" <= tok <= "z":
            idx = ord(tok) - ord("a")
        elif tok.isdigit():
            idx = int(tok) - 1
        else:
            return False
        if not (0 <= idx < num_options):
            return False
        chosen.add(idx)
    return chosen == set(correct_indices)


def _norm_short_answer(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _build_bun_test_from_json(raw_json: str, entry_name: str, suite_label: str) -> str:
    cases = json.loads(raw_json)
    if not isinstance(cases, list) or not cases:
        raise ValueError("JSON testcase block must be a non-empty JSON array")
    fn_key = json.dumps(entry_name or "default")
    cases_json = json.dumps(cases)
    label_json = json.dumps(suite_label)
    return (
        'import { expect, test } from "bun:test";\n'
        'import * as mod from "./solution";\n'
        f"const modRec = mod as Record<string, any>;\n"
        f"const fn = modRec[{fn_key}] ?? modRec.default ?? Object.values(modRec).find((v) => typeof v === 'function');\n"
        f"const cases = {cases_json};\n"
        "for (let i = 0; i < cases.length; i++) {\n"
        "  const tc = cases[i];\n"
        f"  const name = tc.name || ({label_json} + ' #' + (i + 1));\n"
        "  test(name, () => {\n"
        '    expect(typeof fn).toBe("function");\n'
        "    const args = Object.prototype.hasOwnProperty.call(tc, 'args') ? (Array.isArray(tc.args) ? tc.args : [tc.args]) : [tc.input];\n"
        "    expect(fn(...args)).toEqual(tc.expected);\n"
        "  });\n"
        "}\n"
    )


def _parse_bun_test_counts(output: str, returncode: int) -> tuple[int, int]:
    p_m = re.search(r"\b(\d+)\s+pass\b", output)
    f_m = re.search(r"\b(\d+)\s+fail\b", output)
    passed = int(p_m.group(1)) if p_m else (1 if returncode == 0 else 0)
    failed = int(f_m.group(1)) if f_m else (0 if returncode == 0 else 1)
    return passed, failed


def run_bun_code_tests(solution_code: str, task: dict, timeout: int = 15) -> dict:
    """Execute open and hidden testcases for a coding task using `bun test` in an isolated temp dir."""
    bun_bin = shutil.which("bun")
    if not bun_bin:
        return {
            "passed": False,
            "open": {"ran": False, "passed": False, "pass_count": 0, "fail_count": 0, "output": "", "timed_out": False},
            "hidden": {"ran": False, "passed": False, "pass_count": 0, "fail_count": 0, "timed_out": False},
            "error": "bun was not found on PATH; install Bun to run JS/TS coding tasks.",
        }

    lang = (task.get("lang") or "ts").lower()
    ext = "js" if lang in ("js", "javascript") else "ts"
    entry = task.get("entry") or _infer_entry_function(solution_code) or _infer_entry_function(task.get("starter") or "")

    open_raw = (task.get("open_tests") or "").strip()
    hidden_raw = (task.get("hidden_tests") or "").strip()
    if not open_raw and not hidden_raw:
        return {
            "passed": False,
            "open": {"ran": False, "passed": False, "pass_count": 0, "fail_count": 0, "output": "", "timed_out": False},
            "hidden": {"ran": False, "passed": False, "pass_count": 0, "fail_count": 0, "timed_out": False},
            "error": "Coding task has neither open-tests nor hidden-tests defined.",
        }

    try:
        open_code = (
            _build_bun_test_from_json(open_raw, entry, "open")
            if open_raw and task.get("open_tests_format") == "json"
            else open_raw
        )
        hidden_code = (
            _build_bun_test_from_json(hidden_raw, entry, "hidden")
            if hidden_raw and task.get("hidden_tests_format") == "json"
            else hidden_raw
        )
    except ValueError as e:
        return {
            "passed": False,
            "open": {"ran": False, "passed": False, "pass_count": 0, "fail_count": 0, "output": "", "timed_out": False},
            "hidden": {"ran": False, "passed": False, "pass_count": 0, "fail_count": 0, "timed_out": False},
            "error": f"Invalid JSON testcase definition: {e}",
        }

    def _run_suite(tmp_dir: str, fname: str, code_str: str) -> dict:
        fpath = os.path.join(tmp_dir, fname)
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(code_str)
        env = os.environ.copy()
        env["NO_COLOR"] = "1"
        try:
            proc = subprocess.run(
                [bun_bin, "test", fname],
                cwd=tmp_dir,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                timeout=timeout,
                env=env,
                check=False,
            )
            out = (proc.stdout or "").strip()
            p_cnt, f_cnt = _parse_bun_test_counts(out, proc.returncode)
            ok = proc.returncode == 0 and f_cnt == 0
            return {
                "ran": True,
                "passed": ok,
                "pass_count": p_cnt,
                "fail_count": f_cnt,
                "output": out,
                "timed_out": False,
            }
        except subprocess.TimeoutExpired:
            return {
                "ran": True,
                "passed": False,
                "pass_count": 0,
                "fail_count": 1,
                "output": f"Timed out after {timeout}s (possible infinite loop).",
                "timed_out": True,
            }

    open_res = {"ran": False, "passed": True, "pass_count": 0, "fail_count": 0, "output": "", "timed_out": False}
    hidden_res = {"ran": False, "passed": True, "pass_count": 0, "fail_count": 0, "timed_out": False}

    with tempfile.TemporaryDirectory(prefix="ailearn_bun_") as tmp_dir:
        with open(os.path.join(tmp_dir, f"solution.{ext}"), "w", encoding="utf-8") as f:
            f.write(solution_code)
        if open_code:
            open_res = _run_suite(tmp_dir, f"open.test.{ext}", open_code)
        if hidden_code:
            raw_h = _run_suite(tmp_dir, f"hidden.test.{ext}", hidden_code)
            hidden_res = {
                "ran": raw_h["ran"],
                "passed": raw_h["passed"],
                "pass_count": raw_h["pass_count"],
                "fail_count": raw_h["fail_count"],
                "timed_out": raw_h["timed_out"],
            }

    overall = (not open_res["ran"] or open_res["passed"]) and (not hidden_res["ran"] or hidden_res["passed"])
    return {
        "passed": overall,
        "open": open_res,
        "hidden": hidden_res,
        "error": "",
    }


def grade_freetext_answer(
    question: dict,
    user_answer: str,
    model_override: str | None = None,
    use_llm: bool = True,
) -> dict:
    """Grade a free-text answer against rubric/reference via local LLM (falls back cleanly if unavailable)."""
    if not user_answer.strip():
        return {"used_llm": False, "passed": False, "score": 0, "feedback": "Empty answer."}
    if not use_llm:
        return {"used_llm": False, "passed": None, "score": None, "feedback": ""}

    try:
        base_url, models = ensure_server()
        text_model, tm_info = pick_best_text_model(models, model_override)
        tm_status = ((tm_info or {}).get("status") or {}).get("value")
        if tm_info is not None and tm_status != "loaded":
            print(f"(loading {text_model}...)", file=sys.stderr, flush=True)
    except SystemExit:
        return {"used_llm": False, "passed": None, "score": None, "feedback": ""}

    system_prompt = (
        "You grade a student's free-text answer strictly against the provided question, rubric, and reference.\n"
        'Return ONLY valid JSON: {"passed": true|false, "score": 0-100, "feedback": "<2-3 concise sentences of specific feedback>"}.\n'
        "Set passed=true when score >= 70 and the answer covers the core rubric points accurately."
    )
    parts = [f"Question: {question['prompt']}"]
    if question.get("description"):
        parts.append(f"Details:\n{question['description']}")
    if question.get("rubric"):
        parts.append(f"Rubric:\n{question['rubric']}")
    ref_txt = question.get("reference") or question.get("answer") or ""
    if ref_txt:
        parts.append(f"Reference answer:\n{ref_txt}")
    parts.append(f"Student answer:\n{user_answer.strip()}")

    payload = {
        "model": text_model,
        "stream": False,
        "temperature": 0.1,
        "max_tokens": 350,
        "chat_template_kwargs": {"enable_thinking": False},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "\n\n".join(parts)},
        ],
    }
    req = urllib.request.Request(
        f"{base_url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen_local(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw_resp = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
        parsed = _extract_first_json_object(raw_resp)
        if not isinstance(parsed, dict) or "passed" not in parsed:
            return {"used_llm": False, "passed": None, "score": None, "feedback": ""}
        score_val = int(parsed.get("score")) if isinstance(parsed.get("score"), (int, float)) else (100 if parsed["passed"] else 0)
        return {
            "used_llm": True,
            "passed": bool(parsed["passed"]),
            "score": max(0, min(100, score_val)),
            "feedback": str(parsed.get("feedback") or "").strip(),
        }
    except (urllib.error.URLError, OSError, TimeoutError, ValueError):
        return {"used_llm": False, "passed": None, "score": None, "feedback": ""}


def _read_multiline_terminal_input(end_hint: str = "Enter an empty line or 'END' to finish") -> str:
    print(f"  ({end_hint})", file=sys.stderr)
    lines: list[str] = []
    while True:
        try:
            ln = input()
        except EOFError:
            break
        if ln.strip() == "END":
            break
        if ln == "" and lines:
            break
        lines.append(ln)
    return "\n".join(lines).strip()


def _edit_text_in_editor(initial_text: str, suffix: str = ".txt", persist_path: str | None = None) -> str:
    editor = os.environ.get("EDITOR") or "nvim"
    if persist_path:
        os.makedirs(os.path.dirname(persist_path), exist_ok=True)
        if not os.path.isfile(persist_path):
            with open(persist_path, "w", encoding="utf-8") as f:
                f.write(initial_text)
        subprocess.run([editor, persist_path], check=False)
        try:
            with open(persist_path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return initial_text

    with tempfile.NamedTemporaryFile("w+", suffix=suffix, encoding="utf-8", delete=False) as tf:
        tf.write(initial_text)
        tmp_path = tf.name
    try:
        subprocess.run([editor, tmp_path], check=False)
        with open(tmp_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def _run_interactive_code_task(
    task: dict,
    lesson_key: str,
    task_idx: int,
    use_color: bool,
    bun_runner_fn=None,
) -> bool:
    runner = bun_runner_fn or run_bun_code_tests
    lang = (task.get("lang") or "ts").lower()
    ext = "js" if lang in ("js", "javascript") else "ts"
    starter = task.get("starter") or (
        f"export function {task.get('entry') or 'solve'}() {{\n  // TODO: implement\n}}\n"
    )

    if task.get("description"):
        print(f"  {task['description']}")
    if task.get("open_tests"):
        print("\n  --- Open Test Cases ---")
        for ln in task["open_tests"].strip().splitlines():
            print(f"  {ln}")
    if task.get("hidden_tests"):
        print("  (+ hidden test cases will run automatically on submit)")

    work_root = os.path.expanduser(
        os.environ.get("AILEARN_WORK_DIR") or os.path.join(os.path.dirname(get_ainote_state_path()), "learn_work")
    )
    slug = hashlib.sha256(lesson_key.encode("utf-8")).hexdigest()[:10]
    sol_path = os.path.join(work_root, slug, f"task_{task_idx}", f"solution.{ext}")

    if os.path.isfile(sol_path):
        try:
            with open(sol_path, "r", encoding="utf-8", errors="replace") as f:
                current_code = f.read()
        except OSError:
            current_code = starter
    else:
        current_code = starter

    while True:
        action = (
            input("\n  [e]dit in $EDITOR, [t]ype/paste code, [r]un tests (bun), [s]kip [e]: ")
            .strip()
            .lower()
            or "e"
        )
        if action in ("s", "skip", "q", "quit"):
            return False
        if action == "e":
            current_code = _edit_text_in_editor(current_code, suffix=f".{ext}", persist_path=sol_path)
            action = "r"
        elif action == "t":
            typed = _read_multiline_terminal_input("Paste/type your solution, then enter 'END' on its own line (or Ctrl-D)")
            if typed:
                current_code = typed + "\n"
                os.makedirs(os.path.dirname(sol_path), exist_ok=True)
                with open(sol_path, "w", encoding="utf-8") as f:
                    f.write(current_code)
                action = "r"
            else:
                continue

        if action == "r":
            res = runner(current_code, task)
            if res.get("error"):
                print(f"  Error: {res['error']}")
                continue

            o = res["open"]
            h = res["hidden"]
            if o["ran"]:
                o_lbl = f"Open tests: {o['pass_count']} passed, {o['fail_count']} failed"
                if o["passed"]:
                    print(f"  \033[1;32m{o_lbl}\033[0m" if use_color else f"  {o_lbl}")
                else:
                    print(f"  \033[1;31m{o_lbl}\033[0m" if use_color else f"  {o_lbl}")
                    if o.get("output"):
                        for ln in o["output"].splitlines()[:25]:
                            print(f"    {ln}")
            if h["ran"]:
                if h["passed"]:
                    h_lbl = f"Hidden tests: {h['pass_count']} passed, 0 failed"
                    print(f"  \033[1;32m{h_lbl}\033[0m" if use_color else f"  {h_lbl}")
                else:
                    timeout_note = " (timed out)" if h.get("timed_out") else ""
                    h_lbl = f"Hidden tests: {h['pass_count']} passed, {h['fail_count']} failed{timeout_note} (details hidden)"
                    print(f"  \033[1;31m{h_lbl}\033[0m" if use_color else f"  {h_lbl}")

            if res["passed"]:
                msg = "\033[1;32mAll tests passed!\033[0m" if use_color else "All tests passed!"
                print(f"  {msg}")
                return True


def run_interactive_quiz(
    questions: list[dict],
    lesson_title: str,
    model_override: str | None = None,
    use_llm_grader: bool = True,
    lesson_key: str = "",
    bun_runner_fn=None,
    freetext_grader_fn=None,
) -> tuple[int, int, bool]:
    use_color = sys.stdout.isatty()
    total = len(questions)
    correct = 0
    ft_grader = freetext_grader_fn or (
        lambda q, ans: grade_freetext_answer(q, ans, model_override=model_override, use_llm=use_llm_grader)
    )

    print(f"\n=== Assessment: {lesson_title} ({total} item{'s' if total != 1 else ''}) ===")
    for q_idx, q in enumerate(questions, start=1):
        q_type = q.get("type") or ("mcq" if q.get("options") else "short")
        print(f"\nQ{q_idx}/{total}. {q['prompt']}")

        if q_type == "code":
            if _run_interactive_code_task(
                q,
                lesson_key=lesson_key or lesson_title,
                task_idx=q_idx,
                use_color=use_color,
                bun_runner_fn=bun_runner_fn,
            ):
                correct += 1
        elif q_type == "freetext":
            if q.get("description"):
                print(f"  {q['description']}")
            mode = input("  Answer mode: [t]ype here, [e]dit in $EDITOR [t]: ").strip().lower() or "t"
            if mode == "e":
                user_ans = _edit_text_in_editor("", suffix=".md").strip()
            else:
                user_ans = _read_multiline_terminal_input("Type your answer; empty line or 'END' to submit")

            verdict = ft_grader(q, user_ans)
            if verdict.get("used_llm") and verdict.get("passed") is not None:
                score_s = f" ({verdict['score']}/100)" if verdict.get("score") is not None else ""
                if verdict["passed"]:
                    correct += 1
                    lbl = f"Passed{score_s}!"
                    print(f"  \033[1;32m{lbl}\033[0m" if use_color else f"  {lbl}")
                else:
                    lbl = f"Needs work{score_s}."
                    print(f"  \033[1;31m{lbl}\033[0m" if use_color else f"  {lbl}")
                if verdict.get("feedback"):
                    print(f"  Feedback: {verdict['feedback']}")
                if q.get("reference") or q.get("answer"):
                    print(f"  Reference: {q.get('reference') or q.get('answer')}")
            else:
                if q.get("rubric"):
                    print(f"  Rubric: {q['rubric']}")
                if q.get("reference") or q.get("answer"):
                    print(f"  Reference: {q.get('reference') or q.get('answer')}")
                if user_ans:
                    self_ok = input("  Did your answer satisfy the rubric? [y/N]: ").strip().lower()
                    if self_ok in ("y", "yes"):
                        correct += 1
        elif q_type == "mcq" or q.get("options"):
            opts_list = q["options"]
            for o_idx, opt in enumerate(opts_list):
                letter = chr(ord("a") + o_idx)
                print(f"   {letter}) {opt}")
            multi_hint = " (comma-separated if multiple)" if len(q["correct_indices"]) > 1 else ""
            raw = input(f"Your answer{multi_hint}: ").strip()
            is_right = grade_mcq_input(raw, len(opts_list), q["correct_indices"])
            expected_labels = ", ".join(
                f"{chr(ord('a') + ci)}) {opts_list[ci]}" for ci in q["correct_indices"]
            )
            if is_right:
                correct += 1
                msg = "\033[1;32mCorrect!\033[0m" if use_color else "Correct!"
                print(f"  {msg}")
            else:
                msg = "\033[1;31mIncorrect.\033[0m" if use_color else "Incorrect."
                print(f"  {msg} Correct answer: {expected_labels}")
        else:
            raw = input("Your answer: ").strip()
            expected = q.get("answer") or ""
            norm_u = _norm_short_answer(raw)
            norm_e = _norm_short_answer(expected)
            if norm_u and norm_e and (norm_u == norm_e or (len(norm_e) >= 4 and norm_e in norm_u)):
                correct += 1
                msg = "\033[1;32mCorrect!\033[0m" if use_color else "Correct!"
                print(f"  {msg} (Expected: {expected})")
            else:
                print(f"  Expected answer: {expected}")
                self_ok = input("  Did your answer cover this? [y/N]: ").strip().lower()
                if self_ok in ("y", "yes"):
                    correct += 1

        if q.get("explanation"):
            print(f"  Explanation: {q['explanation']}")

    pct = (correct / total) if total > 0 else 0.0
    passed = total > 0 and pct >= LEARN_PASS_THRESHOLD
    return correct, total, passed


def _format_lesson_task_hint(lesson: dict) -> str:
    if not lesson.get("has_quiz"):
        return "auto-quiz"
    qs = parse_lesson_quiz(lesson.get("raw") or "")
    counts: dict[str, int] = {}
    for q in qs:
        t = q.get("type") or "mcq"
        counts[t] = counts.get(t, 0) + 1
    if not counts:
        return "quiz"
    if set(counts.keys()) <= {"mcq", "short"}:
        return "quiz"
    parts = [f"{counts[k]} {k}" for k in ("mcq", "short", "freetext", "code") if k in counts]
    return ", ".join(parts)


def print_learn_topics_list(learn_dir: str, lessons: list[dict], completed: dict[str, dict]) -> None:
    use_color = sys.stdout.isatty()
    grouped = group_lessons_by_topic(lessons)
    multi_topic = len(grouped) > 1 or (len(grouped) == 1 and grouped[0][0] != "")

    print(f"Learning topics & lessons ({learn_dir}):")
    for topic, t_lessons in grouped:
        t_done = sum(1 for ls in t_lessons if ls["rel_path"] in completed)
        t_next_idx, _ = get_next_unlocked_lesson(t_lessons, completed)
        if multi_topic:
            label = topic or "general"
            print(f"\nTopic: {label} ({t_done}/{len(t_lessons)} done)")
        for t_idx, ls in enumerate(t_lessons):
            rel = ls["rel_path"]
            quiz_hint = _format_lesson_task_hint(ls)
            if rel in completed:
                info = completed[rel]
                badge = f"[DONE {info.get('score', '?')}]"
                badge_c = f"\033[1;32m{badge}\033[0m" if use_color else badge
            elif t_next_idx is not None and t_idx == t_next_idx:
                badge = "[NEXT]"
                badge_c = f"\033[1;36m{badge}\033[0m" if use_color else badge
            else:
                badge = "[LOCKED]"
                badge_c = f"\033[2m{badge}\033[0m" if use_color else badge
            print(f"  [{ls['id']}] {badge_c:14} {rel}  — {ls['title']} ({quiz_hint})")

    done_cnt = sum(1 for ls in lessons if ls["rel_path"] in completed)
    print(f"\nProgress: {done_cnt}/{len(lessons)} lessons completed.")
    print("Run: ailearn <id|topic|name> [--viewer tdf|glow|auto]")


def run_learn_session(
    vault_dir: str,
    learn_dir_override: str | None = None,
    target: str | None = None,
    list_only: bool = False,
    reset: bool = False,
    viewer: str = "auto",
    quiz_only: bool = False,
    write_quiz: bool = False,
    dry_run: bool = False,
    model_override: str | None = None,
    use_llm_grader: bool = True,
    today: date | None = None,
    open_viewer_fn=None,
    generate_quiz_fn=None,
    bun_runner_fn=None,
    freetext_grader_fn=None,
) -> None:
    ref = today or date.today()
    learn_dir = resolve_learn_dir(vault_dir, learn_dir_override)
    lessons = scan_learn_lessons(learn_dir, vault_dir=vault_dir)
    viewer_fn = open_viewer_fn or open_lesson_in_viewer
    quiz_gen_fn = generate_quiz_fn or (lambda ls: generate_quiz_with_llm(ls, model_override=model_override))

    if reset:
        if target:
            kind, matched = resolve_learn_target(target, lessons)
            if kind == "none" or matched is None:
                print(f"Error: lesson/topic not found in {learn_dir}: {target}", file=sys.stderr)
                sys.exit(1)
            if kind == "topic":
                if dry_run:
                    print(f"Would reset progress for topic '{target}' ({len(matched)} lessons)")
                    return
                cnt = sum(reset_learn_progress(learn_dir, ls["rel_path"]) for ls in matched)
                print(f"Reset learn progress for topic '{target}' ({cnt} lesson(s) cleared).")
                return
            if dry_run:
                print(f"Would reset progress for {matched['rel_path']}")
                return
            reset_learn_progress(learn_dir, matched["rel_path"])
            print(f"Reset learn progress for {matched['rel_path']}.")
            return
        if dry_run:
            print(f"Would reset all learn progress for {learn_dir}")
            return
        cnt = reset_learn_progress(learn_dir, None)
        print(f"Reset learn progress ({cnt} completed lesson(s) cleared).")
        return

    if not lessons:
        print(f"No lessons (.md or .pdf) found in {learn_dir}.")
        print("Populate that folder with ordered Markdown lessons (e.g. learn/rust/01-ownership.md with a '## Quiz' section) and run 'ailearn'.")
        return

    completed = get_learn_progress(load_ainote_state(), learn_dir)
    if list_only:
        print_learn_topics_list(learn_dir, lessons, completed)
        return

    track_lessons = lessons
    if target:
        kind, matched = resolve_learn_target(target, lessons)
        if kind == "none" or matched is None:
            print(f"Error: lesson or topic not found in {learn_dir}: {target}", file=sys.stderr)
            sys.exit(1)
        if kind == "topic":
            track_lessons = matched
            t_idx, t_next = get_next_unlocked_lesson(track_lessons, completed)
            if t_next is None or t_idx is None:
                print(f"All {len(track_lessons)} lessons in topic '{target}' are completed!")
                print(f"Re-open any lesson by ID/name or run 'ailearn --reset {target}'.")
                return
            current_idx = t_idx
        else:
            unlocked, blocker = is_lesson_unlocked(matched, lessons, completed)
            if not unlocked and blocker is not None:
                print(
                    f"Locked: pass the quiz for '{blocker['rel_path']}' first to unlock '{matched['rel_path']}'.",
                    file=sys.stderr,
                )
                sys.exit(1)
            topic = matched.get("topic") or ""
            track_lessons = [ls for ls in lessons if (ls.get("topic") or "") == topic]
            current_idx = next(i for i, ls in enumerate(track_lessons) if ls["rel_path"] == matched["rel_path"])
    else:
        next_idx, next_lesson = get_next_unlocked_lesson(lessons, completed)
        if next_lesson is None or next_idx is None:
            print(f"All {len(lessons)} lessons in {learn_dir} are completed!")
            print("Add new lessons to that folder, re-open any lesson by ID/name, or run 'ailearn --reset'.")
            return
        topic = next_lesson.get("topic") or ""
        track_lessons = [ls for ls in lessons if (ls.get("topic") or "") == topic]
        current_idx = next(i for i, ls in enumerate(track_lessons) if ls["rel_path"] == next_lesson["rel_path"])

    cur_quiz_only = quiz_only
    while current_idx < len(track_lessons):
        lesson = track_lessons[current_idx]
        if dry_run:
            q_cnt = len(parse_lesson_quiz(lesson["raw"])) if lesson["ext"] == ".md" else 0
            q_desc = f"{q_cnt} embedded quiz question(s)" if q_cnt else "would generate quiz via local LLM"
            print(f"Would study: [{lesson['id']}] {lesson['rel_path']} ({lesson['title']}) via --viewer {viewer} -> {q_desc}")
            return

        if not cur_quiz_only:
            print(
                f"\nOpening lesson {current_idx + 1}/{len(track_lessons)}: "
                f"[{lesson['id']}] {lesson['title']} ({lesson['rel_path']})",
                file=sys.stderr,
            )
            viewer_fn(lesson, viewer=viewer)
            ready = input("\nReady for the quiz? [Y/n/r(e-read)]: ").strip().lower()
            if ready == "r":
                continue
            if ready in ("n", "no", "q", "quit"):
                print("Paused before quiz. Run 'ailearn' when you're ready to test and unlock the next lesson.")
                return

        questions = parse_lesson_quiz(lesson["raw"]) if lesson["ext"] == ".md" else []
        if not questions:
            print("No embedded ## Quiz section found; generating quiz from lesson...", file=sys.stderr, flush=True)
            questions = quiz_gen_fn(lesson)
            if not questions:
                print(
                    f"Error: could not parse or generate quiz questions for '{lesson['rel_path']}'. "
                    "Add a '## Quiz' section to the lesson Markdown.",
                    file=sys.stderr,
                )
                sys.exit(1)
            if lesson["ext"] == ".md" and write_quiz:
                quiz_md = render_quiz_markdown(questions)
                updated_raw = lesson["raw"].rstrip() + "\n\n" + quiz_md
                with open(lesson["abs_path"], "w", encoding="utf-8") as f:
                    f.write(updated_raw)
                lesson["raw"] = updated_raw
                lesson["has_quiz"] = True
                print(f"Saved generated ## Quiz into {lesson['rel_path']}.", file=sys.stderr)

        while True:
            correct, total, passed = run_interactive_quiz(
                questions,
                lesson["title"],
                model_override=model_override,
                use_llm_grader=use_llm_grader,
                lesson_key=lesson["abs_path"],
                bun_runner_fn=bun_runner_fn,
                freetext_grader_fn=freetext_grader_fn,
            )
            pct = round((correct / total) * 100) if total else 0
            if passed:
                save_learn_completion(learn_dir, lesson["rel_path"], correct, total, ref)
                completed[lesson["rel_path"]] = {
                    "passed_on": ref.isoformat(),
                    "score": f"{correct}/{total}",
                    "pct": pct,
                }
                print(f"\nPASSED: {correct}/{total} ({pct}%) — '{lesson['rel_path']}' completed!")
                if current_idx + 1 < len(track_lessons):
                    nxt = track_lessons[current_idx + 1]
                    print(f"Unlocked next lesson: [{nxt['id']}] {nxt['rel_path']} ({nxt['title']})")
                    cont = input(f"Continue to '{nxt['rel_path']}' now? [y/N]: ").strip().lower()
                    if cont in ("y", "yes"):
                        current_idx += 1
                        cur_quiz_only = False
                        break
                else:
                    print(f"All {len(track_lessons)} lessons in this track completed!")
                return

            need_pct = int(LEARN_PASS_THRESHOLD * 100)
            print(f"\nScore: {correct}/{total} ({pct}%) — need >= {need_pct}% to pass and unlock the next lesson.")
            retry = input("[r]e-read lesson, [t]ake quiz again, [q]uit [t]: ").strip().lower() or "t"
            if retry == "r":
                cur_quiz_only = False
                break
            if retry in ("q", "quit", "n", "no"):
                print("Lesson remains locked until you pass the quiz.")
                return
