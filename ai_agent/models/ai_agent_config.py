# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import secrets


class AiAgentConfig(models.Model):
    _name = 'ai.agent.config'
    _description = 'AI Agent Configuration'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Agent Name', required=True, default='AI Agent', tracking=True)
    active = fields.Boolean(string='Active', default=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, required=True)

    # --- UI & Kanban Settings ---
    image_1920 = fields.Image(string="Agent Icon", max_width=1920, max_height=1920)
    description = fields.Text(string="Short Description", help="Description shown in Kanban view")
    tag_1 = fields.Char(string="Tag 1", help="e.g. Natural Language Search")
    tag_2 = fields.Char(string="Tag 2", help="e.g. Information retrieval")

    # --- AI Engine Settings ---
    ai_provider = fields.Selection([
        ('openai', 'OpenAI (ChatGPT / GPT-4o)'),
        ('deepseek', 'DeepSeek (DeepSeek-V3 / R1)'),
        ('gemini', 'Google Gemini (2.0 Flash / 1.5 Pro)'),
        ('anthropic', 'Anthropic Claude (3.5 Sonnet)'),
        ('custom', 'Custom / Self-Hosted LLM'),
    ], string='AI Provider', default='openai', required=True, tracking=True)

    agent_key = fields.Char(string='Agent Key / API Key', help='Universal API Key or Agent Key')

    openai_api_key = fields.Char(string='OpenAI API Key')
    openai_model = fields.Selection([
        ('gpt-4o', 'GPT-4o (Fast & High Intelligence)'),
        ('gpt-4o-mini', 'GPT-4o Mini (Ultra Fast & Cost Efficient)'),
        ('gpt-4-turbo', 'GPT-4 Turbo'),
        ('gpt-3.5-turbo', 'GPT-3.5 Turbo'),
    ], string='OpenAI Model', default='gpt-4o-mini')

    deepseek_api_key = fields.Char(string='DeepSeek API Key')
    deepseek_model = fields.Selection([
        ('deepseek-chat', 'DeepSeek-V3 (Chat & Coding)'),
        ('deepseek-reasoner', 'DeepSeek-R1 (Deep Reasoning & Thinking)'),
    ], string='DeepSeek Model', default='deepseek-chat')

    gemini_api_key = fields.Char(string='Gemini API Key')
    gemini_model = fields.Selection([
        ('gemini-2.0-flash', 'Gemini 2.0 Flash (Recommended)'),
        ('gemini-1.5-flash', 'Gemini 1.5 Flash'),
        ('gemini-1.5-pro', 'Gemini 1.5 Pro'),
    ], string='Gemini Model', default='gemini-2.0-flash')

    anthropic_api_key = fields.Char(string='Anthropic API Key')
    anthropic_model = fields.Selection([
        ('claude-3-5-sonnet-20241022', 'Claude 3.5 Sonnet'),
        ('claude-3-5-haiku-20241022', 'Claude 3.5 Haiku'),
    ], string='Anthropic Model', default='claude-3-5-sonnet-20241022')

    custom_endpoint_url = fields.Char(string='Custom API Endpoint')
    custom_api_key = fields.Char(string='Custom API Key')
    custom_model_name = fields.Char(string='Custom Model Name', default='llama3')

    temperature = fields.Float(string='Temperature (Creativity)', default=0.7, help="Between 0.0 (focused) and 1.0 (creative)")
    max_tokens = fields.Integer(string='Max Output Tokens', default=1024, help="Maximum length of AI response")
    memory_messages_count = fields.Integer(string='Conversation History Memory', default=10, help="Number of past messages included in context")

    # --- System Prompt & Persona ---
    system_prompt = fields.Text(
        string='System Instructions / Persona',
        default="""You are a helpful, professional, and knowledgeable AI workplace assistant for our company employees.
Your goals:
1. Provide accurate, concise, and helpful answers to employees' questions.
2. Maintain a friendly, professional, and respectful tone.
3. Assist with drafting communications, summarizing notes, explaining company procedures, and solving daily operational issues.
4. Keep answers clear and formatted for mobile chat (e.g. WhatsApp markdown like *bold*, _italics_, and bullet points).
5. If you do not know the answer or if the query requires official approval, advise the employee to reach out to HR or their manager.""",
        required=True
    )

    # --- Meta Platform Settings (WhatsApp, Instagram, Facebook) ---
    meta_verify_token = fields.Char(
        string='Meta Webhook Verify Token',
        default=lambda self: secrets.token_urlsafe(16),
        required=True,
        help="Paste this token into Meta App Dashboard -> Webhooks Verification Token."
    )
    meta_app_secret = fields.Char(string='Meta App Secret', help="Used to verify webhook SHA-256 signatures")

    # WhatsApp Cloud API Settings
    enable_whatsapp = fields.Boolean(string='Enable WhatsApp Channel', default=True)
    whatsapp_phone_number_id = fields.Char(string='WhatsApp Phone Number ID', help="From Meta App Dashboard -> WhatsApp -> API Setup")
    whatsapp_business_account_id = fields.Char(string='WhatsApp Business Account ID')
    whatsapp_access_token = fields.Char(string='WhatsApp System User Access Token', help="Permanent System User Token from Meta Business Manager")

    # Facebook & Instagram Settings
    enable_facebook = fields.Boolean(string='Enable Facebook Messenger Channel', default=False)
    facebook_page_id = fields.Char(string='Facebook Page ID')
    facebook_page_access_token = fields.Char(string='Facebook Page Access Token')

    enable_instagram = fields.Boolean(string='Enable Instagram Direct Channel', default=False)
    instagram_account_id = fields.Char(string='Instagram Business Account ID')
    instagram_access_token = fields.Char(string='Instagram Access Token')

    # Status & Stats
    total_conversations_count = fields.Integer(string='Total Sessions', compute='_compute_stats')
    total_messages_count = fields.Integer(string='Total Messages', compute='_compute_stats')

    @api.depends('name')
    def _compute_stats(self):
        session_obj = self.env['ai.agent.session']
        message_obj = self.env['ai.agent.message']
        for record in self:
            record.total_conversations_count = session_obj.search_count([('config_id', '=', record.id)])
            record.total_messages_count = message_obj.search_count([('session_id.config_id', '=', record.id)])

    def action_generate_new_verify_token(self):
        """Regenerate a secure Meta Webhook Verify Token"""
        for record in self:
            record.meta_verify_token = secrets.token_urlsafe(16)

    def action_test_ai_connection(self):
        """Test the configured AI model with a ping prompt"""
        self.ensure_one()
        ai_service = self.env['ai.agent.service']
        try:
            response = ai_service.generate_response(
                config=self,
                messages=[{'role': 'user', 'content': 'Hello! Please reply with "AI Agent connection successful!"'}]
            )
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('AI Connection Success'),
                    'message': _('Response: %s') % response.get('content', 'OK'),
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('AI Connection Failed'),
                    'message': str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def action_open_chat(self):
        """Open or create a chat session with this AI Agent"""
        self.ensure_one()
        user = self.env.user
        partner = user.partner_id
        employee = self.env['hr.employee'].search([('user_id', '=', user.id)], limit=1)

        domain = [
            ('config_id', '=', self.id),
            ('channel', '=', 'web'),
            ('state', '=', 'active'),
        ]
        if partner:
            domain += [('partner_id', '=', partner.id)]

        session = self.env['ai.agent.session'].search(domain, limit=1)

        if not session:
            session = self.env['ai.agent.session'].create({
                'config_id': self.id,
                'channel': 'web',
                'sender_identifier': (partner.email if partner else False) or user.login or 'Web User',
                'partner_id': partner.id if partner else False,
                'employee_id': employee.id if employee else False,
                'state': 'active',
            })

        return {
            'name': _('Chat with AI Agent: %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'ai.agent.session',
            'res_id': session.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.model
    def get_default_config(self):
        config = self.search([('active', '=', True)], limit=1)
        if not config:
            config = self.create({
                'name': 'Odoo AI Agent',
                'ai_provider': 'openai',
                'openai_model': 'gpt-4o-mini',
            })
        return config
