# SmartTrip — AI Travel Planning Agent

A student project built with Python, Flask, HTML/CSS/JavaScript, LangGraph and Gemini.
It supports Pakistan and international destination names through OpenStreetMap and Open-Meteo.

## Features

- Conversational travel planning
- LangGraph agent loop with LLM tool calling
- OpenStreetMap/Nominatim destination geocoding
- OpenStreetMap Overpass attraction search
- Open-Meteo 3-day weather forecast
- Deterministic budget validation tool
- Per-conversation memory while the Flask process is running
- Demo mode if no Gemini API key is configured

## Requirements

- Windows 10/11, macOS or Linux
- Python 3.10–3.12 recommended
- VS Code
- Internet connection for API tools
- Gemini API key for full LLM agent mode

## Setup in VS Code (Windows)

1. Extract the `SmartTrip.zip` folder.
2. Open VS Code.
3. Select **File → Open Folder** and choose the `SmartTrip` folder.
4. Open **Terminal → New Terminal**.
5. Create a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   ```

6. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this for the current terminal only:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

7. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

8. Copy `.env.example` and rename the copy to `.env`.
9. Open `.env` and paste your Gemini API key after `GEMINI_API_KEY=`.
   Get a key from https://aistudio.google.com/apikey
10. Start the website:

   ```powershell
   python app.py
   ```

11. Open http://127.0.0.1:5000 in Chrome.

## macOS/Linux setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your Gemini API key
python app.py
```

Then visit http://127.0.0.1:5000.

## Run without a Gemini key

The website still opens in demo mode. It returns a sample itinerary to let you test the UI.
For the actual LLM-powered LangGraph agent, add a valid Gemini key to `.env` and restart the server.

## How the agent works

1. The browser sends a message and a conversation `thread_id` to Flask.
2. LangGraph loads conversation state for that thread.
3. Gemini receives the conversation and the available tool definitions.
4. Gemini can call:
   - `find_destination`
   - `search_attractions`
   - `get_weather`
   - `validate_budget`
5. Tool results return to the model.
6. The model reasons over the results and responds.
7. LangGraph's in-memory checkpointer retains messages for follow-up turns.

## Important notes

- Memory is in-process and resets when the server restarts. This is intentional for a simple student MVP.
- The app does not book flights, hotels or tickets.
- Attraction search depends on public OpenStreetMap Overpass availability and coverage.
- Weather tool provides a short-range forecast, not a forecast for dates far in the future.
- Prices are estimates unless a verified live price source is added.
- Follow OpenStreetMap's usage policies and avoid sending frequent repeated requests.
- Do not commit `.env` or expose your API key.
- For a public deployment, turn off Flask debug mode, add authentication/rate limits, and use persistent storage for conversation state.

## Troubleshooting

**`python` or `py` is not recognized**
Install Python from https://www.python.org/downloads/ and enable "Add Python to PATH", then restart VS Code.

**`No module named ...`**
Activate `.venv` and run `pip install -r requirements.txt` again.

**PowerShell says scripts are disabled**
Use the temporary execution-policy command in the Windows setup section.

**Port 5000 is busy**
Set `PORT=5001` in `.env`, restart, then open http://127.0.0.1:5001.

**Gemini authentication or quota error**
Check that the key is correct, the Gemini API is enabled for the key, and your account has available quota.

**Attractions or weather do not load**
Check your internet connection. Public map/weather endpoints may rate-limit or temporarily fail.
