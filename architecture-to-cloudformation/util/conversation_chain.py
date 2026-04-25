import base64
import ipaddress
import json
import os
from pathlib import Path
import random
import time
from urllib.parse import urlparse

import requests
import streamlit as st

from util.prompt_templates.code_prompt import CODE_PROMPT
from util.prompt_templates.explain_prompt import EXPLAIN_PROMPT
from util.prompt_templates.sys_code_prompt import SYS_CODE_PROMPT
from util.prompt_templates.sys_explain_prompt import SYS_EXPLAIN_PROMPT
from util.prompt_templates.sys_update_prompt import SYS_UPDATE_PROMPT


APP_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"
OCR_SYSTEM_PROMPT = (
    "You extract readable text and AWS service labels from architecture diagrams. "
    "Return concise JSON only."
)
OCR_PROMPT = """
Read this AWS architecture diagram.

Return JSON with these keys:
- title
- detected_services: array of exact AWS service or component labels visible in the image
- groups: array of visual sections or boundaries
- connections: array of important arrows or numbered flows
- uncertain_text: array of labels you are not confident about

Do not invent services that are not visible.
"""


def _coerce_ollama_think(value):
    if isinstance(value, bool):
        return value

    if value is None:
        return False

    value = str(value).strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False

    # Some Ollama models accept thinking levels such as low, medium, or high.
    return value


def _is_loopback_host(hostname):
    hostname = hostname.lower()
    if hostname in {"localhost", "host.docker.internal", "host.containers.internal"}:
        return True

    try:
        return ipaddress.ip_address(hostname).is_loopback
    except ValueError:
        return False


def _normalise_ollama_base_url(base_url):
    parsed = urlparse(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("OLLAMA_BASE_URL must be an http(s) URL.")

    allow_remote = os.getenv("ALLOW_REMOTE_OLLAMA", "false").lower() == "true"
    if not allow_remote and not _is_loopback_host(parsed.hostname):
        raise ValueError(
            "Only local Ollama endpoints are allowed. Set ALLOW_REMOTE_OLLAMA=true "
            "only if you understand the privacy implications."
        )

    return base_url.rstrip("/")


def invoke_model(
    modelId, inference_params, messages, system_prompt, data_placeholder=None
):
    base_url = _normalise_ollama_base_url(
        inference_params.get("base_url", DEFAULT_OLLAMA_BASE_URL)
    )
    request_timeout = int(os.getenv("OLLAMA_REQUEST_TIMEOUT", "600"))
    result = ""

    ollama_messages = [{"role": "system", "content": system_prompt}]
    ollama_messages.extend(messages)

    payload = {
        "model": modelId,
        "messages": ollama_messages,
        "stream": True,
        "think": _coerce_ollama_think(
            inference_params.get("think", os.getenv("OLLAMA_THINK", "false"))
        ),
        "options": {
            "temperature": inference_params["temperature"],
            "top_p": inference_params["top_p"],
            "top_k": inference_params["top_k"],
            "num_predict": inference_params["num_predict"],
        },
    }

    with requests.Session() as session:
        session.trust_env = False
        with session.post(
            f"{base_url}/api/chat",
            json=payload,
            stream=True,
            timeout=request_timeout,
        ) as response:
            if response.status_code >= 400:
                try:
                    error = response.json().get("error", response.text)
                except json.JSONDecodeError:
                    error = response.text
                raise RuntimeError(
                    f"Ollama returned HTTP {response.status_code}: {error}"
                )

            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue

                event = json.loads(line)
                if "error" in event:
                    raise RuntimeError(event["error"])

                delta = event.get("message", {}).get("content", "")
                if delta:
                    result += delta
                    if data_placeholder is not None:
                        data_placeholder.markdown(result)

                if event.get("done"):
                    break

    return result


def backoff_mechanism(
    func, modelId, inference_params, messages, system_prompt, data_placeholder=None
):
    MAX_RETRIES = 5  # Maximum number of retries
    INITIAL_DELAY = 1  # Initial delay in seconds
    MAX_DELAY = 60  # Maximum delay in second

    delay = INITIAL_DELAY
    retries = 0

    while retries < MAX_RETRIES:
        try:
            return func(
                modelId=modelId,
                inference_params=inference_params,
                messages=messages,
                system_prompt=system_prompt,
                data_placeholder=data_placeholder,
            )
        except requests.exceptions.RequestException as e:
            print(f"Retry {retries + 1}/{MAX_RETRIES}: {e}")
            time.sleep(delay + random.uniform(0, 1))  # Add a random jitter
            delay = min(delay * 2, MAX_DELAY)
            retries += 1

    raise RuntimeError("Ollama request failed after multiple retries.")


class ConvoChain:

    def get_ocr_messages(self, image, image_type):
        image_base64 = base64.b64encode(image.getvalue()).decode("utf-8")
        messages = [
            {
                "role": "user",
                "content": OCR_PROMPT,
                "images": [image_base64],
            }
        ]

        return OCR_SYSTEM_PROMPT, messages

    def get_explain_messages(self, image, image_type, ocr_text=None):
        image_base64 = base64.b64encode(image.getvalue()).decode("utf-8")
        content = EXPLAIN_PROMPT
        if ocr_text:
            content = f"""
{EXPLAIN_PROMPT}

Use this OCR pre-pass as supporting evidence, then inspect the image yourself.
Do not assume the OCR is perfect.

<ocr_prepass>
{ocr_text}
</ocr_prepass>
"""

        messages = [
            {
                "role": "user",
                "content": content,
                "images": [image_base64],
            }
        ]

        return SYS_EXPLAIN_PROMPT, messages

    def read_examples(self, file_path):
        with open(APP_DIR / file_path, "r") as template_file:
            return template_file.read()

    def get_code_messages(self, explain):
        messages = [
            {
                "role": "user",
                "content": f"""
Take this example CloudFormation YAML code as reference:
<example1>
{self.read_examples("data/examples/example1.yaml")}
</example1>

Take this example CloudFormation YAML code as reference:
<example2>
{self.read_examples("data/examples/example2.yaml")}
</example2>

{CODE_PROMPT.replace("{{ explain }}", explain)}
""",
            }
        ]

        return SYS_CODE_PROMPT, messages

    def get_update_messages(self, initial_cfn_code, explain):
        messages = [
            {
                "role": "user",
                "content": f"""
Take this example CloudFormation YAML code as reference:
<example1>
{self.read_examples("data/examples/example1.yaml")}
</example1>

Take this example CloudFormation YAML code as reference:
<example2>
{self.read_examples("data/examples/example2.yaml")}
</example2>

Step-by-step explanation of Architecture Diagram:
<explain>
{explain}
</explain>
""",
            },
            {
                "role": "assistant",
                "content": initial_cfn_code,
            },
        ]

        return SYS_UPDATE_PROMPT, messages
