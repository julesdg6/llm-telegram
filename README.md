# llm-telegram

A Telegram bot for chatting with models served by Ollama. This project is an independent continuation of [julesdg6/ollama-telegram](https://github.com/julesdg6/ollama-telegram), which was itself forked from [rikkichy/ollama-telegram](https://github.com/rikkichy/ollama-telegram). It keeps the original MIT license and commit history.

The bot supports private and group chats, model selection, text and image prompts, saved system prompts, and a user allowlist.

## Run with Docker Compose

You need Docker Compose, a Telegram token from [BotFather](https://core.telegram.org/bots#6-botfather), and an Ollama server with the model you select already pulled.

```sh
git clone https://github.com/julesdg6/llm-telegram.git
cd llm-telegram
cp .env.example .env
```

Set `TOKEN`, `ADMIN_IDS`, `USER_IDS`, `INITMODEL`, and `OLLAMA_BASE_URL` in `.env`. The example uses `host.docker.internal` to reach Ollama on the Docker host. Then build and run this project's own image:

```sh
docker compose build bot
docker compose up -d bot
```

The Compose project is named `llm-telegram`. Its bot image is `llm-telegram:local` and its SQLite data lives in the `llm-telegram_bot-data` volume, separate from the old project. Compose does not publish an Ollama port or assign fixed container names.

If you run the old bot at the same time, give each bot a different Telegram token. Telegram polling with the same token from two processes will conflict.

To run a separate Ollama container in the same Compose project, change `OLLAMA_BASE_URL=ollama` in `.env` and start the optional profile:

```sh
docker compose --profile bundled-ollama up --build -d
docker compose exec ollama ollama pull llama3.2
```

Pull the model named by `INITMODEL` before chatting. The bundled Ollama model data is stored in `llm-telegram_ollama-data`. You can also point `OLLAMA_BASE_URL` at another reachable host and leave the optional profile off. Set `OLLAMA_PORT` separately; omit a scheme, port, and trailing slash from `OLLAMA_BASE_URL`.

## Run without Docker

Use Python 3.12 or newer. From the repository root:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `OLLAMA_BASE_URL=localhost` in `.env`, then run:

```sh
python bot/run.py
```

The local SQLite database defaults to `users.db`; set `DB_PATH` to choose another path. Docker and Unraid use `/data/users.db`.

## Prebuilt image and Unraid

Commits on `main` publish `ghcr.io/julesdg6/llm-telegram:latest` through this repository's GitHub Actions workflow. Version tags also publish versioned tags. The workflow runs independently of the old repository.

For Unraid, use [unraid/llm-telegram.xml](unraid/llm-telegram.xml). It points to this project's image and stores its database under `/mnt/user/appdata/llm-telegram`. Choose the correct `OLLAMA_BASE_URL` for your network. If Ollama runs on the Unraid host, use its IP address.

## Configuration

| Variable | Purpose |
| --- | --- |
| `TOKEN` | Telegram bot token, required |
| `ADMIN_IDS` | Comma-separated Telegram user IDs with admin access |
| `USER_IDS` | Comma-separated Telegram user IDs allowed to chat |
| `INITMODEL` | Default Ollama model |
| `OLLAMA_BASE_URL` | Ollama host name or IP address, without scheme or port |
| `OLLAMA_PORT` | Ollama port, default `11434` |
| `VISION_MODEL` | Model used for photos; empty disables automatic switching |
| `TIMEOUT` | Response timeout in seconds |
| `GROUP_IDS` | Comma-separated group IDs whose members can use the bot |
| `ALLOW_ALL_USERS_IN_GROUPS` | Set to `1` to allow members of any group |
| `LOG_LEVEL` | Python log level |
| `DB_PATH` | SQLite database path |

Start a private conversation with `/start`. Use `/reset` to clear chat context, `/history` to show it, and `/pullmodel <name>` to pull a model. In a group, mention the bot or reply to one of its messages. Admins can switch or delete models, manage prompts, and manage users from the Settings button.

## Attribution

Original project: [rikkichy/ollama-telegram](https://github.com/rikkichy/ollama-telegram). This continuation is based on [julesdg6/ollama-telegram](https://github.com/julesdg6/ollama-telegram). See [LICENSE](LICENSE).
