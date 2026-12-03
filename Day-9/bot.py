import asyncio
import logging
import os
import re
import uuid

from langgraph.errors import GraphRecursionError
from langgraph.types import Command
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler, ContextTypes,
                          MessageHandler, filters)

from team import graph                     # tools.py loads Day-9/.env
from tools import BASE, ROUND

log = logging.getLogger("team")
# The HR manager ("owner") is known by Telegram chat ID, never by what someone types.
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "0").strip() or 0)
# Optional: comma-separated recruiter chat IDs. Leave empty to let anyone with the link use the desk.
RECRUITER_CHAT_IDS = {int(item) for item in os.getenv("RECRUITER_CHAT_IDS", "").replace(" ", "").split(",") if item}
SPOOFED_ROLE = re.compile(r"^\s*(owner|manager|hr manager)\s*:\s*", re.IGNORECASE)
TELEGRAM_LIMIT = 4000
pending = {}                               # thread_id -> chat id of the recruiter who asked


def run_team(payload, tid):
    config = {"configurable": {"thread_id": tid}, "recursion_limit": 15}
    return graph.invoke(payload, config)


def is_owner(chat_id: int) -> bool:
    return OWNER_CHAT_ID != 0 and chat_id == OWNER_CHAT_ID


def allowed(chat_id: int) -> bool:
    return is_owner(chat_id) or not RECRUITER_CHAT_IDS or chat_id in RECRUITER_CHAT_IDS


def clean_message(text: str, chat_id: int) -> str:
    # Nobody can type their way into the manager role: remove any role prefix, then add it by chat ID.
    while SPOOFED_ROLE.match(text):
        text = SPOOFED_ROLE.sub("", text, count=1)
    text = text.strip()
    return "Owner: " + text if text and is_owner(chat_id) else text


def short(text: str) -> str:
    return text if len(text) <= TELEGRAM_LIMIT else text[:TELEGRAM_LIMIT] + "\n[Reply shortened]"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hi! I'm the HR recruiting desk. Ask about applicants A-D, hiring policy, or record an "
        "interview follow-up, e.g. 'Record this for Candidate B, Excel: How did you build the pivot tables?'")


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(f"Your chat id is {update.effective_chat.id}")


async def hiring_round(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not allowed(update.effective_chat.id):
        await update.message.reply_text("This desk is only for the HR team.")
        return
    await update.message.reply_text(
        f"Role: {ROUND['role']}\nRequired: {', '.join(ROUND['required'])}\n"
        f"Preferred: {', '.join(ROUND['preferred'])}\nInterview slots: {ROUND['interview_slots']}")


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if not allowed(chat_id):
        log.info("telegram: refused a chat that is not on the HR team list")
        await update.message.reply_text("This desk is only for the HR team.")
        return
    text = clean_message(update.message.text, chat_id)
    if not text:
        await update.message.reply_text("Please type your request.")
        return
    tid = str(uuid.uuid4())
    log.info("telegram: new request %s from %s", tid, "manager" if is_owner(chat_id) else "recruiter")
    try:
        result = await asyncio.to_thread(run_team, {"message": text, "done": []}, tid)
    except GraphRecursionError:
        log.warning("Graph reached its recursion limit.")
        await update.message.reply_text("Sorry, that took longer than expected. Please refer it to the HR manager.")
        return
    except Exception:
        log.exception("team error")
        await update.message.reply_text("Sorry, something went wrong. Please try again in a minute.")
        return
    if result.get("__interrupt__"):
        draft = result["__interrupt__"][0].value["draft"]
        buttons = InlineKeyboardMarkup([[InlineKeyboardButton("Approve", callback_data=f"yes|{tid}"),
                                         InlineKeyboardButton("Decline", callback_data=f"no|{tid}")]])
        try:
            await context.bot.send_message(
                OWNER_CHAT_ID,
                f"Follow-up for approval\nCandidate {draft['candidate_id']} | {draft['skill']}\n"
                f"{draft['interview_question']}",
                reply_markup=buttons)
        except Exception:
            log.exception("Could not reach the HR manager")
            await update.message.reply_text("I couldn't reach the HR manager for approval. Please try again later.")
            return
        pending[tid] = chat_id
        await update.message.reply_text("Sent to the HR manager for approval. I'll message you with the result.")
        return
    await update.message.reply_text(short(result.get("reply", "Thanks! HR will get back to you.")))


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()                                   # always answer a button press
    if not is_owner(query.from_user.id):                   # only the HR manager can approve
        log.warning("telegram: ignored an approval tap from a non-manager")
        return
    answer, _, tid = (query.data or "").partition("|")
    if answer not in {"yes", "no"}:
        return
    recruiter = pending.pop(tid, None)
    if recruiter is None:
        await query.edit_message_text("Already handled.")
        return
    note = "Approved" if answer == "yes" else "Declined"
    try:
        result = await asyncio.to_thread(run_team, Command(resume=answer), tid)
        reply = result["reply"]
    except Exception:
        log.exception("team error after the manager's decision")
        note, reply = "Could not be completed", "Sorry, your follow-up could not be completed. Please resubmit it."
    await query.edit_message_text(f"{query.message.text or 'Follow-up'}\n{note}")
    await context.bot.send_message(recruiter, short(reply))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.FileHandler(BASE / "team.log", encoding="utf-8"),
                                  logging.StreamHandler()])
    logging.getLogger("httpx").setLevel(logging.WARNING)   # hide Telegram's polling noise
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in Day-9/.env.")
    if not OWNER_CHAT_ID:
        log.warning("OWNER_CHAT_ID is not set. Send /myid from the HR manager's phone, add it to .env and restart.")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("round", hiring_round))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
