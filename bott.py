"""
SESSION 5 – BUILDING YOUR FIRST FUNCTIONAL CHATBOT (MILESTONE 1 + OPENAI)

Goal:
- Terminal chatbot + Telegram chatbot
- Conversation memory using message arrays
- Persistent personality
- Input validation
- Error handling
- OpenAI model produces replies using the Responses API

Architecture (high level):

User (Terminal / Telegram)
      |
      v
Input validation + session selection (terminal_user or tg_<chat_id>)
      |
      v
Message memory (list of messages per session)
      |
      v
OpenAI call (Responses API) -> assistant reply
      |
      v
Store assistant reply in memory and send to user
"""

# ===============================
# IMPORTS
# ===============================

import os
import sys
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional
from dotenv import load_dotenv

# Telegram (async framework)
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# OpenAI official SDK
from openai import OpenAI

# ===============================
# ENV + LOGGING
# ===============================

load_dotenv()  # loads .env into environment variables

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("session5_chatbot")

# ===============================
# TYPES FOR MESSAGE ARRAYS
# ===============================

Role = Literal["system", "user", "assistant"]

@dataclass
class Message:
    role: Role
    content: str

# ===============================
# CHAT ENGINE (BACKEND BRAIN)
# ===============================

@dataclass
class ChatEngine:
    """
    ChatEngine responsibilities:
    1) Keep per-session memory (message arrays)
    2) Validate input (avoid empty/huge messages)
    3) Call OpenAI model to generate replies
    4) Store new messages and trim history for performance
    """

    personality: str
    model: str = "gpt-5-mini"
    max_history: int = 20
    timeout_seconds: int = 30
    memories: Dict[str, List[Message]] = field(default_factory=dict)
    client: OpenAI = field(default_factory=lambda: OpenAI())

    def _get_history(self, session_id: str) -> List[Message]:
        if session_id not in self.memories:
            self.memories[session_id] = [Message(role="system", content=self.personality)]
        return self.memories[session_id]

    def _trim_history(self, history: List[Message]) -> None:
        system = history[:1]
        rest = history[1:]
        if len(rest) > self.max_history:
            rest = rest[-self.max_history:]
        history[:] = system + rest

    def validate_user_input(self, text: Optional[str]) -> str:
        if text is None:
            raise ValueError("Input is missing.")
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Please type something (not empty).")
        if len(cleaned) > 2000:
            raise ValueError("Message too long. Keep it under 2000 characters.")
        return cleaned

    def remember(self, session_id: str, role: Role, content: str) -> None:
        history = self._get_history(session_id)
        history.append(Message(role=role, content=content))
        self._trim_history(history)

    def _messages_as_openai_input(self, history: List[Message]) -> List[dict]:
        return [{"role": m.role, "content": m.content} for m in history]

    def generate_reply_openai(self, session_id: str) -> str:
        history = self._get_history(session_id)
        input_messages = self._messages_as_openai_input(history)
        try:
            response = self.client.responses.create(
                model=self.model,
                input=input_messages,
            )
            text = (response.output_text or "").strip()
            if not text:
                return "I didn’t get that. Could you rephrase?"
            return text
        except Exception as e:
            logger.exception("OpenAI call failed: %s", e)
            return "❌ I had trouble generating a reply just now. Try again."

    async def generate_reply_openai_async(self, session_id: str) -> str:
        return await asyncio.to_thread(self.generate_reply_openai, session_id)

# ===============================
# TERMINAL CHAT LOOP
# ===============================

async def run_terminal(engine: ChatEngine) -> None:
    session_id = "terminal_user"
    print("Terminal Chatbot (OpenAI). Type /quit to exit.\n")

    while True:
        try:
            user_text = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            return

        if user_text.strip().lower() in {"/quit", "/exit"}:
            print("Bye 👋")
            return

        try:
            cleaned = engine.validate_user_input(user_text)
            engine.remember(session_id, "user", cleaned)
            reply = engine.generate_reply_openai(session_id)
            engine.remember(session_id, "assistant", reply)
            print(f"Bot: {reply}\n")

        except ValueError as ve:
            print(f"Bot: ⚠️ {ve}\n")

        except Exception:
            logger.exception("Unexpected terminal error")
            print("Bot: ❌ Something went wrong. Try again.\n")

# ===============================
# TELEGRAM HELPERS + HANDLERS
# ===============================

def telegram_session_id(update: Update) -> str:
    chat_id = update.effective_chat.id if update.effective_chat else "unknown"
    return f"tg_{chat_id}"

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    engine: ChatEngine = context.application.bot_data["engine"]
    sid = telegram_session_id(update)
    msg = "Hi! I’m your OpenAI chatbot. Send a message and I’ll remember context."
    engine.remember(sid, "assistant", msg)
    await update.message.reply_text(msg)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    engine: ChatEngine = context.application.bot_data["engine"]
    sid = telegram_session_id(update)
    try:
        user_text = update.message.text if update.message else ""
        cleaned = engine.validate_user_input(user_text)
        engine.remember(sid, "user", cleaned)
        reply = await engine.generate_reply_openai_async(sid)
        engine.remember(sid, "assistant", reply)
        await update.message.reply_text(reply)
    except ValueError as ve:
        await update.message.reply_text(f"Error: {ve}")
    except Exception:
        logger.exception("Telegram handler error")
        if update.message:
            await update.message.reply_text("Something went wrong. Please try again.")

def run_telegram(engine: ChatEngine) -> None:
    """
    Runs the Telegram bot via long polling.
    """
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN in .env or environment variables.")
 
    app = Application.builder().token(token).build()
 
    # Share the engine (and its memory) with all handlers
    app.bot_data["engine"] = engine
 
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
 
    logger.info("Telegram bot running...")
    print("Telegram bot is running. Open Telegram and send /start")
 
    app.run_polling()
 
 
# ===============================
# ENGINE FACTORY
# ===============================
 
def build_engine() -> ChatEngine:
    """
    Define the bot personality here (persistent).
    This becomes the system message that remains at the start of memory.
    """
    personality = (
        "You are a friendly programming tutor chatbot. "
        "You answer clearly, in short steps, and ask a follow-up question when helpful. "
        "If the user asks for code, provide clean examples. "
        "If the user input is unclear, ask for clarification."
    )
 
    # Choose a model:
    # - gpt-5-mini is typically a good teaching default for cost + quality :contentReference[oaicite:5]{index=5}
    return ChatEngine(personality=personality, model=os.getenv("OPENAI_MODEL", "gpt-5-mini"))
 
 
# ===============================
# MAIN ENTRYPOINT
# ===============================
 
if __name__ == "__main__":
    """
    Run modes:
 
    Terminal (default):
        python bot.py
 
    Telegram:
        python bot.py telegram
    """
    # Ensure OpenAI key is set early so students see errors clearly
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Missing OPENAI_API_KEY in .env or environment variables.")
 
    engine = build_engine()
 
    mode = "terminal"
    if len(sys.argv) >= 2:
        mode = sys.argv[1].strip().lower()
 
    if mode == "telegram":
        run_telegram(engine)
    else:
        asyncio.run(run_terminal(engine))