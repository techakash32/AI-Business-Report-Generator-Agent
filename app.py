import os
import base64
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
from pyngrok import ngrok

load_dotenv()

from helpers import (
    sanitize_phone, get_table_schema,
    get_sql_from_llm, execute_query,
    save_pdf_file, send_whatsapp,
)
from pdf_report import generate_pdf

app = Flask(__name__)
PUBLIC_URL: str | None = None


def start_ngrok():
    """Start ngrok tunnel once (only in the reloader child process)."""
    global PUBLIC_URL
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        ngrok.kill()
        tunnel     = ngrok.connect(5000)
        PUBLIC_URL = tunnel.public_url
        print(f"  NGROK PUBLIC URL: {PUBLIC_URL}")


# ── Routes ─────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/query", methods=["POST"])
def api_query():
    try:
        data     = request.json or {}
        question = data.get("question", "").strip()
        phone    = data.get("phone", "").strip()

        if not question or len(question) < 5:
            return jsonify({"error": "Question too short (min 5 chars)"}), 400
        if not phone:
            return jsonify({"error": "Phone number required"}), 400

        phone     = sanitize_phone(phone)
        schema    = get_table_schema()
        sql_query = get_sql_from_llm(question, schema)
        result    = execute_query(sql_query)

        if not result["success"]:
            return jsonify({"error": result["error"]}), 400

        pdf_buffer = generate_pdf(question, sql_query, result["data"])

        # Save PDF & send via WhatsApp only if PUBLIC_URL is available
        if PUBLIC_URL:
            _, pdf_url = save_pdf_file(pdf_buffer, PUBLIC_URL)
            send_whatsapp(phone, pdf_url, question)

        pdf_b64 = base64.b64encode(pdf_buffer.getvalue()).decode()
        return jsonify({
            "success":   True,
            "message":   f"Report sent to {phone}",
            "pdf_b64":   pdf_b64,
            "sql_query": sql_query,
            "results":   result["data"][:10],
        })

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Server Error: {e}"}), 500


# ── Entry point ────────────────────────────────────────────────────

if __name__ == "__main__":
    start_ngrok()
    app.run(debug=True, host="127.0.0.1", port=5000)