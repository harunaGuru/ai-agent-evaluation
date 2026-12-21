from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from ai_eval.rate_limiter import gemini_rate_limiter

load_dotenv()

chat_model = init_chat_model("google_genai:gemini-3.5-flash-lite")
# chat_model = init_chat_model(
#     "google_genai:gemini-3.1-flash-lite",
#     temperature=0,
#     # rate_limiter=gemini_rate_limiter,
# )
# response = chat_model.invoke("Hello, tell me something about the sun in two sentences.")
# print(response.content)
