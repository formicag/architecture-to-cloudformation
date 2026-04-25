from argparse import ArgumentParser
import os
from pathlib import Path

from dotenv import load_dotenv
import streamlit as st

import util


APP_DIR = Path(__file__).resolve().parent
load_dotenv(APP_DIR / ".env")

parser = ArgumentParser()
parser.add_argument(
    "--modelId",
    type=str,
    default=os.getenv("OLLAMA_MODEL", "qwen3-vl:8b-instruct"),
)
parser.add_argument(
    "--ollamaBaseUrl",
    type=str,
    default=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
)
parser.add_argument(
    "--ocrModelId",
    type=str,
    default=os.getenv("OLLAMA_OCR_MODEL", "glm-ocr"),
)

args, _ = parser.parse_known_args()
st.set_page_config(
    page_title="Local Architecture to CloudFormation",
    page_icon="☁️",
    layout="wide",
)

modelId = args.modelId
ocrModelId = args.ocrModelId
ollama_base_url = args.ollamaBaseUrl

st.header("Architecture to CloudFormation")

st.sidebar.header("Local Model")
modelId = st.sidebar.text_input("Ollama model", value=modelId)
ollama_base_url = st.sidebar.text_input("Ollama URL", value=ollama_base_url)

st.sidebar.header("OCR Pre-pass")
enable_ocr = st.sidebar.checkbox(
    "OCR pre-pass",
    value=bool(ocrModelId.strip()),
)
ocrModelId = st.sidebar.text_input(
    "OCR model",
    value=ocrModelId,
    disabled=not enable_ocr,
)

st.sidebar.header("Inference Parameters")
Temperature = st.sidebar.slider(
    "Temperature", min_value=0.0, max_value=1.0, step=0.1, value=0.0
)
Top_P = st.sidebar.slider("Top P", min_value=0.0, max_value=1.0, step=0.001, value=1.0)
Top_K = st.sidebar.slider("Top K", min_value=0, max_value=500, step=1, value=250)
Num_Predict = st.sidebar.slider(
    "Max tokens",
    min_value=512,
    max_value=8192,
    step=512,
    value=int(os.getenv("OLLAMA_NUM_PREDICT", "4096")),
)
Think = st.sidebar.checkbox(
    "Thinking",
    value=os.getenv("OLLAMA_THINK", "false").lower() in {"1", "true", "yes", "on"},
)

local_model = util.Model(
    modelId=modelId.strip(),
    ocrModelId=ocrModelId.strip() if enable_ocr else "",
    base_url=ollama_base_url.strip(),
    inference_params={
        "temperature": Temperature,
        "top_p": Top_P,
        "top_k": Top_K,
        "num_predict": Num_Predict,
        "think": Think,
    },
)

if st.button("Clear", type="secondary"):
    uploaded_file = None
    local_model.clear_memory()
    local_model.clear_explain()
    st.rerun()

uploaded_file = st.file_uploader(
    "Upload an Architecture diagram to generate AWS CloudFormation code",
    type=["jpeg", "jpg", "png"],
    disabled=bool(local_model.get_explain()),
)

if uploaded_file is not None:

    image, explain = st.columns((5, 5))

    with image:
        st.image(uploaded_file.getvalue())

    with explain:

        if local_model.get_explain():
            st.write(local_model.get_explain())
        else:
            explain_placeholder = st.empty()
            local_model.invoke_explain_model(
                uploaded_file,
                uploaded_file.type.replace("image/", ""),
                explain_placeholder,
            )

    if local_model.check_memory():
        role = "assistant"
        for chat in local_model.return_memory():
            role = "human" if chat["role"] == "user" else "assistant"
            content = chat["content"]
            with st.chat_message(role):
                st.markdown(content)

    if not local_model.check_memory():
        with st.chat_message("assistant"):
            code_placeholder = st.empty()

            local_model.invoke_code_model(code_placeholder)

    if prompt := st.chat_input(
        "Give the bot instructions to update stack...",
    ):
        with st.chat_message("human"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            if local_model.check_memory():
                update_placeholder = st.empty()
                local_model.invoke_update_model(prompt, update_placeholder)
