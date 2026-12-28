import os
import uuid
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

from agent import build_agent, run_agent, demo_plan

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "smarttrip-dev-key-change-me")

AGENT = build_agent()

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/api/plan")
def plan():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    thread_id = (payload.get("thread_id") or str(uuid.uuid4())).strip()
    if not message:
        return jsonify({"error": "Please enter your travel requirements."}), 400

    try:
        if AGENT is None:
            result = demo_plan(message)
            return jsonify({
                "reply": result,
                "thread_id": thread_id,
                "mode": "demo",
                "notice": "Demo mode: add a Gemini API key to .env to enable the full tool-calling AI agent."
            })
        result = run_agent(AGENT, message, thread_id)
        return jsonify({
            "reply": result,
            "thread_id": thread_id,
            "mode": "agent"
        })
    except Exception as exc:
        app.logger.exception("SmartTrip request failed")
        return jsonify({
            "error": "The travel assistant could not complete that request.",
            "detail": str(exc) if app.debug else "Check the terminal for details."
        }), 500

@app.post("/api/new-chat")
def new_chat():
    return jsonify({"thread_id": str(uuid.uuid4())})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=True)
