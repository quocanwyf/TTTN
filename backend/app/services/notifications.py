import asyncio
import logging
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self) -> None:
        self.queue: asyncio.Queue[str] = asyncio.Queue(maxsize=200)
        self.task: asyncio.Task | None = None

    async def start(self) -> None:
        if settings.telegram_enabled and settings.telegram_bot_token and settings.telegram_chat_id:
            self.task = asyncio.create_task(self._worker())

    async def stop(self) -> None:
        if self.task:
            self.task.cancel()
            try: await self.task
            except asyncio.CancelledError: pass
            self.task = None

    def enqueue(self, text: str) -> bool:
        if self.task is None: return False
        safe = text.replace("image_path", "media").replace("embedding", "biometric-data")[:1000]
        try: self.queue.put_nowait(safe); return True
        except asyncio.QueueFull: logger.warning("Telegram queue full; notification dropped"); return False

    async def _worker(self) -> None:
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        async with httpx.AsyncClient(timeout=10) as client:
            while True:
                text = await self.queue.get()
                try:
                    for attempt in range(settings.telegram_max_retries):
                        try:
                            response = await client.post(url, json={"chat_id": settings.telegram_chat_id, "text": text})
                            response.raise_for_status(); break
                        except Exception:
                            if attempt + 1 >= settings.telegram_max_retries: logger.exception("Telegram notification failed")
                            else: await asyncio.sleep(2 ** attempt)
                finally: self.queue.task_done()


telegram_notifier = TelegramNotifier()
