# Tools

Command-line tools the agents use. `setup-machine.sh` checks the core ones and installs the npm ones. Prefer a CLI over an MCP server: a CLI costs context only when it is called, while an MCP server's tool list sits in every agent's context.

## Core: install on every machine

- **gh** (GitHub CLI): issues, labels, PRs and reviews. The planner, workers and reviewer all track work through it. `gh auth login` once.
- **Orca CLI**: starts and supervises workers and reviewers. Ships with Orca.
- **Playwright CLI**: lets workers and the reviewer open the app in a headless browser, click through it, screenshot it and read the console. `npm i -g @playwright/cli@latest`; `setup-machine.sh` installs its skill.
- **ripgrep** (`rg`) and **jq**: fast code search and JSON filtering. `sudo apt install ripgrep jq`.
- **gitleaks**: the secret scan in every project's `./check`, so an agent never pushes an API key. `sudo apt install gitleaks`, or a release binary from github.com/gitleaks/gitleaks.
- **Excalidraw CLI**: renders diagrams for the `/excalidraw` skill. `npm i -g @excalidraw/cli` (Node 22+).
- **anydoc**: used by `/convert-documents-to-markdown` through `npx`, so it needs no install.

## Per stack: install what the project uses

- **Go**: `go` and `golangci-lint` v2 (golangci-lint.run/welcome/install).
- **Node / TypeScript** (React, Vite, Astro): Node, at the version Astro asks for when it is used.
- **C**: `cmake`, `clang-format` and `clang-tidy`. `sudo apt install cmake clang-format clang-tidy`.
- **Python**: `uv`, which installs ruff, mypy and pytest per project.

What each stack's `./check` runs: `skills/factory-bootstrap/STACKS.md`.

## Optional: add when the project needs it

- **Chrome DevTools MCP**: performance traces, network requests and Lighthouse on a live page. Use it for debugging that the Playwright CLI can't do. `npx chrome-devtools-mcp@latest`.
- **Context7**: current documentation for libraries released after the model's training. `npx -y @upstash/context7-mcp`.
- **ast-grep**: structural search and rewrite for wide refactors. `npm i -g @ast-grep/cli`, then run `ast-grep` (on Linux, `sg` is the group-switching command).
- **Docker**: one database or service per worktree, so parallel workers never share state.
