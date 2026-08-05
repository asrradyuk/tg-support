import logging

import httpx

from . import config

log = logging.getLogger("telegram")


async def send_to_user(user_id: int, text: str):
    if config.DEV_MODE or not config.BOT_TOKEN:
        log.info("dev: would send to %s: %s", user_id, text)
        return
    url = f"https://api.telegram.org/bot{config.BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(url, json={"chat_id": user_id, "text": text})
        if r.status_code != 200:
            log.warning("telegram send failed (%s): %s", r.status_code, r.text)
