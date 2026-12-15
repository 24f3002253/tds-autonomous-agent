
import os
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("TELEGRAM_API_ID"))
API_HASH = os.getenv("TELEGRAM_API_HASH")

BOT_USERNAME = os.getenv(
    "TDS_BOT_USERNAME",
    "tdsiitmbot"
).lower()

GROUP_NAME = os.getenv(
    "TDS_GROUP_NAME",
    "TDSp2"
).lower()

SESSION_NAME = "tds_agent"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.8-flash"
)





ENABLE_AUTOMATIC_EXECUTION = os.getenv("ENABLE_AUTOMATIC_EXECUTION", "false").lower() == "true"
ENABLE_AUTOMATIC_SUBMISSION = os.getenv("ENABLE_AUTOMATIC_SUBMISSION", "false").lower() == "true"
