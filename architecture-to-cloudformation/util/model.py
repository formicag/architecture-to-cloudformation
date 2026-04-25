import streamlit as st

from util.conversation_chain import ConvoChain, backoff_mechanism, invoke_model

import copy
import os


DEFAULT_MODEL_ID = "qwen3-vl:8b-instruct"
DEFAULT_OCR_MODEL_ID = "glm-ocr"
DEFAULT_NUM_PREDICT = 4096
DEFAULT_OCR_NUM_PREDICT = 2048


class Model:
    def __init__(
        self, inference_params, modelId=None, ocrModelId=None, base_url=None
    ) -> None:
        self._chain = ConvoChain()
        self._inference_params = {
            **inference_params,
            "base_url": base_url
            or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            "num_predict": int(
                inference_params.get(
                    "num_predict", os.getenv("OLLAMA_NUM_PREDICT", DEFAULT_NUM_PREDICT)
                )
            ),
        }
        self._modelId = modelId or os.getenv("OLLAMA_MODEL", DEFAULT_MODEL_ID)
        self._ocrModelId = (
            ocrModelId
            if ocrModelId is not None
            else os.getenv("OLLAMA_OCR_MODEL", DEFAULT_OCR_MODEL_ID)
        ).strip()
        self._ocr_inference_params = {
            **self._inference_params,
            "temperature": 0.0,
            "top_p": 1.0,
            "top_k": 20,
            "num_predict": int(
                os.getenv("OLLAMA_OCR_NUM_PREDICT", DEFAULT_OCR_NUM_PREDICT)
            ),
            "think": False,
        }

    def invoke_explain_model(self, image, image_type, data_placeholder):

        ocr_text = None
        if self._ocrModelId:
            data_placeholder.markdown("Running local OCR pre-pass...")
            ocr_system_prompt, ocr_messages = self._chain.get_ocr_messages(
                image, image_type
            )
            ocr_text = backoff_mechanism(
                func=invoke_model,
                modelId=self._ocrModelId,
                inference_params=self._ocr_inference_params,
                messages=ocr_messages,
                system_prompt=ocr_system_prompt,
            )
            st.session_state["ocr_text"] = ocr_text
            data_placeholder.markdown("OCR complete. Explaining architecture...")

        system_prompt, messages = self._chain.get_explain_messages(
            image, image_type, ocr_text
        )

        # print("###### Explain ######")
        # print(messages)
        # print("###### Explain ######")

        explain = backoff_mechanism(
            func=invoke_model,
            modelId=self._modelId,
            inference_params=self._inference_params,
            messages=messages,
            system_prompt=system_prompt,
            data_placeholder=data_placeholder,
        )

        st.session_state["explain"] = explain

    def invoke_code_model(self, data_placeholder):

        if "explain" not in st.session_state:
            raise BaseException("explain not found")

        system_prompt, messages = self._chain.get_code_messages(
            st.session_state["explain"]
        )

        initial_cfn_code = backoff_mechanism(
            func=invoke_model,
            modelId=self._modelId,
            inference_params=self._inference_params,
            messages=messages,
            system_prompt=system_prompt,
            data_placeholder=data_placeholder,
        )

        if not self.check_memory():
            st.session_state["system_prompt"], st.session_state["messages"] = (
                self._chain.get_update_messages(
                    initial_cfn_code, st.session_state["explain"]
                )
            )

    def invoke_update_model(self, update_instructions, data_placeholder):

        # model = self._chain.get_llm()

        messages = copy.deepcopy(st.session_state["messages"])

        messages.append(
            {
                "role": "user",
                "content": update_instructions
                + "\n\n"
                + "Do not return examples or explanation, only return the generated "
                + "CloudFormation YAML template encapsulated between triple backticks "
                + "(``` ```). Skip the preamble. Think step-by-step.",
            }
        )
        st.session_state["messages"].append(
            {"role": "user", "content": update_instructions}
        )

        # print("###### update ######")
        # print( st.session_state["memory"])
        # print("###### update ######")

        cfn_code = backoff_mechanism(
            func=invoke_model,
            modelId=self._modelId,
            inference_params=self._inference_params,
            messages=messages,
            system_prompt=st.session_state["system_prompt"],
            data_placeholder=data_placeholder,
        )

        st.session_state["messages"].append(
            {"role": "assistant", "content": cfn_code}
        )

    def clear_memory(self):
        if self.check_memory():
            del st.session_state["messages"]
            del st.session_state["system_prompt"]

    def check_memory(self):
        if "messages" in st.session_state or "system_prompt" in st.session_state:
            return True
        else:
            return False

    def return_memory(self):
        return st.session_state["messages"][1:]

    def get_explain(self):
        if "explain" in st.session_state:
            return st.session_state["explain"]

        return False

    def clear_explain(self):
        if self.get_explain():
            del st.session_state["explain"]
        if "ocr_text" in st.session_state:
            del st.session_state["ocr_text"]
