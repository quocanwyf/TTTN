"""Send a privacy-safe Telegram notification through the application worker."""

import asyncio

from app.services.notifications import telegram_notifier


async def main() -> None:
    await telegram_notifier.start()
    try:
        enqueued = telegram_notifier.enqueue(
            "TTTN Phase 6 Telegram test: queue hoat dong; "
            "image_path=not-sent; embedding=not-sent; "
            "khong gui anh sinh trac hoc."
        )
        print(f"enqueued={str(enqueued).lower()}")
        if not enqueued:
            raise RuntimeError("Telegram notifier is disabled or incomplete")
        await asyncio.wait_for(telegram_notifier.queue.join(), timeout=20)
        print("queue_drained=true")
    finally:
        await telegram_notifier.stop()


if __name__ == "__main__":
    asyncio.run(main())
