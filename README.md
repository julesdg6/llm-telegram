# llm-telegram

A Telegram bot for local or remote OpenAI-compatible chat APIs, including [llama.cpp's server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md). It supports private and group chats, model selection, text and image prompts, saved system prompts, and a user allowlist.

## Run with llama.cpp

Start `llama-server` with a chat model. For example:

```sh
llama-server -m /path/to/model.gguf --host 0.0.0.0 --port 8080
```

Check that the endpoint responds at `http://localhost:8080/v1/models`. Use a vision-capable model for photos. If the bot runs in Docker, the server must listen on an address reachable from the container; bind to `0.0.0.0` only on a trusted network.

## Run with Docker Compose

You need Docker Compose and a Telegram token from [BotFather](https://core.telegram.org/bots#6-botfather).

```sh
git clone https://github.com/julesdg6/llm-telegram.git
cd llm-telegram
cp .env.example .env
```

Set `TOKEN`, `ADMIN_IDS`, and `USER_IDS` in `.env`. Set `API_BASE_URL` to the full API base URL, including `/v1`. The example points to a server on the Docker host; Compose maps `host.docker.internal` to that host on Linux. Set `MODEL` to an ID returned by `/v1/models`, or leave it blank to use the first available model. Set `API_KEY` if the server requires a bearer token.

```sh
docker compose build bot
docker compose up -d bot
```

The Compose project is named `llm-telegram`. Its image is `llm-telegram:local`, and its SQLite database lives in the `llm-telegram_bot-data` volume. It does not launch or publish a model server. If you run another Telegram bot at the same time, give each bot a different token.

## Run without Docker

Use Python 3.12 or newer. From the repository root:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `API_BASE_URL=http://localhost:8080/v1` and the Telegram variables in `.env`, then run `python bot/run.py`. The SQLite database defaults to `users.db`; set `DB_PATH` to choose another path.

## Prebuilt image and Unraid

Pushes to `main` publish `ghcr.io/julesdg6/llm-telegram:latest` for AMD64 and ARM64. Version tags publish versioned image tags. The [Unraid template](unraid/llm-telegram.xml) points to this image and stores the database in `/mnt/user/appdata/llm-telegram`. Set `API_BASE_URL` to an address reachable from your Unraid container, such as the model server's LAN IP and port followed by `/v1`.

## Configuration

| Variable | Purpose |
| --- | --- |
| `TOKEN` | Telegram bot token, required |
| `ADMIN_IDS` | Comma-separated Telegram user IDs with admin access |
| `USER_IDS` | Comma-separated Telegram user IDs allowed to chat |
| `API_BASE_URL` | OpenAI-compatible API base URL, including `/v1` |
| `API_KEY` | Optional bearer token |
| `MODEL` | Default model ID; blank selects the first available model |
| `VISION_MODEL` | Optional model ID for photos; blank uses the selected model |
| `TIMEOUT` | Response timeout in seconds |
| `GROUP_IDS` | Comma-separated group IDs whose members can use the bot |
| `ALLOW_ALL_USERS_IN_GROUPS` | Set to `1` to allow members of any group |
| `LOG_LEVEL` | Python log level |
| `DB_PATH` | SQLite database path |

Start a private conversation with `/start`. Use `/reset` to clear chat context and `/history` to show it. In a group, mention the bot or reply to one of its messages. Admins can select a model exposed by `/v1/models`, manage prompts, and manage users from Settings. Model installation and deletion are handled by your model server, outside the bot.

## License

MIT. See [LICENSE](LICENSE).
