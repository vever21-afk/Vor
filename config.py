import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    openai_key: str = os.getenv("OPENAI_API_KEY", "")
    mode: str = os.getenv("MODE", "").lower()
    webhook_url: str = os.getenv("WEBHOOK_URL", "")
    webhook_secret: str = os.getenv("WEBHOOK_SECRET", "supersecret-path-123")

    def is_render(self) -> bool:
        return bool(os.getenv("RENDER_EXTERNAL_URL"))

settings = Settings()
