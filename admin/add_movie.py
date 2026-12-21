"""The /addmovie flow: language, two titles, poster, then qualities one at a time."""

import re

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CommandHandler, ConversationHandler, MessageHandler, filters

import catalogue
from config import POSTER_CHANNEL_ID

from .common import LANGUAGES, admin_only, draft, rulebook_text

A_LANG, A_TITLE, A_POSTER, A_LINKS = range(4)
FINISH_WORDS = {"skip", "done", "no", "no more", "finished", "stop"}
LINK_RE = re.compile(r"^\s*(.+?)\s*\|\s*(https?://\S+)\s*$")


STEP4 = ("Poster saved.\n\n"
         "Step 4 of 4 - send quality 1.\n"
         "Write the quality label yourself, whatever it is called, then a pipe, "
         "then the link.\n\n"
         "LABEL | LINK\n\n"
         "One quality per line. Send as many as the movie has, then reply SKIP.")

STEP1 = ("Step 1 of 4 - send the language.\n"
         "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop")


@admin_only
async def a_addmovie(update, context):
    context.user_data["draft"] = {"qualities": []}
    await update.message.reply_text(STEP1)
    return A_LANG


@admin_only
async def a_start(update, context):
    """First contact: the instructions, then step 1 straight away."""
    context.user_data["draft"] = {"qualities": []}
    await update.message.reply_text(rulebook_text())
    await update.message.reply_text(STEP1)
    return A_LANG


async def a_lang(update, context):
    value = (update.message.text or "").strip().lower()
    if value not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: "
            + ", ".join(l.upper() for l in LANGUAGES))
        return A_LANG

    draft(context)["language"] = value
    await update.message.reply_text(
        f"Language: {value.upper()}\n\n"
        "Step 2 of 4 - send the title, three lines in ONE message:\n"
        "first line  = the English title\n"
        "second line = the same title in its own script\n"
        "third line  = the print or version, for example HD Rip or Kannada Dubbed")
    return A_TITLE


async def a_title(update, context):
    lines = [line.strip() for line in (update.message.text or "").splitlines() if line.strip()]
    if len(lines) < 3:
        await update.message.reply_text(
            "Three lines are needed, in one message:\n\n"
            "first line  = the English title\n"
            "second line = the same title in its own script\n"
            "third line  = the print or version")
        return A_TITLE

    data = draft(context)
    data["title"] = lines[0]
    data["title_local"] = lines[1]
    data["title_tag"] = lines[2]
    data["id"] = catalogue.slug(lines[0])
    await update.message.reply_text(
        f"Title: {data['title']}\n"
        f"Local title: {data['title_local']}\n"
        f"Tag: {data['title_tag']}\n"
        f"id: {data['id']}\n\n"
        "Step 3 of 4 - send the poster: the picture itself, or an image link.")
    return A_POSTER


async def a_poster(update, context):
    data = draft(context)

    if update.message.photo:
        if not POSTER_CHANNEL_ID:
            await update.message.reply_text(
                "Photos need the archive channel. Send the poster as an image link instead.")
            return A_POSTER
        try:
            archived = await context.bot.copy_message(
                chat_id=POSTER_CHANNEL_ID,
                from_chat_id=update.message.chat_id,
                message_id=update.message.message_id)
        except Exception as exc:
            await update.message.reply_text(
                f"Could not save the picture: {exc}\n\n"
                f"The bot tried to copy it into the poster channel {POSTER_CHANNEL_ID}.\n"
                "Check that POSTER_CHANNEL_ID is the full id starting with -100, and "
                "that this bot is an administrator of that channel.\n\n"
                "Send an image link instead if you want to continue now.")
            return A_POSTER
        data["poster"] = ""
        data["poster_chat"] = POSTER_CHANNEL_ID
        data["poster_message_id"] = archived.message_id
        await update.message.reply_text(STEP4)
        return A_LINKS

    url = (update.message.text or "").strip()
    if not url.startswith("http"):
        await update.message.reply_text(
            "Send the picture itself, or an image link that starts with http.")
        return A_POSTER

    data["poster"] = url
    data["poster_chat"] = None
    data["poster_message_id"] = None
    await update.message.reply_text(STEP4)
    return A_LINKS


async def a_links(update, context):
    text = (update.message.text or "").strip()
    data = draft(context)

    if text.lower().lstrip("/").strip() in FINISH_WORDS:
        if not data["qualities"]:
            await update.message.reply_text(
                "Send at least one quality first, like  720p HD | https://example.com/xxxx")
            return A_LINKS
        return await finish(update, context)

    added, bad = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = LINK_RE.match(line)
        if not match:
            bad.append(line)
            continue
        label = match.group(1)
        data["qualities"].append({
            "label": label,
            "icon": "\U0001f525" if "hd" in label.lower() else "\U0001f4fa",
            "url": match.group(2),
        })
        added.append((len(data["qualities"]), label))

    if not added:
        await update.message.reply_text(
            "Could not read that.\nSend the quality text and the link like this\n\n"
            "720p HD | https://example.com/xxxx")
        return A_LINKS

    lines = [f"Quality {number} saved: {label}" for number, label in added]
    if bad:
        lines.append("")
        lines.append(f"{len(bad)} line could not be read: {bad[0]}")
    lines += ["",
              "Is that all, or are there more?",
              "If there are more, send them directly.",
              "If that is all, reply SKIP."]
    await update.message.reply_text("\n".join(lines))
    return A_LINKS


async def finish(update, context):
    data = draft(context)
    try:
        saved = catalogue.save_movie(data["language"], data)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not saved: {exc}")
        return ConversationHandler.END

    context.user_data.clear()
    lines = [f"All set. {saved['title']} is saved in {saved['language'].upper()}.",
             f"id: {saved['id']}",
             f"qualities: {len(saved['qualities'])}"]
    if saved.get("title_local"):
        lines.append(f"local title: {saved['title_local']}")
    if saved.get("title_tag"):
        lines.append(f"tag: {saved['title_tag']}")
    lines += ["", "Users can find it now by typing the title."]
    await update.message.reply_text("\n".join(lines))
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    context.user_data.clear()
    await update.message.reply_text("Cancelled. Nothing was saved.")
    return ConversationHandler.END


def build_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("start", a_start),
                      CommandHandler("addmovie", a_addmovie)],
        states={
            A_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_lang)],
            A_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_title)],
            A_POSTER: [MessageHandler((filters.TEXT | filters.PHOTO) & ~filters.COMMAND, a_poster)],
            A_LINKS: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_links),
                      CommandHandler("skip", a_links)],
        },
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    )
