# Security Policy

This project is a local-only refactor of an AWS sample application. Uploaded
architecture diagrams, prompts, and generated templates are intended to stay on
the machine running Ollama.

## Supported Versions

Security fixes apply to the `main` branch.

## Reporting a Vulnerability

Please report vulnerabilities through GitHub's private vulnerability reporting
for this repository when available. If that option is unavailable, open a GitHub
issue with only a high-level description and do not include secrets, exploit
payloads, private diagrams, or credentials.

## Local Safety Defaults

- `.env`, Streamlit secrets, virtual environments, uploads, generated outputs,
  local model folders, and private key formats are ignored by git.
- The app rejects non-local Ollama endpoints unless `ALLOW_REMOTE_OLLAMA=true`
  is set deliberately.
- The default model endpoint is `http://localhost:11434`.
- AWS credentials are not required by the local app.

Before publishing changes, run:

```bash
./scripts/security-check.sh
```
