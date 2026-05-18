import os
from dotenv import load_dotenv

# Try loading from the root of the project
load_dotenv()

print(f"LLM_API_KEY present: {bool(os.getenv('LLM_API_KEY'))}")
print(f"LLM_PROVIDER: {os.getenv('LLM_PROVIDER')}")
print(f"EMBEDDING_PROVIDER: {os.getenv('EMBEDDING_PROVIDER')}")
print(f"EMBEDDING_MODEL: {os.getenv('EMBEDDING_MODEL')}")
