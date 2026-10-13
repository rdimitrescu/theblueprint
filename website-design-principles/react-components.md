Libraries used with their components:

- shadcn/ui : npx shadcn@latest add <name> : button, badge, card, input, label, separator, textarea, field, sheet, pagination, carousel, accordion, popover, select, skeleton, slider, tabs, tooltip, navigation-menu, bubble
- Magic UI : npx shadcn@latest add @magicui/<name> : particles, number-ticker, pixel-image, scroll-based-velocity, globe, kinetic-text, safari
- Aceternity : npx shadcn@latest add @aceternity/<name> : text-flipping-board

The Magic UI and Aceternity commands only work once their registries are listed in components.json:

"registries": {
  "@magicui": "https://magicui.design/r/{name}.json",
  "@aceternity": "https://ui.aceternity.com/registry/{name}.json"
}
