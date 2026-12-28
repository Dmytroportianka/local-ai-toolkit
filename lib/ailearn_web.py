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
    --text-body: #2f1b0b;
    --muted: #5b3a19;
    --accent: #8e3609;
    --accent-2: #a8480e;
    --btn-primary-fg: #fffaf0;
    --accent-soft: rgba(142, 54, 9, 0.12);
    --pip-gold: radial-gradient(circle at 35% 30%, #ffe38f 0%, #dfa02c 55%, #9c6010 100%);
    --pip-ring: rgba(118, 72, 26, 0.55);
    --green: #1d5525;
    --green-bg: rgba(29, 85, 37, 0.12);
    --yellow: #733f04;
    --yellow-bg: rgba(115, 63, 4, 0.13);
    --red: #861e12;
    --red-bg: rgba(134, 30, 18, 0.12);
    --code-bg: rgba(102, 58, 18, 0.11);
    --code-text: #3c1b06;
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
      --btn-primary-fg: #1d1005;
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
    --btn-primary-fg: #1d1005;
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

  /* Decorative crimson-orange silk bookmark ribbon at center spine (wide screens) */
  .book-ribbon {
    display: none;
  }

  /* Screen container */
  .screen { display: none; }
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

  /* WIDE SCREENS: Natural open hardcover book (continuous folded parchment + layered page edges) */
  @media (min-width: 1020px) {
    .book-stage { padding: 16px 48px 26px 28px; margin: 0 auto; }
    .book-cover { padding: 12px 26px 18px; border-radius: 6px; }
    .notebook-bookmarks { left: calc(100% - 26px); top: 34px; }
    .notebook-bookmarks .bookmark-tab { margin-left: 10px; width: 28px; }
    .notebook-bookmarks .bookmark-tab.active { margin-left: -1px; width: 42px; padding-left: 11px; }
    /* Subtle silk ribbon bookmark emerging naturally from the bottom of the spine */
    .book-ribbon {
      display: block;
      position: absolute;
      bottom: -24px; left: 50%; transform: translateX(-50%);
      width: 18px; height: 34px;
      background: var(--ribbon);
      clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 78%, 0 100%);
      box-shadow: 0 6px 12px rgba(0, 0, 0, 0.45);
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
      border-radius: 3px;
      perspective: 2000px;
      background: var(--page-edge);
      box-shadow:
        /* Left thick stacked parchment pages */
        -2px 0 0 0 var(--stack-light),
        -3px 0 0 0 var(--stack-dark),
        -5px 0 0 0 var(--stack-light),
        -6px 0 0 0 var(--stack-mid),
        -8px 0 0 0 var(--stack-light),
        -9px 0 0 0 var(--stack-dark),
        -11px 0 0 0 var(--stack-light),
        -12px 0 0 0 var(--stack-mid),
        -14px 0 0 0 var(--stack-dark),
        /* Right thick stacked parchment pages */
        2px 0 0 0 var(--stack-light),
        3px 0 0 0 var(--stack-dark),
        5px 0 0 0 var(--stack-light),
        6px 0 0 0 var(--stack-mid),
        8px 0 0 0 var(--stack-light),
        9px 0 0 0 var(--stack-dark),
        11px 0 0 0 var(--stack-light),
        12px 0 0 0 var(--stack-mid),
        14px 0 0 0 var(--stack-dark),
        /* Bottom layered page-block thickness */
        0 2px 0 0 var(--stack-light),
        0 3px 0 0 var(--stack-dark),
        0 5px 0 0 var(--stack-light),
        0 6px 0 0 var(--stack-mid),
        0 8px 0 0 var(--stack-dark),
        0 14px 30px rgba(0, 0, 0, 0.5);
    }
    /* Soft organic concave book-spine valley (asymmetric warm desk-lamp shading, no harsh black bar) */
    .book-spread::before {
      content: "";
      position: absolute; top: 0; bottom: 0; left: 50%;
      width: 112px; transform: translateX(-50%);
      background: linear-gradient(
        90deg,
        rgba(38, 18, 4, 0) 0%,
        rgba(46, 22, 5, 0.08) 20%,
        rgba(34, 15, 3, 0.22) 41%,
        rgba(22, 9, 2, 0.44) 49.4%,
        rgba(18, 7, 1, 0.54) 50%,
        rgba(24, 10, 2, 0.40) 50.8%,
        rgba(36, 16, 3, 0.19) 60%,
        rgba(46, 22, 5, 0.06) 82%,
        rgba(38, 18, 4, 0) 100%
      );
      pointer-events: none;
      z-index: 6;
    }
    .book-page {
      height: 100%;
      min-height: 0;
      overflow: hidden;
      will-change: transform;
    }
    .book-page .page-content {
      overflow-y: auto;
      overflow-x: hidden;
      padding: 14px 10px 10px 2px;
      scrollbar-width: thin;
      scrollbar-color: var(--border-strong) transparent;
    }
    .book-page.page-left {
      background: var(--page-left-bg);
      padding: 28px 50px 22px 42px;
      border-right: 1px solid rgba(42, 18, 4, 0.24);
      border-radius: 2px 10px 8px 2px / 2px 6px 5px 2px;
      transform-origin: right center;
      transform: rotateY(1.4deg);
      box-shadow:
        inset -26px 0 34px -12px rgba(34, 15, 3, 0.34),
        inset 10px 0 18px -12px rgba(72, 38, 12, 0.20),
        inset 28% 0 48px -28px rgba(255, 246, 220, 0.18);
    }
    .book-page.page-left::before {
      inset: 14px 0 14px 18px;
      border-right: none;
    }
    .book-page.page-right {
      background: var(--page-right-bg);
      padding: 28px 42px 22px 50px;
      border-top: none;
      border-left: none;
      border-radius: 10px 2px 2px 8px / 6px 2px 2px 5px;
      transform-origin: left center;
      transform: rotateY(-1.4deg);
      box-shadow:
        inset 28px 0 36px -12px rgba(30, 13, 2, 0.38),
        inset -10px 0 18px -12px rgba(72, 38, 12, 0.20),
        inset -28% 0 48px -28px rgba(255, 246, 220, 0.14);
    }
    .book-page.page-right::before {
      inset: 14px 18px 14px 0;
      border-left: none;
    }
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

  /* Cards inside parchment pages */
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 16px 18px;
    margin-bottom: 14px;
    box-shadow: 0 1px 4px rgba(68, 36, 10, 0.08);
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
    border-radius: 8px;
    padding: 14px 16px;
    text-align: left;
    margin-top: 6px;
  }

  /* Buttons */
  .btn {
    display: inline-flex; align-items: center; gap: 6px;
    background: var(--surface-2); color: var(--text);
    border: 1px solid var(--border-strong);
    border-radius: 6px; padding: 7px 13px;
    font-family: var(--serif); font-size: 0.88rem; font-weight: 600;
    cursor: pointer; transition: all 0.14s ease;
  }
  .btn:hover:not(:disabled) { border-color: var(--accent); background: var(--accent-soft); }
  .btn:disabled { opacity: 0.42; cursor: not-allowed; }
  .btn-primary {
    background: linear-gradient(135deg, var(--accent-2), var(--accent));
    border-color: transparent; color: var(--btn-primary-fg);
    box-shadow: 0 2px 6px rgba(120, 48, 8, 0.25);
  }
  .btn-primary:hover:not(:disabled) { filter: brightness(1.06); background: linear-gradient(135deg, var(--accent-2), var(--accent)); }
  .btn-danger { border-color: var(--red); color: var(--red); background: var(--red-bg); }
  .btn-sm { padding: 4px 10px; font-size: 0.82rem; }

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

  /* Quiz Cards */
  .q-card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 8px; padding: 16px; margin-bottom: 14px;
  }
  .q-choice {
    display: flex; align-items: flex-start; gap: 10px;
    padding: 9px 12px; margin: 7px 0;
    background: var(--surface-2); border: 1px solid var(--border);
    border-radius: 6px; cursor: pointer; transition: border-color 0.14s ease;
  }
  .q-choice:hover { border-color: var(--accent); }

  .feedback { margin-top: 10px; padding: 10px 12px; border-radius: 6px; font-size: 0.9rem; }
  .fb-ok { background: var(--green-bg); border: 1px solid var(--green); color: var(--green); }
  .fb-bad { background: var(--red-bg); border: 1px solid var(--red); color: var(--red); }
  .fb-info { background: var(--yellow-bg); border: 1px solid var(--yellow); color: var(--text); }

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
  .q-card.hover-block.is-selected,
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
    background: linear-gradient(135deg, var(--accent-2), var(--accent));
    border-color: transparent;
    color: var(--btn-primary-fg);
  }
  .hover-pill-btn.ask-btn:hover { filter: brightness(1.08); }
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
  #screen-lesson .page-folio { justify-content: center; padding-left: 26px; padding-right: 26px; }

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
    transform: translateZ(4px) rotateY(-1.4deg);
  }
  .page-flip-sheet.flip-next.is-turning {
    animation: flipLeafNext 0.52s cubic-bezier(0.32, 0.06, 0.18, 1) forwards;
  }
  .page-flip-sheet.flip-prev {
    left: 0;
    transform-origin: right center;
    transform: translateZ(4px) rotateY(1.4deg);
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
    border-radius: 10px 2px 2px 8px / 6px 2px 2px 5px;
    padding: 28px 42px 22px 50px;
    box-shadow:
      inset 28px 0 36px -12px rgba(30, 13, 2, 0.36),
      0 14px 34px rgba(14, 6, 1, 0.36);
  }
  .flip-next .page-flip-back,
  .flip-prev .page-flip-front {
    background: var(--page-left-bg);
    border-radius: 2px 10px 8px 2px / 2px 6px 5px 2px;
    padding: 28px 50px 22px 42px;
    box-shadow:
      inset -26px 0 34px -12px rgba(34, 15, 3, 0.34),
      0 14px 34px rgba(14, 6, 1, 0.36);
  }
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
    0%   { transform: translateZ(4px) rotateY(-1.4deg); }
    100% { transform: translateZ(4px) rotateY(-178.6deg); }
  }
  @keyframes flipLeafPrev {
    0%   { transform: translateZ(4px) rotateY(1.4deg); }
    100% { transform: translateZ(4px) rotateY(178.6deg); }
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
  .page-corner-next .page-corner-hint { right: 6px; }
  .page-corner-prev .page-corner-hint { left: 6px; }
  .page-corner:hover .page-corner-hint,
  .page-corner:focus-visible .page-corner-hint { opacity: 0.95; }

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
            <button type="button" class="page-corner page-corner-prev" id="btn-prev-lesson" aria-label="Previous page" title="Previous Page [P / ←]" disabled>
              <span class="page-corner-hint" id="corner-prev-hint">&larr;</span>
            </button>
            <button type="button" class="page-corner page-corner-next mobile-only-corner" id="btn-next-lesson-mobile" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-corner-hint" id="corner-next-mobile-hint">&rarr;</span>
            </button>
          </div>

          <div class="book-page page-right">
            <div class="page-content" id="lesson-page-right-box">
              <div id="lesson-right-empty" class="muted" style="margin-top:8px;">
                Grab the curled page corner (or press <strong>N</strong> / <strong>&rarr;</strong> and <strong>P</strong> / <strong>&larr;</strong>) to turn pages. Click any paragraph to Ask AI, jot a Note, expand Full View, or Copy context.
              </div>
              <div id="lesson-right-view" style="display:none;">
                <div class="md-body" id="lesson-md-right"></div>
              </div>
            </div>
            <div class="page-folio">
              <span id="lesson-folio-right"></span>
            </div>
            <button type="button" class="page-corner page-corner-next" id="btn-next-lesson" aria-label="Next page" title="Next Page [N / →]" disabled>
              <span class="page-corner-hint" id="corner-next-hint">&rarr;</span>
            </button>
          </div>
        </div>
      </section>

      <!-- ============================================================
           SCREEN 3: QUIZ (Two-Page Examination Spread)
           ============================================================ -->
      <section class="screen" id="screen-quiz">
        <div class="book-spread">
          <div class="book-page page-left">
            <div class="page-running-head">
              <span>Chapter Examination</span>
              <span>Part I</span>
            </div>
            <div class="page-content">
              <div id="quiz-empty" class="card muted">
                Open a chapter first, then click <strong>Take Chapter Quiz</strong>.
              </div>
              <div id="quiz-view" style="display:none;">
                <div class="row-between" style="margin-bottom:12px;">
                  <div>
                    <h1 id="quiz-title">Quiz</h1>
                    <div class="muted" id="quiz-meta"></div>
                  </div>
                  <button class="btn btn-sm" id="btn-quiz-back-lesson">&larr; Return to Chapter</button>
                </div>
                <div id="quiz-banner" style="display:none;"></div>
                <div id="quiz-questions-left"></div>
              </div>
            </div>
            <div class="page-folio">
              <span>Offline deterministic grading</span>
              <span>Exam · I</span>
            </div>
          </div>

          <div class="book-page page-right">
            <div class="page-running-head">
              <span>Chapter Examination</span>
              <span>Part II &amp; Seal</span>
            </div>
            <div class="page-content">
              <div id="quiz-right-empty" class="muted">
                Questions continue on this page, followed by the grading seal.
              </div>
              <div id="quiz-right-view" style="display:none;">
                <div id="quiz-questions-right"></div>
                <div class="card" style="margin-top:12px;">
                  <div class="row-between">
                    <div>
                      <strong>Ready to grade?</strong>
                      <div class="muted" style="font-size:0.84rem;">Passing unlocks the next chapter; missed items enter Review (1/3/7d).</div>
                    </div>
                    <button class="btn btn-primary" id="btn-submit-quiz">Submit Quiz</button>
                  </div>
                </div>
              </div>
            </div>
            <div class="page-folio">
              <span>Exam · II</span>
              <span>Progress saved in SQLite</span>
            </div>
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
    return `<span class="pip ${cls}" title="${esc(`${idx + 1}. ${ls.title} (${ls.state})`)}"></span>`;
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
        <span class="toc-ch-title">${esc(ls.title)}</span>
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
  return `<div class="ornament" style="margin-top:18px;">&#10022; &#8212;&#8212; &#10086; &#8212;&#8212; &#10022;</div>
    <div class="card" style="margin-top:12px;">
      <div class="row-between">
        <div>
          <h3 style="margin:0;">Chapter Checkpoint</h3>
          <p class="muted" style="font-size:0.86rem; margin-top:4px;">Pass the quiz without peeking to unlock the next chapter.</p>
        </div>
        <button class="btn btn-primary" type="button" onclick="openQuiz('${esc(state.activeTopicId)}','${esc(state.activeLessonId)}')">Take Chapter Quiz &rarr;</button>
      </div>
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

  // Curled bottom-left corner: previous page or previous chapter
  const prevBtn = document.getElementById('btn-prev-lesson');
  const prevHint = document.getElementById('corner-prev-hint');
  if (!atFirstSpread && !data.is_pdf) {
    prevBtn.disabled = false;
    prevBtn.title = 'Previous Page [P / \u2190]';
    if (prevHint) prevHint.textContent = '\u2190';
    prevBtn.onclick = () => turnLessonPage(-1);
  } else if (data.prev_lesson_id) {
    prevBtn.disabled = false;
    prevBtn.title = 'Previous Chapter';
    if (prevHint) prevHint.textContent = 'Ch.';
    prevBtn.onclick = () => openLesson(state.activeTopicId, data.prev_lesson_id);
  } else {
    prevBtn.disabled = true;
    prevBtn.title = '';
    prevBtn.onclick = null;
  }

  // Curled bottom-right corner: next page, next chapter, or chapter quiz
  const applyNextCorner = (btn, hintEl) => {
    if (!btn) return;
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
  };
  applyNextCorner(document.getElementById('btn-next-lesson'), document.getElementById('corner-next-hint'));
  applyNextCorner(document.getElementById('btn-next-lesson-mobile'), document.getElementById('corner-next-mobile-hint'));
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

function renderQuestionCard(q, idx) {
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
      ${q.open_tests ? `<details style="margin-bottom:8px;"><summary class="muted" style="cursor:pointer;">Open test cases${q.has_hidden_tests ? ' (+ hidden tests on run)' : ''}</summary><pre style="background:var(--code-bg);color:var(--code-text);padding:10px;border-radius:6px;overflow-x:auto;margin-top:6px;border:1px solid var(--border);"><code>${esc(q.open_tests)}</code></pre></details>` : ''}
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
  return `<div class="q-card hover-block" id="qcard_${esc(q.id)}">
    <div class="hover-actions">
      <button type="button" class="hover-pill-btn ask-btn" onclick="openAskForQuizQuestion('${esc(q.id)}')" title="Ask your configured AI about this question">&#10022; Ask AI</button>
      <button type="button" class="hover-pill-btn" onclick="copyQuizQuestionContext('${esc(q.id)}', this)" title="Copy question &amp; chapter context to clipboard for any external AI">&#10697; Copy</button>
    </div>
    <div class="row-between" style="margin-bottom:8px;">
      <strong>Q${idx + 1}. ${esc(q.prompt)}</strong>
      <div class="row-gap"><span class="badge">${esc(q.type)}</span>${tagStr}</div>
    </div>
    ${body}
    <div id="fb_${esc(q.id)}"></div>
  </div>`;
}

async function openQuiz(topicId, lessonId) {
  const data = await api(`/api/quiz?topic=${encodeURIComponent(topicId)}&lesson=${encodeURIComponent(lessonId)}`);
  state.activeTopicId = topicId;
  state.activeLessonId = lessonId;
  state.quizData = data;
  state.codePassed = {};
  state.selfChecked = {};
  document.getElementById('quiz-empty').style.display = 'none';
  document.getElementById('quiz-view').style.display = 'block';
  document.getElementById('quiz-right-empty').style.display = 'none';
  document.getElementById('quiz-right-view').style.display = 'block';
  document.getElementById('quiz-banner').style.display = 'none';
  document.getElementById('quiz-title').textContent = `Quiz: ${data.lesson_title}`;
  document.getElementById('quiz-meta').textContent = `${data.questions.length} question(s) · pass threshold ${Math.round(data.pass_threshold * 100)}%`;
  document.getElementById('btn-quiz-back-lesson').onclick = () => openLesson(topicId, lessonId);

  const splitAt = Math.ceil(data.questions.length / 2);
  const leftQs = data.questions.slice(0, splitAt);
  const rightQs = data.questions.slice(splitAt);
  document.getElementById('quiz-questions-left').innerHTML = leftQs.map((q, i) => renderQuestionCard(q, i)).join('');
  document.getElementById('quiz-questions-right').innerHTML = rightQs.length
    ? rightQs.map((q, i) => renderQuestionCard(q, splitAt + i)).join('')
    : '<div class="muted" style="margin-bottom:12px;">All questions for this chapter appear on the left page.</div>';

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
      ${res.passed && res.unlocked_lesson ? `<button class="btn btn-primary btn-sm" onclick="openLesson('${esc(state.activeTopicId)}','${esc(res.unlocked_lesson.lesson_id)}')">Next Chapter &rarr;</button>` : ''}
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
  if (ev.key === 'Escape') {
    clearSelectedBlocks();
    document.getElementById('fullview-modal')?.classList.remove('open');
    document.getElementById('notes-modal')?.classList.remove('open');
    document.getElementById('ask-ai-modal')?.classList.remove('open');
    document.getElementById('provider-modal')?.classList.remove('open');
    return;
  }

  // Page turning on Lesson screen: N / ArrowRight -> next page, P / ArrowLeft -> previous page
  const tag = (ev.target && ev.target.tagName) ? ev.target.tagName.toUpperCase() : '';
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || ev.ctrlKey || ev.metaKey || ev.altKey) return;
  if (document.querySelector('.modal-bg.open')) return;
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
