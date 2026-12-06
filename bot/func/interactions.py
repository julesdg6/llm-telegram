# >> interactions
import logging
import os
import aiohttp
import json
import sqlite3
from aiogram import types
from aiohttp import ClientTimeout
from asyncio import Lock
from functools import wraps
from dotenv import load_dotenv
load_dotenv()
db_path = os.getenv("DB_PATH", "users.db")
token = os.getenv("TOKEN")
allowed_ids = list(map(int, filter(None, os.getenv("USER_IDS", "").split(","))))
admin_ids = list(map(int, filter(None, os.getenv("ADMIN_IDS", "").split(","))))
group_ids = list(map(int, filter(None, os.getenv("GROUP_IDS", "").split(","))))
vision_model = os.getenv("VISION_MODEL", "")
api_base_url = os.getenv("API_BASE_URL", "http://localhost:8080/v1").rstrip("/")
api_key = os.getenv("API_KEY", "")
log_level_str = os.getenv("LOG_LEVEL", "INFO")
allow_all_users_in_groups = bool(int(os.getenv("ALLOW_ALL_USERS_IN_GROUPS", "0")))
log_levels = list(logging._levelToName.values())
timeout = os.getenv("TIMEOUT", "3000")
if log_level_str not in log_levels:
    log_level = logging.DEBUG
else:
    log_level = logging.getLevelName(log_level_str)
logging.basicConfig(level=log_level)

def api_headers():
    return {"Authorization": f"Bearer {api_key}"} if api_key else {}

def add_system_prompt(user_id, prompt, is_global):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("INSERT INTO system_prompts (user_id, prompt, is_global) VALUES (?, ?, ?)",
              (user_id, prompt, is_global))
    conn.commit()
    conn.close()

def get_system_prompts(user_id=None, is_global=None):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    query = "SELECT * FROM system_prompts WHERE 1=1"
    params = []
    
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    
    if is_global is not None:
        query += " AND is_global = ?"
        params.append(is_global)
    
    c.execute(query, params)
    prompts = c.fetchall()
    conn.close()
    return prompts

def delete_ystem_prompt(prompt_id):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("DELETE FROM system_prompts WHERE id = ?", (prompt_id,))
    conn.commit()
    conn.close()

async def model_list():
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{api_base_url}/models", headers=api_headers()) as response:
            response.raise_for_status()
            data = await response.json()
            return [model["id"] for model in data.get("data", [])]

def request_messages(messages):
    """Convert the current photo to OpenAI-style content without retaining image data."""
    result = []
    for message in messages:
        content = message.get("content") or ""
        images = message.get("images") or []
        if images:
            content = [{"type": "text", "text": content}] + [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}}
                for image in images
            ]
        result.append({"role": message["role"], "content": content})
    return result

async def generate(payload: dict, modelname: str):
    client_timeout = ClientTimeout(total=int(timeout))
    async with aiohttp.ClientSession(timeout=client_timeout) as session:
        url = f"{api_base_url}/chat/completions"
        request_payload = {
            "model": modelname,
            "messages": request_messages(payload.get("messages", [])),
            "stream": True,
        }
        try:
            logging.info("Requesting model %s from %s with %d messages", modelname, url, len(request_payload["messages"]))
            async with session.post(url, json=request_payload, headers=api_headers()) as response:
                response.raise_for_status()
                async for line in response.content:
                    line = line.decode("utf-8").strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].lstrip()
                    if data == "[DONE]":
                        break
                    event = json.loads(data)
                    if event.get("error"):
                        raise RuntimeError(str(event["error"]))
                    for choice in event.get("choices", []):
                        content = choice.get("delta", {}).get("content")
                        if content:
                            yield content

        except aiohttp.ClientError as e:
            logging.error(f"Client Error during request: {e}")
            raise

def load_allowed_ids_from_db():
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT id FROM users")
    user_ids = [row[0] for row in c.fetchall()]
    print(f"users_ids: {user_ids}")
    conn.close()
    return user_ids


def get_all_users_from_db():
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT id, name FROM users")
    users = c.fetchall()
    conn.close()
    return users

def remove_user_from_db(user_id):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE id = ?", (user_id,))
    removed = c.rowcount > 0
    conn.commit()
    conn.close()
    if removed:
        allowed_ids = [id for id in allowed_ids if id != user_id]
    return removed

def perms_allowed(func):
    @wraps(func)
    async def wrapper(message: types.Message = None, query: types.CallbackQuery = None):
        user_id = message.from_user.id if message else query.from_user.id
        if user_id in admin_ids or user_id in allowed_ids:
            if message:
                return await func(message)
            elif query:
                return await func(query=query)
        else:
            if message:
                if message and message.chat.type in ["supergroup", "group"]:
                    if allow_all_users_in_groups or message.chat.id in group_ids:
                        logging.info(f"Allowing message from user {user_id} in group {message.chat.id} ({message.chat.title})")
                        return await func(message)
                    logging.info(f"Denying message from user {user_id} in group {message.chat.id} ({message.chat.title}): group not in GROUP_IDS {group_ids}")
                    return
                await message.answer("Access Denied")
            elif query:
                if message and message.chat.type in ["supergroup", "group"]:
                    return
                await query.answer("Access Denied")

    return wrapper


def perms_admins(func):
    @wraps(func)
    async def wrapper(message: types.Message = None, query: types.CallbackQuery = None):
        user_id = message.from_user.id if message else query.from_user.id
        if user_id in admin_ids:
            if message:
                return await func(message)
            elif query:
                return await func(query=query)
        else:
            if message:
                if message and message.chat.type in ["supergroup", "group"]:
                    return
                await message.answer("Access Denied")
                logging.info(
                    f"[MSG] {message.from_user.first_name} {message.from_user.last_name}({message.from_user.id}) is not allowed to use this bot."
                )
            elif query:
                if message and message.chat.type in ["supergroup", "group"]:
                    return
                await query.answer("Access Denied")
                logging.info(
                    f"[QUERY] {message.from_user.first_name} {message.from_user.last_name}({message.from_user.id}) is not allowed to use this bot."
                )

    return wrapper
class contextLock:
    lock = Lock()

    async def __aenter__(self):
        await self.lock.acquire()

    async def __aexit__(self, exc_type, exc_value, exc_traceback):
        self.lock.release()
