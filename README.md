# Ask AI - Intelligent Odoo Copilot & AI Agent

[![Odoo 19](https://img.shields.io/badge/Odoo-19.0-purple.svg)](https://www.odoo.com)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: LGPL-3](https://img.shields.io/badge/License-LGPL--3-green.svg)](https://www.gnu.org/licenses/lgpl-3.0)
[![Multi-LLM](https://img.shields.io/badge/LLMs-OpenAI%20%7C%20Gemini%20%7C%20Claude-orange)](https://platform.openai.com)

**Ask AI** is an enterprise-grade AI Copilot and Multi-Channel AI Agent module built for **Odoo 19**. It empowers organizations with natural-language ERP data intelligence, dedicated AI studio workspaces, omnichannel customer messaging, and custom personas.

---

## 🌟 Key Highlights

### 1. 🖥️ Full-Screen Ask AI Studio (`/ask-ai`)
- Dedicated full-screen chat studio with conversation history sidebar.
- Markdown rendering, syntax-highlighted code blocks with one-click copying.
- Persona selection: switch between Sales Analyst, HR Assistant, Developer, and Executive Copilot.
- Suggested prompt pills for instant insights.

### 2. 📊 Live Odoo ERP Data Assistant
- Translates natural-language queries into real-time database lookups.
- Direct query capabilities across:
  - **Sales & Orders**: Top-selling products, monthly revenue, pending quotes.
  - **Inventory & Stock**: Low-stock alerts, warehouse availability, barcode lookups.
  - **Invoicing & Finance**: Unpaid invoices, overdue receivables, cash flow estimates.
  - **HR & Employees**: Department rosters, attendance summaries, contact details.

### 3. 🧠 Multi-LLM Provider Engine
- Connect your preferred AI model:
  - **OpenAI**: GPT-4o, GPT-4o-mini, GPT-4-turbo
  - **Google Gemini**: Gemini 2.0 Flash, Gemini 1.5 Pro
  - **Anthropic Claude**: Claude 3.5 Sonnet, Claude 3 Haiku
- Intelligent built-in rule-based fallback when offline or without active API keys.
- Temperature, max tokens, and system prompt customization per persona.

### 4. 📱 Omnichannel Meta Webhook Integration
- Connect directly to Meta Cloud API for:
  - **WhatsApp Business API**
  - **Instagram Direct Messages**
  - **Facebook Messenger**
- Handles webhook verification tokens, receives incoming customer inquiries, and delivers contextual AI answers automatically.

### 5. 🛒 Customer-Facing Ecommerce AI Widget
- Floating live chat widget for Odoo Website / eCommerce stores.
- Instant product searches, price comparisons, and personalized recommendations.
- Order tracking and FAQ resolution without human agent wait times.

### 6. 💬 Odoo Discuss Integration
- Mention `@AskAI` in any internal channel to get instant research, summaries, or data lookups.

---

## 📁 Repository Layout

```
Ai-Agent-/
├── README.md                           # Comprehensive documentation & setup guide
├── .gitignore                          # Standard Python / Odoo ignore patterns
└── ai_agent/                           # Odoo 19 Addon Package
    ├── __init__.py                     # Package entry point
    ├── __manifest__.py                 # Odoo addon manifest & dependencies
    ├── controllers/
    │   ├── __init__.py
    │   ├── ask_ai.py                   # /ask-ai studio web controller & JSON-RPC
    │   ├── foodcity_ai.py              # eCommerce chatbot endpoints & cart operations
    │   └── meta_webhook.py             # WhatsApp, Instagram & Messenger webhooks
    ├── data/
    │   └── ai_agent_default_data.xml   # Default personas & configuration seed records
    ├── models/
    │   ├── __init__.py
    │   ├── ai_agent_config.py          # API keys & model settings model
    │   ├── ai_agent_session.py         # Conversation sessions & message memory
    │   ├── ai_service.py               # Core multi-LLM engine & ERP query logic
    │   ├── discuss_channel.py          # Discuss channel listener & bot integration
    │   └── hr_employee.py              # HR Employee AI persona extensions
    ├── security/
    │   ├── ai_agent_security.xml       # User & Manager access groups
    │   └── ir.model.access.csv         # Access control list (ACL)
    ├── static/
    │   ├── description/
    │   │   ├── icon.png                # Addon dashboard icon
    │   │   └── index.html              # Apps store module description page
    │   └── src/
    │       ├── css/
    │       │   ├── ask_ai.css          # Studio dark/light styling
    │       │   └── foodcity_ai.css     # Floating widget styling
    │       └── js/
    │           ├── ask_ai.js           # Studio chat UI & markdown logic
    │           └── foodcity_ai.js      # eCommerce chatbot widget logic
    └── views/
        ├── ai_agent_config_views.xml   # Backend configuration form & list views
        ├── ai_agent_menus.xml          # Main menu definitions
        ├── ai_agent_session_views.xml  # Session history & message thread views
        ├── ask_ai_templates.xml        # Studio HTML web template
        ├── foodcity_ai_templates.xml   # Floating chatbot web template
        └── hr_employee_views.xml       # Employee profile AI settings view
```

---

## 🛠️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone -b development https://github.com/Himasha999/Ai-Agent-.git
   ```

2. **Add to your Odoo `addons_path` in `odoo.conf`:**
   ```ini
   addons_path = /path/to/odoo/addons,/path/to/Ai-Agent-
   ```

3. **Install the module:**
   - Restart your Odoo server:
     ```bash
     ./odoo-bin -c odoo.conf -d your_db -u ai_agent
     ```
   - Or navigate to **Apps**, search for `Ask AI`, and click **Activate**.

---

## ⚙️ Configuration

1. Go to **Ask AI → Configuration → Settings**.
2. Select your AI Provider:
   - **OpenAI**: Enter your `sk-...` API key and select model (e.g. `gpt-4o`).
   - **Google Gemini**: Enter your Gemini API key and select model (e.g. `gemini-2.0-flash`).
   - **Anthropic**: Enter your Claude API key.
3. Configure default personas or adjust temperature (0.0 to 1.0).
4. For Meta Messaging Webhooks:
   - Copy the Webhook Callback URL: `https://your-domain.com/ai/webhook/meta`
   - Set the Verify Token in the configuration form.
   - Enter your Meta Page Access Token or WhatsApp Cloud API Bearer Token.

---

## 📄 License
Released under the [GNU LGPL v3.0](https://www.gnu.org/licenses/lgpl-3.0) license.

---

## 👤 Author
Developed by **Dilki Himasha** ([@Himasha999](https://github.com/Himasha999)).
