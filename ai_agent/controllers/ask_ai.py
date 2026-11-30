# -*- coding: utf-8 -*-
import json
import logging
from odoo import http, fields, _
from odoo.http import request

_logger = logging.getLogger(__name__)


class AskAiWebController(http.Controller):

    # --------------------------------------------------------------------------
    # 1. Full-Screen Interactive Ask AI Chat Studio Page
    # --------------------------------------------------------------------------
    @http.route(['/ask-ai', '/ai-agent/chat'], type='http', auth='public')
    def ask_ai_chat_interface(self, **kwargs):
        config = request.env['ai.agent.config'].sudo().get_default_config()
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1) if user and not user._is_public() else False
        
        values = {
            'config': config,
            'employee': employee,
            'user_name': user.name if user and not user._is_public() else 'Guest User',
            'user_avatar': f'/web/image/res.users/{user.id}/avatar_128' if user and not user._is_public() else '/web/static/img/user_placeholder.jpg',
            'page_title': 'Ask AI - Odoo Intelligent Copilot',
        }
        return request.render('ai_agent.ask_ai_chat_studio_template', values)

    # --------------------------------------------------------------------------
    # 2. JSONRPC API: Get User Sessions
    # --------------------------------------------------------------------------
    @http.route(['/ai-agent/api/sessions'], type='jsonrpc', auth='public', methods=['POST'], csrf=False)
    def api_get_sessions(self, **kwargs):
        user = request.env.user
        partner = user.partner_id if user else False
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1) if user and not user._is_public() else False

        domain = [('channel', '=', 'web')]
        if partner and not user._is_public():
            domain = ['|', ('partner_id', '=', partner.id), ('channel', '=', 'web')]
        if employee:
            domain = ['|', ('employee_id', '=', employee.id)] + domain

        sessions = request.env['ai.agent.session'].sudo().search(domain, order='last_activity_date desc, id desc', limit=30)
        session_list = []
        for s in sessions:
            session_list.append({
                'id': s.id,
                'name': s.name or 'New Conversation',
                'message_count': s.message_count,
                'last_activity': fields.Datetime.to_string(s.last_activity_date),
                'channel': s.channel,
            })
        return {'status': 'success', 'sessions': session_list}

    # --------------------------------------------------------------------------
    # 3. JSONRPC API: Create New Session
    # --------------------------------------------------------------------------
    @http.route(['/ai-agent/api/session/new'], type='jsonrpc', auth='public', methods=['POST'], csrf=False)
    def api_create_session(self, title='New Chat', **kwargs):
        config = request.env['ai.agent.config'].sudo().get_default_config()
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1) if user and not user._is_public() else False
        partner = user.partner_id if user and not user._is_public() else False

        session = request.env['ai.agent.session'].sudo().create({
            'config_id': config.id,
            'name': title,
            'channel': 'web',
            'sender_identifier': (partner.email if partner else False) or (user.login if user and not user._is_public() else 'Web User'),
            'employee_id': employee.id if employee else False,
            'partner_id': partner.id if partner else False,
            'state': 'active',
        })

        return {
            'status': 'success',
            'session': {
                'id': session.id,
                'name': session.name,
                'message_count': 0,
                'last_activity': fields.Datetime.to_string(session.last_activity_date),
            }
        }

    # --------------------------------------------------------------------------
    # 4. JSONRPC API: Get Session Messages
    # --------------------------------------------------------------------------
    @http.route(['/ai-agent/api/session/<int:session_id>/messages'], type='jsonrpc', auth='public', methods=['POST'], csrf=False)
    def api_get_session_messages(self, session_id, **kwargs):
        session = request.env['ai.agent.session'].sudo().browse(session_id)
        if not session.exists():
            return {'status': 'error', 'message': 'Session not found'}

        messages = []
        for m in session.ai_message_ids:
            messages.append({
                'id': m.id,
                'sender_type': m.sender_type,
                'content': m.content,
                'status': m.status,
                'created_at': fields.Datetime.to_string(m.created_at),
                'tokens_used': m.tokens_used,
            })

        return {
            'status': 'success',
            'session_id': session.id,
            'session_name': session.name,
            'messages': messages,
        }

    # --------------------------------------------------------------------------
    # 5. JSONRPC API: Send Prompt & Receive AI Response
    # --------------------------------------------------------------------------
    @http.route(['/ai-agent/api/ask'], type='jsonrpc', auth='public', methods=['POST'], csrf=False)
    def api_ask_ai(self, prompt, session_id=None, persona='general', model_override=None, **kwargs):
        if not prompt or not prompt.strip():
            return {'status': 'error', 'message': 'Prompt cannot be empty'}

        config = request.env['ai.agent.config'].sudo().get_default_config()
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1) if user and not user._is_public() else False
        partner = user.partner_id if user and not user._is_public() else False

        # Get or create session
        session = None
        if session_id:
            session = request.env['ai.agent.session'].sudo().browse(int(session_id))
        
        if not session or not session.exists():
            session_title = prompt.strip()[:35] + ('...' if len(prompt.strip()) > 35 else '')
            session = request.env['ai.agent.session'].sudo().create({
                'config_id': config.id,
                'name': session_title,
                'channel': 'web',
                'sender_identifier': partner.email or request.env.user.login or 'Web User',
                'employee_id': employee.id if employee else False,
                'partner_id': partner.id,
                'state': 'active',
            })
        elif session.name == 'New Chat' or not session.name:
            session_title = prompt.strip()[:35] + ('...' if len(prompt.strip()) > 35 else '')
            session.write({'name': session_title})

        # Record User Message
        user_msg = request.env['ai.agent.message'].sudo().create({
            'session_id': session.id,
            'sender_type': 'user',
            'content': prompt.strip(),
            'status': 'received',
        })

        # Fetch recent history
        limit = config.memory_messages_count or 10
        recent_msgs = request.env['ai.agent.message'].sudo().search(
            [('session_id', '=', session.id)],
            order='id desc',
            limit=limit
        ).sorted('id')

        formatted_messages = []
        for msg in recent_msgs:
            role = 'user' if msg.sender_type == 'user' else 'assistant'
            formatted_messages.append({'role': role, 'content': msg.content})

        # Call AI Service
        try:
            ai_service = request.env['ai.agent.service'].sudo()
            ai_res = ai_service.generate_response(
                config=config,
                messages=formatted_messages,
                employee=employee,
                persona=persona
            )
            response_text = ai_res.get('content', '')
            tokens = ai_res.get('total_tokens', 0)
            model_used = ai_res.get('model', 'AI-Agent')

            # Record AI message
            ai_msg = request.env['ai.agent.message'].sudo().create({
                'session_id': session.id,
                'sender_type': 'assistant',
                'content': response_text,
                'tokens_used': tokens,
                'status': 'sent',
            })

            session.write({'last_activity_date': fields.Datetime.now()})

            return {
                'status': 'success',
                'session_id': session.id,
                'session_name': session.name,
                'message': {
                    'id': ai_msg.id,
                    'sender_type': 'assistant',
                    'content': response_text,
                    'created_at': fields.Datetime.to_string(ai_msg.created_at),
                    'tokens_used': tokens,
                    'model': model_used,
                }
            }

        except Exception as e:
            _logger.exception("Error in Ask AI controller: %s", e)
            error_text = f"⚠️ Sorry, an error occurred while processing your request: {str(e)}"
            return {
                'status': 'error',
                'session_id': session.id,
                'message': {
                    'sender_type': 'assistant',
                    'content': error_text,
                }
            }

    # --------------------------------------------------------------------------
    # 6. JSONRPC API: Delete Session
    # --------------------------------------------------------------------------
    @http.route(['/ai-agent/api/session/<int:session_id>/delete'], type='jsonrpc', auth='public', methods=['POST'], csrf=False)
    def api_delete_session(self, session_id, **kwargs):
        session = request.env['ai.agent.session'].sudo().browse(session_id)
        if session.exists():
            session.unlink()
            return {'status': 'success'}
        return {'status': 'error', 'message': 'Session not found'}
