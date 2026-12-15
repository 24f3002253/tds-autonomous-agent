
import asyncio

from telegram_client import start_telegram

if __name__ == "__main__":

    try:
        asyncio.run(start_telegram())

    except KeyboardInterrupt:
        print("\nAgent stopped.")