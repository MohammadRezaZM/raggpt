from llama_cpp import Llama
import os

MODEL_PATH = os.path.join(
    os.getcwd(),
    "models",
    "farsi-llama2-q4_k_m-imat.gguf"
)

llm = Llama(
    model_path=MODEL_PATH,
    n_ctx=4096,
    n_threads=4,
    n_batch=256,
    verbose=False
)

def generate_response(prompt: str) -> str:
    output = llm(
        prompt,
        max_tokens=150,
        temperature=0.3,
        top_p=0.9,
        repeat_penalty=1.25,
        stop=[
            "<|user|>",
            "<|system|>",
            "<|assistant|>",
            "\nکاربر:",
            "\nمشتری:",
            "\nBot:",
            "\nدستیار:",
        ],
    )
    return output["choices"][0]["text"].strip()
