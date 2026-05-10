# Agentic Telegram Teaching Assistant

This is a lightweight CPU-first implementation for the AUA NLP homework. The bot accepts PDF or PPTX lecture slides, extracts slide/page text, builds a lesson-planning package with a local GGUF model through `llama.cpp`, finds supporting web links, previews the result, and sends email only after approval.

## Model Choice

Use a small quantized instruct model on CPU. A good default is:

- `Qwen2.5-1.5B-Instruct-GGUF`
- Quantization: `Q4_K_M`
- Context length: `4096`
- Backend: `llama-cpp-python`, CPU threads from `LLM_THREADS`

This stays under the requested ~2B parameter size and is much more realistic on a laptop CPU than larger 7B models. If your CPU is slow, `SmolLM2-1.7B-Instruct-GGUF` is also reasonable.

Example server-free command used by this project:

```powershell
python bot.py
```

The model is loaded locally from `LLM_MODEL_PATH`; no cloud LLM is used.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Then edit `.env`:

- `TELEGRAM_BOT_TOKEN`: token from BotFather
- `LLM_MODEL_PATH`: path to your `.gguf` file
- SMTP fields if you want `/send` to actually deliver email

Run:

```powershell
python bot.py
```

## Telegram Flow

- `/start` introduces the bot and shows an example.
- Upload a PDF or PPTX lecture slide deck.
- `/plan 90 beginner NLP students English teacher@example.com` creates a package.
- `/research neural machine translation` returns compact web resources.
- `/status` shows files, current state, and recent errors.
- `/send` sends the latest approved report by email after preview confirmation.

The bot never sends email immediately after generation. It first shows a preview with approval buttons.

## Notes

- PDF parsing uses `pypdf`; PPTX parsing uses `python-pptx`.
- Web search uses DuckDuckGo's lightweight HTML endpoint through the Python standard library. If search fails, the bot reports that gracefully instead of inventing URLs.
- Credentials are read from environment variables and should not be committed.
