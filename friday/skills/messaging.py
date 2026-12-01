"""WhatsApp messages through WhatsApp Web (via pywhatkit)."""

from __future__ import annotations


def send_whatsapp(number: str, message: str) -> None:
    import pywhatkit

    # Opens WhatsApp Web, types the message and sends it, then closes the tab.
    pywhatkit.sendwhatmsg_instantly(number, message, wait_time=15, tab_close=True, close_time=3)
