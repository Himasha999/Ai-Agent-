# Ask AI - Intelligent Odoo Copilot & AI Agent

[![Odoo 19](https://img.shields.io/badge/Odoo-19.0-purple.svg)](https://www.odoo.com)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: LGPL-3](https://img.shields.io/badge/License-LGPL--3-green.svg)](https://www.gnu.org/licenses/lgpl-3.0)
[![Multi-LLM](https://img.shields.io/badge/LLMs-OpenAI%20%7C%20Gemini%20%7C%20Claude-orange)](https://platform.openai.com)

**Ask AI** is an advanced enterprise AI Copilot and Multi-Channel AI Agent custom module for **Odoo 19**. It provides a dedicated full-screen ChatGPT-style studio, multi-persona AI capabilities, direct read-and-query integration into live Odoo ERP records, and omnichannel customer communication (WhatsApp, Instagram Direct, Facebook Messenger, and web chat widgets).

---

## 🚀 Key Features

- 💬 **Full-Screen Interactive Studio (`/ask-ai`)**: Modern ChatGPT-like web studio with sidebar history, markdown parsing, code copy, and prompt templates.
- 🏢 **Live Odoo ERP Assistant**: Query Sales Orders, Invoices, Stock Levels, Products, and Employees using natural language.
- 🧠 **Multi-Persona System**:
  - *Odoo ERP & Sales Analyst*
  - *HR & People Assistant*
  - *Developer & Code Guru*
  - *General Copilot & Assistant*
- 🌐 **Omnichannel Meta Webhook**: Real-time webhook integration for WhatsApp Cloud API, Instagram Direct, and Facebook Messenger.
- 🛒 **Customer-Facing Ecommerce Widget**: Floating AI Assistant for web stores with order tracking, product search, and instant recommendations.
- 🤝 **Discuss & Livechat Integration**: Responds automatically to mentions in Odoo Discuss channels.
- 📊 **Session Memory & Token Analytics**: Tracks user sessions, message tokens, response latency, and user feedback.

---

## 📂 Repository Structure

```
Ai-Agent-/
├── README.md
├── .gitignore
└── ai_agent/
    ├── __init__.py
    ├── __manifest__.py
    ├── controllers/
    ├── data/
    ├── models/
    ├── security/
    ├── static/
    └── views/
```
