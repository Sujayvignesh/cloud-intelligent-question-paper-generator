import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

class Config:
    # LLM Settings - Verified active fast production model
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
    LLM_MODEL = "gemini-2.5-flash"
    TEMPERATURE = 0.3
    
    # Vector Database Settings
    CHUNK_SIZE = 10000
    CHUNK_OVERLAP = 1000
    TOP_K = 5
    
    # File Paths
    DATA_DIR = "data"
    OUTPUT_DIR = "output"
    
    @classmethod
    def setup_dirs(cls):
        os.makedirs(cls.DATA_DIR, exist_ok=True)
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
