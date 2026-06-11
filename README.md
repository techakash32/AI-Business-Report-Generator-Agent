<div align="center">

<!-- Animated Banner SVG -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=7C3AED&height=200&section=header&text=AI%20Business%20Report%20Agent&fontSize=36&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Natural%20Language%20→%20SQL%20→%20Charts%20→%20PDF%20→%20WhatsApp&descAlignY=58&descSize=16" width="100%"/>

<!-- Animated Typing -->
<a href="https://github.com/techakash32/AI-Business-Report-Generator-Agent">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=7C3AED&center=true&vCenter=true&width=700&lines=Ask+a+question+in+plain+English...;Get+SQL+generated+by+AI...;Receive+a+PDF+report...;Delivered+straight+to+WhatsApp+%F0%9F%9A%80" alt="Typing SVG" />
</a>

<br/>

<!-- Badges -->
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=for-the-badge&logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLaMA_3.3_70B-F54D27?style=for-the-badge&logo=groq&logoColor=white)
![WhatsApp](https://img.shields.io/badge/WhatsApp-API-25D366?style=for-the-badge&logo=whatsapp&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

<br/>

[![Stars](https://img.shields.io/github/stars/techakash32/AI-Business-Report-Generator-Agent?style=social)](https://github.com/techakash32/AI-Business-Report-Generator-Agent/stargazers)
[![Forks](https://img.shields.io/github/forks/techakash32/AI-Business-Report-Generator-Agent?style=social)](https://github.com/techakash32/AI-Business-Report-Generator-Agent/network/members)
[![Issues](https://img.shields.io/github/issues/techakash32/AI-Business-Report-Generator-Agent?style=social)](https://github.com/techakash32/AI-Business-Report-Generator-Agent/issues)

</div>

---

## 🧠 What is this?

**AI Business Report Generator Agent** is an end-to-end intelligent analytics system. You type a business question in plain English — the system converts it to SQL using a large language model, queries your MySQL database, generates AI insights, renders beautiful charts, compiles everything into a PDF report, and delivers it directly to a WhatsApp number.

> No SQL knowledge required. No dashboards to maintain. Just ask.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🗣️ **Natural Language → SQL** | Converts plain English questions to safe MySQL `SELECT` queries via LLaMA 3.3 70B |
| 🔒 **SQL Injection Guard** | Blocks all `DELETE`, `UPDATE`, `INSERT`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE` |
| 📊 **AI Chart Selection** | Groq LLM picks the best 2–3 chart types (bar, line, pie, scatter, histogram, area) for your data |
| 🤖 **AI Analysis** | Auto-generates benefits, disadvantages, suggestions & efficiency tips from query results |
| 📄 **PDF Report** | Compiles data table + charts + AI insights into a polished PDF using ReportLab |
| 📱 **WhatsApp Delivery** | Sends the PDF download link directly via the Meta WhatsApp Business API |
| 🌐 **Flask Web UI** | Clean HTML/Jinja2 frontend to submit queries and view reports in browser |

---

## 🔄 How it works

```
User Question (plain English)
        │
        ▼
┌───────────────────┐
│  Groq LLM (NL→SQL)│  ← LLaMA 3.3 70B
└───────────────────┘
        │  SQL SELECT query
        ▼
┌───────────────────┐
│   MySQL Database  │  ← Your business data
└───────────────────┘
        │  Rows + columns
        ▼
┌──────────────────────────────────────┐
│  Groq LLM  ─►  Chart type selection  │
│             ─►  AI analysis           │
└──────────────────────────────────────┘
        │
        ▼
┌───────────────────┐
│  Matplotlib Charts│  ← Bar, Line, Pie, Scatter, Histogram
└───────────────────┘
        │
        ▼
┌───────────────────┐
│  ReportLab PDF    │  ← Table + Charts + Insights
└───────────────────┘
        │
        ▼
┌───────────────────┐
│  WhatsApp API     │  ← PDF link sent to your phone
└───────────────────┘
```

---

## 🗂️ Project Structure

```
AI-Business-Report-Generator-Agent/
│
├── app.py               # Flask routes & main application logic
├── helpers.py           # DB connection, LLM calls, chart generation, WhatsApp sender
├── pdf_report.py        # ReportLab PDF builder
├── requirements.txt     # Python dependencies
├── pyproject.toml       # Project metadata
├── .python-version      # Python version pin (3.11+)
│
├── templates/           # Jinja2 HTML templates
│   └── index.html       # Main web UI
│
├── static/
│   └── reports/         # Generated chart PNGs & PDF reports saved here
│
└── .vscode/             # Editor settings
```

---

## ⚙️ Setup & Installation

### 1. Clone the repository

```bash
git clone https://github.com/techakash32/AI-Business-Report-Generator-Agent.git
cd AI-Business-Report-Generator-Agent
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
# Groq AI
GROQ_API_KEY=your_groq_api_key_here

# MySQL Database
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=your_database_name

# WhatsApp Business API (Meta)
WHATSAPP_TOKEN=your_whatsapp_token
WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id
```

> **Get your API keys:**
> - Groq: [console.groq.com](https://console.groq.com)
> - WhatsApp: [developers.facebook.com](https://developers.facebook.com/docs/whatsapp)

### 5. Run the app

```bash
python app.py
```

Then open [http://localhost:5000](http://localhost:5000) in your browser.

---

## 🚀 Usage

1. **Open** the web UI at `http://localhost:5000`
2. **Type** a business question — e.g. `"Show top 10 customers by revenue this year"`
3. **Enter** a WhatsApp number to receive the report
4. **Click** Generate — the system will:
   - Convert your question to SQL
   - Query your database
   - Generate AI analysis & charts
   - Compile a PDF
   - Send the PDF link to WhatsApp

### Example questions you can ask

```
"What are the top 5 products by sales this month?"
"Show total revenue grouped by country"
"Which customers placed more than 10 orders?"
"What is the average order value per category?"
"List all orders above $500 in the last 30 days"
```

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `Flask` | Web framework |
| `mysql-connector-python` | MySQL database driver |
| `requests` | HTTP calls to Groq & WhatsApp APIs |
| `python-dotenv` | Load `.env` variables |
| `reportlab` | PDF generation |
| `matplotlib` | Chart rendering |
| `pandas` | Data manipulation |
| `sqlalchemy` | ORM / query utilities |
| `pymysql` | MySQL adapter |
| `pyngrok` | Expose local server publicly (optional) |
| `twilio` | SMS/WhatsApp fallback |

---

## 🔐 Security

- Only `SELECT` queries are permitted — all write operations are blocked at the validation layer.
- API keys are loaded from environment variables — never hardcoded.
- SQL is validated before execution to prevent injection attacks.

---

## 🛣️ Roadmap

- [ ] Support for PostgreSQL and SQLite
- [ ] Dashboard with saved query history
- [ ] Scheduled automated reports (cron)
- [ ] Email delivery alongside WhatsApp
- [ ] Multi-language support for questions
- [ ] Voice input via speech-to-text

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

1. Fork the project
2. Create your feature branch: `git checkout -b feature/AmazingFeature`
3. Commit your changes: `git commit -m 'Add AmazingFeature'`
4. Push to the branch: `git push origin feature/AmazingFeature`
5. Open a Pull Request

---

## 👤 Author

**Akash** — [@techakash32](https://github.com/techakash32)

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=7C3AED&height=100&section=footer" width="100%"/>

**If this project helped you, give it a ⭐ on [GitHub](https://github.com/techakash32/AI-Business-Report-Generator-Agent)!**

</div>
