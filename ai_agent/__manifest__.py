# -*- coding: utf-8 -*-
{
    'name': 'Ask AI - Intelligent Odoo Copilot & AI Agent',
    'version': '19.0.1.0.0',
    'category': 'Productivity/AI',
    'summary': 'Ask AI Interactive Chat Studio, ERP Data Assistant & Multi-Channel AI Agent',
    'description': """
Ask AI - Intelligent Odoo Copilot
=================================
Interactive AI Chat application and enterprise assistant for Odoo 19:
- Dedicated full-screen ChatGPT-style Ask AI Chat Studio (/ask-ai)
- Multi-Persona Support: Odoo ERP & Sales Analyst, HR Assistant, Developer & Code Guru, General Copilot
- Live Odoo ERP Data Integration: Live queries for Sales, Orders, Employees, Inventory, and Metrics
- Multi-LLM Cloud Providers: OpenAI (GPT-4o), Google Gemini 1.5/2.0, Anthropic Claude, and Smart Built-in Engine
- WhatsApp, Instagram Direct & Facebook Messenger Meta Webhook Integration
- Conversation memory and session management
    """,
    'author': 'Custom Development',
    'website': 'https://www.odoo.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'hr',
        'mail',
        'website',
    ],
    'data': [
        'security/ai_agent_security.xml',
        'security/ir.model.access.csv',
        'data/ai_agent_default_data.xml',
        'views/ask_ai_templates.xml',
        'views/foodcity_ai_templates.xml',
        'views/ai_agent_session_views.xml',
        'views/ai_agent_config_views.xml',
        'views/hr_employee_views.xml',
        'views/ai_agent_menus.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'ai_agent/static/src/css/foodcity_ai.css',
            'ai_agent/static/src/js/foodcity_ai.js',
        ],
    },
    'demo': [],
    'installable': True,
    'application': False,
    'auto_install': False,
}
