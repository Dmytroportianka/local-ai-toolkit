"""Loopback-only local webapp (http://127.0.0.1) for ailearn."""

from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sys
import urllib.parse
import webbrowser

import ailearn_core
import local_ai_kb


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ailearn — Local Study &amp; Mastery</title>
<style>
  :root {
    --bg: #0b0f17;
    --surface: #121826;
    --surface-2: #182032;
    --border: #253047;
    --text: #e6edf7;
    --muted: #93a4c3;
    --accent: #38bdf8;
    --green: #34d399;
    --yellow: #fbbf24;
    --red: #f87171;
    --code-bg: #090d14;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: var(--sans); background: var(--bg); color: var(--text); line-height: 1.6; }
  a { color: var(--accent); text-decoration: none; }
  a:hover { text-decoration: underline; }
  button, input, textarea, select { font-family: inherit; }

  .topbar {
    position: sticky; top: 0; z-index: 20;
    background: rgba(11, 15, 23, 0.94); backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
    padding: 12px 22px; display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }
  .brand { font-family: var(--mono); font-weight: 700; font-size: 1.05rem; color: var(--accent); }
  .brand span { color: var(--muted); font-weight: 400; font-size: 0.85rem; margin-left: 8px; }
  .nav { display: flex; gap: 6px; flex-wrap: wrap; }
  .nav-btn {
    background: var(--surface); color: var(--muted); border: 1px solid var(--border);
    border-radius: 8px; padding: 7px 14px; font-size: 0.88rem; font-weight: 600; cursor: pointer;
  }
  .nav-btn:hover { color: var(--text); border-color: var(--accent); }
  .nav-btn.active { background: rgba(56, 189, 248, 0.16); color: #fff; border-color: var(--accent); }
  .provider-pill {
    font-family: var(--mono); font-size: 0.78rem; color: var(--muted);
    background: var(--surface); border: 1px solid var(--border); border-radius: 999px;
    padding: 5px 12px; cursor: pointer;
  }
  .provider-pill:hover { border-color: var(--accent); color: var(--text); }

  .container { max-width: 1080px; margin: 0 auto; padding: 24px 20px 60px; }
  .screen { display: none; }
  .screen.active { display: block; }

  h1 { font-size: 1.6rem; margin-bottom: 6px; }
  h2 { font-size: 1.25rem; margin: 18px 0 10px; }
  h3 { font-size: 1.05rem; margin: 14px 0 8px; }
  .muted { color: var(--muted); font-size: 0.92rem; }

  .card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 12px; padding: 18px; margin-bottom: 16px;
  }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
  .lesson-layout { display: grid; grid-template-columns: minmax(0, 2fr) minmax(260px, 1fr); gap: 18px; align-items: start; }
  @media (max-width: 860px) { .lesson-layout { grid-template-columns: 1fr; } }

  .btn {
    display: inline-flex; align-items: center; gap: 6px;
    background: var(--surface-2); color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 8px 14px; font-size: 0.88rem; font-weight: 600; cursor: pointer;
  }
  .btn:hover:not(:disabled) { border-color: var(--accent); }
  .btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .btn-primary { background: linear-gradient(135deg, #0284c7, #059669); border-color: transparent; color: #fff; }
  .btn-danger { border-color: rgba(248, 113, 113, 0.5); color: var(--red); }
  .btn-sm { padding: 5px 10px; font-size: 0.8rem; }

  .badge {
    display: inline-block; font-family: var(--mono); font-size: 0.74rem; font-weight: 700;
    padding: 2px 8px; border-radius: 6px; border: 1px solid var(--border);
  }
  .b-done { color: var(--green); border-color: rgba(52, 211, 153, 0.4); background: rgba(52, 211, 153, 0.1); }
  .b-next { color: var(--accent); border-color: rgba(56, 189, 248, 0.45); background: rgba(56, 189, 248, 0.12); }
  .b-locked { color: var(--muted); background: var(--surface-2); opacity: 0.7; }
  .b-warn { color: var(--yellow); border-color: rgba(251, 191, 36, 0.4); background: rgba(251, 191, 36, 0.1); }
  .b-err { color: var(--red); border-color: rgba(248, 113, 113, 0.45); background: rgba(248, 113, 113, 0.12); }

  .progress-bar { height: 7px; background: var(--code-bg); border-radius: 999px; overflow: hidden; margin: 10px 0 14px; border: 1px solid var(--border); }
  .progress-fill { height: 100%; background: linear-gradient(90deg, var(--accent), var(--green)); }

  .lesson-row {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 9px 10px; border-radius: 8px; border: 1px solid transparent;
  }
  .lesson-row:hover { background: var(--surface-2); border-color: var(--border); }
  .lesson-row.locked { opacity: 0.6; }

  .md-body h1 { font-size: 1.55rem; margin: 0 0 12px; }
  .md-body h2 { font-size: 1.2rem; margin: 22px 0 8px; padding-bottom: 4px; border-bottom: 1px solid var(--border); }
  .md-body h3 { font-size: 1.03rem; margin: 16px 0 6px; color: #fff; }
  .md-body p { margin: 8px 0; color: #d7e2f2; }
  .md-body ul, .md-body ol { padding-left: 22px; margin: 8px 0; color: #d7e2f2; }
  .md-body li { margin: 4px 0; }
  .md-body blockquote { border-left: 3px solid var(--accent); padding: 6px 12px; margin: 10px 0; background: var(--surface-2); color: var(--muted); border-radius: 0 8px 8px 0; }
  .md-body code { font-family: var(--mono); font-size: 0.85em; background: var(--code-bg); padding: 2px 5px; border-radius: 5px; color: #bae6fd; }
  .md-body pre { background: var(--code-bg); border: 1px solid var(--border); border-radius: 9px; padding: 12px; overflow-x: auto; margin: 10px 0; }
  .md-body pre code { background: none; padding: 0; color: #dbe7f7; }

  input[type="text"], input[type="url"], textarea, select {
    width: 100%; background: var(--code-bg); color: var(--text);
    border: 1px solid var(--border); border-radius: 8px; padding: 9px 11px; font-size: 0.9rem;
  }
  textarea.code-input { font-family: var(--mono); font-size: 0.84rem; min-height: 180px; tab-size: 2; }
  textarea.notes-input { min-height: 150px; }

  .q-card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 14px; }
  .q-choice {
    display: flex; align-items: flex-start; gap: 10px; padding: 9px 12px; margin: 6px 0;
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; cursor: pointer;
  }
  .q-choice:hover { border-color: var(--accent); }
  .feedback { margin-top: 10px; padding: 10px 12px; border-radius: 8px; font-size: 0.88rem; }
  .fb-ok { background: rgba(52, 211, 153, 0.12); border: 1px solid rgba(52, 211, 153, 0.4); color: #a7f3d0; }
  .fb-bad { background: rgba(248, 113, 113, 0.12); border: 1px solid rgba(248, 113, 113, 0.4); color: #fecaca; }
  .fb-info { background: rgba(56, 189, 248, 0.12); border: 1px solid rgba(56, 189, 248, 0.35); color: #bae6fd; }

  .row-between { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .row-gap { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .conf-item { display: flex; justify-content: space-between; gap: 8px; background: var(--surface-2); padding: 6px 10px; border-radius: 7px; margin-top: 6px; font-size: 0.85rem; }
  .modal-bg {
    display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 50;
    align-items: center; justify-content: center; padding: 16px;
  }
  .modal-bg.open { display: flex; }
  .modal { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 22px; width: 100%; max-width: 520px; }
  .field { margin-bottom: 12px; }
  .field label { display: block; font-size: 0.83rem; color: var(--muted); margin-bottom: 4px; }
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand">ailearn <span>127.0.0.1 · offline-first</span></div>
    <div class="nav">
      <button class="nav-btn active" data-screen="topics">Topics</button>
      <button class="nav-btn" data-screen="lesson">Lesson</button>
      <button class="nav-btn" data-screen="quiz">Quiz</button>
      <button class="nav-btn" data-screen="review">Review <span id="review-badge"></span></button>
      <button class="nav-btn" data-screen="import">Import Pack</button>
    </div>
    <button class="provider-pill" id="provider-pill" title="Configure optional AI provider">AI: none</button>
  </div>

  <div class="container">
    <!-- TOPICS -->
    <section class="screen active" id="screen-topics">
      <div class="row-between" style="margin-bottom:14px;">
        <div>
          <h1>Learning Topics</h1>
          <div class="muted" id="vault-subtitle">Loading vault...</div>
        </div>
        <button class="btn btn-sm" id="btn-refresh-topics">Refresh</button>
      </div>
      <div id="topics-list"></div>
    </section>

    <!-- LESSON -->
    <section class="screen" id="screen-lesson">
      <div id="lesson-empty" class="card muted">Select an unlocked lesson from <strong>Topics</strong> to begin studying.</div>
      <div id="lesson-view" style="display:none;">
        <div class="row-between" style="margin-bottom:14px;">
          <div class="row-gap">
            <button class="btn btn-sm" id="btn-back-topics">&larr; Topics</button>
            <span class="badge b-next" id="lesson-topic-badge"></span>
            <span class="badge" id="lesson-state-badge"></span>
          </div>
          <div class="row-gap">
            <button class="btn btn-sm" id="btn-prev-lesson">&larr; Previous</button>
            <button class="btn btn-primary btn-sm" id="btn-go-quiz">Take Quiz &rarr;</button>
            <button class="btn btn-sm" id="btn-next-lesson">Next &rarr;</button>
          </div>
        </div>
        <div class="lesson-layout">
          <div class="card">
            <div id="lesson-pdf-bar" style="display:none; margin-bottom:12px;"></div>
            <div class="md-body" id="lesson-md"></div>
          </div>
          <div>
            <div class="card">
              <h3>Your Notes</h3>
              <p class="muted" style="font-size:0.82rem; margin-bottom:8px;">Saved beside the lesson &amp; in local SQLite.</p>
              <textarea class="notes-input" id="lesson-notes-box" placeholder="Key takeaways in your own words..."></textarea>
              <div class="row-between" style="margin-top:8px;">
                <span class="muted" id="notes-status" style="font-size:0.8rem;"></span>
                <button class="btn btn-sm btn-primary" id="btn-save-notes">Save Notes</button>
              </div>
            </div>
            <div class="card">
              <h3>Confusing Parts</h3>
              <p class="muted" style="font-size:0.82rem; margin-bottom:8px;">Mark concepts to revisit or ask about later.</p>
              <div class="row-gap">
                <input type="text" id="confusing-input" placeholder="e.g. KV cache sizing math..." />
                <button class="btn btn-sm" id="btn-add-confusing">Mark</button>
              </div>
              <div id="confusing-list" style="margin-top:8px;"></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- QUIZ -->
    <section class="screen" id="screen-quiz">
      <div id="quiz-empty" class="card muted">Open a lesson first, then click <strong>Take Quiz</strong>.</div>
      <div id="quiz-view" style="display:none;">
        <div class="row-between" style="margin-bottom:14px;">
          <div>
            <h1 id="quiz-title">Quiz</h1>
            <div class="muted" id="quiz-meta"></div>
          </div>
          <div class="row-gap">
            <button class="btn btn-sm" id="btn-quiz-back-lesson">&larr; Back to Lesson</button>
            <button class="btn btn-primary" id="btn-submit-quiz">Submit Quiz</button>
          </div>
        </div>
        <div id="quiz-banner" style="display:none;"></div>
        <div id="quiz-questions"></div>
      </div>
    </section>

    <!-- REVIEW -->
    <section class="screen" id="screen-review">
      <div class="row-between" style="margin-bottom:14px;">
        <div>
          <h1>Review &amp; Spaced Repetition</h1>
          <div class="muted">Wrong answers, weak topics/tags, and due repetitions (1, 3, 7 day schedule).</div>
        </div>
        <div class="row-gap">
          <button class="btn btn-sm" id="btn-ai-weak-summary">Summarize Weak Spots (AI)</button>
          <button class="btn btn-sm" id="btn-refresh-review">Refresh</button>
        </div>
      </div>
      <div id="review-ai-summary" style="display:none;"></div>
      <div class="grid-2">
        <div class="card">
          <h3>Weak Topics</h3>
          <div id="weak-topics-box" class="muted">None yet.</div>
        </div>
        <div class="card">
          <h3>Weak Tags</h3>
          <div id="weak-tags-box" class="muted">None yet.</div>
        </div>
      </div>
      <div class="card">
        <h3>Due Repetitions</h3>
        <div id="due-list" class="muted">No due items today.</div>
      </div>
      <div class="card">
        <h3>Recent Wrong Answers</h3>
        <div id="wrong-list" class="muted">No wrong answers recorded yet.</div>
      </div>
    </section>

    <!-- IMPORT -->
    <section class="screen" id="screen-import">
      <h1>Import &amp; Validate Learning Pack</h1>
      <p class="muted" style="margin-bottom:14px;">Enter a local pack folder path or GitHub repo URL. Packs are validated before install and never overwrite existing progress.</p>
      <div class="card">
        <div class="field">
          <label for="import-source">Local folder path or GitHub URL (e.g. <code>/path/to/pack</code> or <code>https://github.com/owner/repo</code>)</label>
          <input type="text" id="import-source" placeholder="/path/to/learn-pack or https://github.com/user/pack" />
        </div>
        <div class="row-between">
          <label class="row-gap muted" style="font-size:0.86rem; cursor:pointer;">
            <input type="checkbox" id="import-overwrite" style="width:auto;" /> Update files if pack already exists (progress preserved)
          </label>
          <div class="row-gap">
            <button class="btn" id="btn-preview-pack">Preview &amp; Validate</button>
            <button class="btn btn-primary" id="btn-install-pack" disabled>Install Pack</button>
          </div>
        </div>
      </div>
      <div id="import-result"></div>
    </section>
  </div>

  <!-- PROVIDER SETTINGS MODAL -->
  <div class="modal-bg" id="provider-modal">
    <div class="modal">
      <div class="row-between" style="margin-bottom:12px;">
        <h3>AI Provider Settings</h3>
        <button class="btn btn-sm" id="btn-close-modal">Close</button>
      </div>
      <p class="muted" style="font-size:0.84rem; margin-bottom:14px;">
        Deterministic study (reading, select/fill-blank quizzes, Bun tests, progress, review) works with <strong>none</strong>.
        Remote providers require explicit opt-in and only receive the current question/lesson excerpt.
      </p>
      <div class="field">
        <label>Provider</label>
        <select id="cfg-provider">
          <option value="none">none (deterministic only, offline)</option>
          <option value="local">local (llama.cpp loopback)</option>
          <option value="agy">agy (Antigravity CLI — remote)</option>
          <option value="claude">claude (Claude CLI — remote)</option>
          <option value="codex">codex (Codex CLI — remote)</option>
          <option value="opencode">opencode (OpenCode CLI — remote)</option>
          <option value="command">command (custom CLI stdin adapter)</option>
          <option value="openai-compatible">openai-compatible (HTTP endpoint)</option>
        </select>
      </div>
      <div class="field"><label>Model (optional)</label><input type="text" id="cfg-model" placeholder="e.g. Qwen3-4B or sonnet" /></div>
      <div class="field"><label>Custom command (when provider=command)</label><input type="text" id="cfg-command" placeholder="e.g. my-llm-cli --model {model}" /></div>
      <div class="field"><label>Endpoint URL (when provider=openai-compatible)</label><input type="text" id="cfg-endpoint" placeholder="http://127.0.0.1:9931/v1" /></div>
      <div class="field">
        <label class="row-gap" style="cursor:pointer; color:var(--text);">
          <input type="checkbox" id="cfg-allow-remote" style="width:auto;" />
          Allow remote provider (opt-in before lesson/answer text leaves this machine)
        </label>
      </div>
      <div class="row-between">
        <span class="muted" id="cfg-status" style="font-size:0.82rem;"></span>
        <button class="btn btn-primary" id="btn-save-cfg">Save Provider</button>
      </div>
    </div>
  </div>

<script>
const state = {
  topics: [],
  activeTopicId: null,
  activeLessonId: null,
  lessonData: null,
  quizData: null,
  codePassed: {},
  selfChecked: {},
  config: { provider: 'none', model: '', command: '', endpoint: '', allow_remote: false },
  confusing: [],
  lastPreviewValid: false,
};

function esc(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function renderMarkdown(md) {
  const lines = String(md || '').replace(/\r\n/g, '\n').split('\n');
  let html = '', inCode = false, codeBuf = [], inList = null;
  const closeList = () => { if (inList) { html += `</${inList}>`; inList = null; } };
  const inline = (txt) => {
    let s = esc(txt);
    s = s.replace(/`([^`]+)`/g, '<code>$1</code>');
    s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    return s;
  };
  for (const line of lines) {
    if (line.trim().startsWith('```')) {
      closeList();
      if (!inCode) { inCode = true; codeBuf = []; }
      else { html += `<pre><code>${esc(codeBuf.join('\n'))}</code></pre>`; inCode = false; }
      continue;
    }
    if (inCode) { codeBuf.push(line); continue; }
    const tr = line.trim();
    if (!tr) { closeList(); continue; }
    const hm = tr.match(/^(#{1,3})\s+(.+)$/);
    if (hm) { closeList(); const lvl = hm[1].length; html += `<h${lvl}>${inline(hm[2])}</h${lvl}>`; continue; }
    if (tr.startsWith('> ')) { closeList(); html += `<blockquote>${inline(tr.slice(2))}</blockquote>`; continue; }
    const ul = line.match(/^\s*[-*]\s+(.+)$/);
    if (ul) { if (inList !== 'ul') { closeList(); html += '<ul>'; inList = 'ul'; } html += `<li>${inline(ul[1])}</li>`; continue; }
    const ol = line.match(/^\s*\d+\.\s+(.+)$/);
    if (ol) { if (inList !== 'ol') { closeList(); html += '<ol>'; inList = 'ol'; } html += `<li>${inline(ol[1])}</li>`; continue; }
    closeList();
    html += `<p>${inline(tr)}</p>`;
  }
  closeList();
  if (inCode) html += `<pre><code>${esc(codeBuf.join('\n'))}</code></pre>`;
  return html;
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function switchScreen(name) {
  document.querySelectorAll('.nav-btn').forEach((b) => b.classList.toggle('active', b.dataset.screen === name));
  document.querySelectorAll('.screen').forEach((s) => s.classList.toggle('active', s.id === `screen-${name}`));
  if (name === 'topics') loadTopics();
  if (name === 'review') loadReview();
}

document.querySelectorAll('.nav-btn').forEach((b) => b.addEventListener('click', () => switchScreen(b.dataset.screen)));

async function loadConfig() {
  state.config = await api('/api/config');
  const pill = document.getElementById('provider-pill');
  const modelPart = state.config.model ? ` (${state.config.model})` : '';
  pill.textContent = `AI: ${state.config.provider}${modelPart}`;
}

async function loadTopics() {
  const data = await api('/api/topics');
  state.topics = data.topics || [];
  document.getElementById('vault-subtitle').textContent = `${data.learn_dir} · ${state.topics.length} topic(s)`;
  const box = document.getElementById('topics-list');
  if (!state.topics.length) {
    box.innerHTML = '<div class="card muted">No learning packs or lessons found yet. Use the <strong>Import Pack</strong> tab or drop Markdown lessons into <code>learn/&lt;topic&gt;/</code>.</div>';
    return;
  }
  box.innerHTML = state.topics.map((t) => {
    const pct = t.total_count ? Math.round((t.done_count / t.total_count) * 100) : 0;
    const metaBits = [];
    if (t.level) metaBits.push(t.level);
    if (t.estimated_hours) metaBits.push(`~${t.estimated_hours}h`);
    if (t.author) metaBits.push(`by ${t.author}`);
    const rows = t.lessons.map((ls) => {
      const bCls = ls.state === 'DONE' ? 'b-done' : ls.state === 'NEXT' ? 'b-next' : 'b-locked';
      const bTxt = ls.state === 'DONE' && ls.score_label ? `DONE ${ls.score_label}` : ls.state;
      const locked = ls.state === 'LOCKED';
      return `<div class="lesson-row ${locked ? 'locked' : ''}">
        <div class="row-gap">
          <span class="badge ${bCls}">${esc(bTxt)}</span>
          <strong>${esc(ls.title)}</strong>
          <span class="muted" style="font-size:0.8rem;">${ls.has_quiz ? `${ls.question_count} Qs` : 'reading'}</span>
        </div>
        <button class="btn btn-sm ${ls.state === 'NEXT' ? 'btn-primary' : ''}" ${locked ? 'disabled' : ''} onclick="openLesson('${esc(t.id)}','${esc(ls.lesson_id)}')">
          ${locked ? 'Locked' : ls.state === 'DONE' ? 'Review' : 'Start'}
        </button>
      </div>`;
    }).join('');
    return `<div class="card">
      <div class="row-between">
        <div>
          <h2 style="margin:0;">${esc(t.title)}</h2>
          <div class="muted" style="font-size:0.85rem;">${esc(metaBits.join(' · ') || t.id)} · ${t.done_count}/${t.total_count} complete (${pct}%)</div>
        </div>
        ${t.next_lesson_id ? `<button class="btn btn-primary btn-sm" onclick="openLesson('${esc(t.id)}','${esc(t.next_lesson_id)}')">Continue &rarr;</button>` : '<span class="badge b-done">COMPLETED</span>'}
      </div>
      ${t.description ? `<p class="muted" style="margin-top:6px;">${esc(t.description)}</p>` : ''}
      <div class="progress-bar"><div class="progress-fill" style="width:${pct}%"></div></div>
      <div>${rows}</div>
    </div>`;
  }).join('');
}

async function openLesson(topicId, lessonId) {
  try {
    const data = await api(`/api/lesson?topic=${encodeURIComponent(topicId)}&lesson=${encodeURIComponent(lessonId)}`);
    state.activeTopicId = topicId;
    state.activeLessonId = lessonId;
    state.lessonData = data;
    state.confusing = data.notes.confusing || [];

    document.getElementById('lesson-empty').style.display = 'none';
    document.getElementById('lesson-view').style.display = 'block';
    document.getElementById('lesson-topic-badge').textContent = data.topic_title;
    const sb = document.getElementById('lesson-state-badge');
    sb.textContent = data.state;
    sb.className = `badge ${data.state === 'DONE' ? 'b-done' : 'b-next'}`;

    const pdfBar = document.getElementById('lesson-pdf-bar');
    if (data.is_pdf) {
      const pdfUrl = `/api/pdf?topic=${encodeURIComponent(topicId)}&lesson=${encodeURIComponent(lessonId)}`;
      pdfBar.style.display = 'block';
      pdfBar.innerHTML = `<div class="row-between"><span class="muted">PDF Lesson</span><a class="btn btn-sm" href="${pdfUrl}" target="_blank">Open PDF in new tab</a></div>
        <iframe src="${pdfUrl}" style="width:100%; height:640px; border:1px solid var(--border); border-radius:8px; margin-top:10px;"></iframe>`;
      document.getElementById('lesson-md').innerHTML = '';
    } else {
      pdfBar.style.display = 'none';
      document.getElementById('lesson-md').innerHTML = renderMarkdown(data.study_md);
    }

    document.getElementById('lesson-notes-box').value = data.notes.notes_md || '';
    document.getElementById('notes-status').textContent = data.notes.updated_at ? `Saved ${data.notes.updated_at}` : '';
    renderConfusing();

    const prevBtn = document.getElementById('btn-prev-lesson');
    const nextBtn = document.getElementById('btn-next-lesson');
    prevBtn.disabled = !data.prev_lesson_id;
    prevBtn.onclick = () => data.prev_lesson_id && openLesson(topicId, data.prev_lesson_id);
    nextBtn.disabled = !data.next_lesson_id || data.next_locked;
    nextBtn.textContent = data.next_locked ? 'Next (Locked)' : 'Next \u2192';
    nextBtn.onclick = () => data.next_lesson_id && !data.next_locked && openLesson(topicId, data.next_lesson_id);

    const quizBtn = document.getElementById('btn-go-quiz');
    quizBtn.style.display = data.has_quiz ? 'inline-flex' : 'none';
    quizBtn.onclick = () => openQuiz(topicId, lessonId);

    switchScreen('lesson');
  } catch (e) {
    alert(e.message);
  }
}

function renderConfusing() {
  const box = document.getElementById('confusing-list');
  if (!state.confusing.length) { box.innerHTML = '<div class="muted" style="font-size:0.83rem;">Nothing marked yet.</div>'; return; }
  box.innerHTML = state.confusing.map((c, idx) =>
    `<div class="conf-item"><span>${esc(c)}</span><button class="btn btn-sm btn-danger" onclick="removeConfusing(${idx})">&times;</button></div>`
  ).join('');
}

window.removeConfusing = (idx) => { state.confusing.splice(idx, 1); renderConfusing(); saveNotes(); };
document.getElementById('btn-add-confusing').addEventListener('click', () => {
  const inp = document.getElementById('confusing-input');
  const v = inp.value.trim();
  if (!v) return;
  state.confusing.push(v);
  inp.value = '';
  renderConfusing();
  saveNotes();
});

async function saveNotes() {
  if (!state.activeTopicId || !state.activeLessonId) return;
  const notes_md = document.getElementById('lesson-notes-box').value;
  const res = await api('/api/notes', {
    method: 'POST',
    body: { topic_id: state.activeTopicId, lesson_id: state.activeLessonId, notes_md, confusing: state.confusing },
  });
  document.getElementById('notes-status').textContent = `Saved ${res.updated_at}`;
}
document.getElementById('btn-save-notes').addEventListener('click', saveNotes);
document.getElementById('btn-back-topics').addEventListener('click', () => switchScreen('topics'));

async function openQuiz(topicId, lessonId) {
  const data = await api(`/api/quiz?topic=${encodeURIComponent(topicId)}&lesson=${encodeURIComponent(lessonId)}`);
  state.quizData = data;
  state.codePassed = {};
  state.selfChecked = {};
  document.getElementById('quiz-empty').style.display = 'none';
  document.getElementById('quiz-view').style.display = 'block';
  document.getElementById('quiz-banner').style.display = 'none';
  document.getElementById('quiz-title').textContent = `Quiz: ${data.lesson_title}`;
  document.getElementById('quiz-meta').textContent = `${data.questions.length} question(s) · pass threshold ${Math.round(data.pass_threshold * 100)}%`;
  document.getElementById('btn-quiz-back-lesson').onclick = () => openLesson(topicId, lessonId);

  const qBox = document.getElementById('quiz-questions');
  qBox.innerHTML = data.questions.map((q, idx) => {
    let body = '';
    if (q.type === 'select_one') {
      body = q.choices.map((c, ci) =>
        `<label class="q-choice"><input type="radio" name="q_${esc(q.id)}" value="${ci}" style="width:auto; margin-top:4px;" /><span>${esc(c)}</span></label>`
      ).join('');
    } else if (q.type === 'select_many') {
      body = q.choices.map((c, ci) =>
        `<label class="q-choice"><input type="checkbox" name="q_${esc(q.id)}" value="${ci}" style="width:auto; margin-top:4px;" /><span>${esc(c)}</span></label>`
      ).join('');
    } else if (q.type === 'fill_blank') {
      body = `<input type="text" id="ans_${esc(q.id)}" placeholder="Fill in the blank..." />`;
    } else if (q.type === 'code' || q.type === 'code_fix') {
      body = `${q.description ? `<p class="muted" style="margin-bottom:8px;">${esc(q.description)}</p>` : ''}
        ${q.open_tests ? `<details style="margin-bottom:8px;"><summary class="muted" style="cursor:pointer;">Open test cases${q.has_hidden_tests ? ' (+ hidden tests on run)' : ''}</summary><pre style="background:var(--code-bg);padding:10px;border-radius:8px;overflow-x:auto;margin-top:6px;"><code>${esc(q.open_tests)}</code></pre></details>` : ''}
        <textarea class="code-input" id="ans_${esc(q.id)}">${esc(q.starter)}</textarea>
        <div class="row-gap" style="margin-top:8px;">
          <button class="btn btn-sm btn-primary" onclick="runCodeTask('${esc(q.id)}')">Run Tests (Bun)</button>
        </div>`;
    } else {
      body = `${q.description ? `<p class="muted" style="margin-bottom:8px;">${esc(q.description)}</p>` : ''}
        <textarea id="ans_${esc(q.id)}" rows="4" placeholder="Write your answer in your own words..."></textarea>
        <div class="row-gap" style="margin-top:8px;">
          <button class="btn btn-sm" onclick="askAiFeedback('${esc(q.id)}')">Optional AI Feedback (${esc(state.config.provider)})</button>
        </div>`;
    }
    const tagStr = (q.tags || []).map((t) => `<span class="badge">${esc(t)}</span>`).join(' ');
    return `<div class="q-card" id="qcard_${esc(q.id)}">
      <div class="row-between" style="margin-bottom:8px;">
        <strong>Q${idx + 1}. ${esc(q.prompt)}</strong>
        <div class="row-gap"><span class="badge">${esc(q.type)}</span>${tagStr}</div>
      </div>
      ${body}
      <div id="fb_${esc(q.id)}"></div>
    </div>`;
  }).join('');

  switchScreen('quiz');
}

function collectAnswer(q) {
  if (q.type === 'select_one') {
    const el = document.querySelector(`input[name="q_${q.id}"]:checked`);
    return el ? Number(el.value) : null;
  }
  if (q.type === 'select_many') {
    return Array.from(document.querySelectorAll(`input[name="q_${q.id}"]:checked`)).map((el) => Number(el.value));
  }
  const el = document.getElementById(`ans_${q.id}`);
  return el ? el.value : '';
}

window.runCodeTask = async (qid) => {
  const fb = document.getElementById(`fb_${qid}`);
  fb.innerHTML = '<div class="feedback fb-info">Running open &amp; hidden tests via Bun...</div>';
  try {
    const code = document.getElementById(`ans_${qid}`).value;
    const res = await api('/api/code/run', {
      method: 'POST',
      body: { topic_id: state.activeTopicId, lesson_id: state.activeLessonId, question_id: qid, code },
    });
    state.codePassed[qid] = !!res.passed;
    const o = res.open || {}, h = res.hidden || {};
    let html = `<div class="feedback ${res.passed ? 'fb-ok' : 'fb-bad'}">`;
    if (res.error) html += `<div>Error: ${esc(res.error)}</div>`;
    if (o.ran) html += `<div>Open tests: ${o.pass_count} passed, ${o.fail_count} failed</div>`;
    if (o.ran && !o.passed && o.output) html += `<pre style="margin-top:6px;white-space:pre-wrap;">${esc(o.output.slice(0, 1200))}</pre>`;
    if (h.ran) html += `<div>Hidden tests: ${h.pass_count} passed, ${h.fail_count} failed${h.passed ? '' : ' (details hidden)'}</div>`;
    html += '</div>';
    fb.innerHTML = html;
  } catch (e) {
    fb.innerHTML = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
  }
};

window.askAiFeedback = async (qid, confirmRemote = false) => {
  const fb = document.getElementById(`fb_${qid}`);
  const q = (state.quizData?.questions || []).find((x) => x.id === qid);
  const ans = collectAnswer(q);
  if (!String(ans || '').trim()) { fb.innerHTML = '<div class="feedback fb-bad">Write an answer first.</div>'; return; }
  fb.innerHTML = `<div class="feedback fb-info">Requesting feedback from provider: <strong>${esc(state.config.provider)}</strong>...</div>`;
  try {
    const res = await api('/api/ai/assist', {
      method: 'POST',
      body: {
        action: 'grade_text',
        topic_id: state.activeTopicId,
        lesson_id: state.activeLessonId,
        question_id: qid,
        user_answer: ans,
        confirm_remote: confirmRemote,
      },
    });
    if (res.needs_remote_confirm) {
      fb.innerHTML = `<div class="feedback fb-info">
        <div>${esc(res.error)}</div>
        <button class="btn btn-sm btn-primary" style="margin-top:8px;" onclick="askAiFeedback('${esc(qid)}', true)">Confirm &amp; Send Current Question Only (${esc(res.provider)})</button>
      </div>`;
      return;
    }
    if (res.passed !== null && res.passed !== undefined) state.selfChecked[qid] = !!res.passed;
    const tag = `${res.provider}${res.model ? ' / ' + res.model : ''}${res.cached ? ' [cached]' : ''}`;
    fb.innerHTML = `<div class="feedback ${res.passed ? 'fb-ok' : 'fb-info'}">
      <div><strong>Provider:</strong> ${esc(tag)} ${res.score !== null && res.score !== undefined ? `· Score: ${res.score}/100` : ''}</div>
      <div style="margin-top:4px;">${esc(res.feedback || res.error)}</div>
    </div>`;
  } catch (e) {
    fb.innerHTML = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
  }
};

window.markSelfCheck = (qid, val) => {
  state.selfChecked[qid] = val;
  submitQuiz();
};

async function submitQuiz() {
  if (!state.quizData) return;
  const answers = {};
  for (const q of state.quizData.questions) {
    answers[q.id] = collectAnswer(q);
  }
  const res = await api('/api/quiz/check', {
    method: 'POST',
    body: {
      topic_id: state.activeTopicId,
      lesson_id: state.activeLessonId,
      answers,
      self_checked: state.selfChecked,
    },
  });

  const banner = document.getElementById('quiz-banner');
  banner.style.display = 'block';
  banner.innerHTML = `<div class="feedback ${res.passed ? 'fb-ok' : 'fb-bad'}" style="margin-bottom:14px;">
    <div class="row-between">
      <div><strong>${res.passed ? 'PASSED' : 'NOT YET PASSED'}:</strong> ${res.score}/${res.total} (${res.pct}%)
      ${res.passed && res.unlocked_lesson ? ` — Unlocked: <strong>${esc(res.unlocked_lesson.title)}</strong>` : ''}</div>
      ${res.passed && res.unlocked_lesson ? `<button class="btn btn-primary btn-sm" onclick="openLesson('${esc(state.activeTopicId)}','${esc(res.unlocked_lesson.lesson_id)}')">Next Lesson &rarr;</button>` : ''}
    </div>
  </div>`;

  for (const r of res.results) {
    const fb = document.getElementById(`fb_${r.question_id}`);
    if (!fb) continue;
    let extra = '';
    if (r.needs_review) {
      extra = `<div class="row-gap" style="margin-top:8px;">
        <span class="muted">Self-check against rubric/reference:</span>
        <button class="btn btn-sm btn-primary" onclick="markSelfCheck('${esc(r.question_id)}', true)">Covered It</button>
        <button class="btn btn-sm btn-danger" onclick="markSelfCheck('${esc(r.question_id)}', false)">Missed It</button>
      </div>`;
    }
    fb.innerHTML = `<div class="feedback ${r.correct ? 'fb-ok' : (r.needs_review ? 'fb-info' : 'fb-bad')}">
      <div><strong>${r.correct ? 'Correct' : (r.needs_review ? 'Review Required' : 'Incorrect')}</strong> — ${esc(r.feedback)}</div>
      ${r.rubric ? `<div style="margin-top:4px;"><strong>Rubric:</strong> ${esc(r.rubric)}</div>` : ''}
      ${r.explanation ? `<div style="margin-top:4px;"><strong>Explanation:</strong> ${esc(r.explanation)}</div>` : ''}
      ${extra}
    </div>`;
  }
  loadReviewBadge();
}
document.getElementById('btn-submit-quiz').addEventListener('click', submitQuiz);

async function loadReviewBadge() {
  try {
    const rev = await api('/api/review');
    const n = (rev.due_repetitions || []).length + (rev.wrong_answers || []).length;
    document.getElementById('review-badge').textContent = n > 0 ? `(${n})` : '';
  } catch {}
}

function renderReviewItem(item, prefix) {
  const q = item.question;
  const uid = `${prefix}_${item.topic_id}_${item.lesson_id}_${item.question_id}`.replace(/[^a-zA-Z0-9_]/g, '_');
  let retryUi = '';
  if (q && q.type === 'select_one') {
    retryUi = q.choices.map((c, ci) =>
      `<label class="q-choice"><input type="radio" name="rev_${uid}" value="${ci}" style="width:auto;margin-top:4px;" /><span>${esc(c)}</span></label>`
    ).join('') + `<button class="btn btn-sm btn-primary" style="margin-top:6px;" onclick="retryReview('${esc(item.topic_id)}','${esc(item.lesson_id)}','${esc(item.question_id)}','${uid}','select_one')">Check</button>`;
  } else if (q && (q.type === 'fill_blank' || q.type === 'short_text' || q.type === 'explain')) {
    retryUi = `<div class="row-gap" style="margin-top:8px;"><input type="text" id="rev_in_${uid}" placeholder="Retry your answer..." /><button class="btn btn-sm btn-primary" onclick="retryReview('${esc(item.topic_id)}','${esc(item.lesson_id)}','${esc(item.question_id)}','${uid}','text')">Check</button></div>`;
  }
  return `<div class="card" style="background:var(--surface-2); margin-top:10px;">
    <div class="row-between">
      <div><strong>${esc(item.prompt)}</strong><div class="muted" style="font-size:0.8rem;">${esc(item.topic_id)} / ${esc(item.lesson_title)} · missed ${item.wrong_count}x · streak ${item.streak}${item.next_due ? ` · due ${item.next_due}` : ''}</div></div>
      <button class="btn btn-sm" onclick="openQuiz('${esc(item.topic_id)}','${esc(item.lesson_id)}')">Open Quiz</button>
    </div>
    ${retryUi}
    <div id="rev_fb_${uid}"></div>
  </div>`;
}

window.retryReview = async (topicId, lessonId, qid, uid, mode) => {
  let ans = '';
  if (mode === 'select_one') {
    const el = document.querySelector(`input[name="rev_${uid}"]:checked`);
    ans = el ? Number(el.value) : null;
  } else {
    ans = document.getElementById(`rev_in_${uid}`).value;
  }
  const res = await api('/api/review/answer', {
    method: 'POST',
    body: { topic_id: topicId, lesson_id: lessonId, question_id: qid, answer: ans },
  });
  document.getElementById(`rev_fb_${uid}`).innerHTML = `<div class="feedback ${res.correct ? 'fb-ok' : 'fb-bad'}">
    <strong>${res.correct ? 'Correct!' : 'Incorrect'}</strong> ${esc(res.feedback)}
    ${res.schedule?.next_due ? ` (Next review: ${esc(res.schedule.next_due)})` : (res.correct ? ' (Mastered!)' : '')}
  </div>`;
  loadReviewBadge();
};

async function loadReview() {
  const rev = await api('/api/review');
  document.getElementById('weak-topics-box').innerHTML = rev.weak_topics.length
    ? rev.weak_topics.map((t) => `<span class="badge b-warn" style="margin:3px;">${esc(t.topic_id)}: ${t.wrong_total} miss(es)</span>`).join('')
    : 'No weak topics yet.';
  document.getElementById('weak-tags-box').innerHTML = rev.weak_tags.length
    ? rev.weak_tags.map((t) => `<span class="badge b-warn" style="margin:3px;">#${esc(t.tag)}: ${t.wrong_count}</span>`).join('')
    : 'No weak tags yet.';
  document.getElementById('due-list').innerHTML = rev.due_repetitions.length
    ? rev.due_repetitions.map((x) => renderReviewItem(x, 'due')).join('')
    : 'No due repetitions today.';
  document.getElementById('wrong-list').innerHTML = rev.wrong_answers.length
    ? rev.wrong_answers.map((x) => renderReviewItem(x, 'wrong')).join('')
    : 'No wrong answers recorded yet.';
}

document.getElementById('btn-ai-weak-summary').addEventListener('click', async () => {
  const box = document.getElementById('review-ai-summary');
  box.style.display = 'block';
  box.innerHTML = `<div class="feedback fb-info" style="margin-bottom:14px;">Summarizing weak spots via provider: <strong>${esc(state.config.provider)}</strong>...</div>`;
  try {
    const res = await api('/api/ai/assist', { method: 'POST', body: { action: 'summarize_weak_spots' } });
    if (res.needs_remote_confirm) {
      box.innerHTML = `<div class="feedback fb-info" style="margin-bottom:14px;">${esc(res.error)} <button class="btn btn-sm btn-primary" onclick="confirmWeakSummary()">Confirm (${esc(res.provider)})</button></div>`;
      return;
    }
    box.innerHTML = `<div class="card"><strong>Weak-Spot Summary (${esc(res.provider)}${res.cached ? ' cached' : ''}):</strong><div class="md-body" style="margin-top:8px;">${renderMarkdown(res.text || res.error)}</div></div>`;
  } catch (e) {
    box.innerHTML = `<div class="feedback fb-bad" style="margin-bottom:14px;">${esc(e.message)}</div>`;
  }
});
window.confirmWeakSummary = async () => {
  const box = document.getElementById('review-ai-summary');
  const res = await api('/api/ai/assist', { method: 'POST', body: { action: 'summarize_weak_spots', confirm_remote: true } });
  box.innerHTML = `<div class="card"><strong>Weak-Spot Summary (${esc(res.provider)}):</strong><div class="md-body" style="margin-top:8px;">${renderMarkdown(res.text || res.error)}</div></div>`;
};

document.getElementById('btn-preview-pack').addEventListener('click', async () => {
  const source = document.getElementById('import-source').value.trim();
  const box = document.getElementById('import-result');
  const instBtn = document.getElementById('btn-install-pack');
  instBtn.disabled = true;
  if (!source) { box.innerHTML = '<div class="feedback fb-bad">Enter a folder path or GitHub URL first.</div>'; return; }
  box.innerHTML = '<div class="feedback fb-info">Validating pack...</div>';
  try {
    const res = await api('/api/pack/preview', { method: 'POST', body: { source } });
    const s = res.summary || {};
    instBtn.disabled = !res.valid;
    box.innerHTML = `<div class="card">
      <div class="row-between"><h3>${esc(s.title || '(Unnamed pack)')}</h3><span class="badge ${res.valid ? 'b-done' : 'b-err'}">${res.valid ? 'VALID PACK' : 'INVALID'}</span></div>
      <div class="muted" style="margin:6px 0;">ID: <code>${esc(s.id)}</code> · Author: ${esc(s.author)} · License: ${esc(s.license)} · Level: ${esc(s.level)} · ~${s.estimated_hours || 0}h</div>
      <div class="muted">Lessons: ${s.lesson_count || 0} · Quizzes: ${s.quiz_count || 0} (${s.question_count || 0} questions)</div>
      ${(res.errors || []).length ? `<div class="feedback fb-bad"><strong>Errors:</strong><ul>${res.errors.map((e) => `<li>${esc(e)}</li>`).join('')}</ul></div>` : ''}
      ${(res.warnings || []).length ? `<div class="feedback fb-info"><strong>Warnings:</strong><ul>${res.warnings.map((w) => `<li>${esc(w)}</li>`).join('')}</ul></div>` : ''}
    </div>`;
  } catch (e) {
    box.innerHTML = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
  }
});

document.getElementById('btn-install-pack').addEventListener('click', async () => {
  const source = document.getElementById('import-source').value.trim();
  const overwrite = document.getElementById('import-overwrite').checked;
  const box = document.getElementById('import-result');
  try {
    const res = await api('/api/pack/install', { method: 'POST', body: { source, overwrite } });
    if (res.installed) {
      box.innerHTML = `<div class="feedback fb-ok">Installed pack <strong>${esc(res.summary.title)}</strong> into <code>${esc(res.dest)}</code>. Existing progress was preserved.</div>`;
      loadTopics();
    } else {
      box.innerHTML = `<div class="feedback fb-bad">${(res.errors || []).map(esc).join('<br>')}</div>`;
    }
  } catch (e) {
    box.innerHTML = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
  }
});

// Provider modal
const modal = document.getElementById('provider-modal');
document.getElementById('provider-pill').addEventListener('click', () => {
  document.getElementById('cfg-provider').value = state.config.provider;
  document.getElementById('cfg-model').value = state.config.model || '';
  document.getElementById('cfg-command').value = state.config.command || '';
  document.getElementById('cfg-endpoint').value = state.config.endpoint || '';
  document.getElementById('cfg-allow-remote').checked = !!state.config.allow_remote;
  document.getElementById('cfg-status').textContent = '';
  modal.classList.add('open');
});
document.getElementById('btn-close-modal').addEventListener('click', () => modal.classList.remove('open'));
document.getElementById('btn-save-cfg').addEventListener('click', async () => {
  try {
    const saved = await api('/api/config', {
      method: 'POST',
      body: {
        provider: document.getElementById('cfg-provider').value,
        model: document.getElementById('cfg-model').value,
        command: document.getElementById('cfg-command').value,
        endpoint: document.getElementById('cfg-endpoint').value,
        allow_remote: document.getElementById('cfg-allow-remote').checked,
      },
    });
    state.config = saved;
    await loadConfig();
    document.getElementById('cfg-status').textContent = 'Saved!';
  } catch (e) {
    document.getElementById('cfg-status').textContent = e.message;
  }
});

document.getElementById('btn-refresh-topics').addEventListener('click', loadTopics);
document.getElementById('btn-refresh-review').addEventListener('click', loadReview);

loadConfig().then(() => { loadTopics(); loadReviewBadge(); });
</script>
</body>
</html>
"""


def _find_topic_and_lesson(topics: list[dict], topic_id: str, lesson_id: str) -> tuple[dict | None, dict | None, int]:
    for t in topics:
        if t["id"] == topic_id:
            for idx, ls in enumerate(t["lessons"]):
                if ls["lesson_id"] == lesson_id:
                    return t, ls, idx
    return None, None, -1


def make_handler(vault_dir: str, learn_dir_override: str | None = None):
    class AilearnHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            pass

        def _send_json(self, code: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, code: int, html: str) -> None:
            body = html.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 2_000_000:
                return {}
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else {}
            except ValueError:
                return {}

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/" or path == "/index.html":
                self._send_html(200, INDEX_HTML)
                return

            if path == "/api/config":
                self._send_json(200, ailearn_core.load_ailearn_config())
                return

            if path == "/api/topics":
                learn_dir, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                safe_topics = []
                for t in topics:
                    safe_topics.append(
                        {
                            "id": t["id"],
                            "title": t["title"],
                            "author": t["author"],
                            "version": t["version"],
                            "license": t["license"],
                            "level": t["level"],
                            "description": t["description"],
                            "estimated_hours": t["estimated_hours"],
                            "done_count": t["done_count"],
                            "total_count": t["total_count"],
                            "next_lesson_id": t["next_lesson_id"],
                            "next_lesson_title": t["next_lesson_title"],
                            "lessons": [
                                {
                                    "id": ls["id"],
                                    "lesson_id": ls["lesson_id"],
                                    "title": ls["title"],
                                    "state": ls["state"],
                                    "score_label": ls["score_label"],
                                    "has_quiz": ls["has_quiz"],
                                    "question_count": len(ls["questions"]),
                                    "ext": ls["ext"],
                                }
                                for ls in t["lessons"]
                            ],
                        }
                    )
                self._send_json(200, {"learn_dir": learn_dir, "topics": safe_topics})
                return

            if path == "/api/lesson":
                tid = (qs.get("topic") or [""])[0]
                lid = (qs.get("lesson") or [""])[0]
                learn_dir, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                topic, ls, idx = _find_topic_and_lesson(topics, tid, lid)
                if not topic or not ls:
                    self._send_json(404, {"error": "Lesson not found"})
                    return
                if ls["state"] == "LOCKED":
                    self._send_json(403, {"error": f"Lesson '{ls['title']}' is locked. Pass the previous lesson quiz first."})
                    return

                prev_ls = topic["lessons"][idx - 1] if idx > 0 else None
                next_ls = topic["lessons"][idx + 1] if idx + 1 < len(topic["lessons"]) else None
                notes = ailearn_core.get_lesson_notes(learn_dir, tid, lid, notes_file_path=ls.get("notes_file"))
                study_md = local_ai_kb.strip_quiz_section(ls["raw"]) if ls["ext"] == ".md" else ""
                self._send_json(
                    200,
                    {
                        "topic_id": tid,
                        "topic_title": topic["title"],
                        "lesson_id": lid,
                        "title": ls["title"],
                        "state": ls["state"],
                        "is_pdf": ls["ext"] == ".pdf",
                        "study_md": study_md,
                        "has_quiz": ls["has_quiz"],
                        "notes": notes,
                        "prev_lesson_id": prev_ls["lesson_id"] if prev_ls else None,
                        "next_lesson_id": next_ls["lesson_id"] if next_ls else None,
                        "next_locked": bool(next_ls and next_ls["state"] == "LOCKED"),
                    },
                )
                return

            if path == "/api/pdf":
                tid = (qs.get("topic") or [""])[0]
                lid = (qs.get("lesson") or [""])[0]
                _, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                _, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                if not ls or ls["ext"] != ".pdf" or not os.path.isfile(ls["abs_path"]):
                    self._send_json(404, {"error": "PDF not found"})
                    return
                if ls["state"] == "LOCKED":
                    self._send_json(403, {"error": "Lesson is locked"})
                    return
                with open(ls["abs_path"], "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            if path == "/api/quiz":
                tid = (qs.get("topic") or [""])[0]
                lid = (qs.get("lesson") or [""])[0]
                _, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                topic, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                if not topic or not ls:
                    self._send_json(404, {"error": "Lesson not found"})
                    return
                if ls["state"] == "LOCKED":
                    self._send_json(403, {"error": "Lesson is locked"})
                    return
                self._send_json(
                    200,
                    {
                        "topic_id": tid,
                        "lesson_id": lid,
                        "lesson_title": ls["title"],
                        "pass_threshold": ls["pass_threshold"],
                        "questions": [ailearn_core.sanitize_question_for_client(q) for q in ls["questions"]],
                    },
                )
                return

            if path == "/api/review":
                rev = ailearn_core.get_review_summary(vault_dir, learn_dir_override)
                self._send_json(200, rev)
                return

            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            body = self._read_json_body()

            if path == "/api/config":
                try:
                    saved = ailearn_core.save_ailearn_config(body)
                    self._send_json(200, saved)
                except ValueError as e:
                    self._send_json(400, {"error": str(e)})
                return

            if path == "/api/notes":
                tid = str(body.get("topic_id") or "")
                lid = str(body.get("lesson_id") or "")
                learn_dir, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                _, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                if not ls:
                    self._send_json(404, {"error": "Lesson not found"})
                    return
                saved = ailearn_core.save_lesson_notes(
                    learn_dir,
                    tid,
                    lid,
                    str(body.get("notes_md") or ""),
                    list(body.get("confusing") or []),
                    notes_file_path=ls.get("notes_file"),
                )
                self._send_json(200, saved)
                return

            if path == "/api/code/run":
                tid = str(body.get("topic_id") or "")
                lid = str(body.get("lesson_id") or "")
                qid = str(body.get("question_id") or "")
                code = str(body.get("code") or "")
                _, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                _, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                if not ls or ls["state"] == "LOCKED":
                    self._send_json(404, {"error": "Lesson not found or locked"})
                    return
                q = next((x for x in ls["questions"] if x["id"] == qid), None)
                if not q:
                    self._send_json(404, {"error": "Question not found"})
                    return
                res = local_ai_kb.run_bun_code_tests(code, q)
                self._send_json(200, res)
                return

            if path == "/api/quiz/check":
                tid = str(body.get("topic_id") or "")
                lid = str(body.get("lesson_id") or "")
                answers = body.get("answers") or {}
                self_checked = body.get("self_checked") or {}
                learn_dir, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                topic, ls, idx = _find_topic_and_lesson(topics, tid, lid)
                if not topic or not ls:
                    self._send_json(404, {"error": "Lesson not found"})
                    return
                if ls["state"] == "LOCKED":
                    self._send_json(403, {"error": "Lesson is locked"})
                    return

                results = []
                outcomes = []
                score = 0
                for q in ls["questions"]:
                    qid = q["id"]
                    ans = answers.get(qid)
                    graded = ailearn_core.grade_question_deterministic(q, ans)
                    if graded.get("needs_review") and qid in self_checked:
                        graded["correct"] = bool(self_checked[qid])
                        graded["needs_review"] = False
                        graded["feedback"] = "Marked covered." if graded["correct"] else "Marked missed — added to Review."
                    if graded["correct"]:
                        score += 1
                    results.append({"question_id": qid, **graded})
                    outcomes.append(
                        {
                            "question_id": qid,
                            "prompt": q["prompt"],
                            "tags": q.get("tags") or [],
                            "correct": bool(graded["correct"]),
                            "user_answer": json.dumps(ans) if isinstance(ans, (list, dict)) else str(ans or ""),
                        }
                    )

                total = len(ls["questions"])
                passed = total > 0 and (score / total) >= ls["pass_threshold"]
                summary = ailearn_core.record_quiz_attempt(
                    learn_dir, tid, lid, score, total, passed, outcomes, today=date.today()
                )
                unlocked = None
                if passed and idx + 1 < len(topic["lessons"]):
                    nxt = topic["lessons"][idx + 1]
                    unlocked = {"lesson_id": nxt["lesson_id"], "title": nxt["title"]}
                self._send_json(
                    200,
                    {
                        **summary,
                        "results": results,
                        "unlocked_lesson": unlocked,
                    },
                )
                return

            if path == "/api/review/answer":
                tid = str(body.get("topic_id") or "")
                lid = str(body.get("lesson_id") or "")
                qid = str(body.get("question_id") or "")
                ans = body.get("answer")
                learn_dir, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                _, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                if not ls:
                    self._send_json(404, {"error": "Lesson not found"})
                    return
                q = next((x for x in ls["questions"] if x["id"] == qid), None)
                if not q:
                    self._send_json(404, {"error": "Question not found"})
                    return
                graded = ailearn_core.grade_question_deterministic(q, ans)
                sched = ailearn_core.record_single_review_outcome(
                    learn_dir,
                    tid,
                    lid,
                    qid,
                    q["prompt"],
                    q.get("tags") or [],
                    bool(graded["correct"]),
                    str(ans or ""),
                    today=date.today(),
                )
                self._send_json(200, {**graded, "schedule": sched})
                return

            if path == "/api/ai/assist":
                action = str(body.get("action") or "")
                confirm_remote = bool(body.get("confirm_remote", False))
                cfg = ailearn_core.load_ailearn_config()
                if cfg["provider"] == "none":
                    self._send_json(400, {"error": "AI provider is set to 'none'. Open AI settings in the top-right to enable local or another provider."})
                    return
                try:
                    if action == "grade_text":
                        tid = str(body.get("topic_id") or "")
                        lid = str(body.get("lesson_id") or "")
                        qid = str(body.get("question_id") or "")
                        user_ans = str(body.get("user_answer") or "")
                        _, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                        _, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                        q = next((x for x in (ls["questions"] if ls else []) if x["id"] == qid), None)
                        if not ls or not q:
                            self._send_json(404, {"error": "Question not found"})
                            return
                        excerpt = local_ai_kb.strip_quiz_section(ls["raw"])[:1500] if ls["ext"] == ".md" else ""
                        res = ailearn_core.grade_text_with_provider(
                            q, user_ans, lesson_excerpt=excerpt, cfg=cfg, confirm_remote=confirm_remote
                        )
                        self._send_json(200, res)
                        return

                    if action == "summarize_weak_spots":
                        rev = ailearn_core.get_review_summary(vault_dir, learn_dir_override)
                        lines = [
                            f"- [{x['topic_id']}/{x['lesson_id']}] {x['prompt']} (missed {x['wrong_count']}x, tags: {', '.join(x['tags'])})"
                            for x in rev["wrong_answers"][:20]
                        ]
                        if not lines:
                            self._send_json(200, {"ok": True, "provider": cfg["provider"], "text": "No weak spots recorded yet."})
                            return
                        res = ailearn_core.call_ai_provider(
                            "Summarize my weak spots and give a focused 3-bullet study plan:\n" + "\n".join(lines),
                            system_prompt="You are a concise study coach. Focus only on the listed missed questions.",
                            task_type="summarize_weak_spots",
                            scope_id="review",
                            cfg=cfg,
                            confirm_remote=confirm_remote,
                        )
                        self._send_json(200, res)
                        return

                    self._send_json(400, {"error": f"Unknown AI assist action '{action}'"})
                except ailearn_core.ProviderPrivacyError as e:
                    self._send_json(200, {"ok": False, "needs_remote_confirm": True, "provider": cfg["provider"], "error": str(e)})
                return

            if path == "/api/pack/preview":
                src = str(body.get("source") or "").strip()
                if not src:
                    self._send_json(400, {"error": "Missing 'source'"})
                    return
                res = ailearn_core.preview_pack_source(src)
                self._send_json(200, res)
                return

            if path == "/api/pack/install":
                src = str(body.get("source") or "").strip()
                overwrite = bool(body.get("overwrite", False))
                if not src:
                    self._send_json(400, {"error": "Missing 'source'"})
                    return
                res = ailearn_core.install_pack(src, vault_dir, learn_dir_override, overwrite_files=overwrite)
                self._send_json(200, res)
                return

            self._send_json(404, {"error": "Not found"})

    return AilearnHandler


def create_server(
    vault_dir: str,
    learn_dir_override: str | None = None,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    if not local_ai_kb.is_loopback_host(host):
        raise ValueError(f"Refusing to bind ailearn webapp to non-loopback host '{host}'. Use 127.0.0.1.")
    handler = make_handler(vault_dir, learn_dir_override)
    return ThreadingHTTPServer((host, port), handler)


def serve_webapp(
    vault_dir: str,
    learn_dir_override: str | None = None,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
) -> None:
    server = create_server(vault_dir, learn_dir_override=learn_dir_override, host=host, port=port)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}/"
    print(f"ailearn local webapp running at {url} (loopback-only; Ctrl-C to stop)")
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped ailearn webapp.", file=sys.stderr)
    finally:
        server.server_close()
