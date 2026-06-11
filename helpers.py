import os
import re
import json
import requests
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import mysql.connector
from mysql.connector import Error as MySQLError
from datetime import datetime
from pathlib import Path
from io import BytesIO

GROQ_API_KEY  = os.getenv("GROQ_API_KEY")
GROQ_MODEL    = "llama-3.3-70b-versatile"
GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"

DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "user":     os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "test_db"),
}

WA_TOKEN    = os.getenv("WHATSAPP_TOKEN")
WA_PHONE_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WA_BASE     = f"https://graph.facebook.com/v19.0/{WA_PHONE_ID}"

FORBIDDEN  = ["DELETE", "UPDATE", "INSERT", "ALTER", "DROP", "CREATE", "TRUNCATE"]
CHART_DIR  = os.path.join("static", "reports")
PALETTE    = ["#7C3AED", "#06B6D4", "#10B981", "#F59E0B", "#F43F5E", "#3B82F6", "#EC4899", "#84CC16"]


# ── Utilities ──────────────────────────────────────────────────────

def try_float(v):
    try:    return float(v)
    except: return None


def sanitize_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone.strip())
    if not digits:        raise ValueError("Invalid phone number")
    if len(digits) == 10: return f"1{digits}"
    if len(digits) >= 7:  return digits
    raise ValueError("Phone number too short")


# ── Database ───────────────────────────────────────────────────────

def get_table_schema() -> str:
    try:
        conn   = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = %s",
            (DB_CONFIG["database"],)
        )
        tables      = cursor.fetchall()
        schema_info = ""
        for (t,) in tables:
            cursor.execute(f"DESCRIBE `{t}`")
            cols      = cursor.fetchall()
            formatted = [
                f"`{c[0]}`" if any(x in c[0] for x in (' ', '-', '(')) else c[0]
                for c in cols
            ]
            schema_info += f"Table: {t}\n  Columns: {', '.join(formatted)}\n\n"
        cursor.close()
        conn.close()
        return schema_info or "No tables found"
    except MySQLError as e:
        raise Exception(f"Database Error: {e}")


def validate_sql(query: str) -> bool:
    q = query.strip().upper()
    return q.startswith("SELECT") and not any(k in q for k in FORBIDDEN)


def execute_query(sql_query: str) -> dict:
    if not validate_sql(sql_query):
        raise ValueError("Invalid SQL: Only SELECT queries allowed")
    try:
        conn   = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql_query)
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return {"success": True, "data": results}
    except MySQLError as e:
        return {"success": False, "error": f"Database Error: {e}"}


# ── LLM Helpers ────────────────────────────────────────────────────

def _groq_post(prompt: str, max_tokens: int = 200, temperature: float = 0.3) -> str:
    """Shared Groq API call. Raises on HTTP error."""
    resp = requests.post(
        GROQ_ENDPOINT,
        json={
            "model":       GROQ_MODEL,
            "messages":    [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens":  max_tokens,
        },
        headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
        timeout=25,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def get_sql_from_llm(user_question: str, table_schema: str) -> str:
    prompt = f"""You are a SQL query generator. Convert English questions into safe MySQL SELECT queries ONLY.
CRITICAL RULES:
1. Output ONLY the SQL query — no explanation, no markdown
2. ONLY SELECT queries — NO DELETE, UPDATE, INSERT, ALTER, DROP, CREATE, TRUNCATE
3. Column names with spaces MUST use backticks
4. Valid MySQL syntax only

DATABASE SCHEMA:
{table_schema}

User Question: {user_question}
Generate ONLY the SQL query:"""
    sql = _groq_post(prompt, max_tokens=200, temperature=0.3)
    sql = re.sub(r"^```sql\n|^```\n|\n```$", "", sql, flags=re.MULTILINE).strip()
    return re.sub(r'\s+', ' ', sql).strip()


def get_ai_analysis(results: list) -> dict:
    keys      = list(results[0].keys()) if results else []
    row_count = len(results)

    stats_text = ""
    for k in keys:
        vals = [try_float(r[k]) for r in results if try_float(r[k]) is not None]
        if vals:
            stats_text += (
                f"\n  {k}: min={min(vals):,.0f}  max={max(vals):,.0f}"
                f"  avg={sum(vals)/len(vals):,.1f}  total={sum(vals):,.0f}"
            )

    all_rows_text = "\n".join(
        str({k: r[k] for k in keys}) for r in results[:20]
    )

    prompt = f"""You are a data analyst. Analyze ONLY the actual data values below.
Do NOT comment on the SQL query or how data was fetched.

=== RESULT DATA ===
Total Rows: {row_count}
Columns: {', '.join(keys)}
Numeric Statistics:{stats_text if stats_text else ' (none)'}
Data (up to 20 rows):
{all_rows_text}

Respond in EXACTLY this format (no extra text, no markdown):

BENEFITS:
- [positive insight 1]
- [positive insight 2]
- [positive insight 3]
- [positive insight 4]

DISADVANTAGES:
- [weakness 1]
- [weakness 2]
- [weakness 3]
- [weakness 4]

SUGGESTIONS:
- [recommendation 1]
- [recommendation 2]
- [recommendation 3]

EFFICIENCY_TIPS:
- [tip 1]
- [tip 2]"""

    fallback = {
        "benefits":        [f"Dataset has {row_count} rows.", "All columns retrieved successfully.",
                            "Numeric statistics computed.", "Data is accessible for analysis."],
        "disadvantages":   ["AI analysis unavailable — check GROQ_API_KEY.", "Quota may be exhausted.",
                            "Retry after checking console.groq.com.", "Fallback values shown."],
        "suggestions":     ["Add GROQ_API_KEY to .env.", "Check quota at console.groq.com.", "Restart server and retry."],
        "efficiency_tips": ["Index frequently filtered columns.", "Use LIMIT to reduce result size."],
    }

    try:
        content = _groq_post(prompt, max_tokens=900, temperature=0.4)
        sec_map = {
            "BENEFITS": "benefits", "DISADVANTAGES": "disadvantages",
            "SUGGESTIONS": "suggestions", "EFFICIENCY_TIPS": "efficiency_tips",
        }
        limits = {"benefits": 4, "disadvantages": 4, "suggestions": 3, "efficiency_tips": 2}
        out, cur = {k: [] for k in sec_map.values()}, None

        for line in content.splitlines():
            line    = line.strip()
            matched = next((sec for key, sec in sec_map.items() if line.upper().startswith(key)), None)
            if matched:
                cur = matched
            elif cur and line.startswith("- "):
                out[cur].append(line[2:].strip())

        for k, lim in limits.items():
            while len(out[k]) < lim:
                out[k].append("Review dataset for further insights.")
            out[k] = out[k][:lim]

        return out

    except Exception as e:
        print(f"[Analysis Error] {type(e).__name__}: {e}")
        return fallback


# ── Groq Chart Selection ───────────────────────────────────────────

def _ask_groq_chart_selection(data: list, keys: list) -> list:
    """
    Ask Groq which 2-3 chart types best fit this dataset.
    Returns list of dicts: [{type, x_col, y_col, title, reason}]
    """
    payload = {"columns": keys, "rows": data[:20]}

    prompt = f"""You are a data visualization expert.
Given this dataset, choose the 2-3 BEST chart types to visualize the data.

DATA:
{json.dumps(payload, indent=2, default=str)}

Available chart types: bar, line, pie, scatter, histogram, area

Respond ONLY with a valid JSON array, no markdown, no explanation:
[
  {{
    "type": "bar",
    "x_col": "column_name_for_x",
    "y_col": "column_name_for_y",
    "title": "Chart Title",
    "reason": "Why this chart fits"
  }}
]

Rules:
- x_col and y_col MUST be exact column names from: {keys}
- For pie/histogram, y_col can be same as x_col
- Choose charts that reveal different insights
- Max 3 charts"""

    try:
        raw   = _groq_post(prompt, max_tokens=600, temperature=0.3)
        raw   = raw.replace("```json", "").replace("```", "").strip()
        specs = json.loads(raw)
        # Only keep specs whose columns actually exist
        valid = [s for s in specs if s.get("x_col") in keys and s.get("y_col") in keys]
        return valid if valid else _fallback_chart_specs(keys)
    except Exception as e:
        print(f"[Chart Selection Error] {e}")
        return _fallback_chart_specs(keys)


def _fallback_chart_specs(keys: list) -> list:
    """Fallback when Groq fails: bar + line + pie on first two columns."""
    x = keys[0]
    y = next((k for k in keys[1:] if k != x), keys[0])
    return [
        {"type": "bar",  "x_col": x, "y_col": y, "title": f"{y} by {x}",     "reason": "Default bar chart"},
        {"type": "line", "x_col": x, "y_col": y, "title": f"{y} Trend",       "reason": "Default line chart"},
        {"type": "pie",  "x_col": x, "y_col": y, "title": f"{y} Distribution","reason": "Default pie chart"},
    ]


# ── Chart Rendering ────────────────────────────────────────────────

def _style_ax(ax, fig):
    """Apply dark theme to a matplotlib axes."""
    fig.patch.set_facecolor("#0F0F1A")
    ax.set_facecolor("#13131F")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2a2a3e")
    ax.spines["bottom"].set_color("#2a2a3e")
    ax.tick_params(colors="#8888aa", labelsize=8)
    ax.xaxis.label.set_color("#8888aa")
    ax.yaxis.label.set_color("#8888aa")
    ax.title.set_color("#e2e8f0")
    ax.grid(axis="y", color="#1e1e2e", linewidth=0.8, linestyle="--", alpha=0.7)


def _render_chart(spec: dict, data: list) -> str | None:
    """Render a single chart from a Groq-selected spec. Returns saved path or None."""
    try:
        ctype = spec["type"].lower()
        x_col = spec["x_col"]
        y_col = spec["y_col"]
        title = spec.get("title", ctype.title() + " Chart")

        x_vals = [str(r.get(x_col, ""))[:14] for r in data]
        y_raw  = [try_float(r.get(y_col)) for r in data]
        y_vals = [v or 0 for v in y_raw]
        mx     = max(y_vals) if y_vals else 1

        os.makedirs(CHART_DIR, exist_ok=True)
        safe  = title[:20].replace(' ', '_')
        path  = os.path.join(CHART_DIR, f"chart_{ctype}_{safe}.png")

        # ── PIE ──
        if ctype == "pie":
            totals = {}
            for r in data:
                k = str(r.get(x_col, ""))[:14]
                totals[k] = totals.get(k, 0) + (try_float(r.get(y_col)) or 0)
            labels = list(totals.keys())
            sizes  = list(totals.values())
            if sum(sizes) == 0:
                sizes = [1] * len(labels)
            wc = [PALETTE[i % len(PALETTE)] for i in range(len(labels))]
            fig, ax = plt.subplots(figsize=(7, 5))
            fig.patch.set_facecolor("#0F0F1A")
            ax.set_facecolor("#0F0F1A")
            wedges, texts, auto = ax.pie(
                sizes, labels=labels, autopct="%1.1f%%",
                colors=wc, startangle=140, pctdistance=0.82,
                wedgeprops={"edgecolor": "#0a0a0f", "linewidth": 1.5}
            )
            for t in texts: t.set_color("#8888aa"); t.set_fontsize(8)
            for a in auto:  a.set_color("#e2e8f0"); a.set_fontsize(7)
            ax.set_title(title, color="#e2e8f0", fontsize=11, fontweight="bold", pad=14)
            fig.tight_layout()
            fig.savefig(path, dpi=150, bbox_inches="tight")
            plt.close(fig)
            return path

        fig, ax = plt.subplots(figsize=(9, 4))
        _style_ax(ax, fig)

        # ── BAR ──
        if ctype == "bar":
            bc   = [PALETTE[i % len(PALETTE)] for i in range(len(x_vals))]
            bars = ax.bar(x_vals, y_vals, color=bc, edgecolor="#0a0a0f", linewidth=0.5, width=0.65)
            for b, v in zip(bars, y_vals):
                ax.text(b.get_x() + b.get_width() / 2, b.get_height() + mx * 0.01,
                        f"{v:,.1f}", ha="center", fontsize=7, color="#c4c4e0", fontweight="bold")
            ax.tick_params(axis="x", rotation=30)

        # ── LINE / AREA ──
        elif ctype in ("line", "area"):
            xs = range(len(x_vals))
            ax.plot(xs, y_vals, color=PALETTE[0], linewidth=2.5, marker="o",
                    markersize=6, markerfacecolor=PALETTE[1], zorder=3)
            if ctype == "area":
                ax.fill_between(xs, y_vals, alpha=0.18, color=PALETTE[0])
            ax.set_xticks(list(xs))
            ax.set_xticklabels(x_vals, rotation=30, fontsize=7)
            for i, v in enumerate(y_vals):
                ax.text(i, v + mx * 0.025, f"{v:,.1f}", ha="center", fontsize=7, color="#c4c4e0")

        # ── SCATTER ──
        elif ctype == "scatter":
            xn = [try_float(r.get(x_col)) for r in data]
            yn = [try_float(r.get(y_col)) for r in data]
            xv = [x for x, y in zip(xn, yn) if x is not None and y is not None]
            yv = [y for x, y in zip(xn, yn) if x is not None and y is not None]
            ax.scatter(xv, yv, color=PALETTE[0], alpha=0.75, edgecolors=PALETTE[1],
                       linewidths=0.8, s=80, zorder=3)
            if len(xv) > 1:
                m, b = np.polyfit(xv, yv, 1)
                xs_line = np.linspace(min(xv), max(xv), 100)
                ax.plot(xs_line, m * xs_line + b, color=PALETTE[2],
                        linewidth=1.5, linestyle="--", alpha=0.7)

        # ── HISTOGRAM ──
        elif ctype == "histogram":
            vals = [try_float(r.get(y_col)) for r in data if try_float(r.get(y_col)) is not None]
            ax.hist(vals, bins=min(15, len(vals)), color=PALETTE[0],
                    edgecolor="#0a0a0f", linewidth=0.5, alpha=0.85)
            ax.set_xlabel(y_col, color="#8888aa")
            ax.set_ylabel("Frequency", color="#8888aa")

        ax.set_title(title, color="#e2e8f0", fontsize=11, fontweight="bold", pad=12)
        fig.tight_layout()
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return path

    except Exception as e:
        print(f"[Chart Render Error] {e}")
        plt.close("all")
        return None


# ── Public API ─────────────────────────────────────────────────────

def generate_chart(data: list, keys: list) -> list:
    """
    Ask Groq which charts best fit the data, then render them.
    Returns list of saved chart file paths.
    """
    if not data or len(keys) < 2:
        return []

    print("🤖 Asking Groq to select best charts...")
    specs = _ask_groq_chart_selection(data, keys)
    print(f"  Groq chose {len(specs)} charts: {[s['type'] for s in specs]}")

    paths = []
    for spec in specs:
        path = _render_chart(spec, data)
        status = "✅" if path else "❌"
        print(f"  {status} {spec['type']} → {path}")
        if path:
            paths.append(path)

    return paths


# ── WhatsApp ───────────────────────────────────────────────────────

def save_pdf_file(pdf_buffer: BytesIO, public_url: str) -> tuple[str, str]:
    """Save PDF to disk and return (filename, public_url)."""
    static_dir = Path("static/reports")
    static_dir.mkdir(parents=True, exist_ok=True)
    filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    (static_dir / filename).write_bytes(pdf_buffer.getvalue())
    return filename, f"{public_url}/static/reports/{filename}"


def send_whatsapp(phone: str, pdf_url: str, question: str) -> bool:
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "text",
        "text": {"body": f"📊 *DB Report Ready*\n*Question:* {question[:80]}\n📄 Download: {pdf_url}"},
    }
    headers = {"Authorization": f"Bearer {WA_TOKEN}", "Content-Type": "application/json"}
    try:
        r = requests.post(f"{WA_BASE}/messages", json=payload, headers=headers, timeout=10)
        r.raise_for_status()
        return True
    except requests.exceptions.HTTPError as e:
        print(f"[WhatsApp Error] {e.response.status_code} - {e.response.text}")
        return False