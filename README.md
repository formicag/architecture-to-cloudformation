# Local Architecture to CloudFormation

This is a local-only refactor of the AWS sample `architecture-to-cloudformation`.
It keeps the Streamlit interface, but replaces Amazon Bedrock calls with a local
Ollama endpoint so uploaded diagrams and prompts stay on this machine.

The app turns an uploaded architecture diagram into:

1. A step-by-step architecture explanation.
2. A draft AWS CloudFormation YAML template.
3. Iterative edits from chat instructions.

Generated templates are starting points only. Review and harden them before any
real deployment.

## Model Choice

The default model is `qwen2.5vl:7b`.

That is the best default for this machine because it is vision-capable, strong
with diagrams and layout-heavy images, and is small enough to keep disk usage
reasonable. Ollama lists the 7B Qwen2.5-VL model at about 6 GB. If you need a
smaller download, use `qwen2.5vl:3b`; if you have much more RAM and disk, try
`qwen2.5vl:32b`.

## Quick Start

```bash
cd architecture-to-cloudformation
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
ollama pull qwen2.5vl:7b
streamlit run app.py
```

Then open the Streamlit URL shown in the terminal.

## Configuration

The app reads `architecture-to-cloudformation/.env`.

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5vl:7b
OLLAMA_NUM_PREDICT=4096
OLLAMA_REQUEST_TIMEOUT=600
ALLOW_REMOTE_OLLAMA=false
```

Remote Ollama URLs are blocked by default. Keep `ALLOW_REMOTE_OLLAMA=false` if
you want diagram images and prompts to remain local.

## Public Repo Safety

The repository is configured to ignore local secrets and runtime data:

- `.env`, virtual environments, Streamlit secrets, uploads, outputs, and local
  model folders are ignored.
- Common private key and credential file patterns are ignored.
- The app does not require AWS credentials, Bedrock access, or a cloud account.
- The Docker build context excludes `.env` and secret-like files.

Before publishing, run:

```bash
git status --short
git diff --cached --name-only
```

Check that only source, docs, examples, and safe config templates are staged.

## Local Docker

```bash
cd architecture-to-cloudformation
docker build -t architecture-to-cloudformation-local .
docker run --rm -p 8501:8501 architecture-to-cloudformation-local
```

The Dockerfile points to `http://host.docker.internal:11434` so the container can
talk to Ollama running on the host.

## License

This project keeps the upstream MIT-0 license. See `LICENSE`.
