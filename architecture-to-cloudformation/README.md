# Local Streamlit App

This folder contains the local-only Streamlit app. It uses Ollama for all model
inference and does not call Amazon Bedrock or other AWS APIs.

## Run

```bash
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
ollama pull qwen2.5vl:7b
streamlit run app.py
```

## Settings

Use `.env` or the sidebar to select the local Ollama model and endpoint.

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5vl:7b
OLLAMA_NUM_PREDICT=4096
OLLAMA_REQUEST_TIMEOUT=600
ALLOW_REMOTE_OLLAMA=false
```

The app rejects non-local Ollama endpoints unless
`ALLOW_REMOTE_OLLAMA=true` is set deliberately.

## Notes

- Uploaded diagrams are sent only to the configured local Ollama endpoint.
- `.env` is intentionally ignored by git; `.env.example` is safe to publish.
- Generated CloudFormation is a draft and needs review before deployment.
