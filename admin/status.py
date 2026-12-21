"""Storage backend and how many movies each language folder holds."""

import catalogue

from .common import admin_only, esc


@admin_only
async def a_status(update, context):
    info = catalogue.status()
    lines = [f"<b>backend:</b> {info['backend']}", f"<b>error:</b> {esc(info['error'] or 'none')}", ""]
    for lang, count in info["counts"].items():
        lines.append(f"{lang.upper()}: {count}")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")
