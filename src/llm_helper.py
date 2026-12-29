import time
from langchain_google_genai import ChatGoogleGenerativeAI
from src.config import Config

# Verified active production models
PRODUCTION_MODELS = [
    "gemini-2.5-flash",
    "gemini-flash-latest"
]

def format_llm_output(response) -> str:
    """Extracts raw text string from LangChain / Gemini response."""
    if hasattr(response, "content"):
        c = response.content
        if isinstance(c, list):
            return "\n".join([
                item.get("text", str(item)) if isinstance(item, dict) else str(item)
                for item in c
            ])
        return str(c)
    return str(response)

class ResilientLLM:
    def __init__(self, temperature: float = 0.3):
        self.temperature = temperature
        primary = Config.LLM_MODEL if Config.LLM_MODEL in PRODUCTION_MODELS else "gemini-2.5-flash"
        self.models = [primary] + [m for m in PRODUCTION_MODELS if m != primary]

    def invoke(self, prompt_value, max_retries: int = 1):
        last_error = None
        for model_name in self.models:
            for attempt in range(max_retries):
                try:
                    llm = ChatGoogleGenerativeAI(
                        model=model_name,
                        temperature=self.temperature,
                        google_api_key=Config.GOOGLE_API_KEY,
                        max_retries=1
                    )
                    response = llm.invoke(prompt_value)
                    return format_llm_output(response)
                except Exception as e:
                    last_error = e
                    err_str = str(e).lower()
                    print(f"[AI Model Fallback] Model '{model_name}' encountered: {e}. Switching...")
                    if "429" in err_str or "resource_exhausted" in err_str or "quota" in err_str or "404" in err_str or "503" in err_str:
                        break  # Immediately switch to next model without waiting!
                    else:
                        time.sleep(0.5)
                        
        raise last_error

def get_resilient_llm(temperature: float = 0.3):
    return ResilientLLM(temperature=temperature)

