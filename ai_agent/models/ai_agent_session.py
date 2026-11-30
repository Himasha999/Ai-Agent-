# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class AiAgentSession(models.Model):
    _name = 'ai.agent.session'
    _description = 'AI Agent Conversation Session'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'last_activity_date desc, id desc'

    name = fields.Char(string='Session Title', compute='_compute_name', store=True)
    config_id = fields.Many2one('ai.agent.config', string='Agent Config', required=True, ondelete='cascade')
    employee_id = fields.Many2one('hr.employee', string='Employee', tracking=True)
    partner_id = fields.Many2one('res.partner', string='Contact / Partner')

    channel = fields.Selection([
        ('whatsapp', 'WhatsApp'),
        ('instagram', 'Instagram Direct'),
        ('facebook', 'Facebook Messenger'),
        ('web', 'Web Chat / Odoo'),
    ], string='Channel', default='whatsapp', required=True, tracking=True)

    sender_identifier = fields.Char(
        string='Sender Phone / PSID',
        required=True,
        index=True,
        help="WhatsApp phone number or Meta PSID/IGSID"
    )

    state = fields.Selection([
        ('active', 'Active'),
        ('paused', 'Paused / Human Handover'),
        ('closed', 'Closed'),
    ], string='Status', default='active', tracking=True)

    ai_message_ids = fields.One2many('ai.agent.message', 'session_id', string='AI Messages')
    message_count = fields.Integer(string='Message Count', compute='_compute_message_count', store=True)
    last_activity_date = fields.Datetime(string='Last Activity', default=fields.Datetime.now)
    quick_prompt = fields.Text(string='Ask AI Agent', help='Type your question here and click Send to AI Agent')

    @api.depends('employee_id', 'channel', 'sender_identifier')
    def _compute_name(self):
        for rec in self:
            sender_name = rec.employee_id.name if rec.employee_id else (rec.partner_id.name if rec.partner_id else rec.sender_identifier)
            channel_label = dict(rec._fields['channel'].selection).get(rec.channel, rec.channel or 'Chat')
            rec.name = f"{channel_label}: {sender_name or 'Unknown'}"

    @api.depends('ai_message_ids')
    def _compute_message_count(self):
        for rec in self:
            rec.message_count = len(rec.ai_message_ids)

    def action_send_prompt(self):
        """Process incoming user prompt directly from the backend form"""
        self.ensure_one()
        if not self.quick_prompt or not self.quick_prompt.strip():
            return
        prompt = self.quick_prompt.strip()
        self.quick_prompt = False
        self.process_incoming_prompt(prompt)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('AI Agent Replied'),
                'message': _('Response received from AI Agent.'),
                'type': 'success',
                'sticky': False,
            }
        }

    def action_pause_agent(self):
        self.write({'state': 'paused'})

    def action_resume_agent(self):
        self.write({'state': 'active'})

    def action_close_session(self):
        self.write({'state': 'closed'})

    @api.model
    def get_or_create_session(self, config, channel, sender_identifier, employee=None, partner=None):
        """Find an existing active session or create a new one"""
        domain = [
            ('config_id', '=', config.id),
            ('channel', '=', channel),
            ('sender_identifier', '=', sender_identifier),
            ('state', 'in', ['active', 'paused']),
        ]
        session = self.search(domain, order='id desc', limit=1)
        if not session:
            session = self.create({
                'config_id': config.id,
                'channel': channel,
                'sender_identifier': sender_identifier,
                'employee_id': employee.id if employee else False,
                'partner_id': partner.id if partner else (employee.user_id.partner_id.id if employee and employee.user_id else False),
                'state': 'active',
            })
        elif employee and not session.employee_id:
            session.write({
                'employee_id': employee.id,
                'partner_id': employee.user_id.partner_id.id if employee.user_id else session.partner_id.id
            })
        return session

    def process_incoming_prompt(self, user_prompt, external_message_id=None):
        """
        Record the user's prompt, generate AI reply, record the reply, and return the reply text.
        """
        self.ensure_one()

        # 1. Record incoming user message
        user_msg = self.env['ai.agent.message'].create({
            'session_id': self.id,
            'sender_type': 'user',
            'content': user_prompt,
            'external_message_id': external_message_id,
            'status': 'received',
        })

        if self.state == 'paused':
            _logger.info("Session %s is paused for human agent.", self.id)
            return None

        # 2. Build conversational history window
        limit = self.config_id.memory_messages_count or 10
        recent_msgs = self.env['ai.agent.message'].search(
            [('session_id', '=', self.id)],
            order='id desc',
            limit=limit
        )
        # Reverse to chronological order
        recent_msgs = recent_msgs.sorted('id')

        formatted_messages = []
        for msg in recent_msgs:
            role = 'user' if msg.sender_type == 'user' else 'assistant'
            formatted_messages.append({'role': role, 'content': msg.content})

        # 3. Call AI Service
        try:
            ai_service = self.env['ai.agent.service']
            ai_res = ai_service.generate_response(
                config=self.config_id,
                messages=formatted_messages,
                employee=self.employee_id
            )
            response_text = ai_res.get('content', '')
            total_tokens = ai_res.get('total_tokens', 0)

            # 4. Record AI assistant message
            self.env['ai.agent.message'].create({
                'session_id': self.id,
                'sender_type': 'assistant',
                'content': response_text,
                'tokens_used': total_tokens,
                'status': 'sent',
            })

            self.write({'last_activity_date': fields.Datetime.now()})
            return response_text

        except Exception as e:
            error_msg = f"Sorry, I encountered an error processing your request: {str(e)}"
            self.env['ai.agent.message'].create({
                'session_id': self.id,
                'sender_type': 'assistant',
                'content': error_msg,
                'status': 'error',
                'error_detail': str(e),
            })
            _logger.exception("AI Generation error in session %s", self.id)
            return error_msg


class AiAgentMessage(models.Model):
    _name = 'ai.agent.message'
    _description = 'AI Agent Message Log'
    _order = 'id asc'

    session_id = fields.Many2one('ai.agent.session', string='Session', required=True, ondelete='cascade', index=True)
    sender_type = fields.Selection([
        ('user', 'Employee / User'),
        ('assistant', 'AI Agent'),
        ('human_agent', 'Human Agent / Support'),
    ], string='Sender', required=True)

    content = fields.Text(string='Message Content', required=True)
    tokens_used = fields.Integer(string='Tokens Used', default=0)
    external_message_id = fields.Char(string='Meta Message ID')
    status = fields.Selection([
        ('received', 'Received'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('error', 'Error'),
    ], string='Delivery Status', default='sent')
    error_detail = fields.Text(string='Error Details')
    created_at = fields.Datetime(string='Timestamp', default=fields.Datetime.now)
