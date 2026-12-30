# Contributing

Thanks for your interest in alparta-mcp.

## Setup

```
pip install -e .
export ALPARTA_API_KEY=ak_live_XXXX
python -m alparta_mcp.server --stdio
```

## Workflow

1. Create a branch from `main` named `feature/<topic>` or `fix/<topic>`.
2. Keep commits small and atomic. Use conventional commit subjects in English: `feat:`, `fix:`, `docs:`, `chore:`, `ci:`, `refactor:`, `test:`.
3. Check the server with `python tests/smoke.py <url> <key>` before pushing.
4. Never commit credentials, databases or personal data. Secrets are scanned with gitleaks on every push.
5. Finished branches are merged into `main` with a merge commit.

Comments and documentation are written in English.
