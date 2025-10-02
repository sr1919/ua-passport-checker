# Repository Guidelines

## Project Structure & Module Organization
- Mirror the runtime tree under `tests/`; keep fixtures in `tests/fixtures/` with sanitized MRZ samples.
- Place configuration templates in `config/`, automation scripts in `scripts/`, and heavy assets in `assets/` (consider Git LFS for binaries).

## Coding Style & Naming Conventions
Use TypeScript, 2-space indentation, and Prettier defaults. Prefer `camelCase` for functions and variables, `PascalCase` for classes and types, and `SCREAMING_SNAKE_CASE` for constants. Export modules via directory `index.ts` barrels when it clarifies public APIs. Keep files under 300 lines and split by responsibility. Run `npm run lint -- --fix` before pushing.

## Testing Guidelines
Write unit specs in `tests/unit/*.spec.ts` and integration workflows in `tests/integration/*.test.ts`. Target >=90% branch coverage and enforce it with `npm run test -- --coverage`. Mock external services in `tests/mocks/`. Include realistic MRZ strings that do not expose personal data.

## Commit & Pull Request Guidelines
Follow Conventional Commits (`feat:`, `fix:`, `chore:`). Scope commits narrowly and keep subjects under 72 characters. Rebase before opening a PR. Each PR should describe intent, link a tracking issue, list the tests you ran, and attach screenshots or sample payloads when UI or API responses change. Request review from at least one maintainer and confirm CI is green.

## Security & Configuration Tips
Never commit real passport data; scrub logs and fixtures. Store secrets in `.env.local` and load them via `dotenv`. Document environment variables in `config/README.md`. Review dependency upgrades - especially crypto libraries - before merging.
