# 03. Iterative Taste & Visual Critique

The first working version of `ailearn serve` was a plain dark-mode web dashboard. It passed every unit test — yet it did not feel *pleasant* to read for an hour.

Turning a functional prototype into a tool you actually enjoy opening every day requires a specific way of collaborating with a coding agent: **concrete critique, reference-anchored direction, and ruthless subtraction**.

## 1. Show a Reference, Then Name Exact Symptoms

Compare two prompts you might give an agent when UI feels wrong:

- **Vague**: *"Make it look cooler and more realistic."*
- **Actionable**: *"Use this open Field Guide reference. Right now it still looks like straight rectangular borders around two boxes, the topbar wastes vertical height, and the Next button sits on the opposite page from the question."*

Every concrete symptom maps directly to an engineering fix:
1. **"Still looks like borders around boxes"** → replaced a padded rectangular container with an arched gull-wing SVG book silhouette, curved stacked page layers, spine V-notch, and woven headband.
2. **"Scrolling inside book pages feels unnatural"** → built exact DOM height measurement that paginates paragraphs, lists, tables (repeating `<thead>`), and code blocks across two zero-scroll pages, plus a Full View modal for wide tables.
3. **"Page corners don't line up with the visual page"** → discovered CSS `%` vertical padding resolves against container *width*, and switched to height-accurate absolute positioning matching the SVG coordinates.
4. **"Checkboxes and buttons look odd on parchment"** → replaced glossy rounded SaaS gradients and browser-blue checkboxes with matte archival ink stamps and hand-drawn fountain-pen SVG marks.

## 2. Subtract Before You Add

Notice how many of the biggest UX wins in `ailearn` were **deletions**, not additions:

- **Removed the topbar** (`ailearn 127.0.0.1 · Theme · AI`) to reclaim vertical reading space.
- **Removed hover popups** on paragraphs — switching to click-to-select so moving the mouse while reading never distracts your eyes.
- **Removed redundant running headers & page-turn hints** from Lesson pages so text breathes like a real book.
- **Cut 6 bookmarks down to 3** (`Topics`, `Lesson`, `Review`): `Import` and `Settings` moved quietly into `Topics`; `Lesson` auto-resumes your last reading spot so it is never a dead-end; and `Q1..Qn` question tabs appear *only* while taking a quiz.

> **Prompting habit:** After a few feature commits, ask the agent: *"Review the navigation and UI elements we show the user — which ones are dead-ends, rare utilities, or clutter we should remove?"*

## 3. Ask the Agent to Critique Its Own UX

You do not have to spot every flaw yourself. Some of the sharpest improvements in this project came from simple open-ended review prompts:

- *"What are the UX drawbacks we have now?"* → surfaced viewport-independent reading bookmarks (`first_block_idx` + text snippet anchor), Full View for tall code blocks/tables, and keyboard shortcuts.
- *"Recheck if text is still readable."* → caught light-mode contrast dips near the curved spine shadow and tea-stained corners before they ever shipped.
- *"Should quizzes stay in the book layout? What are the options?"* → led to Option A: keeping the warm eye-friendly parchment palette while switching to a focused one-question examination desk and split-screen coding workbench, plus the flying Success ribbon (`Click` or `Enter` → Next Chapter).

## 4. Keep Interaction Models Consistent

Once a user learns a physical gesture in one place, reuse it everywhere:
- Curled corners (top & bottom), clickable outer page edges, and `P`/`←` & `N`/`→` work identically in **Lesson** and **Quiz**.
- In **Quiz**, turning forward on the final question submits, and pressing `Enter` advances once a question is checked — and advances from the Success ribbon straight into the next chapter.
