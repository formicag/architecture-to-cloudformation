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

The default model is `qwen3-vl:8b-instruct`.

That is the best first-run default for this project because it is the newer Qwen
vision-language line, is built for image understanding, OCR, diagram reasoning,
and visual coding tasks, and keeps the local download close to 6 GB. The
`instruct` tag avoids the thinking-only response path and is better suited to a
Streamlit app that needs final answers. It also requires only a local Ollama
server, so uploaded diagrams do not leave the machine.

Gemma 4 is also a strong current option. If you have more disk and memory and
want to compare a newer Google DeepMind multimodal model, try `gemma4:e4b`
or `gemma4`. Those are larger downloads, so this repo keeps
`qwen3-vl:8b-instruct` as the practical default.

This choice was checked against the official Ollama library pages for
[Qwen3-VL](https://ollama.com/library/qwen3-vl/tags) and
[Gemma 4](https://ollama.com/library/gemma4) on 2026-04-24.

For dense AWS diagrams, the app also uses an OCR pre-pass by default with
`glm-ocr`. In local evaluation against three AWS-hosted reference diagrams, the
OCR pre-pass improved expected AWS label coverage on the hardest diagram from
63% to 89%. GLM-OCR is a small dedicated OCR model, so it improves diagram text
recognition without replacing the main reasoning/code-generation model.

## Quick Start

```bash
cd architecture-to-cloudformation
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
ollama pull qwen3-vl:8b-instruct
ollama pull glm-ocr
streamlit run app.py
```

Then open the Streamlit URL shown in the terminal.

## Configuration

The app reads `architecture-to-cloudformation/.env`.

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3-vl:8b-instruct
OLLAMA_OCR_MODEL=glm-ocr
OLLAMA_OCR_NUM_PREDICT=2048
OLLAMA_NUM_PREDICT=4096
OLLAMA_THINK=false
OLLAMA_REQUEST_TIMEOUT=600
ALLOW_REMOTE_OLLAMA=false
```

Remote Ollama URLs are blocked by default. Keep `ALLOW_REMOTE_OLLAMA=false` if
you want diagram images and prompts to remain local.

Set `OLLAMA_OCR_MODEL=` to disable the OCR pre-pass.

## Public Repo Safety

The repository is configured to ignore local secrets and runtime data:

- `.env`, virtual environments, Streamlit secrets, uploads, outputs, and local
  model folders are ignored.
- Common private key and credential file patterns are ignored.
- The app does not require AWS credentials, Bedrock access, or a cloud account.
- The Docker build context excludes `.env` and secret-like files.

Before publishing, run:

```bash
./scripts/security-check.sh
```

Also check that only source, docs, examples, and safe config templates are
staged:

```bash
git status --short
git diff --cached --name-only
```

GitHub Actions runs the same security check and Python compile check on pushes
and pull requests. Dependabot is configured for Python and GitHub Actions.

## Diagram Evaluation

AWS-hosted reference diagrams can be downloaded locally and evaluated without
committing the images:

```bash
python3 scripts/download-eval-diagrams.py
python3 scripts/evaluate-diagrams.py \
  --ocr-model glm-ocr \
  --explain-model qwen3-vl:8b-instruct
```

The downloaded diagrams and generated reports live under
`evaluation/aws-reference-diagrams/` and are ignored by git.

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
