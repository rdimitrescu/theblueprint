---
name: website-design
description: Rules for building or changing a website or web UI (React, Vite, Tailwind, shadcn). Use when a task adds pages, components, styling or layout.
---

# Website design

Pick components from [references/react-components.md](references/react-components.md): it lists the approved libraries, their install commands and the components already in use.

Tech Stack: React 19, Typescript 6, Vite 8, Tailwind CSS v4. When the project's `PROJECT.md` chose other styling, that choice wins; the rest of this skill still applies.

Do not do the following things when making the website:
- Don't use other colours than ones explicitly mentioned in the design-system
- Don’t add eyebrow labels, numbered sections or section kickers (like “01 —”), or decorative accent lines above headings; let each heading stand on its own.
- Never use emoji's.
- Don't put a small pill badge (like "✨ New" or "Now in beta") above the hero headline.
- Don't use em dashes, between words or anywhere else.
- Don't add a dot grid, line grid, or noise texture to the background.
- Don't use shimmer, animated gradient borders, or glow effects on buttons.
- Don't use cream, beige or off-white backgrounds.
- Don't set one word of a headline in italics or a different font.
- Don't use the Instrument Serif font.
- Don't use sparkle icons.
- Don't put everything in a card; use cards only for a set of like items, never as the default wrapper for a section.
- Don't lay out three icon cards in a row.
- Don't give cards, quotes or callouts a coloured left border.
- Don't add pulsing green dots or other "live" indicators.
- Don't put blurry glows or blobs behind the hero.
- Don't draw hills, waves or landscape shapes above the headline.
- Don't use dithering, on images or backgrounds.
- Don't fade, slide or reveal sections as the page scrolls.
- Don't use the words "quiet" or "real" in copy.
- Don't write two-word sentences ("Fast. Simple.").
- Don't make up stats or numbers.
- Don't show progress states: "in progress", "coming soon", "TODO", "beta", "next up", badges, apology notes, or promises of future pages.
- Don't put a description under the page title when the first section says the same thing.
- Don't cite sources on screen ("see chapter 4", "Figure 1"). That goes in code only.
- Don't keep two sections that say the same thing; merge or delete one.
- Don't "fill in" the palette or borrow colours from shadcn, Magic UI, Tailwind (slate-800, blue-500) or examples online.
- Don't ship without checking 340–360 px, 768 px and 1440 px or wider, in portrait and landscape.
- Don't let text collide with other text or run off the edge of the screen.
- Don't let anything jump, grow or resize when switching tabs.
- Don't hand-write components when an approved library has one.
- Don't use components that aren't approved or already in the project.

## Motion and interaction

- Confirm success on the element the person used: expand it in place and pulse once, so their eye never loses it. Keep the same element; a "Saved" label alone or a swap to a new element is not enough.
- Crossfade icon changes with a short blur, so the change reads as a morph. A hard swap looks like a glitch.
- Let drags and scrolls stretch past the edge with resistance and spring back (rubber band). A hard stop feels broken.
- Bring new elements, such as a dialog or a revealed panel, in with a mask or wipe; a plain fade is the fallback. This is for things entering, not for sections revealing on scroll.
- Stage the focus: when one thing needs attention, dim the rest. If everything is loud, nothing is.
- The more often an action is used, the less it animates. Everyday actions get little or no motion.
- Fitts's law: make frequent targets big and close to where the pointer or thumb already is.
- Hick's law: every extra choice slows people down, so cut menus to what is needed.
- Doherty threshold: respond to every input within 400 ms. When the work takes longer, show the response at once and the result when it is ready.
- Animate with transform and opacity, so motion never shifts the layout around it.
