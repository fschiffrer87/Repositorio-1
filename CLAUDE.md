# CLAUDE.md

This file provides guidance to AI assistants (e.g., Claude Code) working in this repository.

---

## Repository Overview

**Repository**: `fschiffrer87/Repositorio-1`
**Status**: Newly initialized — no source code has been committed yet.

This repository is currently empty and awaiting its first project files. The guidelines below establish conventions to follow as the codebase grows.

---

## Git Conventions

### Branch Naming

- Feature branches: `feature/<short-description>`
- Bug fixes: `fix/<short-description>`
- Documentation: `docs/<short-description>`
- AI-assisted branches: `claude/<task-description>` (required for Claude Code sessions)

### Commit Messages

Use the imperative mood and keep the subject line under 72 characters:

```
Add user authentication module
Fix null pointer in payment handler
Update README with setup instructions
```

For larger changes, add a body after a blank line explaining the *why*, not the *what*.

### Pull Requests

- Keep PRs focused on a single concern.
- Include a description of what changed and why.
- Reference related issues with `Closes #<issue-number>` when applicable.

---

## Development Workflow

Since the project stack is not yet defined, the following are general guidelines:

1. **Understand before changing** — Read relevant files before modifying them.
2. **Small, focused commits** — Each commit should represent one logical change.
3. **No commented-out code** — Remove dead code rather than commenting it out.
4. **No debug artifacts** — Do not commit `console.log`, `print`, `debugger`, or equivalent debug statements.
5. **Environment secrets** — Never commit credentials, tokens, or secrets. Use `.env` files (excluded via `.gitignore`) or a secrets manager.

---

## Code Style (Language-Agnostic Defaults)

Until a linter/formatter is configured, follow these conventions:

- **Indentation**: 2 spaces (adjust once a project formatter is adopted).
- **Line length**: 100 characters max.
- **Naming**: `camelCase` for variables/functions, `PascalCase` for classes/types, `UPPER_SNAKE_CASE` for constants.
- **File names**: `kebab-case` for most files; match the framework's convention once a stack is chosen.
- **Trailing whitespace**: None.
- **Final newline**: All files must end with a single newline character.

---

## Project Structure (Expected)

As the project evolves, structure it around these principles:

```
/
├── src/          # Application source code
├── tests/        # Unit and integration tests
├── docs/         # Documentation
├── scripts/      # Build, deploy, and utility scripts
├── .github/      # GitHub Actions workflows and PR templates
├── .env.example  # Template for required environment variables
├── .gitignore    # Files excluded from version control
├── README.md     # Human-readable project overview
└── CLAUDE.md     # This file — AI assistant guidance
```

---

## Testing

- Write tests alongside new features, not after.
- Tests must pass before merging to the default branch.
- Aim for meaningful coverage of business logic; avoid testing implementation details.
- Test file naming: `<module>.test.<ext>` or `<module>.spec.<ext>`, co-located or in a `tests/` directory.

---

## CI/CD

No pipeline is configured yet. When one is added:

- All commits to `main` / `master` should trigger automated tests.
- Merges to `main` should only be allowed when all checks pass.
- Deployment workflows should be documented in `.github/workflows/`.

---

## Security

- Validate all external input at system boundaries.
- Avoid dependencies with known critical vulnerabilities.
- Follow the principle of least privilege for all service accounts and API keys.
- Keep dependencies up to date.

---

## AI Assistant Instructions

When working in this repository as Claude Code or a similar AI assistant:

1. **Read before writing** — Always read existing files before modifying them.
2. **Minimal changes** — Only change what is necessary to fulfill the task. Avoid refactoring unrelated code.
3. **No guessed URLs** — Do not generate or assume external URLs unless provided by the user or clearly present in the codebase.
4. **Ask about ambiguity** — If the task is unclear, ask a clarifying question rather than assuming.
5. **Commit and push** — When asked to implement something, commit with a clear message and push to the designated branch.
6. **Branch discipline** — Always develop on the branch specified in the task. Never push to `main` without explicit permission.
7. **No secrets** — Never commit API keys, passwords, tokens, or any credentials.
8. **Document your changes** — Update this `CLAUDE.md` if architectural decisions are made that future AI sessions should know about.

---

## Updating This File

This file should be kept current. Update it when:

- A new language, framework, or tool is adopted.
- Build, test, or deployment commands change.
- New conventions are established by the team.
- Significant architectural decisions are made.

*Last updated: 2026-03-20*
