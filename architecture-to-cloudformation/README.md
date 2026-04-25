# Local Streamlit App

This folder contains the local-only Streamlit app. It uses Ollama for all model
inference and does not call Amazon Bedrock or other AWS APIs.

## Run

```bash
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
ollama pull qwen3-vl:8b-instruct
ollama pull glm-ocr
streamlit run app.py
```

## Settings

Use `.env` or the sidebar to select the local Ollama model and endpoint.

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

The app rejects non-local Ollama endpoints unless
`ALLOW_REMOTE_OLLAMA=true` is set deliberately.

Set `OLLAMA_OCR_MODEL=` to disable the OCR pre-pass.

## Notes

- Uploaded diagrams are sent only to the configured local Ollama endpoint.
- The `glm-ocr` pre-pass extracts diagram labels before the main model explains
  the architecture and generates CloudFormation.
- The default `qwen3-vl:8b-instruct` model is chosen for local vision and
  diagram reasoning. `gemma4:e4b` or `gemma4` are good alternatives if you have
  more disk and memory available.
- `.env` is intentionally ignored by git; `.env.example` is safe to publish.
- Generated CloudFormation is a draft and needs review before deployment.
