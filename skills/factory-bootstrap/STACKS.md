# Stacks

Every module needs a linter, a formatter, a type check and a test runner, or `./check` stays red and says which one is missing. `.factory/lib.sh` runs them; this is what each stack needs installed.

## Go (backend, the default for speed)

- Scaffold: `go mod init <module>`.
- Machine: `go` and `golangci-lint` (v2).
- `check_go` runs `gofmt -l`, `go vet`, `golangci-lint run`, `go build`, `go test -race`.

## Vite + React + TypeScript

- Scaffold: `npm create vite@latest <folder> -- --template react-ts`. Its `lint` script runs Oxlint; add `--eslint` for ESLint instead.
- Add: `npm i -D prettier vitest @testing-library/react jsdom`, a `"test": "vitest"` script, and `npx prettier --write .` once.
- `check_node` runs `lint`, `tsc -b`, `prettier --check`, `vitest run`, `build`.

## Astro

- Scaffold: `npm create astro@latest <folder>` (needs a recent Node; Astro says which).
- Add: `npm i -D @astrojs/check typescript eslint eslint-plugin-astro prettier prettier-plugin-astro vitest`, a `lint` script running ESLint, a `"test": "vitest"` script, and `npx prettier --write .` once.
- `check_node` runs `lint`, `astro check`, `prettier --check`, `vitest run`, `build`.

## Python

- Scaffold: `uv init --lib`.
- Add: `uv add --dev ruff mypy pytest`.
- `check_python` runs `ruff check`, `ruff format --check`, `mypy`, `pytest`.

## C (CMake)

- Scaffold: a `CMakeLists.txt` with the code as a library, `enable_testing()`, and one test executable per module registered with `add_test` (plain `assert.h` works; add Unity through `FetchContent` when tests grow). Ignore `build/` in `.gitignore`.
- Add: a `.clang-format` (`clang-format -style=llvm -dump-config > .clang-format`), and a `.clang-tidy` when the default checks need changing.
- Machine: `cmake`, `clang-format`, `clang-tidy`, and gcc or clang.
- `check_c` runs `clang-format`, builds with `-Wall -Wextra -Wpedantic -Werror`, runs `clang-tidy` (the project's `.clang-tidy`, else the static analyzer plus `bugprone`, `performance` and `portability` checks), then `ctest` with the address and undefined-behaviour sanitizers on.

A stack not listed here gets its own `check_<stack>` and `setup_<stack>` functions in `.factory/lib.sh`, following the same pattern.
