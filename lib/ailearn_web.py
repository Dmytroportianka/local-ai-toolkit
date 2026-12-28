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
<meta name="color-scheme" content="light dark" />
<title>ailearn — Local Study Compendium</title>
<style>
  /* =====================================================================
     REALISTIC OLD-BOOK TOME THEME (inspired by antique illuminated field guides)
     Strong yellowish/orange aged parchment in light mode;
     Automatically adapts to machine dark mode via prefers-color-scheme
     ===================================================================== */
  :root {
    color-scheme: light dark;
    /* Study Desk & Worn Leather Hardcover */
    --desk-bg: #2e2218;
    --desk-vignette: radial-gradient(ellipse at 50% 30%, #4b3828 0%, #2c2016 58%, #18100a 100%);
    --cover-bg: linear-gradient(145deg, #4b2b15 0%, #311a0b 48%, #211006 100%);
    --cover-border: #6f4220;
    --cover-trim: rgba(218, 165, 86, 0.36);

    /* Weathered Tea-Stained Yellowish-Orange Parchment */
    --page-base: #ebd5a4;
    --page-warm: #e2c487;
    --page-edge: #c79e5e;
    --page-left-bg:
      radial-gradient(ellipse at 0% 0%, rgba(132, 84, 30, 0.28) 0%, transparent 42%),
      radial-gradient(ellipse at 0% 100%, rgba(132, 84, 30, 0.30) 0%, transparent 45%),
      radial-gradient(ellipse at 100% 50%, rgba(78, 42, 10, 0.24) 0%, transparent 32%),
      linear-gradient(90deg, #cda260 0%, #e1be80 3.5%, #edd6a6 14%, #f1ddb2 52%, #ebd29f 86%, #d0a462 96.5%, #8f632b 100%);
    --page-right-bg:
      radial-gradient(ellipse at 100% 0%, rgba(132, 84, 30, 0.28) 0%, transparent 42%),
      radial-gradient(ellipse at 100% 100%, rgba(132, 84, 30, 0.30) 0%, transparent 45%),
      radial-gradient(ellipse at 0% 50%, rgba(78, 42, 10, 0.24) 0%, transparent 32%),
      linear-gradient(90deg, #8f632b 0%, #d0a462 3.5%, #ebd29f 14%, #f1ddb2 48%, #edd6a6 86%, #e1be80 96.5%, #cda260 100%);
    --page-single-bg:
      radial-gradient(ellipse at 100% 0%, rgba(132, 84, 30, 0.22) 0%, transparent 40%),
      radial-gradient(ellipse at 100% 100%, rgba(132, 84, 30, 0.26) 0%, transparent 42%),
      linear-gradient(90deg, #9f7036 0%, #d7ae6e 3%, #eed8a9 11%, #f1ddb2 88%, #d7ae6e 97%, #c49654 100%);

    /* Layered Fanned Page Edges (like a thick bound tome) */
    --stack-light: #e2c48c;
    --stack-mid: #c69f61;
    --stack-dark: #8e6632;

    /* Ink, Filigree & Warm Accents (WCAG AA/AAA tuned for heavy reading) */
    --surface: rgba(255, 245, 218, 0.48);
    --surface-2: rgba(212, 168, 100, 0.28);
    --border: rgba(114, 68, 24, 0.30);
    --border-strong: rgba(114, 68, 24, 0.56);
    --filigree: rgba(118, 72, 26, 0.42);
    --text: #241307;
    --text-body: #2c1809;
    --muted: #543415;
    --accent: #7c2d06;
    --accent-2: #9b3e0a;
    --btn-primary-fg: #fbf0d9;
    --btn-stamp-bg: #6e2409;
    --btn-stamp-hover: #581b05;
    --btn-stamp-border: #3d1203;
    --btn-stamp-inner: rgba(251, 240, 217, 0.34);
    --btn-ghost-bg: rgba(114, 68, 24, 0.05);
    --btn-ghost-hover: rgba(124, 45, 6, 0.13);
    --accent-soft: rgba(124, 45, 6, 0.12);
    --pip-gold: radial-gradient(circle at 35% 30%, #ffe38f 0%, #dfa02c 55%, #9c6010 100%);
    --pip-ring: rgba(118, 72, 26, 0.55);
    --green: #17491e;
    --green-bg: rgba(23, 73, 30, 0.12);
    --yellow: #6d3a04;
    --yellow-bg: rgba(109, 58, 4, 0.13);
    --red: #7a180d;
    --red-bg: rgba(122, 24, 13, 0.12);
    --code-bg: rgba(102, 58, 18, 0.11);
    --code-text: #381805;
    --ribbon: linear-gradient(180deg, #a63416 0%, #7a210a 100%);
    --shadow-book: 0 32px 72px rgba(10, 5, 1, 0.65), 0 10px 24px rgba(10, 5, 1, 0.42);
    --topbar-bg: rgba(34, 20, 10, 0.92);
    --topbar-text: #f7e3ba;
    --topbar-muted: #cca978;
    --ruled-line: rgba(132, 82, 30, 0.18);
    --tab-bg: linear-gradient(90deg, #b88c50 0%, #d4b074 18%, #dfbe87 68%, #d2ab6d 100%);
    --tab-bg-hover: linear-gradient(90deg, #c69a5c 0%, #dfc088 18%, #e9ce9a 68%, #deb97e 100%);
    --tab-bg-active: linear-gradient(90deg, #e1be80 0%, #ecd4a4 24%, #f1ddb2 100%);
    --tab-border: rgba(102, 60, 18, 0.52);
    --tab-text: #2e1909;
    --tab-text-active: #201004;
    --tab-inset-shadow: inset 7px 0 9px -5px rgba(56, 26, 4, 0.55);

    /* Physical Open-Book SVG Palette (Light — Aged Yellow-Orange Parchment) */
    --svg-leather-1: #5a3519;
    --svg-leather-2: #3a1f0c;
    --svg-leather-3: #200f04;
    --svg-leather-edge: #7c4c26;
    --svg-brass: #b5853b;
    --svg-stack-1: #7e592d;
    --svg-stack-2: #a57a44;
    --svg-stack-3: #c79d60;
    --svg-stack-4: #dcb97e;
    --svg-stack-5: #e9cc95;
    --svg-stack-line: rgba(68, 36, 10, 0.42);
    --svg-page-edge-l: #d4ac6a;
    --svg-page-mid-l: #f0dbae;
    --svg-page-hi-l: #f6e6c2;
    --svg-page-valley-l: #e2c287;
    --svg-page-crease: #573413;
    --svg-page-valley-r: #dab87a;
    --svg-page-hi-r: #f8e9c7;
    --svg-page-mid-r: #efdaac;
    --svg-page-edge-r: #d4ac6a;
    --svg-stain: rgba(134, 82, 26, 0.18);
    --svg-mottle-opacity: 0.10;
    --svg-grain-opacity: 0.07;
    --svg-flourish: #6b421c;
    --svg-headband-a: #982b12;
    --svg-headband-b: #d8a346;

    --serif: "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, Cambria, "Times New Roman", serif;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  }

  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) {
      --desk-bg: #0c0906;
      --desk-vignette: radial-gradient(ellipse at 50% 28%, #1e150d 0%, #100b07 58%, #070503 100%);
      --cover-bg: linear-gradient(145deg, #2d1b0d 0%, #1b0f07 52%, #110904 100%);
      --cover-border: #523217;
      --cover-trim: rgba(226, 166, 78, 0.30);

      /* Candlelit Aged Amber-Parchment Dark Mode */
      --page-base: #261c11;
      --page-warm: #20170e;
      --page-edge: #171009;
      --page-left-bg:
        radial-gradient(ellipse at 0% 0%, rgba(8, 4, 1, 0.42) 0%, transparent 42%),
        radial-gradient(ellipse at 0% 100%, rgba(8, 4, 1, 0.44) 0%, transparent 45%),
        radial-gradient(ellipse at 100% 50%, rgba(0, 0, 0, 0.45) 0%, transparent 32%),
        linear-gradient(90deg, #191109 0%, #24190f 4%, #2b1f13 18%, #2e2215 54%, #251a0f 86%, #181008 96%, #0b0603 100%);
      --page-right-bg:
        radial-gradient(ellipse at 100% 0%, rgba(8, 4, 1, 0.42) 0%, transparent 42%),
        radial-gradient(ellipse at 100% 100%, rgba(8, 4, 1, 0.44) 0%, transparent 45%),
        radial-gradient(ellipse at 0% 50%, rgba(0, 0, 0, 0.45) 0%, transparent 32%),
        linear-gradient(90deg, #0b0603 0%, #181008 4%, #251a0f 14%, #2e2215 46%, #2b1f13 82%, #24190f 96%, #191109 100%);
      --page-single-bg:
        radial-gradient(ellipse at 100% 0%, rgba(8, 4, 1, 0.36) 0%, transparent 40%),
        linear-gradient(90deg, #0f0904 0%, #1d140b 4%, #2b1f13 14%, #261c11 90%, #181008 100%);

      --stack-light: #3d2b19;
      --stack-mid: #2a1d10;
      --stack-dark: #150d07;

      --surface: rgba(54, 38, 22, 0.56);
      --surface-2: rgba(74, 52, 29, 0.48);
      --border: rgba(226, 166, 86, 0.24);
      --border-strong: rgba(226, 166, 86, 0.46);
      --filigree: rgba(226, 166, 86, 0.30);
      --text: #f5e4c0;
      --text-body: #e8d2a8;
      --muted: #c8aa7e;
      --accent: #f0a24a;
      --accent-2: #f4b354;
      --btn-primary-fg: #1c0f04;
      --btn-stamp-bg: #d89b44;
      --btn-stamp-hover: #e4ab56;
      --btn-stamp-border: #8c5c19;
      --btn-stamp-inner: rgba(28, 15, 4, 0.28);
      --btn-ghost-bg: rgba(226, 166, 86, 0.06);
      --btn-ghost-hover: rgba(240, 162, 74, 0.16);
      --accent-soft: rgba(240, 162, 74, 0.16);
      --pip-gold: radial-gradient(circle at 35% 30%, #fff0b8 0%, #f0b142 52%, #a86414 100%);
      --pip-ring: rgba(226, 166, 86, 0.5);
      --green: #92d484;
      --green-bg: rgba(146, 212, 132, 0.14);
      --yellow: #f4bd5a;
      --yellow-bg: rgba(244, 189, 90, 0.15);
      --red: #f6937b;
      --red-bg: rgba(246, 147, 123, 0.15);
      --code-bg: rgba(10, 6, 3, 0.64);
      --code-text: #f6cb89;
      --ribbon: linear-gradient(180deg, #b8491f 0%, #7d2c0e 100%);
      --shadow-book: 0 34px 78px rgba(0, 0, 0, 0.82), 0 10px 28px rgba(0, 0, 0, 0.6);
      --topbar-bg: rgba(20, 13, 7, 0.94);
      --topbar-text: #f5dfb4;
      --topbar-muted: #b99463;
      --ruled-line: rgba(226, 165, 85, 0.12);
      --tab-bg: linear-gradient(90deg, #160e07 0%, #24190e 22%, #2c1f12 72%, #251a0f 100%);
      --tab-bg-hover: linear-gradient(90deg, #1b1209 0%, #2d1f12 22%, #362617 72%, #2d2013 100%);
      --tab-bg-active: linear-gradient(90deg, #24190f 0%, #2e2215 35%, #342618 100%);
      --tab-border: rgba(214, 158, 82, 0.34);
      --tab-text: #dec293;
      --tab-text-active: #f8e9ca;
      --tab-inset-shadow: inset 8px 0 10px -4px rgba(0, 0, 0, 0.78);

      /* Physical Open-Book SVG Palette (Candlelit Dark Amber-Parchment) */
      --svg-leather-1: #301c0e;
      --svg-leather-2: #1c1007;
      --svg-leather-3: #0d0703;
      --svg-leather-edge: #5a381b;
      --svg-brass: #966c2f;
      --svg-stack-1: #160e07;
      --svg-stack-2: #22160c;
      --svg-stack-3: #2e1f12;
      --svg-stack-4: #3a2717;
      --svg-stack-5: #45301c;
      --svg-stack-line: rgba(6, 3, 1, 0.72);
      --svg-page-edge-l: #1a1109;
      --svg-page-mid-l: #2b1f13;
      --svg-page-hi-l: #332517;
      --svg-page-valley-l: #1c130a;
      --svg-page-crease: #060301;
      --svg-page-valley-r: #170f07;
      --svg-page-hi-r: #352718;
      --svg-page-mid-r: #2a1e12;
      --svg-page-edge-r: #1a1109;
      --svg-stain: rgba(6, 3, 1, 0.48);
      --svg-mottle-opacity: 0.14;
      --svg-grain-opacity: 0.09;
      --svg-flourish: #b48448;
      --svg-headband-a: #8c2c12;
      --svg-headband-b: #b88432;
    }
  }

  :root[data-theme="dark"] {
    --desk-bg: #0c0906;
    --desk-vignette: radial-gradient(ellipse at 50% 28%, #1e150d 0%, #100b07 58%, #070503 100%);
    --cover-bg: linear-gradient(145deg, #2d1b0d 0%, #1b0f07 52%, #110904 100%);
    --cover-border: #523217;
    --cover-trim: rgba(226, 166, 78, 0.30);
    --page-base: #261c11;
    --page-warm: #20170e;
    --page-edge: #171009;
    --page-left-bg:
      radial-gradient(ellipse at 0% 0%, rgba(8, 4, 1, 0.42) 0%, transparent 42%),
      radial-gradient(ellipse at 0% 100%, rgba(8, 4, 1, 0.44) 0%, transparent 45%),
      radial-gradient(ellipse at 100% 50%, rgba(0, 0, 0, 0.45) 0%, transparent 32%),
      linear-gradient(90deg, #191109 0%, #24190f 4%, #2b1f13 18%, #2e2215 54%, #251a0f 86%, #181008 96%, #0b0603 100%);
    --page-right-bg:
      radial-gradient(ellipse at 100% 0%, rgba(8, 4, 1, 0.42) 0%, transparent 42%),
      radial-gradient(ellipse at 100% 100%, rgba(8, 4, 1, 0.44) 0%, transparent 45%),
      radial-gradient(ellipse at 0% 50%, rgba(0, 0, 0, 0.45) 0%, transparent 32%),
      linear-gradient(90deg, #0b0603 0%, #181008 4%, #251a0f 14%, #2e2215 46%, #2b1f13 82%, #24190f 96%, #191109 100%);
    --page-single-bg:
      radial-gradient(ellipse at 100% 0%, rgba(8, 4, 1, 0.36) 0%, transparent 40%),
      linear-gradient(90deg, #0f0904 0%, #1d140b 4%, #2b1f13 14%, #261c11 90%, #181008 100%);
    --stack-light: #3d2b19;
    --stack-mid: #2a1d10;
    --stack-dark: #150d07;
    --surface: rgba(54, 38, 22, 0.56);
    --surface-2: rgba(74, 52, 29, 0.48);
    --border: rgba(226, 166, 86, 0.24);
    --border-strong: rgba(226, 166, 86, 0.46);
    --filigree: rgba(226, 166, 86, 0.30);
    --text: #f5e4c0;
    --text-body: #e8d2a8;
    --muted: #c8aa7e;
    --accent: #f0a24a;
    --accent-2: #f4b354;
    --btn-primary-fg: #1c0f04;
    --btn-stamp-bg: #d89b44;
    --btn-stamp-hover: #e4ab56;
    --btn-stamp-border: #8c5c19;
    --btn-stamp-inner: rgba(28, 15, 4, 0.28);
    --btn-ghost-bg: rgba(226, 166, 86, 0.06);
    --btn-ghost-hover: rgba(240, 162, 74, 0.16);
    --accent-soft: rgba(240, 162, 74, 0.16);
    --pip-gold: radial-gradient(circle at 35% 30%, #fff0b8 0%, #f0b142 52%, #a86414 100%);
    --pip-ring: rgba(226, 166, 86, 0.5);
    --green: #92d484;
    --green-bg: rgba(146, 212, 132, 0.14);
    --yellow: #f4bd5a;
    --yellow-bg: rgba(244, 189, 90, 0.15);
    --red: #f6937b;
    --red-bg: rgba(246, 147, 123, 0.15);
    --code-bg: rgba(10, 6, 3, 0.64);
    --code-text: #f6cb89;
    --ribbon: linear-gradient(180deg, #b8491f 0%, #7d2c0e 100%);
    --shadow-book: 0 34px 78px rgba(0, 0, 0, 0.82), 0 10px 28px rgba(0, 0, 0, 0.6);
    --topbar-bg: rgba(20, 13, 7, 0.94);
    --topbar-text: #f5dfb4;
    --topbar-muted: #b99463;
    --ruled-line: rgba(226, 165, 85, 0.12);
    --tab-bg: linear-gradient(90deg, #160e07 0%, #24190e 22%, #2c1f12 72%, #251a0f 100%);
    --tab-bg-hover: linear-gradient(90deg, #1b1209 0%, #2d1f12 22%, #362617 72%, #2d2013 100%);
    --tab-bg-active: linear-gradient(90deg, #24190f 0%, #2e2215 35%, #342618 100%);
    --tab-border: rgba(214, 158, 82, 0.34);
    --tab-text: #dec293;
    --tab-text-active: #f8e9ca;
    --tab-inset-shadow: inset 8px 0 10px -4px rgba(0, 0, 0, 0.78);
    --svg-leather-1: #301c0e;
    --svg-leather-2: #1c1007;
    --svg-leather-3: #0d0703;
    --svg-leather-edge: #5a381b;
    --svg-brass: #966c2f;
    --svg-stack-1: #160e07;
    --svg-stack-2: #22160c;
    --svg-stack-3: #2e1f12;
    --svg-stack-4: #3a2717;
    --svg-stack-5: #45301c;
    --svg-stack-line: rgba(6, 3, 1, 0.72);
    --svg-page-edge-l: #1a1109;
    --svg-page-mid-l: #2b1f13;
    --svg-page-hi-l: #332517;
    --svg-page-valley-l: #1c130a;
    --svg-page-crease: #060301;
    --svg-page-valley-r: #170f07;
    --svg-page-hi-r: #352718;
    --svg-page-mid-r: #2a1e12;
    --svg-page-edge-r: #1a1109;
    --svg-stain: rgba(6, 3, 1, 0.48);
    --svg-mottle-opacity: 0.14;
    --svg-grain-opacity: 0.09;
    --svg-flourish: #b48448;
    --svg-headband-a: #8c2c12;
    --svg-headband-b: #b88432;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; }
  body {
    font-family: var(--serif);
    background: var(--desk-bg);
    background-image: var(--desk-vignette);
    background-attachment: fixed;
    color: var(--text);
    line-height: 1.68;
    height: 100dvh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  a { color: var(--accent); text-decoration: underline; text-decoration-color: rgba(191, 83, 21, 0.4); text-underline-offset: 2px; }
  a:hover { color: var(--accent-2); }
  button, input, textarea, select { font-family: inherit; }

  /* =====================================================================
     BOOK STAGE & PHYSICAL PAGE-EDGE INDEX TABS
     Slim aged-paper index tabs tucked directly into the right page stack,
     overlapping the leather cover rim just like real book divider tabs.
     On narrow mobile screens (< 680px), they tuck along the top page edge.
     ===================================================================== */
  .book-stage {
    flex: 1;
    min-height: 0;
    width: 100%;
    max-width: 1460px;
    margin: 0 auto;
    padding: 16px 34px 18px 22px;
    display: flex;
    flex-direction: row;
    align-items: stretch;
  }

  .book-cover {
    position: relative;
    z-index: 4;
    flex: 1;
    min-width: 0;
    min-height: 0;
    display: flex;
    flex-direction: column;
    background: var(--cover-bg);
    border: 1px solid var(--cover-border);
    border-radius: 6px;
    padding: 10px 14px 14px;
    box-shadow: var(--shadow-book);
  }
  /* Subtle embossed antique leather edge tooling */
  .book-cover::before {
    content: "";
    position: absolute; inset: 4px;
    border: 1px solid var(--cover-trim);
    border-radius: 4px;
    pointer-events: none;
  }

  /* Slim vertical aged-paper tabs tucked right into the fanned right page edge */
  .notebook-bookmarks {
    position: absolute;
    top: 32px;
    left: calc(100% - 14px);
    z-index: 12;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
    pointer-events: none;
  }
  .bookmark-tab {
    pointer-events: auto;
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
    writing-mode: vertical-rl;
    text-orientation: mixed;
    width: 30px;
    padding: 15px 4px 15px 6px;
    background: var(--tab-bg);
    color: var(--tab-text);
    border: 1px solid var(--tab-border);
    border-left: none;
    border-right: 3px solid var(--tab-ink, var(--accent));
    border-radius: 0 5px 5px 0;
    font-family: var(--serif);
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    white-space: nowrap;
    cursor: pointer;
    box-shadow:
      var(--tab-inset-shadow),
      3px 2px 7px rgba(14, 6, 1, 0.34);
    transition: width 0.16s ease, transform 0.16s ease, background 0.16s ease, box-shadow 0.16s ease;
  }
  .bookmark-tab:hover {
    background: var(--tab-bg-hover);
    transform: translateX(3px);
    box-shadow:
      var(--tab-inset-shadow),
      4px 3px 9px rgba(14, 6, 1, 0.42);
  }
  /* Active tab merges seamlessly with the open right parchment sheet */
  .bookmark-tab.active {
    z-index: 16;
    width: 36px;
    margin-left: -2px;
    padding: 17px 5px 17px 8px;
    background: var(--tab-bg-active);
    color: var(--tab-text-active);
    border-right: 4px solid var(--tab-ink, var(--accent));
    transform: translateX(0);
    box-shadow:
      4px 3px 10px rgba(14, 6, 1, 0.42),
      0 1px 2px rgba(14, 6, 1, 0.24);
  }

  /* Muted archival ink edge-stripes (subtle book-divider color coding) */
  .bm-topics { --tab-ink: #8e3609; }
  .bm-lesson { --tab-ink: #9d6312; }
  .bm-review { --tab-ink: #355224; }

  /* Dynamic Quiz Question Bookmark Tabs (nested directly below Lesson, visible ONLY in Quiz) */
  .quiz-bookmarks-group {
    display: none;
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
    margin: 2px 0 4px;
    pointer-events: none;
  }
  .quiz-bookmarks-group.open { display: flex; }
  .bookmark-tab.bm-quiz-q {
    --tab-ink: var(--border-strong);
    font-family: var(--mono);
    font-size: 0.74rem;
    letter-spacing: 0.04em;
    padding: 9px 4px 9px 6px;
  }
  .bookmark-tab.bm-quiz-q.active { padding: 11px 5px 11px 11px; }
  .bookmark-tab.bm-quiz-q.is-answered { --tab-ink: var(--accent); }
  .bookmark-tab.bm-quiz-q.is-ok { --tab-ink: var(--green); }
  .bookmark-tab.bm-quiz-q.is-bad { --tab-ink: var(--red); }
  .bookmark-tab.bm-quiz-q.is-review { --tab-ink: var(--yellow); }

  /* Very narrow phones: compact paper index tabs tucked along top edge of page */
  @media (max-width: 679px) {
    .book-stage {
      padding: 34px 8px 10px;
    }
    .notebook-bookmarks {
      top: -28px;
      left: 12px;
      right: 12px;
      flex-direction: row;
      flex-wrap: nowrap;
      align-items: flex-end;
      gap: 4px;
    }
    .quiz-bookmarks-group {
      flex-direction: row;
      align-items: flex-end;
      margin-top: 0;
      margin-left: 6px;
      gap: 3px;
    }
    .bookmark-tab.bm-quiz-q,
    .bookmark-tab.bm-quiz-q.active { padding: 5px 8px 7px; }
    .bookmark-tab {
      writing-mode: horizontal-tb;
      width: auto;
      padding: 5px 11px 7px;
      border: 1px solid var(--tab-border);
      border-bottom: none;
      border-top: 3px solid var(--tab-ink, var(--accent));
      border-radius: 5px 5px 0 0;
      font-size: 0.78rem;
      letter-spacing: 0.02em;
      box-shadow:
        inset 0 -5px 7px -4px rgba(34, 15, 3, 0.45),
        0 -2px 6px rgba(14, 6, 1, 0.28);
    }
    .bookmark-tab:hover { transform: translateY(-2px); }
    .bookmark-tab.active {
      width: auto;
      margin-left: 0;
      margin-bottom: -2px;
      padding: 6px 12px 9px;
      border-top: 4px solid var(--tab-ink, var(--accent));
      transform: translateY(0);
      box-shadow: 0 -3px 8px rgba(14, 6, 1, 0.34);
    }
  }

  /* Physical Open-Book 3D Arched SVG Backdrop (shown on wide spreads >= 1020px) */
  .book-physical-svg {
    display: none;
  }

  /* Decorative crimson-orange silk bookmark ribbon at center spine (wide screens) */
  .book-ribbon {
    display: none;
  }

  /* Screen container */
  .screen { display: none; position: relative; z-index: 4; }
  .screen.active {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
  }

  /* Two-page book spread (single page scrolls inside cover on smaller screens) */
  .book-spread {
    position: relative;
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    border-radius: 6px;
    overflow-y: auto;
    overflow-x: hidden;
    scrollbar-width: thin;
    scrollbar-color: var(--border-strong) transparent;
    background: var(--page-single-bg);
    box-shadow:
      /* Layered fanned paper pages on right edge */
      2px 0 0 0 var(--stack-light),
      3px 0 0 0 var(--stack-dark),
      5px 0 0 0 var(--stack-light),
      6px 0 0 0 var(--stack-mid),
      8px 0 0 0 var(--stack-light),
      9px 0 0 0 var(--stack-dark),
      11px 0 0 0 var(--stack-mid),
      0 6px 18px rgba(0, 0, 0, 0.36);
  }

  /* Subtle fibrous paper grain overlay across pages (100% inline offline SVG) */
  .book-spread::after {
    content: "";
    position: absolute; inset: 0;
    pointer-events: none;
    opacity: 0.08;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.78' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  }

  .book-page {
    position: relative;
    z-index: 1;
    padding: 26px 24px 26px;
    min-width: 0;
    display: flex;
    flex-direction: column;
  }
  /* Delicate whisper-thin book margin rule (open toward the spine so pages feel continuous) */
  .book-page::before {
    content: "";
    position: absolute;
    inset: 14px 16px;
    border: 1px solid var(--filigree);
    border-radius: 2px;
    opacity: 0.45;
    pointer-events: none;
  }
  .book-page.page-right {
    border-top: 1px dashed var(--border);
  }

  /* Running book header & page folio footer */
  .page-running-head {
    flex-shrink: 0;
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    font-size: 0.72rem; letter-spacing: 0.14em; text-transform: uppercase;
    color: var(--muted);
    padding-bottom: 8px; margin-bottom: 10px;
    border-bottom: 1px solid rgba(114, 68, 24, 0.18);
  }
  .page-content {
    flex: 1;
    min-width: 0;
    min-height: 0;
    padding: 12px 6px 6px 2px;
  }
  .page-content::-webkit-scrollbar,
  .book-spread::-webkit-scrollbar { width: 7px; }
  .page-content::-webkit-scrollbar-track,
  .book-spread::-webkit-scrollbar-track { background: transparent; }
  .page-content::-webkit-scrollbar-thumb,
  .book-spread::-webkit-scrollbar-thumb {
    background: var(--border-strong);
    border-radius: 999px;
  }
  .page-folio {
    flex-shrink: 0;
    margin-top: 12px; padding-top: 8px;
    border-top: 1px solid rgba(114, 68, 24, 0.16);
    display: flex; align-items: center; justify-content: space-between;
    font-size: 0.82rem; font-style: italic; color: var(--muted);
  }

  /* WIDE SCREENS: True Arched 3D Open-Book Silhouette (Curved Gull-Wing Pages, Layered Stacks, Spine V-Notch) */
  @media (min-width: 1020px) {
    .book-stage { padding: 12px 46px 24px 20px; margin: 0 auto; }
    .book-cover {
      padding: 0;
      background: transparent;
      border: none;
      border-radius: 0;
      box-shadow: none;
    }
    .book-cover::before { display: none; }
    /* Lock active book spread 100% pixel-exact to the SVG open parchment outer corners:
       x: 48..1152 / 1200 (4.0% left/right), y: 22..726 / 760 (2.89% top, 4.47% bottom) */
    .screen.active {
      position: absolute;
      top: 2.89%;
      right: 4.0%;
      bottom: 4.47%;
      left: 4.0%;
    }
    .book-physical-svg {
      display: block;
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      z-index: 1;
      pointer-events: none;
      transform: translateZ(0);
      filter:
        drop-shadow(0 24px 36px rgba(8, 3, 0, 0.72))
        drop-shadow(0 6px 12px rgba(8, 3, 0, 0.52));
    }
    .notebook-bookmarks { left: calc(100% - 4.0%); top: 44px; z-index: 14; }
    .notebook-bookmarks .bookmark-tab { margin-left: 16px; width: 28px; }
    .notebook-bookmarks .bookmark-tab.active { margin-left: -1px; width: 45px; padding-left: 12px; }
    /* Subtle silk ribbon bookmark emerging naturally from the bottom spine V-notch */
    .book-ribbon {
      display: block;
      position: absolute;
      bottom: -18px; left: 50%; transform: translateX(-50%);
      width: 18px; height: 34px;
      background: var(--ribbon);
      clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 78%, 0 100%);
      box-shadow: 0 6px 12px rgba(0, 0, 0, 0.5);
      z-index: 10;
      pointer-events: none;
    }
    .book-spread {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      grid-template-rows: minmax(0, 1fr);
      gap: 0;
      height: 100%;
      overflow: visible;
      border-radius: 0;
      perspective: 2000px;
      background: transparent;
      box-shadow: none;
    }
    .book-spread::before,
    .book-spread::after { display: none; }
    .book-page {
      height: 100%;
      min-height: 0;
      overflow: hidden;
      background: transparent;
      will-change: transform;
    }
    .book-page::before { display: none; }
    /* Delicate hand-drawn botanical corner flourishes (aspect-locked, never stretched) */
    .book-page::after {
      content: "";
      position: absolute;
      inset: 8px 14px;
      pointer-events: none;
      opacity: 0.22;
      background-repeat: no-repeat;
      background-size: 52px 52px, 52px 52px;
    }
    .book-page.page-left::after {
      background-position: top left, bottom left;
      background-image:
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' fill='none' stroke='%238c5a28' stroke-width='1.35' stroke-linecap='round'%3E%3Cpath d='M6 48 C6 20 18 8 48 6'/%3E%3Cpath d='M12 34 C12 18 20 12 36 12'/%3E%3Cpath d='M10 10 C18 12 22 18 16 24 C12 20 12 14 10 10 Z' fill='%238c5a28' fill-opacity='0.22'/%3E%3Cpath d='M38 6 C42 10 40 15 34 15'/%3E%3Cpath d='M6 38 C10 42 15 40 15 34'/%3E%3Ccircle cx='18' cy='18' r='1.6' fill='%238c5a28'/%3E%3C/svg%3E"),
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' fill='none' stroke='%238c5a28' stroke-width='1.35' stroke-linecap='round'%3E%3Cg transform='translate(0,64) scale(1,-1)'%3E%3Cpath d='M6 48 C6 20 18 8 48 6'/%3E%3Cpath d='M12 34 C12 18 20 12 36 12'/%3E%3Cpath d='M10 10 C18 12 22 18 16 24 C12 20 12 14 10 10 Z' fill='%238c5a28' fill-opacity='0.22'/%3E%3Cpath d='M38 6 C42 10 40 15 34 15'/%3E%3Cpath d='M6 38 C10 42 15 40 15 34'/%3E%3Ccircle cx='18' cy='18' r='1.6' fill='%238c5a28'/%3E%3C/g%3E%3C/svg%3E");
    }
    .book-page.page-right::after {
      background-position: top right, bottom right;
      background-image:
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' fill='none' stroke='%238c5a28' stroke-width='1.35' stroke-linecap='round'%3E%3Cg transform='translate(64,0) scale(-1,1)'%3E%3Cpath d='M6 48 C6 20 18 8 48 6'/%3E%3Cpath d='M12 34 C12 18 20 12 36 12'/%3E%3Cpath d='M10 10 C18 12 22 18 16 24 C12 20 12 14 10 10 Z' fill='%238c5a28' fill-opacity='0.22'/%3E%3Cpath d='M38 6 C42 10 40 15 34 15'/%3E%3Cpath d='M6 38 C10 42 15 40 15 34'/%3E%3Ccircle cx='18' cy='18' r='1.6' fill='%238c5a28'/%3E%3C/g%3E%3C/svg%3E"),
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' fill='none' stroke='%238c5a28' stroke-width='1.35' stroke-linecap='round'%3E%3Cg transform='translate(64,64) scale(-1,-1)'%3E%3Cpath d='M6 48 C6 20 18 8 48 6'/%3E%3Cpath d='M12 34 C12 18 20 12 36 12'/%3E%3Cpath d='M10 10 C18 12 22 18 16 24 C12 20 12 14 10 10 Z' fill='%238c5a28' fill-opacity='0.22'/%3E%3Cpath d='M38 6 C42 10 40 15 34 15'/%3E%3Cpath d='M6 38 C10 42 15 40 15 34'/%3E%3Ccircle cx='18' cy='18' r='1.6' fill='%238c5a28'/%3E%3C/g%3E%3C/svg%3E");
    }
    .book-page .page-content {
      overflow-y: auto;
      overflow-x: hidden;
      padding: 10px 10px 8px 4px;
      scrollbar-width: thin;
      scrollbar-color: var(--border-strong) transparent;
    }
    .book-page.page-left {
      padding: 26px 58px 26px 36px;
      border-right: none;
    }
    .book-page.page-right {
      padding: 26px 36px 26px 58px;
      border-top: none;
      border-left: none;
    }
    /* Keep centered page numbers dead-center horizontally in each physical half-page */
    .book-page.page-left .page-folio { padding-left: 22px; padding-right: 0; }
    .book-page.page-right .page-folio { padding-left: 0; padding-right: 22px; }
  }

  @media (max-width: 600px) {
    .book-stage { padding: 4px 8px 10px; margin: 0 auto; }
    .book-cover { padding: 8px 10px 10px; border-radius: 10px; }
    .book-page { padding: 18px 16px 20px; }
  }

  /* Typography & Ornaments */
  h1 {
    font-family: var(--serif); font-size: 1.7rem; font-weight: 700;
    line-height: 1.25; color: var(--text); margin-bottom: 6px;
  }
  h2 { font-family: var(--serif); font-size: 1.28rem; font-weight: 700; color: var(--text); margin: 18px 0 8px; }
  h3 { font-family: var(--serif); font-size: 1.08rem; font-weight: 700; color: var(--text); margin: 14px 0 6px; }
  .muted { color: var(--muted); font-size: 0.92rem; }
  .ornament {
    text-align: center; color: var(--accent); opacity: 0.72;
    letter-spacing: 0.4em; font-size: 0.85rem; margin: 12px 0;
    user-select: none;
  }

  /* Engraved Parchment Callout Boxes (matte, flat-printed — no plastic web-card shadows) */
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 3px;
    padding: 15px 17px;
    margin-bottom: 14px;
    box-shadow: none;
  }
  /* Printed End-of-Chapter Colophon / Quiz Seal (looks typeset on the page, not a pasted widget) */
  .chapter-checkpoint {
    margin-top: 22px;
    padding: 16px 12px 18px;
    text-align: center;
    border-top: 3px double var(--border-strong);
    border-bottom: 3px double var(--border-strong);
  }
  .chapter-checkpoint-kicker {
    font-size: 0.72rem;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 4px;
  }
  .chapter-checkpoint h3 {
    margin: 0 0 5px;
    font-size: 1.18rem;
    color: var(--text);
  }
  .chapter-checkpoint p {
    margin: 0 0 14px;
    font-style: italic;
    font-size: 0.9rem;
    color: var(--muted);
  }
  /* Classic Book Chapter-List Accordion (Learning Volumes) */
  .toc-volume {
    border-bottom: 1px solid var(--border);
    padding: 4px 0;
  }
  .toc-volume:last-child { border-bottom: none; }
  .toc-vol-head {
    width: 100%;
    background: transparent;
    border: none;
    color: var(--text);
    padding: 11px 6px;
    display: flex;
    align-items: baseline;
    gap: 8px;
    text-align: left;
    cursor: pointer;
    border-radius: 5px;
    transition: background 0.15s ease;
  }
  .toc-vol-head:hover { background: var(--surface-2); }
  .toc-volume.open > .toc-vol-head { background: var(--accent-soft); }
  .toc-chevron {
    color: var(--accent);
    font-size: 0.78rem;
    width: 14px;
    flex-shrink: 0;
    transition: transform 0.18s ease;
    display: inline-block;
  }
  .toc-volume.open .toc-chevron { transform: rotate(90deg); }
  .toc-roman {
    font-family: var(--serif);
    font-variant: small-caps;
    color: var(--muted);
    font-size: 0.92rem;
    min-width: 24px;
    flex-shrink: 0;
  }
  .toc-vol-title {
    font-family: var(--serif);
    font-size: 1.08rem;
    font-weight: 700;
    color: var(--text);
  }
  .toc-vol-title.all-done {
    text-decoration: line-through;
    text-decoration-color: var(--green);
    opacity: 0.84;
  }
  .toc-leader {
    flex: 1;
    min-width: 16px;
    border-bottom: 1px dotted var(--border-strong);
    margin: 0 4px;
    transform: translateY(-4px);
    opacity: 0.75;
  }
  .toc-vol-count {
    font-family: var(--serif);
    font-style: italic;
    font-size: 0.86rem;
    color: var(--muted);
    white-space: nowrap;
  }
  .toc-vol-count.done { color: var(--green); font-style: normal; font-weight: 700; }

  .toc-chapters {
    display: none;
    padding: 4px 6px 12px 26px;
  }
  .toc-volume.open .toc-chapters { display: block; }

  .toc-chapter-row {
    width: 100%;
    background: transparent;
    border: none;
    color: var(--text-body);
    padding: 6px 8px;
    display: flex;
    align-items: baseline;
    gap: 8px;
    text-align: left;
    border-radius: 4px;
    cursor: pointer;
    font-family: var(--serif);
    font-size: 0.95rem;
    transition: background 0.12s ease;
  }
  .toc-chapter-row:hover:not(:disabled) { background: var(--surface-2); }
  .toc-chapter-row:disabled { cursor: not-allowed; opacity: 0.72; }
  .toc-chapter-row.is-done .toc-ch-title {
    text-decoration: line-through;
    text-decoration-thickness: 1.5px;
    text-decoration-color: var(--muted);
    color: var(--muted);
  }
  .toc-chapter-row.is-next .toc-ch-title {
    font-weight: 700;
    color: var(--text);
  }
  .toc-ch-mark {
    width: 18px;
    flex-shrink: 0;
    text-align: center;
    font-size: 0.9rem;
  }
  .toc-ch-mark.done { color: var(--green); font-weight: 700; }
  .toc-ch-mark.next { color: var(--accent); font-weight: 700; }
  .toc-ch-mark.locked { color: var(--muted); font-size: 0.78rem; }
  .toc-ch-num {
    font-family: var(--mono);
    font-size: 0.76rem;
    color: var(--muted);
    flex-shrink: 0;
  }
  .toc-ch-meta {
    font-family: var(--serif);
    font-style: italic;
    font-size: 0.8rem;
    color: var(--muted);
    white-space: nowrap;
  }

  /* Engraved Field-Guide Volume Plate (Right Page of Topics Spread) */
  .volume-plate {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 18px 14px 10px;
  }
  .volume-crest {
    width: 112px;
    height: 112px;
    margin-bottom: 14px;
    color: var(--filigree);
  }
  .volume-plate-title {
    font-family: var(--serif);
    font-size: 1.6rem;
    font-weight: 700;
    color: var(--text);
    margin-bottom: 6px;
  }
  .volume-plate-meta {
    font-style: italic;
    color: var(--muted);
    font-size: 0.9rem;
    margin-bottom: 14px;
  }
  .volume-plate-desc {
    max-width: 420px;
    color: var(--text-body);
    font-size: 0.96rem;
    margin-bottom: 18px;
  }
  /* Golden pip dots inspired by Wizard's Field Guide collection medallions */
  .pip-row {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    padding: 10px 16px;
    margin: 4px 0 16px;
    border-top: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
  }
  .pip {
    width: 13px;
    height: 13px;
    border-radius: 50%;
    border: 1.5px solid var(--pip-ring);
    background: transparent;
    transition: transform 0.15s ease;
  }
  .pip.filled {
    background: var(--pip-gold);
    border-color: var(--accent-2);
    box-shadow: 0 0 8px rgba(235, 168, 52, 0.55);
  }
  .pip.current {
    border-color: var(--accent);
    box-shadow: inset 0 0 0 2px var(--accent-soft);
    transform: scale(1.12);
  }
  .volume-next-box {
    width: 100%;
    max-width: 440px;
    background: var(--surface);
    border: 1px solid var(--border-strong);
    border-radius: 3px;
    padding: 14px 16px;
    text-align: left;
    margin-top: 6px;
  }

  /* Book-Native Controls: Hand-Inked Double-Rule Plates & Matte Archival Stamps */
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    background: var(--btn-ghost-bg); color: var(--text);
    border: 1px solid var(--border-strong);
    border-radius: 2px; padding: 7px 14px;
    font-family: var(--serif); font-size: 0.88rem; font-weight: 700;
    letter-spacing: 0.03em;
    cursor: pointer;
    box-shadow: inset 0 0 0 2px transparent;
    transition: background 0.14s ease, border-color 0.14s ease, color 0.14s ease, box-shadow 0.14s ease;
  }
  .btn:hover:not(:disabled) {
    border-color: var(--accent);
    background: var(--btn-ghost-hover);
    box-shadow: inset 0 0 0 2px var(--accent-soft);
  }
  .btn:active:not(:disabled) { transform: translateY(0.5px); }
  .btn:disabled { opacity: 0.42; cursor: not-allowed; }
  .btn-primary {
    background: var(--btn-stamp-bg);
    border: 1px solid var(--btn-stamp-border);
    color: var(--btn-primary-fg);
    font-variant: small-caps;
    letter-spacing: 0.07em;
    padding: 8px 18px;
    box-shadow: inset 0 0 0 2px var(--btn-stamp-inner);
  }
  .btn-primary:hover:not(:disabled) {
    background: var(--btn-stamp-hover);
    border-color: var(--btn-stamp-border);
    box-shadow: inset 0 0 0 2px var(--btn-stamp-inner);
  }
  .btn-danger { border-color: var(--red); color: var(--red); background: var(--red-bg); }
  .btn-sm { padding: 4px 10px; font-size: 0.82rem; }
  .btn-primary.btn-sm { padding: 5px 13px; font-size: 0.84rem; }

  /* Ink-stamp Badges */
  .badge {
    display: inline-block; font-family: var(--mono); font-size: 0.72rem; font-weight: 700;
    padding: 2px 7px; border-radius: 4px; border: 1px solid var(--border-strong);
    background: var(--surface-2); color: var(--muted);
  }
  .b-done { color: var(--green); border-color: var(--green); background: var(--green-bg); }
  .b-next { color: var(--accent); border-color: var(--accent); background: var(--accent-soft); }
  .b-locked { color: var(--muted); opacity: 0.76; }
  .b-warn { color: var(--yellow); border-color: var(--yellow); background: var(--yellow-bg); }
  .b-err { color: var(--red); border-color: var(--red); background: var(--red-bg); }

  .progress-bar {
    height: 7px; background: var(--code-bg); border-radius: 999px;
    overflow: hidden; margin: 9px 0 4px; border: 1px solid var(--border);
  }
  .progress-fill { height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }

  .lesson-row {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 10px 10px;
    border-bottom: 1px dotted var(--border-strong);
    transition: background 0.14s ease;
  }
  .lesson-row:last-child { border-bottom: none; }
  .lesson-row:hover { background: var(--surface-2); border-radius: 6px; }
  .lesson-row.locked { opacity: 0.58; }

  /* Classic Book Markdown Typography */
  .md-body { color: var(--text-body); font-size: 1.03rem; line-height: 1.76; }
  .md-body h1 {
    font-size: 1.75rem; margin: 0 0 14px; padding-bottom: 8px;
    border-bottom: 2px double var(--border-strong); color: var(--text);
  }
  .md-body h2 {
    font-size: 1.3rem; margin: 24px 0 10px; padding-bottom: 4px;
    border-bottom: 1px solid var(--border); color: var(--text);
  }
  .md-body h3 { font-size: 1.08rem; margin: 18px 0 6px; color: var(--accent); }
  .md-body p { margin: 10px 0; }
  .md-body ul, .md-body ol { padding-left: 24px; margin: 10px 0; }
  .md-body li { margin: 5px 0; }
  .md-body blockquote {
    border-left: 3px solid var(--accent);
    padding: 8px 14px; margin: 14px 0;
    background: var(--surface-2); color: var(--muted);
    font-style: italic; border-radius: 0 6px 6px 0;
  }
  .md-body code {
    font-family: var(--mono); font-size: 0.84em;
    background: var(--code-bg); color: var(--code-text);
    padding: 2px 5px; border-radius: 4px; border: 1px solid var(--border);
  }
  .md-body pre {
    background: var(--code-bg); border: 1px solid var(--border-strong);
    border-radius: 7px; padding: 12px 14px; overflow-x: auto; margin: 12px 0;
  }
  .md-body pre code { background: none; border: none; padding: 0; color: var(--code-text); }
  .md-body hr { border: none; border-top: 1px solid var(--border-strong); margin: 16px 0; }
  .md-body table {
    display: block; overflow-x: auto; max-width: 100%;
    border-collapse: collapse; margin: 12px 0; font-size: 0.9rem;
    background: var(--surface); border: 1px solid var(--border-strong);
  }
  .fullview-body table { display: table; width: 100%; }
  .md-body th, .md-body td {
    padding: 6px 9px; border: 1px solid var(--border); text-align: left; vertical-align: top;
  }
  .md-body th { background: var(--surface-2); font-weight: 700; color: var(--text); }
  .resume-banner {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    background: var(--accent-soft); border: 1px solid var(--accent);
    border-left: 4px solid var(--accent); border-radius: 6px;
    padding: 9px 12px; margin-bottom: 12px; font-size: 0.9rem;
  }

  /* Inputs & Ruled Notebook Marginalia */
  input[type="text"], input[type="url"], textarea, select {
    width: 100%;
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border-strong);
    border-radius: 6px;
    padding: 9px 11px;
    font-size: 0.94rem;
  }
  input[type="text"]:focus, textarea:focus, select:focus {
    outline: none; border-color: var(--accent);
    box-shadow: 0 0 0 2px var(--accent-soft);
  }
  /* Hand-Drawn Fountain-Pen Checkboxes & Radio Marks (adapts to Light & Dark ink via CSS mask) */
  input[type="checkbox"],
  input[type="radio"] {
    position: relative;
    appearance: none;
    -webkit-appearance: none;
    width: 22px !important;
    height: 22px !important;
    min-width: 22px;
    flex-shrink: 0;
    margin: 2px 0 0;
    padding: 0;
    background: transparent;
    border: none;
    cursor: pointer;
    vertical-align: middle;
  }
  input[type="checkbox"]:focus-visible,
  input[type="radio"]:focus-visible {
    outline: 1.5px dashed var(--accent);
    outline-offset: 2px;
    border-radius: 3px;
  }
  input[type="checkbox"]::before,
  input[type="checkbox"]::after,
  input[type="radio"]::before,
  input[type="radio"]::after {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    -webkit-mask-repeat: no-repeat;
    mask-repeat: no-repeat;
    -webkit-mask-position: center;
    mask-position: center;
    -webkit-mask-size: contain;
    mask-size: contain;
  }
  /* Hand-sketched ink box */
  input[type="checkbox"]::before {
    background-color: var(--muted);
    opacity: 0.85;
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.85' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4.2 5.4 C8.8 4.3 15.6 4.7 19.5 5.2 C20.1 9.6 19.7 14.9 19.1 19.2 C14.3 20.1 9.1 19.6 4.6 19.0 C4.1 14.3 4.6 9.8 4.2 5.4 Z'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.85' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4.2 5.4 C8.8 4.3 15.6 4.7 19.5 5.2 C20.1 9.6 19.7 14.9 19.1 19.2 C14.3 20.1 9.1 19.6 4.6 19.0 C4.1 14.3 4.6 9.8 4.2 5.4 Z'/%3E%3C/svg%3E");
    transition: background-color 0.14s ease, opacity 0.14s ease;
  }
  /* Sweeping hand-drawn quill checkmark */
  input[type="checkbox"]::after {
    background-color: var(--accent);
    transform: scale(0.45) rotate(-8deg);
    opacity: 0;
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5.2 12.5 C7.6 14.9 9.0 16.9 10.3 18.2 C13.2 13.2 16.8 8.2 21.6 3.5'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5.2 12.5 C7.6 14.9 9.0 16.9 10.3 18.2 C13.2 13.2 16.8 8.2 21.6 3.5'/%3E%3C/svg%3E");
    transition: transform 0.16s cubic-bezier(0.22, 1.35, 0.36, 1), opacity 0.12s ease;
  }
  /* Hand-sketched ink circle */
  input[type="radio"]::before {
    background-color: var(--muted);
    opacity: 0.85;
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.85' stroke-linecap='round'%3E%3Cpath d='M12.4 3.9 C17.1 3.7 20.4 7.4 20.1 12.2 C19.8 17.1 16.2 20.3 11.6 20.1 C6.8 19.8 3.7 16.3 3.9 11.6 C4.1 6.9 7.8 4.2 13.0 4.2'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.85' stroke-linecap='round'%3E%3Cpath d='M12.4 3.9 C17.1 3.7 20.4 7.4 20.1 12.2 C19.8 17.1 16.2 20.3 11.6 20.1 C6.8 19.8 3.7 16.3 3.9 11.6 C4.1 6.9 7.8 4.2 13.0 4.2'/%3E%3C/svg%3E");
    transition: background-color 0.14s ease, opacity 0.14s ease;
  }
  /* Organic hand-inked nib blot inside sketched radio circle */
  input[type="radio"]::after {
    background-color: var(--accent);
    transform: scale(0.35);
    opacity: 0;
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='%23000' d='M8.1 12.1 C7.9 9.2 10.5 7.5 13.2 7.9 C15.9 8.3 16.8 11.1 16.0 13.6 C15.0 16.2 11.6 16.8 9.4 15.3 C8.4 14.5 8.2 13.2 8.1 12.1 Z'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='%23000' d='M8.1 12.1 C7.9 9.2 10.5 7.5 13.2 7.9 C15.9 8.3 16.8 11.1 16.0 13.6 C15.0 16.2 11.6 16.8 9.4 15.3 C8.4 14.5 8.2 13.2 8.1 12.1 Z'/%3E%3C/svg%3E");
    transition: transform 0.16s cubic-bezier(0.22, 1.35, 0.36, 1), opacity 0.12s ease;
  }
  input[type="checkbox"]:hover::before,
  input[type="radio"]:hover::before,
  input[type="checkbox"]:checked::before,
  input[type="radio"]:checked::before {
    background-color: var(--accent);
    opacity: 1;
  }
  input[type="checkbox"]:checked::after {
    transform: scale(1) rotate(0deg);
    opacity: 1;
  }
  input[type="radio"]:checked::after {
    transform: scale(1);
    opacity: 1;
  }
  textarea.code-input {
    font-family: var(--mono); font-size: 0.84rem; min-height: 180px; tab-size: 2;
    background: var(--code-bg); color: var(--code-text);
  }
  textarea.notes-input {
    min-height: 220px;
    line-height: 28px;
    padding: 4px 12px;
    background-image: repeating-linear-gradient(
      to bottom,
      transparent 0px,
      transparent 27px,
      var(--ruled-line) 27px,
      var(--ruled-line) 28px
    );
    background-attachment: local;
  }

  /* Quiz Examination Page (typeset directly on parchment — minimal borders, no heavy boxes) */
  .q-card {
    background: transparent;
    border: none;
    border-radius: 3px;
    padding: 4px 6px 8px;
    margin-bottom: 8px;
  }
  .q-choice {
    display: flex; align-items: flex-start; gap: 11px;
    padding: 11px 10px; margin: 0;
    background: transparent;
    border: none;
    border-bottom: 1px dotted var(--border);
    border-radius: 2px;
    cursor: pointer;
    transition: background 0.14s ease, box-shadow 0.14s ease;
  }
  .q-choice:last-of-type { border-bottom-color: transparent; }
  .q-choice:hover { background: var(--btn-ghost-bg); }
  .q-choice:has(input:checked) {
    background: var(--accent-soft);
    box-shadow: inset 3px 0 0 var(--accent);
  }
  .quiz-seal-note {
    margin-top: auto;
    padding: 14px 2px 4px;
    border-top: 3px double var(--border-strong);
    background: transparent;
  }

  .quiz-header-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px dotted var(--border-strong);
  }

  #screen-quiz .book-page .page-content {
    display: flex; flex-direction: column;
  }
  #quiz-view, #quiz-right-view {
    flex: 1; min-height: 0; display: flex; flex-direction: column;
  }
  .quiz-code-workbench {
    flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 10px;
  }
  #screen-quiz .page-folio {
    justify-content: center;
    margin-top: 6px;
    padding-top: 4px;
    border-top: none;
  }
  .quiz-code-workbench textarea.code-input {
    flex: 1; min-height: 240px; resize: none; line-height: 1.5;
  }
  .quiz-open-tests {
    background: var(--code-bg); color: var(--code-text);
    border: 1px solid var(--border-strong); border-radius: 7px;
    padding: 10px 12px; font-family: var(--mono); font-size: 0.8rem;
    overflow: auto; max-height: 280px; margin-top: 6px;
  }

  /* Flying Silk Success Ribbon on Quiz Pass (Click or Enter -> Next Chapter) */
  .success-ribbon-overlay {
    display: none;
    position: fixed;
    inset: 0;
    z-index: 72;
    background: rgba(14, 7, 2, 0.44);
    backdrop-filter: blur(2px);
    align-items: center;
    justify-content: center;
    flex-direction: column;
    gap: 16px;
    padding: 20px;
  }
  .success-ribbon-overlay.open { display: flex; }
  .success-ribbon-btn {
    position: relative;
    display: flex;
    align-items: center;
    gap: 18px;
    max-width: min(740px, 92vw);
    padding: 20px 44px 20px 28px;
    border: 2px solid #e6b65c;
    border-radius: 6px;
    background: linear-gradient(135deg, #8e2410 0%, #a83214 45%, #7a1c0b 100%);
    color: #fff8e7;
    text-align: left;
    cursor: pointer;
    box-shadow:
      0 22px 54px rgba(0, 0, 0, 0.62),
      inset 0 1px 0 rgba(255, 232, 174, 0.45),
      inset 0 -2px 0 rgba(48, 10, 2, 0.45);
    animation: ribbonFlyIn 0.56s cubic-bezier(0.18, 0.96, 0.28, 1.06) forwards,
               ribbonFloat 2.8s ease-in-out 0.6s infinite;
    transition: filter 0.15s ease, transform 0.15s ease;
  }
  .success-ribbon-btn:hover { filter: brightness(1.08); }
  /* Swallowtail silk ribbon tails left & right */
  .success-ribbon-btn::before,
  .success-ribbon-btn::after {
    content: "";
    position: absolute;
    top: 14px;
    width: 44px;
    height: calc(100% - 10px);
    z-index: -1;
    background: linear-gradient(180deg, #681708 0%, #4b1005 100%);
    border: 1px solid rgba(230, 182, 92, 0.5);
  }
  .success-ribbon-btn::before {
    left: -34px;
    clip-path: polygon(0 0, 100% 0, 100% 100%, 0 100%, 16px 50%);
  }
  .success-ribbon-btn::after {
    right: -34px;
    clip-path: polygon(0 0, 100% 0, calc(100% - 16px) 50%, 100% 100%, 0 100%);
  }
  .ribbon-wax-seal {
    width: 54px;
    height: 54px;
    flex-shrink: 0;
    border-radius: 50%;
    background: radial-gradient(circle at 32% 28%, #ffe598 0%, #e0a032 58%, #9c6010 100%);
    color: #2b1303;
    font-size: 1.65rem;
    font-weight: 800;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.42), inset 0 0 0 2px rgba(255, 248, 224, 0.5);
  }
  .ribbon-copy { min-width: 0; }
  .ribbon-kicker {
    font-family: var(--mono);
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #ffe39e;
    margin-bottom: 3px;
  }
  .ribbon-title {
    font-family: var(--serif);
    font-size: 1.38rem;
    font-weight: 700;
    line-height: 1.25;
    color: #fffaf0;
  }
  .ribbon-hint {
    margin-top: 6px;
    font-family: var(--mono);
    font-size: 0.76rem;
    color: #f9dfb0;
    opacity: 0.92;
  }
  .ribbon-dismiss {
    background: rgba(24, 14, 6, 0.84);
    color: #f4dfc0;
    border: 1px solid rgba(230, 182, 92, 0.45);
    border-radius: 999px;
    padding: 6px 14px;
    font-size: 0.82rem;
    cursor: pointer;
  }
  .ribbon-dismiss:hover { background: rgba(44, 24, 10, 0.95); border-color: #e6b65c; }
  @keyframes ribbonFlyIn {
    0%   { opacity: 0; transform: translate3d(120px, -90px, 0) scale(0.76) rotate(-5deg); }
    72%  { opacity: 1; transform: translate3d(-6px, 4px, 0) scale(1.03) rotate(0.8deg); }
    100% { opacity: 1; transform: translate3d(0, 0, 0) scale(1) rotate(0deg); }
  }
  @keyframes ribbonFloat {
    0%, 100% { transform: translateY(0); }
    50%      { transform: translateY(-5px); }
  }
  @media (prefers-reduced-motion: reduce) {
    .success-ribbon-btn { animation: none !important; }
  }

  .feedback {
    margin-top: 10px; padding: 10px 14px;
    border-radius: 0 3px 3px 0; font-size: 0.92rem;
    border: none; border-left: 3px solid var(--border-strong);
  }
  .fb-ok { background: var(--green-bg); border-left-color: var(--green); color: var(--green); }
  .fb-bad { background: var(--red-bg); border-left-color: var(--red); color: var(--red); }
  .fb-info { background: var(--yellow-bg); border-left-color: var(--yellow); color: var(--text); }

  .row-between { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .row-gap { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .conf-item {
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    background: var(--surface-2); border: 1px solid var(--border);
    padding: 6px 10px; border-radius: 6px; margin-top: 6px; font-size: 0.88rem;
  }

  /* Modal */
  .modal-bg {
    display: none; position: fixed; inset: 0; background: rgba(16, 9, 3, 0.72); z-index: 50;
    align-items: center; justify-content: center; padding: 16px;
  }
  .modal-bg.open { display: flex; }
  .modal {
    background: var(--page-base);
    color: var(--text);
    border: 2px solid var(--cover-border);
    border-radius: 12px;
    padding: 22px; width: 100%; max-width: 540px;
    max-height: 88vh; overflow-y: auto;
    box-shadow: var(--shadow-book);
  }
  .modal.ask-modal { max-width: 660px; }
  .modal.fullview-modal { max-width: min(1160px, 94vw); max-height: 90vh; }
  .fullview-body { overflow: auto; max-height: calc(90vh - 96px); padding: 6px 4px; }
  .fullview-body pre { font-size: 0.94rem; line-height: 1.62; }
  .fullview-body table { font-size: 0.96rem; }
  .field { margin-bottom: 12px; }
  .field label { display: block; font-size: 0.85rem; color: var(--muted); margin-bottom: 4px; }

  /* Click-to-select Ask-AI & Copy-Context margin toolbar on passages and questions */
  .hover-block {
    position: relative;
    border-radius: 6px;
    transition: background 0.14s ease, box-shadow 0.14s ease;
  }
  .md-body .hover-block {
    padding: 2px 8px;
    margin: 0 -8px 10px -8px;
    cursor: pointer;
  }
  .md-body .hover-block > :first-child { margin-top: 0; }
  .md-body .hover-block > :last-child { margin-bottom: 0; }
  .md-body .hover-block.is-selected {
    background: var(--accent-soft);
    box-shadow: inset 3px 0 0 var(--accent);
  }
  .md-body .hover-block.has-confusing {
    box-shadow: inset 3px 0 0 var(--yellow);
    background: rgba(216, 132, 34, 0.08);
    padding-left: 24px;
  }
  .md-body .hover-block.has-confusing.is-selected {
    background: var(--accent-soft);
    box-shadow: inset 3px 0 0 var(--accent);
  }
  .confusing-pin {
    position: absolute;
    left: 6px;
    top: 6px;
    background: transparent;
    border: none;
    color: var(--accent);
    font-size: 0.82rem;
    line-height: 1;
    cursor: pointer;
    padding: 2px;
    opacity: 0.9;
    transition: transform 0.14s ease, opacity 0.14s ease;
  }
  .confusing-pin:hover { transform: scale(1.2); opacity: 1; }
  .q-card.hover-block.is-selected {
    background: var(--accent-soft);
    box-shadow: inset 3px 0 0 var(--accent);
  }
  .card.hover-block.is-selected {
    border-color: var(--accent);
    box-shadow: 0 0 0 2px var(--accent-soft);
  }
  .hover-actions {
    position: absolute;
    top: -13px;
    right: 6px;
    z-index: 12;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 3px 5px;
    border-radius: 999px;
    background: var(--page-base);
    border: 1px solid var(--border-strong);
    box-shadow: 0 4px 12px rgba(24, 10, 2, 0.28);
    opacity: 0;
    pointer-events: none;
    transform: translateY(3px);
    transition: opacity 0.14s ease, transform 0.14s ease;
  }
  .hover-block.is-selected > .hover-actions {
    opacity: 1;
    pointer-events: auto;
    transform: translateY(0);
  }
  .hover-pill-btn {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: var(--surface-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 2px 9px;
    font-family: var(--serif);
    font-size: 0.76rem;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.12s ease;
  }
  .hover-pill-btn:hover {
    background: var(--accent);
    border-color: var(--accent);
    color: var(--btn-primary-fg);
  }
  .hover-pill-btn.ask-btn {
    background: var(--btn-stamp-bg);
    border-color: var(--btn-stamp-border);
    color: var(--btn-primary-fg);
  }
  .hover-pill-btn.ask-btn:hover { background: var(--btn-stamp-hover); }
  .excerpt-box {
    background: var(--surface-2);
    border-left: 3px solid var(--accent);
    border-radius: 0 6px 6px 0;
    padding: 10px 12px;
    margin-bottom: 12px;
    font-size: 0.9rem;
    color: var(--text-body);
    max-height: 150px;
    overflow-y: auto;
    white-space: pre-wrap;
  }
  .preset-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .preset-chip {
    background: var(--surface-2);
    color: var(--text);
    border: 1px solid var(--border-strong);
    border-radius: 999px;
    padding: 4px 11px;
    font-size: 0.8rem;
    cursor: pointer;
  }
  .preset-chip:hover { border-color: var(--accent); background: var(--accent-soft); }
  .copy-toast {
    position: fixed;
    bottom: 20px;
    right: 22px;
    z-index: 80;
    background: var(--topbar-bg);
    color: var(--topbar-text);
    border: 1px solid var(--accent-2);
    border-radius: 8px;
    padding: 9px 15px;
    font-size: 0.86rem;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
    opacity: 0;
    pointer-events: none;
    transform: translateY(8px);
    transition: opacity 0.18s ease, transform 0.18s ease;
  }
  .copy-toast.show { opacity: 1; transform: translateY(0); }

  /* Paginated Lesson Book Mode (STRICT zero scrolling — overflow goes to next page!) */
  #screen-lesson .book-spread { overflow: hidden; }
  @media (min-width: 1020px) {
    #screen-lesson .book-spread { overflow: visible; }
  }
  #screen-lesson .book-page.page-left { flex: 1; height: 100%; min-height: 0; overflow: hidden; }
  #screen-lesson .page-content { overflow: hidden !important; }
  #screen-lesson .page-folio {
    justify-content: center;
    margin-top: 6px;
    padding-top: 4px;
    border-top: none;
  }

  /* Realistic 3D Hinged Parchment Leaf Flip Across the Center Spine
     NOTE: Never put CSS `filter` on `.page-flip-sheet` — `filter` flattens `preserve-3d`! */
  .page-flip-sheet {
    position: absolute;
    top: 0;
    bottom: 0;
    width: 50%;
    z-index: 30;
    pointer-events: none;
    transform-style: preserve-3d;
    -webkit-transform-style: preserve-3d;
    will-change: transform;
  }
  .page-flip-sheet.flip-next {
    left: 50%;
    transform-origin: left center;
    transform: translateZ(4px) rotateY(0deg);
  }
  .page-flip-sheet.flip-next.is-turning {
    animation: flipLeafNext 0.52s cubic-bezier(0.32, 0.06, 0.18, 1) forwards;
  }
  .page-flip-sheet.flip-prev {
    left: 0;
    transform-origin: right center;
    transform: translateZ(4px) rotateY(0deg);
  }
  .page-flip-sheet.flip-prev.is-turning {
    animation: flipLeafPrev 0.52s cubic-bezier(0.32, 0.06, 0.18, 1) forwards;
  }
  .page-flip-sheet.flip-single-next,
  .page-flip-sheet.flip-single-prev {
    left: 0;
    width: 100%;
    transform-origin: left center;
  }
  .page-flip-sheet.flip-single-next.is-turning {
    animation: flipSingleNext 0.42s cubic-bezier(0.32, 0.06, 0.18, 1) forwards;
  }
  .page-flip-sheet.flip-single-prev.is-turning {
    animation: flipSinglePrev 0.42s cubic-bezier(0.32, 0.06, 0.18, 1) forwards;
  }
  .page-flip-face {
    position: absolute;
    inset: 0;
    backface-visibility: hidden;
    -webkit-backface-visibility: hidden;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: 0 14px 36px rgba(14, 6, 1, 0.42);
  }
  .page-flip-face::after {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    opacity: 0;
  }
  .flip-next .page-flip-front,
  .flip-prev .page-flip-back {
    background: var(--page-right-bg);
    border-radius: 26% 2px 2px 22% / 12px 2px 2px 10px;
    padding: 26px 36px 26px 58px;
    box-shadow:
      inset 28px 0 36px -12px rgba(30, 13, 2, 0.36),
      0 14px 34px rgba(14, 6, 1, 0.36);
  }
  .flip-next .page-flip-back,
  .flip-prev .page-flip-front {
    background: var(--page-left-bg);
    border-radius: 2px 26% 22% 2px / 2px 12px 10px 2px;
    padding: 26px 58px 26px 36px;
    box-shadow:
      inset -26px 0 34px -12px rgba(34, 15, 3, 0.34),
      0 14px 34px rgba(14, 6, 1, 0.36);
  }
  .flip-next .page-flip-front .page-folio,
  .flip-prev .page-flip-back .page-folio { padding-left: 0; padding-right: 22px; }
  .flip-next .page-flip-back .page-folio,
  .flip-prev .page-flip-front .page-folio { padding-left: 22px; padding-right: 0; }
  .flip-single-next .page-flip-front,
  .flip-single-prev .page-flip-front {
    background: var(--page-single-bg);
    border-radius: 6px;
    padding: 26px 24px 26px;
  }
  .page-flip-back {
    transform: rotateY(180deg);
  }
  .is-turning .page-flip-front::after {
    background: linear-gradient(90deg, rgba(24, 10, 2, 0.30), rgba(24, 10, 2, 0.14));
    animation: flipShadeFront 0.52s ease-in-out forwards;
  }
  .is-turning .page-flip-back::after {
    background: linear-gradient(270deg, rgba(24, 10, 2, 0.30), rgba(24, 10, 2, 0.14));
    animation: flipShadeBack 0.52s ease-in-out forwards;
  }
  @keyframes flipLeafNext {
    0%   { transform: translateZ(4px) rotateY(0deg); }
    100% { transform: translateZ(4px) rotateY(-180deg); }
  }
  @keyframes flipLeafPrev {
    0%   { transform: translateZ(4px) rotateY(0deg); }
    100% { transform: translateZ(4px) rotateY(180deg); }
  }
  @keyframes flipSingleNext {
    0%   { transform: perspective(1600px) rotateY(0deg); opacity: 1; }
    85%  { opacity: 0.92; }
    100% { transform: perspective(1600px) rotateY(-102deg); opacity: 0; }
  }
  @keyframes flipSinglePrev {
    0%   { transform: perspective(1600px) rotateY(-102deg); opacity: 0.25; }
    100% { transform: perspective(1600px) rotateY(0deg); opacity: 1; }
  }
  @keyframes flipShadeFront {
    0%   { opacity: 0; }
    48%  { opacity: 0.85; }
    100% { opacity: 0; }
  }
  @keyframes flipShadeBack {
    0%   { opacity: 0; }
    52%  { opacity: 0.85; }
    100% { opacity: 0; }
  }
  @media (prefers-reduced-motion: reduce) {
    .page-flip-sheet { display: none !important; }
  }

  /* Interactive Curled Page Corners (grab corner with pointer to turn page) */
  .page-corner {
    position: absolute;
    bottom: 0;
    z-index: 18;
    width: 78px;
    height: 78px;
    border: none;
    background: transparent;
    padding: 0;
    cursor: pointer;
    overflow: hidden;
    outline: none;
  }
  .page-corner:disabled {
    opacity: 0;
    pointer-events: none;
  }
  .page-corner-prev { left: 0; }
  .page-corner-next { right: 0; }

  /* Underlying darker page peeking beneath the lifted corner */
  .page-corner::before {
    content: "";
    position: absolute;
    bottom: 0;
    width: 24px;
    height: 24px;
    transition: width 0.26s cubic-bezier(0.22, 1, 0.36, 1), height 0.26s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.2s ease;
    pointer-events: none;
  }
  .page-corner-next::before {
    right: 0;
    background: linear-gradient(315deg, var(--stack-dark) 0%, var(--stack-mid) 44%, rgba(0, 0, 0, 0.32) 50%, transparent 51%);
  }
  .page-corner-prev::before {
    left: 0;
    background: linear-gradient(45deg, var(--stack-dark) 0%, var(--stack-mid) 44%, rgba(0, 0, 0, 0.32) 50%, transparent 51%);
  }

  /* Curled parchment flap lifting up like picking the corner with a finger */
  .page-corner::after {
    content: "";
    position: absolute;
    bottom: 0;
    width: 24px;
    height: 24px;
    transition:
      width 0.26s cubic-bezier(0.22, 1, 0.36, 1),
      height 0.26s cubic-bezier(0.22, 1, 0.36, 1),
      box-shadow 0.26s ease,
      border-radius 0.26s ease;
    pointer-events: none;
  }
  .page-corner-next::after {
    right: 0;
    border-top-left-radius: 7px;
    background: linear-gradient(
      315deg,
      transparent 49.5%,
      rgba(68, 36, 10, 0.28) 50%,
      var(--page-base) 54%,
      var(--page-warm) 74%,
      var(--page-edge) 100%
    );
    box-shadow: -3px -3px 8px rgba(24, 10, 2, 0.28);
  }
  .page-corner-prev::after {
    left: 0;
    border-top-right-radius: 7px;
    background: linear-gradient(
      45deg,
      transparent 49.5%,
      rgba(68, 36, 10, 0.28) 50%,
      var(--page-base) 54%,
      var(--page-warm) 74%,
      var(--page-edge) 100%
    );
    box-shadow: 3px -3px 8px rgba(24, 10, 2, 0.28);
  }

  .page-corner:hover::before,
  .page-corner:focus-visible::before,
  .page-corner:hover::after,
  .page-corner:focus-visible::after {
    width: 66px;
    height: 66px;
  }
  .page-corner-next:hover::after,
  .page-corner-next:focus-visible::after {
    border-top-left-radius: 14px;
    box-shadow: -8px -8px 20px rgba(20, 8, 2, 0.42);
  }
  .page-corner-prev:hover::after,
  .page-corner-prev:focus-visible::after {
    border-top-right-radius: 14px;
    box-shadow: 8px -8px 20px rgba(20, 8, 2, 0.42);
  }
  .page-corner:active::before,
  .page-corner:active::after {
    width: 76px;
    height: 76px;
  }
  /* Top outer curled page corners (subtle at rest, lift smoothly on pointer hover) */
  .page-corner-top {
    bottom: auto;
    top: 0;
  }
  .page-corner-top::before,
  .page-corner-top::after {
    bottom: auto;
    top: 0;
    width: 14px;
    height: 14px;
    opacity: 0.55;
  }
  .page-corner-top.page-corner-next::before {
    background: linear-gradient(225deg, var(--stack-dark) 0%, var(--stack-mid) 44%, rgba(0, 0, 0, 0.32) 50%, transparent 51%);
  }
  .page-corner-top.page-corner-prev::before {
    background: linear-gradient(135deg, var(--stack-dark) 0%, var(--stack-mid) 44%, rgba(0, 0, 0, 0.32) 50%, transparent 51%);
  }
  .page-corner-top.page-corner-next::after {
    border-top-left-radius: 0;
    border-bottom-left-radius: 7px;
    background: linear-gradient(
      225deg,
      transparent 49.5%,
      rgba(68, 36, 10, 0.28) 50%,
      var(--page-base) 54%,
      var(--page-warm) 74%,
      var(--page-edge) 100%
    );
    box-shadow: -3px 3px 8px rgba(24, 10, 2, 0.26);
  }
  .page-corner-top.page-corner-prev::after {
    border-top-right-radius: 0;
    border-bottom-right-radius: 7px;
    background: linear-gradient(
      135deg,
      transparent 49.5%,
      rgba(68, 36, 10, 0.28) 50%,
      var(--page-base) 54%,
      var(--page-warm) 74%,
      var(--page-edge) 100%
    );
    box-shadow: 3px 3px 8px rgba(24, 10, 2, 0.26);
  }
  .page-corner-top:hover::before,
  .page-corner-top:focus-visible::before,
  .page-corner-top:hover::after,
  .page-corner-top:focus-visible::after {
    width: 66px;
    height: 66px;
    opacity: 1;
  }
  .page-corner-top.page-corner-next:hover::after,
  .page-corner-top.page-corner-next:focus-visible::after {
    border-top-left-radius: 0;
    border-bottom-left-radius: 14px;
    box-shadow: -8px 8px 20px rgba(20, 8, 2, 0.42);
  }
  .page-corner-top.page-corner-prev:hover::after,
  .page-corner-top.page-corner-prev:focus-visible::after {
    border-top-right-radius: 0;
    border-bottom-right-radius: 14px;
    box-shadow: 8px 8px 20px rgba(20, 8, 2, 0.42);
  }
  .page-corner-top:active::before,
  .page-corner-top:active::after {
    width: 76px;
    height: 76px;
  }
  .page-corner-hint {
    position: absolute;
    bottom: 6px;
    font-family: var(--serif);
    font-style: italic;
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--topbar-text);
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.7);
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.18s ease;
    z-index: 2;
  }
  .page-corner-top .page-corner-hint { bottom: auto; top: 6px; }
  .page-corner-next .page-corner-hint { right: 6px; }
  .page-corner-prev .page-corner-hint { left: 6px; }
  .page-corner:hover .page-corner-hint,
  .page-corner:focus-visible .page-corner-hint { opacity: 0.95; }

  /* Clickable Outer Page Margin Edge (between top & bottom corners — outside text column) */
  .page-edge-turn {
    position: absolute;
    top: 78px;
    bottom: 78px;
    width: 30px;
    z-index: 16;
    border: none;
    background: transparent;
    padding: 0;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    outline: none;
    transition: background 0.18s ease;
  }
  .page-edge-turn:disabled {
    opacity: 0;
    pointer-events: none;
  }
  .page-edge-turn-prev { left: 0; }
  .page-edge-turn-next { right: 0; }
  .page-edge-turn-prev:hover,
  .page-edge-turn-prev:focus-visible {
    background: linear-gradient(90deg, var(--accent-soft), transparent);
  }
  .page-edge-turn-next:hover,
  .page-edge-turn-next:focus-visible {
    background: linear-gradient(270deg, var(--accent-soft), transparent);
  }
  .page-edge-chevron {
    font-family: var(--serif);
    font-size: 1.35rem;
    line-height: 1;
    color: var(--muted);
    opacity: 0;
    transform: translateX(0);
    transition: opacity 0.18s ease, transform 0.18s ease;
    pointer-events: none;
  }
  .page-edge-turn:hover .page-edge-chevron,
  .page-edge-turn:focus-visible .page-edge-chevron {
    opacity: 0.85;
  }
  .page-edge-turn-prev:hover .page-edge-chevron { transform: translateX(-2px); }
  .page-edge-turn-next:hover .page-edge-chevron { transform: translateX(2px); }

  .mobile-only-inline { display: inline-flex; }
  .mobile-only-corner { display: block; }
  @media (max-width: 1019px) {
    #screen-lesson .book-page.page-right { display: none; }
  }
  @media (min-width: 1020px) {
    .mobile-only-inline { display: none !important; }
    .mobile-only-corner { display: none !important; }
  }
</style>
</head>
<body>
  <div class="book-stage">
    <div class="book-cover">
      <!-- Realistic Arched Open-Book Physical Silhouette (Hardcover Boards, Curved Layered Page Stacks, Gull-Wing Parchment, Woven Headband & Spine Valley) -->
      <svg class="book-physical-svg" viewBox="0 0 1200 760" preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <linearGradient id="leatherGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="var(--svg-leather-1)" />
            <stop offset="48%" stop-color="var(--svg-leather-2)" />
            <stop offset="100%" stop-color="var(--svg-leather-3)" />
          </linearGradient>
          <linearGradient id="spineLeatherGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="var(--svg-leather-3)" />
            <stop offset="35%" stop-color="var(--svg-leather-1)" />
            <stop offset="50%" stop-color="var(--svg-leather-2)" />
            <stop offset="65%" stop-color="var(--svg-leather-1)" />
            <stop offset="100%" stop-color="var(--svg-leather-3)" />
          </linearGradient>
          <linearGradient id="pageLeftGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="var(--svg-page-edge-l)" />
            <stop offset="4%" stop-color="var(--svg-page-mid-l)" />
            <stop offset="44%" stop-color="var(--svg-page-hi-l)" />
            <stop offset="86%" stop-color="var(--svg-page-mid-l)" />
            <stop offset="94%" stop-color="var(--svg-page-valley-l)" />
            <stop offset="100%" stop-color="var(--svg-page-crease)" />
          </linearGradient>
          <linearGradient id="pageRightGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="var(--svg-page-crease)" />
            <stop offset="6%" stop-color="var(--svg-page-valley-r)" />
            <stop offset="16%" stop-color="var(--svg-page-hi-r)" />
            <stop offset="68%" stop-color="var(--svg-page-mid-r)" />
            <stop offset="96%" stop-color="var(--svg-page-mid-r)" />
            <stop offset="100%" stop-color="var(--svg-page-edge-r)" />
          </linearGradient>
          <linearGradient id="spineValleyShade" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="var(--svg-page-crease)" stop-opacity="0" />
            <stop offset="22%" stop-color="var(--svg-page-crease)" stop-opacity="0.06" />
            <stop offset="42%" stop-color="var(--svg-page-crease)" stop-opacity="0.32" />
            <stop offset="50%" stop-color="var(--svg-page-crease)" stop-opacity="0.64" />
            <stop offset="58%" stop-color="var(--svg-page-crease)" stop-opacity="0.28" />
            <stop offset="78%" stop-color="var(--svg-page-crease)" stop-opacity="0.05" />
            <stop offset="100%" stop-color="var(--svg-page-crease)" stop-opacity="0" />
          </linearGradient>
          <radialGradient id="cornerStainTL" cx="0%" cy="0%" r="32%">
            <stop offset="0%" stop-color="var(--svg-stain)" />
            <stop offset="100%" stop-color="var(--svg-stain)" stop-opacity="0" />
          </radialGradient>
          <radialGradient id="cornerStainBL" cx="0%" cy="100%" r="32%">
            <stop offset="0%" stop-color="var(--svg-stain)" />
            <stop offset="100%" stop-color="var(--svg-stain)" stop-opacity="0" />
          </radialGradient>
          <radialGradient id="cornerStainTR" cx="100%" cy="0%" r="32%">
            <stop offset="0%" stop-color="var(--svg-stain)" />
            <stop offset="100%" stop-color="var(--svg-stain)" stop-opacity="0" />
          </radialGradient>
          <radialGradient id="cornerStainBR" cx="100%" cy="100%" r="32%">
            <stop offset="0%" stop-color="var(--svg-stain)" />
            <stop offset="100%" stop-color="var(--svg-stain)" stop-opacity="0" />
          </radialGradient>
          <pattern id="headbandWeave" width="8" height="8" patternUnits="userSpaceOnUse">
            <rect width="4" height="8" fill="var(--svg-headband-a)" />
            <rect x="4" width="4" height="8" fill="var(--svg-headband-b)" />
          </pattern>
          <filter id="parchmentMottle" x="0%" y="0%" width="100%" height="100%">
            <feTurbulence type="fractalNoise" baseFrequency="0.012 0.018" numOctaves="4" seed="7" result="cloud" />
            <feColorMatrix type="matrix" values="0.35 0 0 0 0.25  0.22 0 0 0 0.14  0.08 0 0 0 0.04  0 0 0 0.65 0" />
          </filter>
          <filter id="paperFiber" x="0%" y="0%" width="100%" height="100%">
            <feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="3" seed="19" />
            <feColorMatrix type="saturate" values="0" />
          </filter>
          <clipPath id="openSpreadClip">
            <path d="M 48 22 C 200 5, 455 2, 566 17 C 584 20, 595 26, 600 33 C 605 26, 616 20, 634 17 C 745 2, 1000 5, 1152 22 L 1152 726 C 1000 715, 745 712, 634 724 C 616 726, 605 732, 600 738 C 595 732, 584 726, 566 724 C 455 712, 200 715, 48 726 Z" />
          </clipPath>
        </defs>

        <!-- Worn Hardcover Leather Boards (peeking cleanly at outer sides, bottom & spine notches) -->
        <path d="M 8 24 Q 4 14 14 14 L 570 22 Q 600 28 630 22 L 1186 14 Q 1196 14 1192 24 L 1196 742 Q 1196 754 1184 754 L 632 752 Q 600 758 568 752 L 16 754 Q 4 754 4 742 Z"
              fill="url(#leatherGrad)" stroke="var(--svg-leather-edge)" stroke-width="1.5" />
        <!-- Recessed Curved Leather Spine Bridge -->
        <path d="M 566 20 Q 600 28 634 20 L 634 752 Q 600 760 566 752 Z" fill="url(#spineLeatherGrad)" />
        <!-- Subtle Aged Brass Corner Guards on Hardcover Boards -->
        <path d="M 4 46 L 4 22 Q 4 14 14 14 L 38 14 L 18 34 Z" fill="var(--svg-brass)" opacity="0.45" />
        <path d="M 1196 46 L 1196 22 Q 1196 14 1186 14 L 1162 14 L 1182 34 Z" fill="var(--svg-brass)" opacity="0.45" />
        <path d="M 4 716 L 4 742 Q 4 754 16 754 L 40 754 L 18 732 Z" fill="var(--svg-brass)" opacity="0.45" />
        <path d="M 1196 716 L 1196 742 Q 1196 754 1184 754 L 1160 754 L 1182 732 Z" fill="var(--svg-brass)" opacity="0.45" />

        <!-- Woven Bookbinder's Headband Peeking in Top & Bottom Spine V-Notches -->
        <path d="M 578 24 Q 600 15 622 24 L 620 35 Q 600 28 580 35 Z" fill="url(#headbandWeave)" opacity="0.9" />
        <path d="M 580 731 Q 600 738 620 731 L 622 745 Q 600 753 578 745 Z" fill="url(#headbandWeave)" opacity="0.9" />

        <!-- Thick 3D Stepped Fanned Page-Blocks (Left & Right & Curved Bottom Thickness) -->
        <!-- Layer 1 (deepest pages nearest the leather boards) -->
        <path d="M 16 32 C 175 18, 455 15, 588 34 L 588 744 C 455 734, 175 736, 16 744 Z" fill="var(--svg-stack-1)" stroke="var(--svg-stack-line)" stroke-width="1" />
        <path d="M 1184 32 C 1025 18, 745 15, 612 34 L 612 744 C 745 734, 1025 736, 1184 744 Z" fill="var(--svg-stack-1)" stroke="var(--svg-stack-line)" stroke-width="1" />
        <!-- Layer 2 -->
        <path d="M 22 30 C 180 15, 455 12, 591 33 L 591 742 C 455 730, 180 733, 22 740 Z" fill="var(--svg-stack-2)" stroke="var(--svg-stack-line)" stroke-width="1" />
        <path d="M 1178 30 C 1020 15, 745 12, 609 33 L 609 742 C 745 730, 1020 733, 1178 740 Z" fill="var(--svg-stack-2)" stroke="var(--svg-stack-line)" stroke-width="1" />
        <!-- Layer 3 -->
        <path d="M 28 28 C 185 12, 455 10, 594 33 L 594 741 C 455 726, 185 729, 28 737 Z" fill="var(--svg-stack-3)" stroke="var(--svg-stack-line)" stroke-width="1" />
        <path d="M 1172 28 C 1015 12, 745 10, 606 33 L 606 741 C 745 726, 1015 729, 1172 737 Z" fill="var(--svg-stack-3)" stroke="var(--svg-stack-line)" stroke-width="1" />
        <!-- Layer 4 -->
        <path d="M 35 26 C 190 10, 455 7, 596 33 L 596 740 C 455 722, 190 725, 35 734 Z" fill="var(--svg-stack-4)" stroke="var(--svg-stack-line)" stroke-width="0.9" />
        <path d="M 1165 26 C 1010 10, 745 7, 604 33 L 604 740 C 745 722, 1010 725, 1165 734 Z" fill="var(--svg-stack-4)" stroke="var(--svg-stack-line)" stroke-width="0.9" />
        <!-- Layer 5 (just underneath the top open leaf) -->
        <path d="M 41 24 C 195 7, 455 4, 598 33 L 598 739 C 455 717, 195 720, 41 730 Z" fill="var(--svg-stack-5)" stroke="var(--svg-stack-line)" stroke-width="0.85" />
        <path d="M 1159 24 C 1005 7, 745 4, 602 33 L 602 739 C 745 717, 1005 720, 1159 730 Z" fill="var(--svg-stack-5)" stroke="var(--svg-stack-line)" stroke-width="0.85" />

        <!-- Top Open Spread — Left & Right Gull-Wing Arched Parchment Pages -->
        <path d="M 48 22 C 200 5, 455 2, 566 17 C 584 20, 595 26, 600 33 L 600 738 C 595 732, 584 726, 566 724 C 455 712, 200 715, 48 726 Z"
              fill="url(#pageLeftGrad)" stroke="var(--svg-stack-line)" stroke-width="0.8" />
        <path d="M 600 33 C 605 26, 616 20, 634 17 C 745 2, 1000 5, 1152 22 L 1152 726 C 1000 715, 745 712, 634 724 C 616 726, 605 732, 600 738 Z"
              fill="url(#pageRightGrad)" stroke="var(--svg-stack-line)" stroke-width="0.8" />

        <!-- Clipped Aging, Tea-Stained Corners, Organic Mottling, Paper Grain & Concave Spine Valley -->
        <g clip-path="url(#openSpreadClip)">
          <rect x="48" y="0" width="1104" height="750" filter="url(#parchmentMottle)" opacity="var(--svg-mottle-opacity)" />
          <rect x="48" y="0" width="1104" height="750" filter="url(#paperFiber)" opacity="var(--svg-grain-opacity)" />
          <rect x="48" y="0" width="552" height="380" fill="url(#cornerStainTL)" />
          <rect x="48" y="370" width="552" height="380" fill="url(#cornerStainBL)" />
          <rect x="600" y="0" width="552" height="380" fill="url(#cornerStainTR)" />
          <rect x="600" y="370" width="552" height="380" fill="url(#cornerStainBR)" />
          <!-- Deep Soft Concave Center Spine Gully (confined tightly to the binding gutter) -->
          <rect x="546" y="0" width="108" height="750" fill="url(#spineValleyShade)" />
          <line x1="600" y1="30" x2="600" y2="740" stroke="var(--svg-page-crease)" stroke-width="1.2" opacity="0.55" />
        </g>
      </svg>
      <div class="book-ribbon" aria-hidden="true"></div>

      <!-- ============================================================
           SCREEN 1: TOPICS (Left: Book Chapter-List Accordion | Right: Field Guide Plate)
           ============================================================ -->
      <section class="screen active" id="screen-topics">
        <div class="book-spread">
          <div class="book-page page-left">
            <div class="page-running-head">
              <span>Field Guide · Contents</span>
              <span>Learning Volumes</span>
            </div>
            <div class="page-content">
              <div class="row-between" style="margin-bottom:6px;">
                <div>
                  <h1>Table of Contents</h1>
                  <div class="muted" id="vault-subtitle">Loading vault...</div>
                </div>
                <div class="row-gap">
                  <button class="btn btn-sm" id="btn-open-import" type="button" title="Import a learning pack from a folder or GitHub URL">+ Import</button>
                  <button class="btn btn-sm" id="provider-pill" type="button" title="Configure AI provider &amp; book theme">&#9881; AI: none</button>
                  <button class="btn btn-sm" id="btn-refresh-topics" type="button" title="Refresh vault">&#8635;</button>
                </div>
              </div>
              <div class="ornament">&#10022; &#8212;&#8212; &#10086; &#8212;&#8212; &#10022;</div>
              <div id="resume-reading-box" style="display:none;"></div>
              <div id="topics-list"></div>
            </div>
            <div class="page-folio">
              <span>i</span>
              <span>Click a volume to expand its chapters</span>
            </div>
          </div>

          <div class="book-page page-right">
            <div class="page-running-head">
              <span id="toc-right-head">Volume Plate</span>
              <span>Mastery Record</span>
            </div>
            <div class="page-content" id="topics-chapters-panel">
              <div class="muted">Select a volume on the left page to view its study overview.</div>
            </div>
            <div class="page-folio">
              <span>Pass &ge;80% to mark a chapter complete</span>
              <span>ii</span>
            </div>
          </div>
        </div>
      </section>

      <!-- ============================================================
           SCREEN 2: LESSON (Paginated Open-Book Reading — N/→ Next, P/← Prev)
           ============================================================ -->
      <section class="screen" id="screen-lesson">
        <div class="book-spread">
          <div class="book-page page-left">
            <div class="page-content" id="lesson-page-left-box">
              <div id="lesson-empty" class="card muted">
                Open a chapter from <strong>Topics</strong> to begin reading.
              </div>
              <div id="lesson-view" style="display:none;">
                <div id="lesson-pdf-bar" style="display:none; margin-bottom:12px;"></div>
                <div class="md-body" id="lesson-md-left"></div>
              </div>
            </div>
            <div class="page-folio">
              <span id="lesson-folio-left"></span>
            </div>
            <button type="button" class="page-corner page-corner-top page-corner-prev lesson-turn-prev" aria-label="Previous page" title="Previous Page [P / ←]" disabled>
              <span class="page-corner-hint">&larr;</span>
            </button>
            <button type="button" class="page-edge-turn page-edge-turn-prev lesson-turn-prev" aria-label="Previous page" title="Previous Page [P / ←]" disabled>
              <span class="page-edge-chevron" aria-hidden="true">&lsaquo;</span>
            </button>
            <button type="button" class="page-corner page-corner-prev lesson-turn-prev" id="btn-prev-lesson" aria-label="Previous page" title="Previous Page [P / ←]" disabled>
              <span class="page-corner-hint" id="corner-prev-hint">&larr;</span>
            </button>
            <button type="button" class="page-corner page-corner-top page-corner-next mobile-only-corner lesson-turn-next" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-corner-hint">&rarr;</span>
            </button>
            <button type="button" class="page-edge-turn page-edge-turn-next mobile-only-corner lesson-turn-next" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-edge-chevron" aria-hidden="true">&rsaquo;</span>
            </button>
            <button type="button" class="page-corner page-corner-next mobile-only-corner lesson-turn-next" id="btn-next-lesson-mobile" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-corner-hint" id="corner-next-mobile-hint">&rarr;</span>
            </button>
          </div>

          <div class="book-page page-right">
            <div class="page-content" id="lesson-page-right-box">
              <div id="lesson-right-empty" class="muted" style="margin-top:8px;">
                Grab any outer corner or page edge (or press <strong>N</strong> / <strong>&rarr;</strong> and <strong>P</strong> / <strong>&larr;</strong>) to turn pages. Click any paragraph to Ask AI, jot a Note, expand Full View, or Copy context.
              </div>
              <div id="lesson-right-view" style="display:none;">
                <div class="md-body" id="lesson-md-right"></div>
              </div>
            </div>
            <div class="page-folio">
              <span id="lesson-folio-right"></span>
            </div>
            <button type="button" class="page-corner page-corner-top page-corner-next lesson-turn-next" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-corner-hint">&rarr;</span>
            </button>
            <button type="button" class="page-edge-turn page-edge-turn-next lesson-turn-next" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-edge-chevron" aria-hidden="true">&rsaquo;</span>
            </button>
            <button type="button" class="page-corner page-corner-next lesson-turn-next" id="btn-next-lesson" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-corner-hint" id="corner-next-hint">&rarr;</span>
            </button>
          </div>
        </div>
      </section>

      <!-- ============================================================
           SCREEN 3: QUIZ (Option A — Focused One-Question Examination Desk)
           ============================================================ -->
      <section class="screen" id="screen-quiz">
        <div class="book-spread">
          <div class="book-page page-left">
            <div class="page-content">
              <div id="quiz-empty" class="card muted">
                Open a chapter first, then click <strong>Take Chapter Quiz</strong>.
              </div>
              <div id="quiz-view" style="display:none;">
                <div class="quiz-header-bar">
                  <div>
                    <strong id="quiz-title" style="font-size:1.05rem;">Quiz</strong>
                    <div class="muted" id="quiz-meta" style="font-size:0.78rem;"></div>
                  </div>
                  <button class="btn btn-sm" id="btn-quiz-help" type="button" title="Reveal answer &amp; explanation for this question">? Help</button>
                </div>
                <div id="quiz-question-stage" style="display:flex; flex-direction:column;"></div>
              </div>
            </div>
            <div class="page-folio">
              <span id="quiz-folio-counter">Q1 / 1</span>
            </div>
            <button type="button" class="page-corner page-corner-top page-corner-prev quiz-turn-prev" aria-label="Previous question" title="Previous Question [P / ←]">
              <span class="page-corner-hint">&larr;</span>
            </button>
            <button type="button" class="page-edge-turn page-edge-turn-prev quiz-turn-prev" aria-label="Previous question" title="Previous Question [P / ←]">
              <span class="page-edge-chevron" aria-hidden="true">&lsaquo;</span>
            </button>
            <button type="button" class="page-corner page-corner-prev quiz-turn-prev" id="btn-quiz-prev" aria-label="Previous question" title="Previous Question [P / ←]">
              <span class="page-corner-hint" id="quiz-corner-prev-hint">&larr;</span>
            </button>
            <button type="button" class="page-corner page-corner-top page-corner-next mobile-only-corner quiz-turn-next" aria-label="Next question" title="Next Question [N / →]">
              <span class="page-corner-hint">&rarr;</span>
            </button>
            <button type="button" class="page-edge-turn page-edge-turn-next mobile-only-corner quiz-turn-next" aria-label="Next question" title="Next Question [N / →]">
              <span class="page-edge-chevron" aria-hidden="true">&rsaquo;</span>
            </button>
            <button type="button" class="page-corner page-corner-next mobile-only-corner quiz-turn-next" id="btn-quiz-next-mobile" aria-label="Next question" title="Next Question [N / →]">
              <span class="page-corner-hint" id="quiz-corner-next-mobile-hint">&rarr;</span>
            </button>
          </div>

          <div class="book-page page-right">
            <div class="page-content">
              <div id="quiz-right-empty" class="muted">
                Answer each question one at a time, then turn the outer right edge or corner on the final question to submit.
              </div>
              <div id="quiz-right-view" style="display:none;">
                <div id="quiz-banner" style="display:none;"></div>
                <div id="quiz-right-stage" style="flex:1; min-height:0; display:flex; flex-direction:column;"></div>
              </div>
            </div>
            <div class="page-folio">
              <span id="quiz-answered-summary" class="muted" style="font-size:0.8rem;">0 answered</span>
            </div>
            <button type="button" class="page-corner page-corner-top page-corner-next quiz-turn-next" aria-label="Next question" title="Next Question [N / →]">
              <span class="page-corner-hint">&rarr;</span>
            </button>
            <button type="button" class="page-edge-turn page-edge-turn-next quiz-turn-next" aria-label="Next question" title="Next Question [N / →]">
              <span class="page-edge-chevron" aria-hidden="true">&rsaquo;</span>
            </button>
            <button type="button" class="page-corner page-corner-next quiz-turn-next" id="btn-quiz-next" aria-label="Next question" title="Next Question [N / →]">
              <span class="page-corner-hint" id="quiz-corner-next-hint">&rarr;</span>
            </button>
          </div>
        </div>
      </section>

      <!-- ============================================================
           SCREEN 4: REVIEW (Left: Due & Weak Spots | Right: Wrong Log)
           ============================================================ -->
      <section class="screen" id="screen-review">
        <div class="book-spread">
          <div class="book-page page-left">
            <div class="page-running-head">
              <span>Spaced Repetition</span>
              <span>1 · 3 · 7 Day Schedule</span>
            </div>
            <div class="page-content">
              <div class="row-between" style="margin-bottom:12px;">
                <div>
                  <h1>Review Queue</h1>
                  <div class="muted">Weak spots and due repetitions ready for recall.</div>
                </div>
                <div class="row-gap">
                  <button class="btn btn-sm" id="btn-ai-weak-summary">Summarize (AI)</button>
                  <button class="btn btn-sm" id="btn-refresh-review">Refresh</button>
                </div>
              </div>
              <div id="review-ai-summary" style="display:none;"></div>
              <div class="card">
                <h3 style="margin-top:0;">Weak Topics &amp; Tags</h3>
                <div id="weak-topics-box" class="muted" style="margin-bottom:8px;">None yet.</div>
                <div id="weak-tags-box" class="muted">None yet.</div>
              </div>
              <div class="card">
                <h3 style="margin-top:0;">Due Repetitions</h3>
                <div id="due-list" class="muted">No due items today.</div>
              </div>
            </div>
            <div class="page-folio">
              <span>Review · Left</span>
              <span>1d &rarr; 3d &rarr; 7d &rarr; Mastered</span>
            </div>
          </div>

          <div class="book-page page-right">
            <div class="page-running-head">
              <span>Errata &amp; Retries</span>
              <span>Missed Questions</span>
            </div>
            <div class="page-content">
              <h2 style="margin-top:0;">Recent Wrong Answers</h2>
              <p class="muted" style="margin-bottom:12px;">Retry directly on the page or jump back into the chapter quiz.</p>
              <div id="wrong-list" class="muted">No wrong answers recorded yet.</div>
            </div>
            <div class="page-folio">
              <span>Active recall builds skill</span>
              <span>Review · Right</span>
            </div>
          </div>
        </div>
      </section>

      <!-- ============================================================
           SCREEN 5: IMPORT PACK (Left: Source | Right: Preview & Errors)
           ============================================================ -->
      <section class="screen" id="screen-import">
        <div class="book-spread">
          <div class="book-page page-left">
            <div class="page-running-head">
              <span>Bookbinder</span>
              <span>Import Pack</span>
            </div>
            <div class="page-content">
              <div class="row-between" style="margin-bottom:8px;">
                <h1 style="margin:0;">Bind a Learning Pack</h1>
                <button class="btn btn-sm" id="btn-import-back" type="button">&larr; Topics</button>
              </div>
              <p class="muted" style="margin-bottom:14px;">
                Provide a local folder path or GitHub repo URL. Packs are validated before install and never overwrite existing SQLite progress or notes.
              </p>
              <div class="card">
                <div class="field">
                  <label for="import-source">Local folder or GitHub URL (e.g. <code>/path/to/pack</code> or <code>https://github.com/owner/repo</code>)</label>
                  <input type="text" id="import-source" placeholder="/path/to/learn-pack or https://github.com/user/pack" />
                </div>
                <div class="field">
                  <label class="row-gap muted" style="font-size:0.86rem; cursor:pointer;">
                    <input type="checkbox" id="import-overwrite" style="width:auto;" />
                    Update files if pack already exists (progress &amp; notes preserved)
                  </label>
                </div>
                <div class="row-gap">
                  <button class="btn" id="btn-preview-pack">Preview &amp; Validate</button>
                  <button class="btn btn-primary" id="btn-install-pack" disabled>Install Pack</button>
                </div>
              </div>
              <div class="card">
                <h3 style="margin-top:0;">Expected Pack Layout</h3>
                <pre style="background:var(--code-bg); color:var(--code-text); padding:10px 12px; border-radius:6px; font-family:var(--mono); font-size:0.8rem; overflow-x:auto; border:1px solid var(--border);">learn/&lt;topic&gt;/
  manifest.json
  lessons/01-intro.md
  quizzes/01-intro.json
  project/README.md
  sources.md</pre>
              </div>
            </div>
            <div class="page-folio">
              <span>Offline local vault</span>
              <span>Import · Left</span>
            </div>
          </div>

          <div class="book-page page-right">
            <div class="page-running-head">
              <span>Inspection Sheet</span>
              <span>Validation Report</span>
            </div>
            <div class="page-content">
              <h2 style="margin-top:0;">Pack Preview &amp; Status</h2>
              <div id="import-result" class="muted">
                Click <strong>Preview &amp; Validate</strong> on the left page to inspect title, author, license, chapters, quiz counts, and any format errors before installing.
              </div>
            </div>
            <div class="page-folio">
              <span>Files remain source of truth</span>
              <span>Import · Right</span>
            </div>
          </div>
        </div>
      </section>
      <nav class="notebook-bookmarks" aria-label="Book Index Tabs">
        <button class="nav-btn bookmark-tab bm-topics active" data-screen="topics" title="Table of Contents &amp; Volumes">Topics</button>
        <button class="nav-btn bookmark-tab bm-lesson" data-screen="lesson" title="Continue Reading">Lesson</button>
        <div class="quiz-bookmarks-group" id="quiz-bookmarks" aria-label="Quiz Questions"></div>
        <button class="nav-btn bookmark-tab bm-review" data-screen="review" title="Spaced Repetition &amp; Missed Questions">Review <span id="review-badge"></span></button>
      </nav>
    </div>
  </div>

  <!-- FULL-SCREEN UNINTERRUPTED VIEW MODAL (Tables, Code Blocks & Passages) -->
  <div class="modal-bg" id="fullview-modal">
    <div class="modal fullview-modal">
      <div class="row-between" style="margin-bottom:12px; padding-bottom:10px; border-bottom:1px solid var(--border);">
        <div class="row-gap">
          <h3 style="margin:0;" id="fullview-title">Full View</h3>
          <span class="muted" id="fullview-subtitle" style="font-size:0.82rem;"></span>
        </div>
        <div class="row-gap">
          <button class="btn btn-sm btn-primary" id="btn-fullview-ask" type="button">&#10022; Ask AI</button>
          <button class="btn btn-sm" id="btn-fullview-note" type="button">&#9998; Note</button>
          <button class="btn btn-sm" id="btn-fullview-copy" type="button">&#10697; Copy</button>
          <button class="btn btn-sm" id="btn-close-fullview" type="button">Close</button>
        </div>
      </div>
      <div class="fullview-body md-body" id="fullview-content"></div>
    </div>
  </div>

  <!-- MARGIN NOTES & CONFUSING PASSAGES MODAL -->
  <div class="modal-bg" id="notes-modal">
    <div class="modal ask-modal">
      <div class="row-between" style="margin-bottom:10px;">
        <div class="row-gap">
          <h3 style="margin:0;">Margin Notes &amp; Bookmarks</h3>
          <span class="muted" id="notes-status" style="font-size:0.8rem;"></span>
        </div>
        <button class="btn btn-sm" id="btn-close-notes-modal" type="button">Close</button>
      </div>
      <div id="notes-excerpt-wrap" style="display:none; margin-bottom:10px;">
        <div class="row-between" style="margin-bottom:4px;">
          <span class="muted" style="font-size:0.8rem;">Selected passage:</span>
          <div class="row-gap">
            <button type="button" class="btn btn-sm" id="btn-quote-to-notes">Quote in Notes</button>
            <button type="button" class="btn btn-sm" id="btn-bookmark-excerpt">Mark Confusing</button>
          </div>
        </div>
        <div class="excerpt-box" id="notes-excerpt-preview" style="max-height:95px; margin-bottom:0;"></div>
      </div>
      <div class="field">
        <label for="lesson-notes-box">Your Notes (saved beside this lesson &amp; in local SQLite)</label>
        <textarea class="notes-input" id="lesson-notes-box" placeholder="Write key takeaways in your own words..."></textarea>
      </div>
      <div class="row-between" style="margin-bottom:14px;">
        <span class="muted" style="font-size:0.8rem;">Plain Markdown</span>
        <button class="btn btn-sm btn-primary" id="btn-save-notes" type="button">Save Notes</button>
      </div>
      <div style="border-top:1px solid var(--border); padding-top:12px;">
        <h3 style="margin:0 0 6px;">Confusing Passages</h3>
        <div class="row-gap">
          <input type="text" id="confusing-input" placeholder="e.g. KV cache sizing math..." />
          <button class="btn btn-sm" id="btn-add-confusing" type="button">Bookmark</button>
        </div>
        <div id="confusing-list" style="margin-top:8px;"></div>
      </div>
    </div>
  </div>

  <!-- ASK AI ABOUT EXCERPT / QUESTION MODAL -->
  <div class="modal-bg" id="ask-ai-modal">
    <div class="modal ask-modal">
      <div class="row-between" style="margin-bottom:10px;">
        <div class="row-gap">
          <h3 style="margin:0;">Ask AI About This Part</h3>
          <span class="badge b-next" id="ask-provider-badge">AI: none</span>
          <button class="btn btn-sm" id="btn-ask-change-provider" type="button">Change AI</button>
        </div>
        <button class="btn btn-sm" id="btn-close-ask-modal" type="button">Close</button>
      </div>
      <div class="muted" id="ask-context-label" style="font-size:0.82rem; margin-bottom:6px;"></div>
      <div class="excerpt-box" id="ask-excerpt-preview"></div>
      <div class="preset-chips" id="ask-preset-chips">
        <button type="button" class="preset-chip" data-prompt="Explain this clearly in simpler words with a concrete example.">Explain simply</button>
        <button type="button" class="preset-chip" data-prompt="Why does this matter in real-world engineering?">Why it matters</button>
        <button type="button" class="preset-chip" data-prompt="Give me a conceptual hint without spoiling the exact answer.">Give a hint</button>
        <button type="button" class="preset-chip" data-prompt="Walk through this step by step.">Step-by-step</button>
      </div>
      <div class="field">
        <label for="ask-user-prompt">Your question (optional — leave default or write your own)</label>
        <input type="text" id="ask-user-prompt" placeholder="Explain this clearly in simpler words with a concrete example." />
      </div>
      <div class="row-between" style="margin-bottom:12px;">
        <button type="button" class="btn btn-sm" id="btn-ask-copy-context">&#10697; Copy Context for External AI</button>
        <button type="button" class="btn btn-primary btn-sm" id="btn-ask-send">Send to AI &rarr;</button>
      </div>
      <div id="ask-ai-response"></div>
    </div>
  </div>
  <div class="copy-toast" id="copy-toast" role="status" aria-live="polite"></div>

  <!-- FLYING SILK SUCCESS RIBBON (Quiz Passed -> Click or Press Enter for Next Chapter) -->
  <div class="success-ribbon-overlay" id="quiz-success-ribbon" role="dialog" aria-modal="true" aria-labelledby="ribbon-title-text">
    <button type="button" class="success-ribbon-btn" id="btn-success-ribbon-go">
      <span class="ribbon-wax-seal" aria-hidden="true">&#10003;</span>
      <span class="ribbon-copy">
        <div class="ribbon-kicker" id="ribbon-kicker-text">SUCCESS · PASSED</div>
        <div class="ribbon-title" id="ribbon-title-text">Next Chapter &rarr;</div>
        <div class="ribbon-hint">Click ribbon or press <strong>Enter</strong> to continue</div>
      </span>
    </button>
    <button type="button" class="ribbon-dismiss" id="btn-success-ribbon-dismiss">Stay &amp; Review Answers (Esc)</button>
  </div>

  <!-- PROVIDER & BOOK SETTINGS MODAL -->
  <div class="modal-bg" id="provider-modal">
    <div class="modal">
      <div class="row-between" style="margin-bottom:12px;">
        <h3 style="margin:0;">ailearn Settings</h3>
        <button class="btn btn-sm" id="btn-close-modal">Close</button>
      </div>
      <p class="muted" style="font-size:0.84rem; margin-bottom:12px;">
        Running locally on <code>127.0.0.1</code> (offline-first). Deterministic study works with provider <strong>none</strong>; remote providers require opt-in and only receive the current excerpt/question.
      </p>
      <div class="field">
        <label>Book Theme</label>
        <select id="cfg-theme">
          <option value="auto">Auto (match system light/dark mode)</option>
          <option value="light">Light (aged yellow-orange parchment)</option>
          <option value="dark">Dark (candlelit amber parchment)</option>
        </select>
      </div>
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
        <span class="muted" id="cfg-status" style="font-size:0.84rem;"></span>
        <button class="btn btn-primary" id="btn-save-cfg">Save Provider</button>
      </div>
    </div>
  </div>

<script>
const state = {
  topics: [],
  selectedTocTopicId: null,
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

// Theme preference: defaults to 'auto' (follows machine dark/light mode via prefers-color-scheme)
function applyTheme(mode) {
  const root = document.documentElement;
  const sel = document.getElementById('cfg-theme');
  if (mode === 'light' || mode === 'dark') {
    root.setAttribute('data-theme', mode);
    localStorage.setItem('ailearn_theme', mode);
    if (sel) sel.value = mode;
  } else {
    root.removeAttribute('data-theme');
    localStorage.removeItem('ailearn_theme');
    if (sel) sel.value = 'auto';
  }
}

document.getElementById('cfg-theme').addEventListener('change', (ev) => {
  applyTheme(ev.target.value);
});
if (window.matchMedia) {
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
    if (!localStorage.getItem('ailearn_theme')) applyTheme('auto');
  });
}
applyTheme(localStorage.getItem('ailearn_theme') || 'auto');

function esc(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function renderMarkdown(md) {
  const lines = String(md || '').replace(/\r\n/g, '\n').split('\n');
  let html = '', inCode = false, codeBuf = [];
  const listStack = []; // [{ tag: 'ul'|'ol', indent: number, liOpen: boolean }]
  const closeListTo = (targetLen = 0) => {
    while (listStack.length > targetLen) {
      const top = listStack.pop();
      if (top.liOpen) html += '</li>';
      html += `</${top.tag}>`;
    }
  };
  const closeList = () => closeListTo(0);
  const inline = (txt) => {
    let s = esc(txt);
    s = s.replace(/`([^`]+)`/g, '<code>$1</code>');
    s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    return s;
  };
  const splitCells = (row) => row.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
  const isTableSep = (row) => /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(row);

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.trim().startsWith('```')) {
      closeList();
      if (!inCode) { inCode = true; codeBuf = []; }
      else { html += `<pre><code>${esc(codeBuf.join('\n'))}</code></pre>`; inCode = false; }
      continue;
    }
    if (inCode) { codeBuf.push(line); continue; }
    const tr = line.trim();
    if (!tr) { closeList(); continue; }
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(tr)) { closeList(); html += '<hr />'; continue; }

    // Markdown table support
    if (tr.includes('|') && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      closeList();
      const headers = splitCells(tr);
      i += 1; // skip separator row
      let tHtml = '<table><thead><tr>' + headers.map((h) => `<th>${inline(h)}</th>`).join('') + '</tr></thead><tbody>';
      while (i + 1 < lines.length && lines[i + 1].trim().includes('|') && lines[i + 1].trim() !== '') {
        i += 1;
        const cells = splitCells(lines[i]);
        tHtml += '<tr>' + headers.map((_, ci) => `<td>${inline(cells[ci] ?? '')}</td>`).join('') + '</tr>';
      }
      tHtml += '</tbody></table>';
      html += tHtml;
      continue;
    }

    const hm = tr.match(/^(#{1,3})\s+(.+)$/);
    if (hm) { closeList(); const lvl = hm[1].length; html += `<h${lvl}>${inline(hm[2])}</h${lvl}>`; continue; }
    if (tr.startsWith('> ')) { closeList(); html += `<blockquote>${inline(tr.slice(2))}</blockquote>`; continue; }

    const ul = line.match(/^(\s*)[-*]\s+(.+)$/);
    const ol = ul ? null : line.match(/^(\s*)(\d+)\.\s+(.+)$/);
    if (ul || ol) {
      const tag = ul ? 'ul' : 'ol';
      const indent = (ul ? ul[1] : ol[1]).replace(/\t/g, '  ').length;
      const startNum = ol ? Number(ol[2]) : 1;
      const body = inline(ul ? ul[2] : ol[3]);

      // Unwind deeper nested lists back to matching indent level
      while (listStack.length && indent < listStack[listStack.length - 1].indent) {
        closeListTo(listStack.length - 1);
      }

      if (!listStack.length || indent > listStack[listStack.length - 1].indent) {
        // Start a top-level or nested list (if nested, stay inside parent's open <li>)
        html += tag === 'ol' && startNum !== 1 ? `<ol start="${startNum}">` : `<${tag}>`;
        listStack.push({ tag, indent, liOpen: false });
      } else if (listStack[listStack.length - 1].tag !== tag) {
        // Same indent but switched ul <-> ol
        closeListTo(listStack.length - 1);
        html += tag === 'ol' && startNum !== 1 ? `<ol start="${startNum}">` : `<${tag}>`;
        listStack.push({ tag, indent, liOpen: false });
      } else if (listStack[listStack.length - 1].liOpen) {
        // Sibling item at the same list level
        html += '</li>';
        listStack[listStack.length - 1].liOpen = false;
      }

      html += `<li>${body}`;
      listStack[listStack.length - 1].liOpen = true;
      continue;
    }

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
  // Auto-resume last-read (or next unlocked) chapter when clicking Lesson with none open yet
  if (name === 'lesson' && (!state.activeTopicId || !state.activeLessonId)) {
    const lr = state.lastReading;
    if (lr && lr.topic_id && lr.lesson_id) {
      openLesson(lr.topic_id, lr.lesson_id);
      return;
    }
    const firstActive = (state.topics || []).find((t) => t.next_lesson_id) || (state.topics || [])[0];
    const firstLessonId = firstActive?.next_lesson_id || firstActive?.lessons?.[0]?.lesson_id;
    if (firstActive && firstLessonId) {
      openLesson(firstActive.id, firstLessonId);
      return;
    }
  }
  const activeTab = name === 'quiz' ? 'lesson' : (name === 'import' ? 'topics' : name);
  document.querySelectorAll('.nav-btn').forEach((b) => b.classList.toggle('active', b.dataset.screen === activeTab));
  document.querySelectorAll('.screen').forEach((s) => s.classList.toggle('active', s.id === `screen-${name}`));
  document.getElementById('quiz-bookmarks')?.classList.toggle('open', name === 'quiz' && !!(state.quizData?.questions?.length));
  if (name === 'topics') loadTopics();
  if (name === 'review') loadReview();
  const activeSec = document.getElementById(`screen-${name}`);
  if (activeSec) {
    activeSec.querySelectorAll('.page-content, .book-spread').forEach((el) => { el.scrollTop = 0; });
  }
}

document.querySelectorAll('.nav-btn').forEach((b) => b.addEventListener('click', () => switchScreen(b.dataset.screen)));
document.getElementById('btn-open-import')?.addEventListener('click', () => switchScreen('import'));
document.getElementById('btn-import-back')?.addEventListener('click', () => switchScreen('topics'));

async function loadConfig() {
  state.config = await api('/api/config');
  const pill = document.getElementById('provider-pill');
  const modelPart = state.config.model ? ` (${state.config.model})` : '';
  if (pill) {
    pill.textContent = `\u2699 AI: ${state.config.provider}`;
    pill.title = `AI: ${state.config.provider}${modelPart} — configure AI provider & book theme`;
  }
}

function toRoman(num) {
  const vals = [[1000,'M'],[900,'CM'],[500,'D'],[400,'CD'],[100,'C'],[90,'XC'],[50,'L'],[40,'XL'],[10,'X'],[9,'IX'],[5,'V'],[4,'IV'],[1,'I']];
  let n = Math.max(1, Number(num) || 1), out = '';
  for (const [v, sym] of vals) { while (n >= v) { out += sym; n -= v; } }
  return out;
}

function stripLeadingNum(title) {
  const s = String(title || '').trim();
  return s.replace(/^\d+\s*[.):-]\s+/, '').trim() || s;
}

function renderSelectedTopicChapters() {
  const panel = document.getElementById('topics-chapters-panel');
  const head = document.getElementById('toc-right-head');
  const tIdx = state.topics.findIndex((x) => x.id === state.selectedTocTopicId);
  const t = tIdx >= 0 ? state.topics[tIdx] : state.topics[0];
  if (!t) {
    head.textContent = 'Volume Plate';
    panel.innerHTML = '<div class="muted" style="margin-top:20px;">No volumes bound yet. Click <strong>+ Import</strong> on the left page or place lessons under <code>learn/&lt;topic&gt;/</code>.</div>';
    return;
  }
  const volNum = toRoman((tIdx >= 0 ? tIdx : 0) + 1);
  const pct = t.total_count ? Math.round((t.done_count / t.total_count) * 100) : 0;
  const metaBits = [];
  if (t.level) metaBits.push(t.level);
  if (t.estimated_hours) metaBits.push(`~${t.estimated_hours}h`);
  if (t.author) metaBits.push(`by ${t.author}`);
  head.textContent = `Volume ${volNum}`;

  const pips = t.lessons.map((ls, idx) => {
    const cls = ls.state === 'DONE' ? 'filled' : ls.state === 'NEXT' ? 'current' : '';
    return `<span class="pip ${cls}" title="${esc(`${idx + 1}. ${stripLeadingNum(ls.title)} (${ls.state})`)}"></span>`;
  }).join('');

  const nextLesson = t.lessons.find((ls) => ls.state === 'NEXT') || t.lessons[0];
  const allDone = t.total_count > 0 && t.done_count === t.total_count;

  panel.innerHTML = `
    <div class="volume-plate">
      <svg class="volume-crest" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <circle cx="60" cy="60" r="52" stroke="currentColor" stroke-width="1.2" stroke-dasharray="3 3"/>
        <circle cx="60" cy="60" r="44" stroke="currentColor" stroke-width="1.4"/>
        <polygon points="60,12 65,24 60,20 55,24" fill="currentColor"/>
        <polygon points="60,108 65,96 60,100 55,96" fill="currentColor"/>
        <polygon points="12,60 24,65 20,60 24,55" fill="currentColor"/>
        <polygon points="108,60 96,65 100,60 96,55" fill="currentColor"/>
        <text x="60" y="69" text-anchor="middle" font-family="Georgia, serif" font-size="28" font-weight="700" fill="currentColor">${esc(volNum)}</text>
      </svg>
      <div class="volume-plate-title">${esc(t.title)}</div>
      <div class="volume-plate-meta">${esc(metaBits.join(' · ') || t.id)}</div>
      ${t.description ? `<p class="volume-plate-desc">${esc(t.description)}</p>` : ''}
      <div class="pip-row" aria-label="Chapter completion pips">${pips}</div>
      <div class="muted" style="font-size:0.88rem; margin-bottom:14px;">
        <strong>${t.done_count} of ${t.total_count}</strong> chapters completed (${pct}%)
      </div>
      ${nextLesson ? `
        <div class="volume-next-box">
          <div class="row-between">
            <div>
              <div class="muted" style="font-size:0.76rem; text-transform:uppercase; letter-spacing:0.1em;">
                ${allDone ? 'Volume Completed ✓' : 'Up Next in This Volume'}
              </div>
              <strong style="font-size:1rem;">${esc(nextLesson.title)}</strong>
              <div class="muted" style="font-size:0.82rem;">${nextLesson.has_quiz ? `${nextLesson.question_count} quiz question(s)` : 'Reading chapter'}</div>
            </div>
            <div class="row-gap">
              ${nextLesson.has_quiz ? `<button class="btn btn-sm" onclick="openQuiz('${esc(t.id)}','${esc(nextLesson.lesson_id)}')">Quiz</button>` : ''}
              <button class="btn btn-primary btn-sm" onclick="openLesson('${esc(t.id)}','${esc(nextLesson.lesson_id)}')">
                ${allDone ? 'Re-read &rarr;' : 'Open Chapter &rarr;'}
              </button>
            </div>
          </div>
        </div>
      ` : ''}
    </div>
  `;
}

window.toggleTocTopic = (tid) => {
  state.selectedTocTopicId = state.selectedTocTopicId === tid ? null : tid;
  renderTocLeft();
  renderSelectedTopicChapters();
};

function renderTocLeft() {
  const box = document.getElementById('topics-list');
  if (!state.topics.length) {
    box.innerHTML = '<div class="card muted">No learning packs or lessons found yet. Click <strong>+ Import</strong> above or place Markdown lessons into <code>learn/&lt;topic&gt;/</code>.</div>';
    return;
  }
  box.innerHTML = state.topics.map((t, tIdx) => {
    const isOpen = t.id === state.selectedTocTopicId;
    const allDone = t.total_count > 0 && t.done_count === t.total_count;
    const roman = toRoman(tIdx + 1);
    const chaptersHtml = t.lessons.map((ls, idx) => {
      const done = ls.state === 'DONE';
      const next = ls.state === 'NEXT';
      const locked = ls.state === 'LOCKED';
      const markCls = done ? 'done' : next ? 'next' : 'locked';
      const markGlyph = done ? '&#10003;' : next ? '&#9758;' : '&#183;';
      const rowCls = done ? 'is-done' : next ? 'is-next' : 'is-locked';
      const rightLabel = done
        ? (ls.score_label ? `&#10003; ${esc(ls.score_label)}` : '&#10003; done')
        : next
          ? `${ls.has_quiz ? `${ls.question_count} Qs` : 'read'} &rarr;`
          : 'locked';
      return `<button type="button" class="toc-chapter-row ${rowCls}" ${locked ? 'disabled' : ''} onclick="openLesson('${esc(t.id)}','${esc(ls.lesson_id)}')">
        <span class="toc-ch-mark ${markCls}" aria-hidden="true">${markGlyph}</span>
        <span class="toc-ch-num">${String(idx + 1).padStart(2, '0')}.</span>
        <span class="toc-ch-title">${esc(stripLeadingNum(ls.title))}</span>
        <span class="toc-leader"></span>
        <span class="toc-ch-meta">${rightLabel}</span>
      </button>`;
    }).join('');

    return `<div class="toc-volume ${isOpen ? 'open' : ''}">
      <button type="button" class="toc-vol-head" aria-expanded="${isOpen ? 'true' : 'false'}" onclick="toggleTocTopic('${esc(t.id)}')">
        <span class="toc-chevron">&#9656;</span>
        <span class="toc-roman">${esc(roman)}.</span>
        <span class="toc-vol-title ${allDone ? 'all-done' : ''}">${esc(t.title)}</span>
        <span class="toc-leader"></span>
        <span class="toc-vol-count ${allDone ? 'done' : ''}">${allDone ? `&#10003; ${t.done_count}/${t.total_count}` : `${t.done_count}/${t.total_count}`}</span>
      </button>
      <div class="toc-chapters">${chaptersHtml}</div>
    </div>`;
  }).join('');
}

async function loadTopics() {
  const data = await api('/api/topics');
  state.topics = data.topics || [];
  state.lastReading = data.last_reading || null;
  document.getElementById('vault-subtitle').textContent = `${data.learn_dir} · ${state.topics.length} volume(s)`;
  if (!state.selectedTocTopicId || !state.topics.some((t) => t.id === state.selectedTocTopicId)) {
    const firstActive = state.topics.find((t) => t.next_lesson_id) || state.topics[0];
    state.selectedTocTopicId = firstActive ? firstActive.id : null;
  }
  const resBox = document.getElementById('resume-reading-box');
  const lr = data.last_reading;
  if (resBox && lr && lr.topic_id && lr.lesson_id) {
    resBox.style.display = 'block';
    const snip = lr.first_snippet ? ` — "${lr.first_snippet.slice(0, 68)}${lr.first_snippet.length > 68 ? '\u2026' : ''}"` : '';
    resBox.innerHTML = `<div class="resume-banner">
      <div style="min-width:0;">
        <div class="muted" style="font-size:0.74rem; text-transform:uppercase; letter-spacing:0.1em;">Silk Bookmark · Resume Where You Left Off</div>
        <strong>${esc(lr.lesson_title || lr.lesson_id)}</strong><span class="muted" style="font-size:0.84rem;">${esc(snip)}</span>
      </div>
      <button type="button" class="btn btn-primary btn-sm" onclick="openLesson('${esc(lr.topic_id)}','${esc(lr.lesson_id)}')">Resume &rarr;</button>
    </div>`;
  } else if (resBox) {
    resBox.style.display = 'none';
  }
  renderTocLeft();
  renderSelectedTopicChapters();
}

// =========================================================================
// True Book Pagination + Viewport-Independent Reading Position Anchor
// Records first & last visible paragraph/block index + snippet so resizing
// or returning later jumps back to the exact passage regardless of page size.
// =========================================================================
state.lessonPages = [];
state.lessonSpreadIdx = 0;
state.currentReadingAnchor = null;

function isWideSpread() {
  return window.innerWidth >= 1020;
}

function normSnippet(txt) {
  return String(txt || '').replace(/\s+/g, ' ').trim().slice(0, 120);
}

function getLocalReadingPos(topicId, lessonId) {
  try {
    const map = JSON.parse(localStorage.getItem('ailearn_reading_pos') || '{}');
    return map[`${topicId}::${lessonId}`] || null;
  } catch {
    return null;
  }
}

let _savePosTimer = null;
function persistReadingAnchor(topicId, lessonId, anchor) {
  if (!topicId || !lessonId || !anchor) return;
  state.currentReadingAnchor = anchor;
  try {
    const map = JSON.parse(localStorage.getItem('ailearn_reading_pos') || '{}');
    map[`${topicId}::${lessonId}`] = anchor;
    localStorage.setItem('ailearn_reading_pos', JSON.stringify(map));
  } catch {}
  clearTimeout(_savePosTimer);
  _savePosTimer = setTimeout(() => {
    api('/api/reading-position', {
      method: 'POST',
      body: {
        topic_id: topicId,
        lesson_id: lessonId,
        first_block_idx: anchor.first_block_idx,
        last_block_idx: anchor.last_block_idx,
        first_snippet: anchor.first_snippet,
        last_snippet: anchor.last_snippet,
      },
    }).catch(() => {});
  }, 220);
}

function findSpreadForAnchor(anchor, pages, perSpread) {
  if (!anchor || !pages || !pages.length) return 0;
  const fIdx = Number(anchor.first_block_idx);
  const lIdx = Number(anchor.last_block_idx);
  const fKey = normSnippet(anchor.first_snippet).slice(0, 48).toLowerCase();
  const lKey = normSnippet(anchor.last_snippet).slice(0, 48).toLowerCase();

  // 1. Exact block index + matching snippet (fastest & exact when unchanged)
  if (!Number.isNaN(fIdx) && fKey) {
    const p1 = pages.findIndex((p) => p.blockIds.includes(fIdx) && p.snippets.some((s) => s.toLowerCase().includes(fKey)));
    if (p1 >= 0) return Math.floor(p1 / perSpread);
  }
  // 2. Match first visible paragraph snippet (survives lesson edits or renumbering!)
  if (fKey) {
    const p2 = pages.findIndex((p) => p.snippets.some((s) => s.toLowerCase().includes(fKey)));
    if (p2 >= 0) return Math.floor(p2 / perSpread);
  }
  // 3. Fallback to first_block_idx directly
  if (!Number.isNaN(fIdx)) {
    const p3 = pages.findIndex((p) => p.blockIds.includes(fIdx));
    if (p3 >= 0) return Math.floor(p3 / perSpread);
  }
  // 4. Fallback to last visible paragraph snippet or index
  if (lKey) {
    const p4 = pages.findIndex((p) => p.snippets.some((s) => s.toLowerCase().includes(lKey)));
    if (p4 >= 0) return Math.floor(p4 / perSpread);
  }
  if (!Number.isNaN(lIdx)) {
    const p5 = pages.findIndex((p) => p.blockIds.includes(lIdx));
    if (p5 >= 0) return Math.floor(p5 / perSpread);
  }
  return 0;
}

function buildCheckpointCardHtml(data) {
  if (!data || !data.has_quiz) return '';
  return `<div class="chapter-checkpoint">
      <div class="chapter-checkpoint-kicker">&#10022; Finis · Examination &#10022;</div>
      <h3>Chapter Checkpoint</h3>
      <p>Seal your understanding without peeking to unlock the next chapter.</p>
      <button class="btn btn-primary" type="button" onclick="openQuiz('${esc(state.activeTopicId)}','${esc(state.activeLessonId)}')">Take Chapter Quiz &rarr;</button>
    </div>`;
}

function paginateLessonMarkdown(studyMd, data) {
  const box = document.getElementById('lesson-page-left-box');
  const meas = document.getElementById('lesson-md-left');
  if (!box || !meas) return [];

  const tmp = document.createElement('div');
  tmp.innerHTML = renderMarkdown(studyMd);
  const queue = Array.from(tmp.children);
  // Assign stable deterministic block indices & cache complete unsplit HTML for Full View
  state.lessonFullBlocks = {};
  queue.forEach((el, idx) => {
    el.dataset.blockIdx = String(idx);
    state.lessonFullBlocks[String(idx)] = el.outerHTML;
  });

  const cs = window.getComputedStyle(box);
  const padV = (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0);
  const maxH = Math.max(220, box.clientHeight - padV - 6);
  const pages = [];
  let curNodes = [];
  meas.innerHTML = '';

  // Measure using the EXACT same .hover-block wrapper CSS used on display (zero margin-collapse drift!)
  const wrapForMeasure = (el) => {
    const w = document.createElement('div');
    w.className = 'hover-block';
    w.appendChild(el);
    return w;
  };
  const fitsPage = () => Math.ceil(meas.getBoundingClientRect().height) <= maxH;

  const flushPage = () => {
    if (!curNodes.length) return;
    const holder = document.createElement('div');
    const blockIds = [];
    const snippets = [];
    curNodes.forEach((n) => {
      if (n.dataset && n.dataset.blockIdx !== undefined) {
        const bi = Number(n.dataset.blockIdx);
        if (!Number.isNaN(bi)) blockIds.push(bi);
        const sn = normSnippet(n.textContent);
        if (sn) snippets.push(sn);
      }
      holder.appendChild(n);
    });
    pages.push({ html: holder.innerHTML, blockIds, snippets });
    curNodes = [];
    meas.innerHTML = '';
  };

  while (queue.length) {
    const node = queue.shift();
    const wrapped = wrapForMeasure(node);
    meas.appendChild(wrapped);
    curNodes.push(node);

    if (!fitsPage()) {
      const hadPrior = curNodes.length > 1;
      curNodes.pop();
      meas.removeChild(wrapped);

      // 1. Split UL / OL lists item-by-item
      if ((node.tagName === 'UL' || node.tagName === 'OL') && node.children.length > 1) {
        const listPart1 = document.createElement(node.tagName);
        const listPart2 = document.createElement(node.tagName);
        if (node.dataset.blockIdx !== undefined) {
          listPart1.dataset.blockIdx = node.dataset.blockIdx;
          listPart2.dataset.blockIdx = node.dataset.blockIdx;
        }
        if (node.tagName === 'OL' && node.start) listPart1.start = node.start;
        const items = Array.from(node.children);
        const w1 = wrapForMeasure(listPart1);
        meas.appendChild(w1);
        let moved = 0;
        for (let i = 0; i < items.length; i++) {
          listPart1.appendChild(items[i]);
          if (fitsPage()) {
            moved += 1;
          } else {
            listPart1.removeChild(items[i]);
            for (let j = i; j < items.length; j++) listPart2.appendChild(items[j]);
            break;
          }
        }
        if (moved > 0 && listPart2.children.length > 0) {
          curNodes.push(listPart1);
          if (node.tagName === 'OL') listPart2.start = (node.start || 1) + moved;
          flushPage();
          queue.unshift(listPart2);
          continue;
        }
        meas.removeChild(w1);
        Array.from(listPart1.children).forEach((li) => node.appendChild(li));
        Array.from(listPart2.children).forEach((li) => node.appendChild(li));
      }

      // 2. Split TABLE row-by-row (repeating thead on next page; Full View still shows complete table!)
      if (node.tagName === 'TABLE') {
        const thead = node.querySelector('thead');
        const tbody = node.querySelector('tbody');
        const rows = tbody ? Array.from(tbody.children) : [];
        if (rows.length > 1) {
          const t1 = document.createElement('table');
          const t2 = document.createElement('table');
          if (node.dataset.blockIdx !== undefined) {
            t1.dataset.blockIdx = node.dataset.blockIdx;
            t2.dataset.blockIdx = node.dataset.blockIdx;
          }
          if (thead) { t1.appendChild(thead.cloneNode(true)); t2.appendChild(thead.cloneNode(true)); }
          const tb1 = document.createElement('tbody');
          const tb2 = document.createElement('tbody');
          t1.appendChild(tb1); t2.appendChild(tb2);
          const wt1 = wrapForMeasure(t1);
          meas.appendChild(wt1);
          let moved = 0;
          for (let i = 0; i < rows.length; i++) {
            tb1.appendChild(rows[i]);
            if (fitsPage()) {
              moved += 1;
            } else {
              tb1.removeChild(rows[i]);
              for (let j = i; j < rows.length; j++) tb2.appendChild(rows[j]);
              break;
            }
          }
          if (moved > 0 && tb2.children.length > 0) {
            curNodes.push(t1);
            flushPage();
            queue.unshift(t2);
            continue;
          }
          meas.removeChild(wt1);
          Array.from(tb1.children).forEach((r) => tbody.appendChild(r));
          Array.from(tb2.children).forEach((r) => tbody.appendChild(r));
        }
      }

      // 3. Split PRE code blocks line-by-line (Full View still shows complete code block!)
      if (node.tagName === 'PRE') {
        const codeLines = (node.textContent || '').split('\n');
        if (codeLines.length > 4) {
          const pre1 = document.createElement('pre');
          const c1 = document.createElement('code');
          pre1.appendChild(c1);
          if (node.dataset.blockIdx !== undefined) pre1.dataset.blockIdx = node.dataset.blockIdx;
          const wp1 = wrapForMeasure(pre1);
          meas.appendChild(wp1);
          let fitLines = 0;
          for (let i = 0; i < codeLines.length; i++) {
            c1.textContent = codeLines.slice(0, i + 1).join('\n');
            if (fitsPage()) {
              fitLines = i + 1;
            } else {
              break;
            }
          }
          meas.removeChild(wp1);
          const minLines = hadPrior ? 3 : 1;
          if (fitLines >= minLines && fitLines < codeLines.length) {
            const pA = document.createElement('pre');
            const cA = document.createElement('code');
            cA.textContent = codeLines.slice(0, fitLines).join('\n');
            pA.appendChild(cA);
            const pB = document.createElement('pre');
            const cB = document.createElement('code');
            cB.textContent = codeLines.slice(fitLines).join('\n');
            pB.appendChild(cB);
            if (node.dataset.blockIdx !== undefined) {
              pA.dataset.blockIdx = node.dataset.blockIdx;
              pB.dataset.blockIdx = node.dataset.blockIdx;
            }
            curNodes.push(pA);
            flushPage();
            queue.unshift(pB);
            continue;
          }
        }
      }

      // 4. Split long paragraphs (including inline <strong>/<em>/<code>/<a> tags) cleanly across page breaks
      if (node.tagName === 'P') {
        const pieces = [];
        const pushTextPieces = (text, wrapEl) => {
          const chunks = String(text || '').match(/\S+\s*/g) || [];
          for (const ch of chunks) {
            if (wrapEl) {
              const clone = wrapEl.cloneNode(false);
              clone.textContent = ch;
              pieces.push({ el: clone, wrapTag: wrapEl.tagName, text: ch });
            } else {
              pieces.push({ el: document.createTextNode(ch), wrapTag: null, text: ch });
            }
          }
        };
        Array.from(node.childNodes).forEach((ch) => {
          if (ch.nodeType === 3) {
            pushTextPieces(ch.textContent, null);
          } else if (ch.nodeType === 1 && (ch.tagName === 'STRONG' || ch.tagName === 'EM') && ch.childElementCount === 0) {
            pushTextPieces(ch.textContent, ch);
          } else if (ch.nodeType === 1) {
            pieces.push({ el: ch.cloneNode(true), wrapTag: null, text: ch.textContent || '' });
          }
        });

        if (pieces.length >= 6) {
          const buildPara = (slice) => {
            const p = document.createElement('p');
            if (node.dataset.blockIdx !== undefined) p.dataset.blockIdx = node.dataset.blockIdx;
            for (const item of slice) {
              const last = p.lastChild;
              if (item.wrapTag && last && last.nodeType === 1 && last.tagName === item.wrapTag) {
                last.textContent += item.text;
              } else if (!item.wrapTag && item.el.nodeType === 3 && last && last.nodeType === 3) {
                last.textContent += item.text;
              } else {
                p.appendChild(item.el.cloneNode(true));
              }
            }
            return p;
          };

          const p1 = document.createElement('p');
          if (node.dataset.blockIdx !== undefined) p1.dataset.blockIdx = node.dataset.blockIdx;
          const wp1 = wrapForMeasure(p1);
          meas.appendChild(wp1);
          let fitCount = 0;
          let lastSentenceFit = 0;
          let fitChars = 0;
          let sentenceChars = 0;
          for (let i = 0; i < pieces.length; i++) {
            const item = pieces[i];
            const last = p1.lastChild;
            if (item.wrapTag && last && last.nodeType === 1 && last.tagName === item.wrapTag) {
              last.textContent += item.text;
            } else if (!item.wrapTag && item.el.nodeType === 3 && last && last.nodeType === 3) {
              last.textContent += item.text;
            } else {
              p1.appendChild(item.el.cloneNode(true));
            }
            if (fitsPage()) {
              fitCount = i + 1;
              fitChars += item.text.length;
              if (/[.!?]\s*$/.test(item.text)) {
                lastSentenceFit = i + 1;
                sentenceChars = fitChars;
              }
            } else {
              break;
            }
          }
          meas.removeChild(wp1);

          const splitAt = (lastSentenceFit > 0 && sentenceChars >= 65) ? lastSentenceFit : fitCount;
          const minChars = hadPrior ? 60 : 20;
          if (splitAt > 0 && splitAt < pieces.length && fitChars >= minChars) {
            const leftP = buildPara(pieces.slice(0, splitAt));
            const rightP = buildPara(pieces.slice(splitAt));
            curNodes.push(leftP);
            flushPage();
            queue.unshift(rightP);
            continue;
          }
        }
      }

      if (!hadPrior) {
        // Atomic block taller than an entire page — place it on this page so we always make progress
        meas.appendChild(wrapForMeasure(node));
        curNodes.push(node);
        flushPage();
        continue;
      }

      let carriedHeading = null;
      if (curNodes.length > 1 && ['H1', 'H2', 'H3'].includes(curNodes[curNodes.length - 1].tagName)) {
        carriedHeading = curNodes.pop();
        if (meas.lastChild) meas.removeChild(meas.lastChild);
      }

      flushPage();
      if (carriedHeading) queue.unshift(node);
      const nextToPush = carriedHeading || node;
      meas.appendChild(wrapForMeasure(nextToPush));
      curNodes.push(nextToPush);
    }
  }

  const checkpointHtml = buildCheckpointCardHtml(data);
  if (checkpointHtml) {
    const cpWrap = document.createElement('div');
    cpWrap.innerHTML = checkpointHtml;
    const cpNodes = Array.from(cpWrap.children);
    const addedWraps = cpNodes.map((n) => {
      const w = document.createElement('div');
      w.appendChild(n);
      meas.appendChild(w);
      curNodes.push(n);
      return w;
    });
    if (!fitsPage() && curNodes.length > cpNodes.length) {
      cpNodes.forEach(() => curNodes.pop());
      addedWraps.forEach((w) => meas.removeChild(w));
      flushPage();
      cpNodes.forEach((n) => curNodes.push(n));
    }
  }

  flushPage();
  return pages.length ? pages : [{ html: '<p class="muted">(Empty chapter)</p>', blockIds: [0], snippets: [] }];
}

function renderLessonSpread(turnDir = 0) {
  const data = state.lessonData;
  if (!data) return;

  const wide = isWideSpread();
  const perSpread = wide ? 2 : 1;
  const totalPages = Math.max(1, state.lessonPages.length);
  const totalSpreads = Math.max(1, Math.ceil(totalPages / perSpread));
  state.lessonSpreadIdx = Math.max(0, Math.min(state.lessonSpreadIdx, totalSpreads - 1));

  const leftIdx = state.lessonSpreadIdx * perSpread;
  const rightIdx = leftIdx + 1;
  const leftPage = state.lessonPages[leftIdx] || { html: '', blockIds: [], snippets: [] };
  const rightPage = wide && rightIdx < totalPages ? state.lessonPages[rightIdx] : null;

  const leftMd = document.getElementById('lesson-md-left');
  const rightMd = document.getElementById('lesson-md-right');
  const leftBox = document.getElementById('lesson-page-left-box');
  const rightBox = document.getElementById('lesson-page-right-box');

  if (!data.is_pdf) {
    const meta = {
      kind: 'lesson_text',
      topicId: state.activeTopicId,
      lessonId: state.activeLessonId,
      topicTitle: data.topic_title,
      lessonTitle: data.title,
    };
    leftMd.innerHTML = leftPage.html || '';
    enhanceHoverableBlocks(leftMd, meta);

    if (wide) {
      rightMd.innerHTML = rightPage ? rightPage.html : '<div class="ornament" style="margin-top:35%;">&#10022; &#8212;&#8212; &#10086; &#8212;&#8212; &#10022;</div>';
      if (rightPage) enhanceHoverableBlocks(rightMd, meta);
    }

    // Record first & last visible paragraph/block in current viewport
    const visBlockIds = [...leftPage.blockIds, ...(rightPage ? rightPage.blockIds : [])];
    const visSnippets = [...leftPage.snippets, ...(rightPage ? rightPage.snippets : [])];
    if (visBlockIds.length) {
      persistReadingAnchor(state.activeTopicId, state.activeLessonId, {
        first_block_idx: visBlockIds[0],
        last_block_idx: visBlockIds[visBlockIds.length - 1],
        first_snippet: visSnippets[0] || '',
        last_snippet: visSnippets[visSnippets.length - 1] || '',
      });
    }
  }

  if (leftBox) leftBox.scrollTop = 0;
  if (rightBox) rightBox.scrollTop = 0;
  clearSelectedBlocks();

  if (data.is_pdf) {
    document.getElementById('lesson-folio-left').textContent = 'PDF';
    document.getElementById('lesson-folio-right').textContent = data.title;
  } else {
    document.getElementById('lesson-folio-left').textContent = `${leftIdx + 1}`;
    document.getElementById('lesson-folio-right').textContent =
      rightIdx < totalPages ? `${rightIdx + 1}` : '';
  }

  const atFirstSpread = state.lessonSpreadIdx === 0;
  const atLastSpread = state.lessonSpreadIdx >= totalSpreads - 1;

  // Top/bottom curled left corners + outer left page edge: previous page or previous chapter
  document.querySelectorAll('.lesson-turn-prev').forEach((btn) => {
    const hintEl = btn.querySelector('.page-corner-hint');
    if (!atFirstSpread && !data.is_pdf) {
      btn.disabled = false;
      btn.title = 'Previous Page [P / \u2190]';
      if (hintEl) hintEl.textContent = '\u2190';
      btn.onclick = () => turnLessonPage(-1);
    } else if (data.prev_lesson_id) {
      btn.disabled = false;
      btn.title = 'Previous Chapter';
      if (hintEl) hintEl.textContent = 'Ch.';
      btn.onclick = () => openLesson(state.activeTopicId, data.prev_lesson_id);
    } else {
      btn.disabled = true;
      btn.title = '';
      btn.onclick = null;
    }
  });

  // Top/bottom curled right corners + outer right page edge: next page, next chapter, or chapter quiz
  document.querySelectorAll('.lesson-turn-next').forEach((btn) => {
    const hintEl = btn.querySelector('.page-corner-hint');
    if (!atLastSpread && !data.is_pdf) {
      btn.disabled = false;
      btn.title = 'Next Page [N / \u2192]';
      if (hintEl) hintEl.textContent = '\u2192';
      btn.onclick = () => turnLessonPage(1);
    } else if (data.next_lesson_id && !data.next_locked) {
      btn.disabled = false;
      btn.title = 'Next Chapter';
      if (hintEl) hintEl.textContent = 'Ch.';
      btn.onclick = () => openLesson(state.activeTopicId, data.next_lesson_id);
    } else if (data.has_quiz) {
      btn.disabled = false;
      btn.title = 'Take Chapter Quiz';
      if (hintEl) hintEl.textContent = 'Quiz';
      btn.onclick = () => openQuiz(state.activeTopicId, state.activeLessonId);
    } else {
      btn.disabled = true;
      btn.title = data.next_locked ? 'Next chapter locked' : '';
      btn.onclick = null;
    }
  });
}

let _activeFlipCleanup = null;

function wrapBlocksForFlip(rawHtml) {
  const tmp = document.createElement('div');
  tmp.innerHTML = rawHtml || '';
  const out = document.createElement('div');
  Array.from(tmp.children).forEach((el) => {
    if (['H1', 'H2', 'H3', 'P', 'UL', 'OL', 'BLOCKQUOTE', 'PRE', 'TABLE'].includes(el.tagName)) {
      const w = document.createElement('div');
      w.className = 'hover-block';
      w.appendChild(el);
      out.appendChild(w);
    } else {
      out.appendChild(el);
    }
  });
  return out.innerHTML;
}

function turnLessonPage(delta) {
  const data = state.lessonData;
  if (!data || data.is_pdf) return;
  const wide = isWideSpread();
  const perSpread = wide ? 2 : 1;
  const totalPages = Math.max(1, state.lessonPages.length);
  const totalSpreads = Math.max(1, Math.ceil(totalPages / perSpread));
  const nextSpread = state.lessonSpreadIdx + delta;
  if (nextSpread < 0 || nextSpread >= totalSpreads) return;

  // Cancel any in-flight page turn cleanly if user flips rapidly
  if (_activeFlipCleanup) {
    _activeFlipCleanup();
    _activeFlipCleanup = null;
  }

  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const spreadEl = document.querySelector('#screen-lesson .book-spread');
  if (reducedMotion || !spreadEl) {
    state.lessonSpreadIdx = nextSpread;
    renderLessonSpread(delta);
    return;
  }

  const forward = delta > 0;
  const endOrn = '<div class="ornament" style="margin-top:35%;">&#10022; &#8212;&#8212; &#10086; &#8212;&#8212; &#10022;</div>';
  const leftMd = document.getElementById('lesson-md-left');
  const rightMd = document.getElementById('lesson-md-right');

  // Single-page mode (< 1020px): crisp 3D parchment page lift hinged on the left spine
  if (!wide) {
    const oldHtml = wrapBlocksForFlip((state.lessonPages[state.lessonSpreadIdx]?.html) || '');
    const newHtml = wrapBlocksForFlip((state.lessonPages[nextSpread]?.html) || '');
    const sheet = document.createElement('div');
    sheet.className = `page-flip-sheet ${forward ? 'flip-single-next' : 'flip-single-prev'}`;
    const shownHtml = forward ? oldHtml : newHtml;
    const shownNum = forward ? `${state.lessonSpreadIdx + 1}` : `${nextSpread + 1}`;
    sheet.innerHTML = `<div class="page-flip-face page-flip-front">
      <div class="page-content"><div class="md-body">${shownHtml}</div></div>
      <div class="page-folio"><span>${shownNum}</span></div>
    </div>`;
    if (forward) {
      state.lessonSpreadIdx = nextSpread;
      renderLessonSpread(0);
    } else {
      state.lessonSpreadIdx = nextSpread;
    }
    spreadEl.appendChild(sheet);
    void sheet.offsetWidth;
    sheet.classList.add('is-turning');

    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      clearTimeout(timer);
      if (sheet.parentNode) sheet.parentNode.removeChild(sheet);
      _activeFlipCleanup = null;
      if (!forward) renderLessonSpread(0);
    };
    const onEnd = (ev) => { if (ev.target === sheet) finish(); };
    const timer = setTimeout(finish, 480);
    sheet.addEventListener('animationend', onEnd);
    _activeFlipCleanup = finish;
    return;
  }

  // Wide two-page spread: full 3D double-sided parchment leaf turning across the center spine
  const oldLeftIdx = state.lessonSpreadIdx * 2;
  const oldRightIdx = oldLeftIdx + 1;
  const newLeftIdx = nextSpread * 2;
  const newRightIdx = newLeftIdx + 1;

  const oldLeftHtml = wrapBlocksForFlip((state.lessonPages[oldLeftIdx]?.html) || '');
  const oldRightHtml = oldRightIdx < totalPages ? wrapBlocksForFlip(state.lessonPages[oldRightIdx].html) : endOrn;
  const newLeftHtml = wrapBlocksForFlip((state.lessonPages[newLeftIdx]?.html) || '');
  const newRightHtml = newRightIdx < totalPages ? wrapBlocksForFlip(state.lessonPages[newRightIdx].html) : endOrn;

  const folioHtml = (idx) => `<div class="page-folio"><span>${idx < totalPages ? idx + 1 : ''}</span></div>`;

  const sheet = document.createElement('div');
  sheet.className = `page-flip-sheet ${forward ? 'flip-next' : 'flip-prev'}`;
  const frontHtml = forward ? oldRightHtml : oldLeftHtml;
  const backHtml = forward ? newLeftHtml : newRightHtml;
  const frontFolio = forward ? folioHtml(oldRightIdx) : folioHtml(oldLeftIdx);
  const backFolio = forward ? folioHtml(newLeftIdx) : folioHtml(newRightIdx);
  sheet.innerHTML = `
    <div class="page-flip-face page-flip-front"><div class="page-content"><div class="md-body">${frontHtml}</div></div>${frontFolio}</div>
    <div class="page-flip-face page-flip-back"><div class="page-content"><div class="md-body">${backHtml}</div></div>${backFolio}</div>
  `;

  // Update the destination underlying page immediately so it peeks out cleanly as the leaf lifts!
  if (forward) {
    rightMd.innerHTML = newRightHtml;
    document.getElementById('lesson-folio-right').textContent = newRightIdx < totalPages ? `${newRightIdx + 1}` : '';
  } else {
    leftMd.innerHTML = newLeftHtml;
    document.getElementById('lesson-folio-left').textContent = `${newLeftIdx + 1}`;
  }
  spreadEl.appendChild(sheet);
  void sheet.offsetWidth;
  sheet.classList.add('is-turning');

  state.lessonSpreadIdx = nextSpread;
  let finished = false;
  const finish = () => {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    if (sheet.parentNode) sheet.parentNode.removeChild(sheet);
    _activeFlipCleanup = null;
    renderLessonSpread(0);
  };
  const onEnd = (ev) => { if (ev.target === sheet) finish(); };
  const timer = setTimeout(finish, 580);
  sheet.addEventListener('animationend', onEnd);
  _activeFlipCleanup = finish;
}

// Re-paginate cleanly on viewport resize using exact first/last paragraph anchor!
let _resizeTimer = null;
window.addEventListener('resize', () => {
  clearTimeout(_resizeTimer);
  _resizeTimer = setTimeout(() => {
    const lessonActive = document.getElementById('screen-lesson')?.classList.contains('active');
    if (!lessonActive || !state.lessonData || state.lessonData.is_pdf) return;
    const anchor = state.currentReadingAnchor;
    state.lessonPages = paginateLessonMarkdown(state.lessonData.study_md, state.lessonData);
    state.lessonSpreadIdx = findSpreadForAnchor(anchor, state.lessonPages, isWideSpread() ? 2 : 1);
    renderLessonSpread(0);
  }, 150);
});

async function openLesson(topicId, lessonId) {
  try {
    const data = await api(`/api/lesson?topic=${encodeURIComponent(topicId)}&lesson=${encodeURIComponent(lessonId)}`);
    state.activeTopicId = topicId;
    state.activeLessonId = lessonId;
    state.selectedTocTopicId = topicId;
    state.lessonData = data;
    state.confusing = data.notes.confusing || [];
    state.lessonSpreadIdx = 0;

    try {
      window.history.replaceState(null, '', `#lesson/${encodeURIComponent(topicId)}/${encodeURIComponent(lessonId)}`);
    } catch {}

    document.getElementById('lesson-empty').style.display = 'none';
    document.getElementById('lesson-view').style.display = 'block';
    document.getElementById('lesson-right-empty').style.display = 'none';
    document.getElementById('lesson-right-view').style.display = 'block';

    document.getElementById('lesson-notes-box').value = data.notes.notes_md || '';
    document.getElementById('notes-status').textContent = data.notes.updated_at ? `Saved ${data.notes.updated_at}` : '';
    renderConfusing();

    switchScreen('lesson');

    const pdfBar = document.getElementById('lesson-pdf-bar');
    const leftMd = document.getElementById('lesson-md-left');
    const rightMd = document.getElementById('lesson-md-right');
    if (data.is_pdf) {
      const pdfUrl = `/api/pdf?topic=${encodeURIComponent(topicId)}&lesson=${encodeURIComponent(lessonId)}`;
      pdfBar.style.display = 'block';
      pdfBar.innerHTML = `<div class="row-between"><span class="muted">PDF Chapter</span><div class="row-gap"><button class="btn btn-sm" type="button" onclick="openNotesModal('')">&#9998; Notes</button><a class="btn btn-sm" href="${pdfUrl}" target="_blank">Open PDF in new tab</a></div></div>
        <iframe src="${pdfUrl}" style="width:100%; height:62vh; border:1px solid var(--border-strong); border-radius:6px; margin-top:10px;"></iframe>`;
      leftMd.innerHTML = '';
      rightMd.innerHTML = `<p class="muted">Use <strong>&#9998; Notes</strong> to record takeaways while reading this PDF.</p>${buildCheckpointCardHtml(data)}`;
      state.lessonPages = [{ html: '', blockIds: [0], snippets: [] }];
    } else {
      pdfBar.style.display = 'none';
      state.lessonPages = paginateLessonMarkdown(data.study_md, data);
      const savedPos = data.reading_position || getLocalReadingPos(topicId, lessonId);
      state.lessonSpreadIdx = findSpreadForAnchor(savedPos, state.lessonPages, isWideSpread() ? 2 : 1);
    }

    renderLessonSpread(0);
  } catch (e) {
    alert(e.message);
  }
}

function renderConfusing() {
  const box = document.getElementById('confusing-list');
  if (!state.confusing.length) {
    box.innerHTML = '<div class="muted" style="font-size:0.84rem;">No passages bookmarked yet.</div>';
  } else {
    box.innerHTML = state.confusing.map((c, idx) =>
      `<div class="conf-item"><span>${esc(c)}</span><button class="btn btn-sm btn-danger" onclick="removeConfusing(${idx})">&times;</button></div>`
    ).join('');
  }
  refreshConfusingMarks();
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

let activeNotesExcerpt = '';
window.openNotesModal = function openNotesModal(excerptText = '') {
  activeNotesExcerpt = (excerptText || '').trim();
  const wrap = document.getElementById('notes-excerpt-wrap');
  const prev = document.getElementById('notes-excerpt-preview');
  if (activeNotesExcerpt) {
    wrap.style.display = 'block';
    prev.textContent = activeNotesExcerpt.slice(0, 600);
    document.getElementById('confusing-input').value = activeNotesExcerpt.replace(/\s+/g, ' ').slice(0, 110);
  } else {
    wrap.style.display = 'none';
  }
  document.getElementById('notes-modal').classList.add('open');
  document.getElementById('lesson-notes-box').focus();
};

document.getElementById('btn-close-notes-modal').addEventListener('click', () => {
  document.getElementById('notes-modal').classList.remove('open');
});
document.getElementById('notes-modal').addEventListener('click', (ev) => {
  if (ev.target.id === 'notes-modal') document.getElementById('notes-modal').classList.remove('open');
});
document.getElementById('btn-quote-to-notes').addEventListener('click', () => {
  if (!activeNotesExcerpt) return;
  const box = document.getElementById('lesson-notes-box');
  const quote = '> ' + activeNotesExcerpt.replace(/\s+/g, ' ').slice(0, 240) + '\n\n';
  box.value = (box.value.trim() ? box.value.trimEnd() + '\n\n' : '') + quote;
  box.focus();
  box.setSelectionRange(box.value.length, box.value.length);
});
document.getElementById('btn-bookmark-excerpt').addEventListener('click', () => {
  const snippet = (document.getElementById('confusing-input').value || activeNotesExcerpt).replace(/\s+/g, ' ').trim().slice(0, 140);
  if (!snippet) return;
  state.confusing.push(snippet);
  document.getElementById('confusing-input').value = '';
  renderConfusing();
  saveNotes();
  showToast('Bookmarked confusing passage');
});

state.quizIdx = 0;
state.quizAnswers = {};
state.quizResults = null;
state.quizResultMap = {};
state.quizExtraFeedback = {};
state.successRibbonAction = null;

function openSuccessRibbon(res) {
  const ov = document.getElementById('quiz-success-ribbon');
  if (!ov) return;
  const kicker = document.getElementById('ribbon-kicker-text');
  const title = document.getElementById('ribbon-title-text');
  kicker.textContent = `SUCCESS · PASSED ${res.score}/${res.total} (${res.pct}%)`;
  if (res.unlocked_lesson) {
    title.textContent = `Next: ${res.unlocked_lesson.title} \u2192`;
    state.successRibbonAction = () => openLesson(state.activeTopicId, res.unlocked_lesson.lesson_id);
  } else {
    title.textContent = 'Volume Complete · Back to Topics \u2192';
    state.successRibbonAction = () => switchScreen('topics');
  }
  try { document.activeElement?.blur(); } catch {}
  ov.classList.add('open');
}

function closeSuccessRibbon() {
  document.getElementById('quiz-success-ribbon')?.classList.remove('open');
  state.successRibbonAction = null;
}

function triggerSuccessRibbon() {
  const fn = state.successRibbonAction;
  closeSuccessRibbon();
  if (typeof fn === 'function') fn();
}

document.getElementById('btn-success-ribbon-go')?.addEventListener('click', triggerSuccessRibbon);
document.getElementById('btn-success-ribbon-dismiss')?.addEventListener('click', (ev) => {
  ev.stopPropagation();
  closeSuccessRibbon();
});
document.getElementById('quiz-success-ribbon')?.addEventListener('click', (ev) => {
  if (ev.target.id === 'quiz-success-ribbon') closeSuccessRibbon();
});

function isCodeQuestion(q) {
  return q && (q.type === 'code' || q.type === 'code_fix');
}

function readAnswerFromDom(q) {
  if (!q) return null;
  if (q.type === 'select_one') {
    const el = document.querySelector(`input[name="q_${q.id}"]:checked`);
    return el ? Number(el.value) : null;
  }
  if (q.type === 'select_many') {
    return Array.from(document.querySelectorAll(`input[name="q_${q.id}"]:checked`)).map((el) => Number(el.value));
  }
  const el = document.getElementById(`ans_${q.id}`);
  return el ? el.value : (state.quizAnswers[q.id] ?? '');
}

function saveCurrentQuizAnswer() {
  const qs = state.quizData?.questions || [];
  const q = qs[state.quizIdx];
  if (!q) return;
  const val = readAnswerFromDom(q);
  if (val !== undefined) state.quizAnswers[q.id] = val;
}

function isQuestionAnswered(q) {
  const val = state.quizAnswers[q.id];
  if (q.type === 'select_one') return typeof val === 'number' && !Number.isNaN(val);
  if (q.type === 'select_many') return Array.isArray(val) && val.length > 0;
  if (isCodeQuestion(q)) {
    return !!state.codePassed[q.id] || (typeof val === 'string' && val.trim().length > 0 && val.trim() !== String(q.starter || '').trim());
  }
  return String(val || '').trim().length > 0;
}

function collectAnswer(q) {
  saveCurrentQuizAnswer();
  const val = state.quizAnswers[q.id];
  if (q.type === 'select_one') return typeof val === 'number' ? val : null;
  if (q.type === 'select_many') return Array.isArray(val) ? val : [];
  if (isCodeQuestion(q)) return typeof val === 'string' ? val : (q.starter || '');
  return typeof val === 'string' ? val : '';
}

function renderQuizResultHtml(r) {
  if (!r) return '';
  let extra = '';
  if (r.needs_review) {
    extra = `<div class="row-gap" style="margin-top:10px;">
      <span class="muted">Self-check against rubric/reference:</span>
      <button type="button" class="btn btn-sm btn-primary" onclick="markSelfCheck('${esc(r.question_id)}', true)">Covered It</button>
      <button type="button" class="btn btn-sm btn-danger" onclick="markSelfCheck('${esc(r.question_id)}', false)">Missed It</button>
    </div>`;
  }
  return `<div class="feedback ${r.correct ? 'fb-ok' : (r.needs_review ? 'fb-info' : 'fb-bad')}">
    <div><strong>${r.correct ? 'Correct' : (r.needs_review ? 'Self-Check Required' : 'Incorrect')}</strong> — ${esc(r.feedback)}</div>
    ${r.rubric ? `<div style="margin-top:6px;"><strong>Rubric:</strong> ${esc(r.rubric)}</div>` : ''}
    ${r.explanation ? `<div style="margin-top:6px;"><strong>Explanation:</strong> ${esc(r.explanation)}</div>` : ''}
    ${extra}
  </div>`;
}

function updateQuizProgressChrome() {
  const qs = state.quizData?.questions || [];
  const qTabs = document.getElementById('quiz-bookmarks');
  if (qTabs) {
    const onQuiz = document.getElementById('screen-quiz')?.classList.contains('active');
    qTabs.classList.toggle('open', !!onQuiz && qs.length > 0);
    qTabs.innerHTML = qs.map((q, i) => {
      const r = state.quizResultMap[q.id];
      const cls = [
        'bookmark-tab',
        'bm-quiz-q',
        i === state.quizIdx ? 'active' : '',
        r ? (r.correct ? 'is-ok' : (r.needs_review ? 'is-review' : 'is-bad')) : (isQuestionAnswered(q) ? 'is-answered' : ''),
      ].filter(Boolean).join(' ');
      const suffix = r ? (r.correct ? ' \u2713' : (r.needs_review ? ' ?' : ' \u2717')) : '';
      return `<button type="button" class="${cls}" onclick="goToQuizQuestion(${i})" title="Question ${i + 1}">${`Q${i + 1}${suffix}`}</button>`;
    }).join('');
  }
  const ansCount = qs.filter(isQuestionAnswered).length;
  const summaryEl = document.getElementById('quiz-answered-summary');
  if (summaryEl) summaryEl.textContent = `${ansCount} of ${qs.length} answered`;
  const sealStatus = document.getElementById('quiz-seal-status');
  if (sealStatus) {
    const unans = qs.length - ansCount;
    sealStatus.innerHTML = unans > 0
      ? `<span class="muted">${unans} question(s) still unanswered.</span>`
      : '<strong style="color:var(--green);">All questions answered — ready to submit!</strong>';
  }
  const counterEl = document.getElementById('quiz-folio-counter');
  if (counterEl) counterEl.textContent = `Q${state.quizIdx + 1} / ${qs.length}`;

  const isFirst = state.quizIdx <= 0;
  const isLast = state.quizIdx >= qs.length - 1;

  document.querySelectorAll('.quiz-turn-prev').forEach((btn) => {
    btn.disabled = false;
    btn.title = isFirst ? 'Back to Chapter [P / \u2190]' : 'Previous Question [P / \u2190]';
    const hintEl = btn.querySelector('.page-corner-hint');
    if (hintEl) hintEl.textContent = isFirst ? 'Ch.' : '\u2190';
  });
  document.querySelectorAll('.quiz-turn-next').forEach((btn) => {
    btn.disabled = !qs.length;
    btn.title = isLast ? 'Submit Quiz [N / \u2192]' : 'Next Question [N / \u2192]';
    const hintEl = btn.querySelector('.page-corner-hint');
    if (hintEl) hintEl.textContent = isLast ? 'Submit' : '\u2192';
  });
}

function quizStepBack() {
  if (!state.quizData?.questions?.length) return;
  if (state.quizIdx > 0) {
    goToQuizQuestion(state.quizIdx - 1);
  } else if (state.activeTopicId && state.activeLessonId) {
    openLesson(state.activeTopicId, state.activeLessonId);
  }
}

function quizStepForward() {
  const qs = state.quizData?.questions || [];
  if (!qs.length) return;
  if (state.quizIdx < qs.length - 1) {
    goToQuizQuestion(state.quizIdx + 1);
  } else {
    submitQuiz();
  }
}

window.goToQuizQuestion = (idx) => {
  const qs = state.quizData?.questions || [];
  if (!qs.length) return;
  saveCurrentQuizAnswer();
  state.quizIdx = Math.max(0, Math.min(idx, qs.length - 1));
  renderCurrentQuizQuestion();
};

function renderCurrentQuizQuestion() {
  const qs = state.quizData?.questions || [];
  const q = qs[state.quizIdx];
  if (!q) return;

  const leftStage = document.getElementById('quiz-question-stage');
  const rightStage = document.getElementById('quiz-right-stage');
  const saved = state.quizAnswers[q.id];
  const tagStr = (q.tags || []).map((t) => `<span class="badge">${esc(t)}</span>`).join(' ');
  const hoverToolbar = `<div class="hover-actions">
    <button type="button" class="hover-pill-btn ask-btn" onclick="openAskForQuizQuestion('${esc(q.id)}')" title="Ask your configured AI about this question">&#10022; Ask AI</button>
    <button type="button" class="hover-pill-btn" onclick="copyQuizQuestionContext('${esc(q.id)}', this)" title="Copy question &amp; chapter context to clipboard for any external AI">&#10697; Copy</button>
  </div>`;

  const gradedResult = state.quizResultMap[q.id];
  const extraFb = state.quizExtraFeedback[q.id] || '';

  if (isCodeQuestion(q)) {
    // Coding Workbench Split: Left = Problem + Open Tests | Right = Full-Height Editor + Bun Output
    leftStage.innerHTML = `<div class="q-card hover-block" id="qcard_${esc(q.id)}" style="flex:1; display:flex; flex-direction:column; margin-bottom:0;">
      ${hoverToolbar}
      <div class="row-between" style="margin-bottom:8px;">
        <strong style="font-size:1.06rem;">Q${state.quizIdx + 1}. ${esc(q.prompt)}</strong>
        <div class="row-gap"><span class="badge">${esc(q.type)}</span>${tagStr}</div>
      </div>
      ${q.description ? `<p class="muted" style="margin-bottom:10px;">${esc(q.description)}</p>` : ''}
      ${q.open_tests ? `<div style="margin-top:4px;">
        <div class="muted" style="font-size:0.8rem; text-transform:uppercase; letter-spacing:0.08em;">Open Test Cases${q.has_hidden_tests ? ' (+ hidden tests on run)' : ''}</div>
        <pre class="quiz-open-tests"><code>${esc(q.open_tests)}</code></pre>
      </div>` : ''}
    </div>`;

    const codeVal = typeof saved === 'string' ? saved : (q.starter || '');
    rightStage.innerHTML = `<div class="quiz-code-workbench">
      <div class="row-between">
        <strong style="font-size:0.94rem;">Solution Workbench</strong>
        <button class="btn btn-sm btn-primary" type="button" onclick="runCodeTask('${esc(q.id)}')">&#9654; Run Tests (Bun)</button>
      </div>
      <textarea class="code-input" id="ans_${esc(q.id)}" spellcheck="false">${esc(codeVal)}</textarea>
      <div id="fb_${esc(q.id)}">${extraFb}${renderQuizResultHtml(gradedResult)}</div>
    </div>`;
  } else {
    // Concept Question Split: Left = Focused Question + Input | Right = Examination Seal & Graded Explanation
    let inputBody = '';
    if (q.type === 'select_one') {
      inputBody = q.choices.map((c, ci) =>
        `<label class="q-choice"><input type="radio" name="q_${esc(q.id)}" value="${ci}" ${saved === ci ? 'checked' : ''} style="width:auto; margin-top:4px;" /><span><strong>${ci + 1}.</strong> ${esc(c)}</span></label>`
      ).join('');
    } else if (q.type === 'select_many') {
      const arr = Array.isArray(saved) ? saved : [];
      inputBody = q.choices.map((c, ci) =>
        `<label class="q-choice"><input type="checkbox" name="q_${esc(q.id)}" value="${ci}" ${arr.includes(ci) ? 'checked' : ''} style="width:auto; margin-top:4px;" /><span>${esc(c)}</span></label>`
      ).join('');
    } else if (q.type === 'fill_blank') {
      inputBody = `<input type="text" id="ans_${esc(q.id)}" value="${esc(saved || '')}" placeholder="Type your answer..." />`;
    } else {
      inputBody = `${q.description ? `<p class="muted" style="margin-bottom:8px;">${esc(q.description)}</p>` : ''}
        <textarea id="ans_${esc(q.id)}" rows="6" placeholder="Explain in your own words...">${esc(saved || '')}</textarea>
        <div class="row-gap" style="margin-top:8px;">
          <button type="button" class="btn btn-sm" onclick="askAiFeedback('${esc(q.id)}')">Optional AI Feedback (${esc(state.config.provider)})</button>
        </div>`;
    }

    leftStage.innerHTML = `<div class="q-card hover-block" id="qcard_${esc(q.id)}" style="margin-bottom:0;">
      ${hoverToolbar}
      <div style="margin-bottom:12px;">
        <div class="row-gap" style="margin-bottom:6px;"><span class="muted" style="font-size:0.78rem; text-transform:uppercase; letter-spacing:0.12em;">Question ${state.quizIdx + 1}</span>${tagStr}</div>
        <div style="font-size:1.15rem; font-weight:700; line-height:1.45; color:var(--text);">${esc(q.prompt)}</div>
      </div>
      ${inputBody}
    </div>`;

    const ansCount = qs.filter(isQuestionAnswered).length;
    const unans = qs.length - ansCount;
    rightStage.innerHTML = `<div id="fb_${esc(q.id)}">${extraFb}${renderQuizResultHtml(gradedResult)}</div>
      ${!gradedResult ? `<div class="quiz-seal-note">
        <div class="muted" style="font-size:0.74rem; text-transform:uppercase; letter-spacing:0.16em; margin-bottom:6px;">&#10022; Examination Seal</div>
        <p style="font-size:0.95rem; margin-bottom:8px;">
          Pass threshold: <strong>${Math.round((state.quizData.pass_threshold || 0.8) * 100)}%</strong>.
          <span id="quiz-seal-status">${unans > 0 ? `<span class="muted">${unans} question(s) still unanswered.</span>` : '<strong style="color:var(--green);">All questions answered — ready to submit!</strong>'}</span>
        </p>
        <div class="muted" style="font-size:0.82rem; font-style:italic;">
          Turn the page corners (or press <strong>P / &larr;</strong> and <strong>N / &rarr;</strong>) to move between questions — on the final question, turning forward submits the quiz.
        </div>
      </div>` : ''}`;
  }

  // Live-save answers as user interacts so pips & counts stay instant
  const bindSave = () => {
    saveCurrentQuizAnswer();
    updateQuizProgressChrome();
  };
  leftStage.querySelectorAll('input, textarea').forEach((el) => {
    el.addEventListener('change', bindSave);
    el.addEventListener('input', bindSave);
  });
  rightStage.querySelectorAll('input, textarea').forEach((el) => {
    el.addEventListener('change', bindSave);
    el.addEventListener('input', bindSave);
  });

  updateQuizProgressChrome();
}

document.querySelectorAll('.quiz-turn-prev').forEach((b) => b.addEventListener('click', quizStepBack));
document.querySelectorAll('.quiz-turn-next').forEach((b) => b.addEventListener('click', quizStepForward));

window.applyRevealedAnswer = (qid) => {
  const rev = (state.quizHelpMap || {})[qid];
  const q = (state.quizData?.questions || []).find((x) => x.id === qid);
  if (!rev || !q) return;
  if (q.type === 'select_one' && Array.isArray(rev.correct_indices) && rev.correct_indices.length) {
    state.quizAnswers[qid] = rev.correct_indices[0];
  } else if (q.type === 'select_many' && Array.isArray(rev.correct_indices)) {
    state.quizAnswers[qid] = [...rev.correct_indices];
  } else if ((q.type === 'fill_blank' || q.type === 'short_text' || q.type === 'explain') && rev.fill_value) {
    state.quizAnswers[qid] = rev.fill_value;
  } else if (isCodeQuestion(q) && rev.reference_code) {
    state.quizAnswers[qid] = rev.reference_code;
  }
  renderCurrentQuizQuestion();
};

async function revealCurrentQuizHelp() {
  const qs = state.quizData?.questions || [];
  const q = qs[state.quizIdx];
  if (!q || !state.activeTopicId || !state.activeLessonId) return;
  const fb = document.getElementById(`fb_${q.id}`);
  try {
    const res = await api('/api/quiz/reveal', {
      method: 'POST',
      body: { topic_id: state.activeTopicId, lesson_id: state.activeLessonId, question_id: q.id },
    });
    state.quizHelpMap = state.quizHelpMap || {};
    state.quizHelpMap[q.id] = res;

    const canFill = (
      (q.type === 'select_one' && Array.isArray(res.correct_indices) && res.correct_indices.length > 0) ||
      (q.type === 'select_many' && Array.isArray(res.correct_indices) && res.correct_indices.length > 0) ||
      ((q.type === 'fill_blank' || q.type === 'short_text' || q.type === 'explain') && !!res.fill_value) ||
      (isCodeQuestion(q) && !!res.reference_code)
    );
    let html = `<div class="feedback fb-info">
      <div class="row-between" style="margin-bottom:6px;">
        <strong>&#10022; Help · Answer Key</strong>
        ${canFill ? `<button type="button" class="btn btn-sm" onclick="applyRevealedAnswer('${esc(q.id)}')">Fill Answer</button>` : ''}
      </div>`;
    if (res.answer_lines && res.answer_lines.length) {
      html += `<div><strong>Answer:</strong> ${res.answer_lines.map((line) => esc(line)).join('<br>')}</div>`;
    }
    if (res.reference_code) {
      html += `<pre style="margin-top:8px; background:var(--code-bg); color:var(--code-text); padding:9px 11px; border-radius:4px; overflow:auto; max-height:220px; border:1px solid var(--border);"><code>${esc(res.reference_code)}</code></pre>`;
    }
    if (res.rubric) {
      html += `<div style="margin-top:6px;"><strong>Rubric:</strong> ${esc(res.rubric)}</div>`;
    }
    if (res.explanation) {
      html += `<div style="margin-top:6px;"><strong>Explanation:</strong> ${esc(res.explanation)}</div>`;
    }
    if (!res.answer_lines?.length && !res.reference_code && !res.rubric && !res.explanation) {
      html += `<div class="muted">No answer key is stored for this question. Click the question text to <strong>Ask AI</strong> or <strong>Copy</strong> context.</div>`;
    }
    html += '</div>';
    state.quizExtraFeedback[q.id] = html;
    if (fb) fb.innerHTML = html + renderQuizResultHtml(state.quizResultMap[q.id]);
  } catch (e) {
    if (fb) fb.innerHTML = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
  }
}
document.getElementById('btn-quiz-help')?.addEventListener('click', revealCurrentQuizHelp);

async function openQuiz(topicId, lessonId) {
  const data = await api(`/api/quiz?topic=${encodeURIComponent(topicId)}&lesson=${encodeURIComponent(lessonId)}`);
  state.activeTopicId = topicId;
  state.activeLessonId = lessonId;
  state.quizData = data;
  state.quizIdx = 0;
  state.quizAnswers = {};
  state.quizResults = null;
  state.quizResultMap = {};
  state.quizExtraFeedback = {};
  state.quizHelpMap = {};
  state.codePassed = {};
  state.selfChecked = {};
  closeSuccessRibbon();

  document.getElementById('quiz-empty').style.display = 'none';
  document.getElementById('quiz-view').style.display = 'flex';
  document.getElementById('quiz-right-empty').style.display = 'none';
  document.getElementById('quiz-right-view').style.display = 'flex';
  document.getElementById('quiz-banner').style.display = 'none';
  document.getElementById('quiz-title').textContent = data.lesson_title;
  document.getElementById('quiz-meta').textContent = `${data.questions.length} question(s) · pass ${Math.round(data.pass_threshold * 100)}%`;

  renderCurrentQuizQuestion();
  switchScreen('quiz');
}

window.runCodeTask = async (qid) => {
  saveCurrentQuizAnswer();
  const fb = document.getElementById(`fb_${qid}`);
  const pendingHtml = '<div class="feedback fb-info">Running open &amp; hidden tests via Bun...</div>';
  if (fb) fb.innerHTML = pendingHtml;
  try {
    const code = state.quizAnswers[qid] ?? '';
    const res = await api('/api/code/run', {
      method: 'POST',
      body: { topic_id: state.activeTopicId, lesson_id: state.activeLessonId, question_id: qid, code },
    });
    state.codePassed[qid] = !!res.passed;
    const o = res.open || {}, h = res.hidden || {};
    let html = `<div class="feedback ${res.passed ? 'fb-ok' : 'fb-bad'}">`;
    if (res.error) html += `<div>Error: ${esc(res.error)}</div>`;
    if (o.ran) html += `<div>Open tests: ${o.pass_count} passed, ${o.fail_count} failed</div>`;
    if (o.ran && !o.passed && o.output) html += `<pre style="margin-top:6px;white-space:pre-wrap;max-height:150px;overflow:auto;">${esc(o.output.slice(0, 1200))}</pre>`;
    if (h.ran) html += `<div>Hidden tests: ${h.pass_count} passed, ${h.fail_count} failed${h.passed ? '' : ' (details hidden)'}</div>`;
    html += '</div>';
    state.quizExtraFeedback[qid] = html;
    if (fb) fb.innerHTML = html + renderQuizResultHtml(state.quizResultMap[qid]);
    updateQuizProgressChrome();
  } catch (e) {
    const errHtml = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
    state.quizExtraFeedback[qid] = errHtml;
    if (fb) fb.innerHTML = errHtml;
  }
};

window.askAiFeedback = async (qid, confirmRemote = false) => {
  const fb = document.getElementById(`fb_${qid}`);
  const q = (state.quizData?.questions || []).find((x) => x.id === qid);
  const ans = collectAnswer(q);
  if (!String(ans || '').trim()) {
    const msg = '<div class="feedback fb-bad">Write an answer first.</div>';
    if (fb) fb.innerHTML = msg;
    return;
  }
  if (fb) fb.innerHTML = `<div class="feedback fb-info">Requesting feedback from provider: <strong>${esc(state.config.provider)}</strong>...</div>`;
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
      const html = `<div class="feedback fb-info">
        <div>${esc(res.error)}</div>
        <button type="button" class="btn btn-sm btn-primary" style="margin-top:8px;" onclick="askAiFeedback('${esc(qid)}', true)">Confirm &amp; Send Current Question Only (${esc(res.provider)})</button>
      </div>`;
      state.quizExtraFeedback[qid] = html;
      if (fb) fb.innerHTML = html;
      return;
    }
    if (res.passed !== null && res.passed !== undefined) state.selfChecked[qid] = !!res.passed;
    const tag = `${res.provider}${res.model ? ' / ' + res.model : ''}${res.cached ? ' [cached]' : ''}`;
    const html = `<div class="feedback ${res.passed ? 'fb-ok' : 'fb-info'}">
      <div><strong>Provider:</strong> ${esc(tag)} ${res.score !== null && res.score !== undefined ? `· Score: ${res.score}/100` : ''}</div>
      <div style="margin-top:4px;">${esc(res.feedback || res.error)}</div>
    </div>`;
    state.quizExtraFeedback[qid] = html;
    if (fb) fb.innerHTML = html + renderQuizResultHtml(state.quizResultMap[qid]);
  } catch (e) {
    const errHtml = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
    state.quizExtraFeedback[qid] = errHtml;
    if (fb) fb.innerHTML = errHtml;
  }
};

window.markSelfCheck = (qid, val) => {
  state.selfChecked[qid] = val;
  submitQuiz();
};

async function submitQuiz() {
  if (!state.quizData) return;
  saveCurrentQuizAnswer();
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

  state.quizResults = res;
  state.quizResultMap = {};
  for (const r of res.results) state.quizResultMap[r.question_id] = r;

  const banner = document.getElementById('quiz-banner');
  banner.style.display = 'block';
  banner.innerHTML = `<div class="feedback ${res.passed ? 'fb-ok' : 'fb-bad'}" style="margin-bottom:12px;">
    <div class="row-between">
      <div><strong>${res.passed ? 'PASSED' : 'NOT YET PASSED'}:</strong> ${res.score}/${res.total} (${res.pct}%)
      ${res.passed && res.unlocked_lesson ? ` — Unlocked: <strong>${esc(res.unlocked_lesson.title)}</strong>` : ''}</div>
      ${res.passed && res.unlocked_lesson ? `<button type="button" class="btn btn-primary btn-sm" onclick="openLesson('${esc(state.activeTopicId)}','${esc(res.unlocked_lesson.lesson_id)}')">Next Chapter &rarr;</button>` : ''}
    </div>
  </div>`;

  // If not yet passed and there is a self-check or missed item, jump to the first one needing attention
  if (!res.passed) {
    const needsIdx = state.quizData.questions.findIndex((q) => {
      const r = state.quizResultMap[q.id];
      return r && (r.needs_review || !r.correct);
    });
    if (needsIdx >= 0) state.quizIdx = needsIdx;
  }

  renderCurrentQuizQuestion();
  loadReviewBadge();

  if (res.passed) {
    openSuccessRibbon(res);
  }
}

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
  state.reviewItemMap = state.reviewItemMap || {};
  state.reviewItemMap[uid] = item;
  return `<div class="card hover-block" style="background:var(--surface-2); margin-top:10px;">
    <div class="hover-actions">
      <button type="button" class="hover-pill-btn ask-btn" onclick="openAskForReviewItem('${uid}')" title="Ask your configured AI about this review question">&#10022; Ask AI</button>
      <button type="button" class="hover-pill-btn" onclick="copyReviewItemContext('${uid}', this)" title="Copy review question context to clipboard">&#10697; Copy</button>
    </div>
    <div class="row-between">
      <div><strong>${esc(item.prompt)}</strong><div class="muted" style="font-size:0.82rem;">${esc(item.topic_id)} / ${esc(item.lesson_title)} · missed ${item.wrong_count}x · streak ${item.streak}${item.next_due ? ` · due ${item.next_due}` : ''}</div></div>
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
      <div class="row-between"><h3 style="margin:0;">${esc(s.title || '(Unnamed pack)')}</h3><span class="badge ${res.valid ? 'b-done' : 'b-err'}">${res.valid ? 'VALID PACK' : 'INVALID'}</span></div>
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

// =========================================================================
// Click-to-Select Ask-AI & Copy-Context-to-Clipboard (Passages & Questions)
// =========================================================================
let activeAskCtx = null;

function clearSelectedBlocks(exceptEl = null) {
  document.querySelectorAll('.hover-block.is-selected').forEach((el) => {
    if (el !== exceptEl) el.classList.remove('is-selected');
  });
}

let _mouseDownBlock = null;
document.addEventListener('mousedown', (ev) => {
  _mouseDownBlock = ev.target.closest('.hover-block');
});

document.addEventListener('click', (ev) => {
  let block = ev.target.closest('.hover-block');
  // If the user dragged to highlight text starting inside a block and released slightly outside it, keep it selected
  if (!block && _mouseDownBlock && getSelectedTextWithin(_mouseDownBlock)) {
    clearSelectedBlocks(_mouseDownBlock);
    _mouseDownBlock.classList.add('is-selected');
    _mouseDownBlock = null;
    return;
  }
  _mouseDownBlock = null;
  if (!block) {
    if (!ev.target.closest('.modal')) clearSelectedBlocks();
    return;
  }
  // Ignore clicks on interactive controls inside a block (buttons, links, radios, inputs, details)
  if (ev.target.closest('button, a, input, textarea, select, label, summary, .hover-actions')) {
    return;
  }
  const hasHighlight = !!getSelectedTextWithin(block);
  if (hasHighlight) {
    clearSelectedBlocks(block);
    block.classList.add('is-selected');
    return;
  }
  const already = block.classList.contains('is-selected');
  clearSelectedBlocks();
  if (!already) block.classList.add('is-selected');
});

document.addEventListener('keydown', (ev) => {
  // Flying Success Ribbon: Enter immediately advances to next chapter, Esc dismisses
  const ribbonOpen = document.getElementById('quiz-success-ribbon')?.classList.contains('open');
  if (ribbonOpen) {
    if (ev.key === 'Enter') {
      ev.preventDefault();
      triggerSuccessRibbon();
    } else if (ev.key === 'Escape') {
      ev.preventDefault();
      closeSuccessRibbon();
    }
    return;
  }

  if (ev.key === 'Escape') {
    clearSelectedBlocks();
    document.getElementById('fullview-modal')?.classList.remove('open');
    document.getElementById('notes-modal')?.classList.remove('open');
    document.getElementById('ask-ai-modal')?.classList.remove('open');
    document.getElementById('provider-modal')?.classList.remove('open');
    return;
  }

  if (document.querySelector('.modal-bg.open')) return;

  const tag = (ev.target && ev.target.tagName) ? ev.target.tagName.toUpperCase() : '';
  const inputType = tag === 'INPUT' ? String(ev.target.type || '').toLowerCase() : '';
  const isTextTyping = tag === 'TEXTAREA' || tag === 'SELECT' || (tag === 'INPUT' && !['radio', 'checkbox'].includes(inputType));

  // Quiz Enter shortcut: when current question is answered/checked, Enter moves to next question (or submits on last)
  const quizActive = document.getElementById('screen-quiz')?.classList.contains('active');
  if (quizActive && ev.key === 'Enter' && !ev.ctrlKey && !ev.metaKey && !ev.altKey && tag !== 'TEXTAREA' && tag !== 'BUTTON' && tag !== 'A') {
    const qs = state.quizData?.questions || [];
    const q = qs[state.quizIdx];
    if (q) {
      saveCurrentQuizAnswer();
      if (isQuestionAnswered(q)) {
        ev.preventDefault();
        try { document.activeElement?.blur(); } catch {}
        quizStepForward();
        return;
      }
    }
  }

  if (isTextTyping || ev.ctrlKey || ev.metaKey || ev.altKey) return;

  // Quiz keyboard navigation: Left/Right (or P/N) step questions (last question forward -> submit); 1-9 select multiple choice
  if (quizActive && state.quizData && state.quizData.questions?.length) {
    if (ev.key === 'ArrowRight' || ev.key === 'n' || ev.key === 'N') {
      ev.preventDefault();
      quizStepForward();
      return;
    }
    if (ev.key === 'ArrowLeft' || ev.key === 'p' || ev.key === 'P') {
      ev.preventDefault();
      quizStepBack();
      return;
    }
    if (/^[1-9]$/.test(ev.key)) {
      const q = state.quizData.questions[state.quizIdx];
      const ci = Number(ev.key) - 1;
      if (q && q.type === 'select_one' && ci < (q.choices || []).length) {
        const radio = document.querySelector(`input[name="q_${q.id}"][value="${ci}"]`);
        if (radio) {
          radio.checked = true;
          state.quizAnswers[q.id] = ci;
          updateQuizProgressChrome();
        }
      }
      return;
    }
  }

  // Page turning on Lesson screen: N / ArrowRight -> next page, P / ArrowLeft -> previous page
  const lessonActive = document.getElementById('screen-lesson')?.classList.contains('active');
  if (!lessonActive || !state.lessonData || state.lessonData.is_pdf) return;

  if (ev.key === 'n' || ev.key === 'N' || ev.key === 'ArrowRight') {
    ev.preventDefault();
    turnLessonPage(1);
  } else if (ev.key === 'p' || ev.key === 'P' || ev.key === 'ArrowLeft') {
    ev.preventDefault();
    turnLessonPage(-1);
  }
});

function showToast(msg) {
  const el = document.getElementById('copy-toast');
  if (!el) return;
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.remove('show'), 2200);
}

async function copyTextToClipboard(text) {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {}
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try { ok = document.execCommand('copy'); } catch {}
  document.body.removeChild(ta);
  return ok;
}

function getSelectedTextWithin(el) {
  try {
    const sel = window.getSelection();
    if (!sel || sel.isCollapsed) return '';
    const txt = sel.toString().trim();
    if (!txt) return '';
    if (el && sel.anchorNode && el.contains(sel.anchorNode)) return txt;
    return '';
  } catch {
    return '';
  }
}

function buildContextClipboardText(ctx, customPrompt = '') {
  const lines = [];
  if (ctx.topicTitle || ctx.topicId) lines.push(`Topic: ${ctx.topicTitle || ctx.topicId}`);
  if (ctx.lessonTitle || ctx.lessonId) lines.push(`Lesson: ${ctx.lessonTitle || ctx.lessonId}`);
  lines.push(ctx.kind === 'question' ? 'Kind: Quiz / Review Question' : 'Kind: Lesson Passage');
  lines.push('');
  lines.push('--- Excerpt ---');
  lines.push(ctx.selectedText || '');
  lines.push('--- End Excerpt ---');
  lines.push('');
  const qText = (customPrompt || '').trim() || (
    ctx.kind === 'question'
      ? 'Help me understand the concept behind this question (give a clear explanation or hint without spoiling the answer).'
      : 'Explain this passage clearly in simpler words with a concrete example.'
  );
  lines.push(`Question: ${qText}`);
  return lines.join('\n');
}

let activeFullViewCtx = null;
function openFullViewModal(el, meta) {
  const kindLabel = el.tagName === 'TABLE' ? 'Table — Full View'
    : el.tagName === 'PRE' ? 'Code Block — Full View'
    : 'Passage — Full View';
  const bIdx = el.dataset ? el.dataset.blockIdx : undefined;
  const fullHtml = (bIdx !== undefined && state.lessonFullBlocks) ? state.lessonFullBlocks[bIdx] : null;
  const body = document.getElementById('fullview-content');
  body.innerHTML = '';
  if (fullHtml) {
    body.innerHTML = fullHtml;
  } else {
    body.appendChild(el.cloneNode(true));
  }
  const rawText = (body.innerText || body.textContent || '').trim();
  activeFullViewCtx = { ...meta, selectedText: rawText };
  document.getElementById('fullview-title').textContent = kindLabel;
  document.getElementById('fullview-subtitle').textContent =
    `${meta.topicTitle || meta.topicId || ''} · ${meta.lessonTitle || meta.lessonId || ''}`;
  document.getElementById('fullview-modal').classList.add('open');
}

document.getElementById('btn-close-fullview').addEventListener('click', () => {
  document.getElementById('fullview-modal').classList.remove('open');
});
document.getElementById('fullview-modal').addEventListener('click', (ev) => {
  if (ev.target.id === 'fullview-modal') document.getElementById('fullview-modal').classList.remove('open');
});
document.getElementById('btn-fullview-ask').addEventListener('click', () => {
  if (!activeFullViewCtx) return;
  document.getElementById('fullview-modal').classList.remove('open');
  openAskAiModal(activeFullViewCtx);
});
document.getElementById('btn-fullview-note').addEventListener('click', () => {
  if (!activeFullViewCtx) return;
  document.getElementById('fullview-modal').classList.remove('open');
  openNotesModal(activeFullViewCtx.selectedText || '');
});
document.getElementById('btn-fullview-copy').addEventListener('click', async () => {
  if (!activeFullViewCtx) return;
  const payload = buildContextClipboardText(activeFullViewCtx);
  if (await copyTextToClipboard(payload)) {
    showToast('Copied full context to clipboard');
  }
});

function refreshConfusingMarks() {
  const marks = (state.confusing || [])
    .map((c) => normSnippet(c).toLowerCase())
    .filter((c) => c.length >= 4);
  document.querySelectorAll('#lesson-md-left .hover-block, #lesson-md-right .hover-block').forEach((wrap) => {
    const contentEl = wrap.firstElementChild;
    const blockTxt = normSnippet(contentEl ? contentEl.textContent : '').toLowerCase();
    const matched = marks.find((m) => {
      const needle = m.slice(0, 42);
      return blockTxt.includes(needle) || (blockTxt.length >= 16 && m.includes(blockTxt.slice(0, 42)));
    });
    const oldPin = wrap.querySelector(':scope > .confusing-pin');
    if (matched) {
      wrap.classList.add('has-confusing');
      if (!oldPin) {
        const pin = document.createElement('button');
        pin.type = 'button';
        pin.className = 'confusing-pin';
        pin.innerHTML = '&#9873;';
        pin.title = 'Marked confusing — click to open Margin Notes & Bookmarks';
        pin.addEventListener('click', (ev) => {
          ev.stopPropagation();
          openNotesModal('');
        });
        wrap.appendChild(pin);
      }
    } else {
      wrap.classList.remove('has-confusing');
      if (oldPin) oldPin.remove();
    }
  });
}

function enhanceHoverableBlocks(container, meta) {
  if (!container) return;
  const targets = Array.from(container.children).filter((el) =>
    ['H1', 'H2', 'H3', 'P', 'UL', 'OL', 'BLOCKQUOTE', 'PRE', 'TABLE'].includes(el.tagName)
  );
  targets.forEach((child) => {
    const wrap = document.createElement('div');
    wrap.className = 'hover-block';
    child.parentNode.insertBefore(wrap, child);
    wrap.appendChild(child);

    const bar = document.createElement('div');
    bar.className = 'hover-actions';

    const askBtn = document.createElement('button');
    askBtn.type = 'button';
    askBtn.className = 'hover-pill-btn ask-btn';
    askBtn.innerHTML = '&#10022; Ask AI';
    askBtn.title = 'Ask your configured AI about this passage';
    askBtn.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const chosen = getSelectedTextWithin(child) || (child.innerText || child.textContent || '').trim();
      openAskAiModal({ ...meta, selectedText: chosen });
    });

    const noteBtn = document.createElement('button');
    noteBtn.type = 'button';
    noteBtn.className = 'hover-pill-btn';
    noteBtn.innerHTML = '&#9998; Note';
    noteBtn.title = 'Add a margin note or mark this passage as confusing';
    noteBtn.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const chosen = getSelectedTextWithin(child) || (child.innerText || child.textContent || '').trim();
      openNotesModal(chosen);
    });

    bar.appendChild(askBtn);
    bar.appendChild(noteBtn);

    if (['TABLE', 'PRE', 'BLOCKQUOTE', 'UL', 'OL', 'P'].includes(child.tagName)) {
      const fullBtn = document.createElement('button');
      fullBtn.type = 'button';
      fullBtn.className = 'hover-pill-btn';
      fullBtn.innerHTML = '&#10530; Full';
      fullBtn.title = 'Open uninterrupted full-screen view (ideal for wide tables & code blocks)';
      fullBtn.addEventListener('click', (ev) => {
        ev.stopPropagation();
        openFullViewModal(child, meta);
      });
      bar.appendChild(fullBtn);
    }

    const copyBtn = document.createElement('button');
    copyBtn.type = 'button';
    copyBtn.className = 'hover-pill-btn';
    copyBtn.innerHTML = '&#10697; Copy';
    copyBtn.title = 'Copy passage + lesson context to clipboard for another AI client';
    copyBtn.addEventListener('click', async (ev) => {
      ev.stopPropagation();
      const chosen = getSelectedTextWithin(child) || (child.innerText || child.textContent || '').trim();
      const payload = buildContextClipboardText({ ...meta, selectedText: chosen });
      const ok = await copyTextToClipboard(payload);
      if (ok) {
        const orig = copyBtn.innerHTML;
        copyBtn.textContent = 'Copied \u2713';
        showToast('Copied passage & chapter context to clipboard');
        setTimeout(() => { copyBtn.innerHTML = orig; }, 1400);
      }
    });

    bar.appendChild(copyBtn);
    wrap.appendChild(bar);
  });
  refreshConfusingMarks();
}

function formatQuestionContextText(q) {
  const parts = [q.prompt || ''];
  if (q.description) parts.push(q.description);
  if (q.choices && q.choices.length) {
    parts.push('Choices:\n' + q.choices.map((c, i) => `  ${String.fromCharCode(65 + i)}) ${c}`).join('\n'));
  }
  if (q.starter) parts.push('Starter code:\n' + q.starter);
  if (q.open_tests) parts.push('Open tests:\n' + q.open_tests);
  return parts.join('\n\n').trim();
}

window.openAskForQuizQuestion = (qid) => {
  const q = (state.quizData?.questions || []).find((x) => x.id === qid);
  if (!q) return;
  const cardEl = document.getElementById(`qcard_${qid}`);
  const sel = getSelectedTextWithin(cardEl);
  openAskAiModal({
    kind: 'question',
    topicId: state.activeTopicId,
    lessonId: state.activeLessonId,
    questionId: q.id,
    topicTitle: state.lessonData?.topic_title || state.activeTopicId || '',
    lessonTitle: state.quizData?.lesson_title || state.activeLessonId || '',
    selectedText: sel || formatQuestionContextText(q),
  });
};

window.copyQuizQuestionContext = async (qid, btnEl) => {
  const q = (state.quizData?.questions || []).find((x) => x.id === qid);
  if (!q) return;
  const cardEl = document.getElementById(`qcard_${qid}`);
  const sel = getSelectedTextWithin(cardEl);
  const text = buildContextClipboardText({
    kind: 'question',
    topicId: state.activeTopicId,
    lessonId: state.activeLessonId,
    topicTitle: state.lessonData?.topic_title || state.activeTopicId || '',
    lessonTitle: state.quizData?.lesson_title || state.activeLessonId || '',
    selectedText: sel || formatQuestionContextText(q),
  });
  if (await copyTextToClipboard(text)) {
    showToast('Copied question context to clipboard');
    if (btnEl) {
      const orig = btnEl.innerHTML;
      btnEl.textContent = 'Copied \u2713';
      setTimeout(() => { btnEl.innerHTML = orig; }, 1400);
    }
  }
};

window.openAskForReviewItem = (uid) => {
  const item = (state.reviewItemMap || {})[uid];
  if (!item) return;
  const q = item.question;
  openAskAiModal({
    kind: 'question',
    topicId: item.topic_id,
    lessonId: item.lesson_id,
    questionId: item.question_id,
    topicTitle: item.topic_id,
    lessonTitle: item.lesson_title || item.lesson_id,
    selectedText: q ? formatQuestionContextText(q) : item.prompt,
  });
};

window.copyReviewItemContext = async (uid, btnEl) => {
  const item = (state.reviewItemMap || {})[uid];
  if (!item) return;
  const q = item.question;
  const text = buildContextClipboardText({
    kind: 'question',
    topicId: item.topic_id,
    lessonId: item.lesson_id,
    topicTitle: item.topic_id,
    lessonTitle: item.lesson_title || item.lesson_id,
    selectedText: q ? formatQuestionContextText(q) : item.prompt,
  });
  if (await copyTextToClipboard(text)) {
    showToast('Copied review question context to clipboard');
    if (btnEl) {
      const orig = btnEl.innerHTML;
      btnEl.textContent = 'Copied \u2713';
      setTimeout(() => { btnEl.innerHTML = orig; }, 1400);
    }
  }
};

function openAskAiModal(ctx) {
  activeAskCtx = ctx;
  const askModal = document.getElementById('ask-ai-modal');
  const modelPart = state.config.model ? ` / ${state.config.model}` : '';
  document.getElementById('ask-provider-badge').textContent = `AI: ${state.config.provider}${modelPart}`;
  document.getElementById('ask-context-label').textContent =
    `${ctx.topicTitle || ctx.topicId || 'Study'} · ${ctx.lessonTitle || ctx.lessonId || 'Passage'}`;
  document.getElementById('ask-excerpt-preview').textContent = (ctx.selectedText || '').slice(0, 1400);
  const inputEl = document.getElementById('ask-user-prompt');
  inputEl.value = '';
  inputEl.placeholder = ctx.kind === 'question'
    ? 'Give me a conceptual hint without spoiling the exact answer.'
    : 'Explain this clearly in simpler words with a concrete example.';
  document.getElementById('ask-ai-response').innerHTML = '';
  askModal.classList.add('open');
  inputEl.focus();
}

async function sendAskAiRequest(confirmRemote = false) {
  if (!activeAskCtx) return;
  const box = document.getElementById('ask-ai-response');
  const userQ = document.getElementById('ask-user-prompt').value.trim() || document.getElementById('ask-user-prompt').placeholder;
  if (state.config.provider === 'none') {
    box.innerHTML = `<div class="feedback fb-info">
      <div><strong>No AI provider configured</strong> (currently <code>none</code>). Click <strong>Change AI</strong> above to choose <code>local</code>, <code>claude</code>, <code>agy</code>, <code>codex</code>, or <code>opencode</code> — or click <strong>Copy Context for External AI</strong> to paste into any client.</div>
    </div>`;
    return;
  }
  box.innerHTML = `<div class="feedback fb-info">Asking <strong>${esc(state.config.provider)}</strong> about this excerpt...</div>`;
  try {
    const res = await api('/api/ai/assist', {
      method: 'POST',
      body: {
        action: 'explain_excerpt',
        kind: activeAskCtx.kind || 'lesson_text',
        topic_id: activeAskCtx.topicId || '',
        lesson_id: activeAskCtx.lessonId || '',
        question_id: activeAskCtx.questionId || '',
        selected_text: activeAskCtx.selectedText || '',
        user_question: userQ,
        confirm_remote: confirmRemote,
      },
    });
    if (res.needs_remote_confirm) {
      box.innerHTML = `<div class="feedback fb-info">
        <div>${esc(res.error)}</div>
        <button type="button" class="btn btn-sm btn-primary" style="margin-top:8px;" onclick="confirmAskExcerpt()">Confirm &amp; Send Only This Excerpt (${esc(res.provider)})</button>
      </div>`;
      return;
    }
    if (!res.ok) {
      box.innerHTML = `<div class="feedback fb-bad">${esc(res.error || 'Provider request failed.')}</div>`;
      return;
    }
    const tag = `${res.provider}${res.model ? ' / ' + res.model : ''}${res.cached ? ' [cached]' : ''}`;
    box.innerHTML = `<div class="card" style="margin-bottom:0;">
      <div class="row-between" style="margin-bottom:6px;">
        <strong>Response (${esc(tag)})</strong>
      </div>
      <div class="md-body">${renderMarkdown(res.text || '')}</div>
    </div>`;
  } catch (e) {
    box.innerHTML = `<div class="feedback fb-bad">${esc(e.message)}</div>`;
  }
}
window.confirmAskExcerpt = () => sendAskAiRequest(true);

document.getElementById('btn-close-ask-modal').addEventListener('click', () => {
  document.getElementById('ask-ai-modal').classList.remove('open');
});
document.getElementById('ask-ai-modal').addEventListener('click', (ev) => {
  if (ev.target.id === 'ask-ai-modal') document.getElementById('ask-ai-modal').classList.remove('open');
});
document.getElementById('btn-ask-change-provider').addEventListener('click', () => {
  document.getElementById('provider-pill').click();
});
document.getElementById('btn-ask-send').addEventListener('click', () => sendAskAiRequest(false));
document.getElementById('ask-user-prompt').addEventListener('keydown', (ev) => {
  if (ev.key === 'Enter') { ev.preventDefault(); sendAskAiRequest(false); }
});
document.querySelectorAll('#ask-preset-chips .preset-chip').forEach((chip) => {
  chip.addEventListener('click', () => {
    document.getElementById('ask-user-prompt').value = chip.dataset.prompt || '';
    sendAskAiRequest(false);
  });
});
document.getElementById('btn-ask-copy-context').addEventListener('click', async () => {
  if (!activeAskCtx) return;
  const userQ = document.getElementById('ask-user-prompt').value.trim();
  const payload = buildContextClipboardText(activeAskCtx, userQ);
  if (await copyTextToClipboard(payload)) {
    showToast('Copied full context + question to clipboard');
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
    const askBadge = document.getElementById('ask-provider-badge');
    if (askBadge) {
      const mp = state.config.model ? ` / ${state.config.model}` : '';
      askBadge.textContent = `AI: ${state.config.provider}${mp}`;
    }
    document.getElementById('cfg-status').textContent = 'Saved!';
  } catch (e) {
    document.getElementById('cfg-status').textContent = e.message;
  }
});

document.getElementById('btn-refresh-topics').addEventListener('click', loadTopics);
document.getElementById('btn-refresh-review').addEventListener('click', loadReview);

loadConfig().then(async () => {
  await loadTopics();
  loadReviewBadge();
  // Restore exact lesson & saved paragraph if refreshed while reading (#lesson/<topic>/<lesson>)
  const hm = String(window.location.hash || '').match(/^#lesson\/([^/]+)\/([^/]+)$/);
  if (hm) {
    openLesson(decodeURIComponent(hm[1]), decodeURIComponent(hm[2]));
  }
});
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
                last_reading = ailearn_core.get_last_reading_position(learn_dir)
                if last_reading:
                    _, l_ls, _ = _find_topic_and_lesson(topics, last_reading["topic_id"], last_reading["lesson_id"])
                    if l_ls and l_ls["state"] != "LOCKED":
                        last_reading["lesson_title"] = l_ls["title"]
                    else:
                        last_reading = None
                self._send_json(200, {"learn_dir": learn_dir, "topics": safe_topics, "last_reading": last_reading})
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
                reading_pos = ailearn_core.get_reading_position(learn_dir, tid, lid)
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
                        "reading_position": reading_pos,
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

            if path == "/api/reading-position":
                tid = str(body.get("topic_id") or "")
                lid = str(body.get("lesson_id") or "")
                if not tid or not lid:
                    self._send_json(400, {"error": "Missing topic_id or lesson_id"})
                    return
                learn_dir = local_ai_kb.resolve_learn_dir(vault_dir, learn_dir_override)
                saved = ailearn_core.save_reading_position(
                    learn_dir,
                    tid,
                    lid,
                    first_block_idx=int(body.get("first_block_idx") or 0),
                    last_block_idx=int(body.get("last_block_idx") or 0),
                    first_snippet=str(body.get("first_snippet") or ""),
                    last_snippet=str(body.get("last_snippet") or ""),
                )
                self._send_json(200, saved)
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

            if path == "/api/quiz/reveal":
                tid = str(body.get("topic_id") or "")
                lid = str(body.get("lesson_id") or "")
                qid = str(body.get("question_id") or "")
                _, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                _, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                if not ls or ls["state"] == "LOCKED":
                    self._send_json(404, {"error": "Lesson not found or locked"})
                    return
                q = next((x for x in ls["questions"] if x["id"] == qid), None)
                if not q:
                    self._send_json(404, {"error": "Question not found"})
                    return

                qtype = q.get("type", "select_one")
                choices = q.get("choices") or []
                correct_indices = [int(i) for i in (q.get("correct_indices") or []) if 0 <= int(i) < len(choices)]
                answer_lines: list[str] = []
                fill_value = ""
                reference_code = ""

                if qtype in ("select_one", "select_many") and correct_indices:
                    answer_lines = [f"{i + 1}. {choices[i]}" for i in correct_indices]
                elif qtype in ("fill_blank", "short_text"):
                    raw_ans = q.get("answer")
                    if isinstance(raw_ans, list):
                        vals = [str(x).strip() for x in raw_ans if str(x).strip()]
                        if vals:
                            answer_lines = [" / ".join(vals)]
                            fill_value = vals[0]
                    elif isinstance(raw_ans, str) and raw_ans.strip():
                        answer_lines = [raw_ans.strip()]
                        fill_value = raw_ans.strip()
                    if not answer_lines and q.get("reference"):
                        answer_lines = [str(q["reference"]).strip()]
                        fill_value = str(q["reference"]).strip()
                elif qtype == "explain":
                    ref = str(q.get("reference") or "").strip()
                    if ref:
                        answer_lines = [ref]
                        fill_value = ref
                elif qtype in ("code", "code_fix"):
                    ref_code = str(q.get("solution") or q.get("reference") or "").strip()
                    if ref_code:
                        reference_code = ref_code

                self._send_json(
                    200,
                    {
                        "question_id": qid,
                        "type": qtype,
                        "correct_indices": correct_indices,
                        "answer_lines": answer_lines,
                        "fill_value": fill_value,
                        "reference_code": reference_code,
                        "rubric": str(q.get("rubric") or "").strip(),
                        "explanation": str(q.get("explanation") or "").strip(),
                    },
                )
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

                    if action == "explain_excerpt":
                        selected_text = str(body.get("selected_text") or "").strip()[:2400]
                        user_question = str(body.get("user_question") or "").strip()[:600]
                        kind = str(body.get("kind") or "lesson_text").strip()
                        tid = str(body.get("topic_id") or "")
                        lid = str(body.get("lesson_id") or "")
                        qid = str(body.get("question_id") or "")
                        if not selected_text:
                            self._send_json(400, {"error": "Missing 'selected_text'"})
                            return

                        lesson_title = lid
                        lesson_context = ""
                        if tid and lid:
                            _, topics, _ = ailearn_core.discover_topics_and_lessons(vault_dir, learn_dir_override)
                            _, ls, _ = _find_topic_and_lesson(topics, tid, lid)
                            if ls and ls["state"] != "LOCKED":
                                lesson_title = ls["title"]
                                if ls["ext"] == ".md":
                                    lesson_context = local_ai_kb.strip_quiz_section(ls["raw"])[:1200]

                        if kind == "question":
                            sys_prompt = (
                                "You are a concise, encouraging tutor. Help the learner understand the concepts "
                                "behind this study question. Give a clear explanation or hint without simply "
                                "giving away the final multiple-choice letter or full solution code unless they explicitly asked."
                            )
                        else:
                            sys_prompt = (
                                "You are a concise, clear engineering tutor. Explain only the selected study passage "
                                "clearly in plain language with a brief concrete example."
                            )

                        prompt_parts = []
                        if tid or lesson_title:
                            prompt_parts.append(f"Study context: {tid} / {lesson_title}".strip(" /"))
                        prompt_parts.append(f"Selected {('question' if kind == 'question' else 'passage')}:\n{selected_text}")
                        if lesson_context and kind == "question":
                            prompt_parts.append(f"Brief chapter context:\n{lesson_context}")
                        prompt_parts.append(
                            f"Learner question: {user_question or 'Explain this clearly in simpler words with a concrete example.'}"
                        )

                        res = ailearn_core.call_ai_provider(
                            "\n\n".join(prompt_parts),
                            system_prompt=sys_prompt,
                            task_type="explain_excerpt",
                            scope_id=f"{tid}:{lid}:{qid or 'passage'}",
                            cfg=cfg,
                            confirm_remote=confirm_remote,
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
    seeded = ailearn_core.ensure_starter_pack_if_empty(vault_dir, learn_dir_override=learn_dir_override)
    if seeded:
        title = (seeded.get("summary") or {}).get("title") or "starter pack"
        print(f"Seeded starter volume '{title}' into {seeded['dest']}")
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
