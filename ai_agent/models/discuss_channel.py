# -*- coding: utf-8 -*-
from odoo import models, api, _
from odoo.tools import html2plaintext, plaintext2html
import logging

_logger = logging.getLogger(__name__)


class DiscussChannel(models.Model):
    _inherit = 'discuss.channel'

    def _message_post_after_hook(self, message, msg_vals):
        res = super()._message_post_after_hook(message, msg_vals)
        self._process_ai_agent_discuss_reply(message, msg_vals)
        return res

    def _process_ai_agent_discuss_reply(self, message, msg_vals):
        """
        Intercept messages posted in Discuss Channels.
        If the AI Agent partner is a member of the chat or mentioned, generate an AI reply.
        """
        try:
            ai_partner = self.env.ref('ai_agent.partner_ai_agent', raise_if_not_found=False)
            if not ai_partner:
                return

            # Avoid infinite loops: ignore messages sent by AI Agent itself or non-comment messages
            if msg_vals.get('author_id') == ai_partner.id or msg_vals.get('message_type') != 'comment':
                return

            # Check if active AI agent config exists
            config = self.env['ai.agent.config'].sudo().search([('active', '=', True)], limit=1)
            if not config:
                return

            body_html = msg_vals.get('body', '') or ''
            clean_text = html2plaintext(body_html).strip()

            is_direct_chat = self.channel_type == 'chat' and ai_partner in self.channel_member_ids.partner_id
            is_mentioned = ai_partner in message.partner_ids or f"@{ai_partner.name}" in clean_text
            is_ai_command = clean_text.lower().startswith('/ai ')

            if not (is_direct_chat or is_mentioned or is_ai_command):
                return

            user_prompt = clean_text
            if is_ai_command:
                user_prompt = clean_text[4:].strip()
            elif is_mentioned:
                user_prompt = user_prompt.replace(f"@{ai_partner.name}", "").strip()

            if not user_prompt:
                return

            # Find employee from author partner
            author_partner = self.env['res.partner'].browse(msg_vals.get('author_id'))
            employee = self.env['hr.employee'].sudo().search([
                '|',
                ('user_id.partner_id', '=', author_partner.id),
                ('work_contact_id', '=', author_partner.id)
            ], limit=1)

            # Get or create session
            session = self.env['ai.agent.session'].sudo().get_or_create_session(
                config=config,
                channel='web',
                sender_identifier=f"discuss_{self.id}_{author_partner.id}",
                employee=employee,
                partner=author_partner
            )

            # Process prompt with AI
            ai_reply = session.sudo().process_incoming_prompt(user_prompt=user_prompt)

            if ai_reply:
                # Format markdown to clean HTML paragraphs/bullet points
                formatted_html = plaintext2html(ai_reply)
                self.sudo().message_post(
                    author_id=ai_partner.id,
                    body=formatted_html,
                    message_type='comment',
                    subtype_xmlid='mail.mt_comment',
                )

        except Exception as e:
            _logger.exception("Failed to process AI Agent Discuss reply: %s", str(e))

    def action_open_ai_chat(self):
        """Action for employees to quickly open a 1-on-1 direct chat with the AI Agent in Odoo Discuss"""
        ai_partner = self.env.ref('ai_agent.partner_ai_agent', raise_if_not_found=False)
        if not ai_partner:
            ai_partner = self.env['res.partner'].sudo().create({
                'name': 'AI Agent',
                'is_company': False,
                'email': 'ai.agent@company.local',
                'active': True,
            })

        # Create or find existing 1-on-1 chat channel between current user and AI agent
        channel = self.env['discuss.channel'].with_user(self.env.user).channel_get(partners_to=[ai_partner.id])
        return {
            'type': 'ir.actions.client',
            'tag': 'open_chat',
            'params': {
                'channel_id': channel['id'] if isinstance(channel, dict) else channel.id,
            }
        }
