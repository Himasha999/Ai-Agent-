# -*- coding: utf-8 -*-
import json
import logging
import urllib.request
import urllib.error
from odoo import http
from odoo.http import request, Response

_logger = logging.getLogger(__name__)


class MetaWebhookController(http.Controller):

    # -------------------------------------------------------------------------
    # 1. Meta Webhook Verification Handshake (GET)
    # -------------------------------------------------------------------------
    @http.route([
        '/ai_agent/webhook/meta',
        '/ai_agent/webhook/whatsapp',
        '/ai_agent/webhook/instagram',
        '/ai_agent/webhook/facebook'
    ], type='http', auth='public', methods=['GET'], csrf=False)
    def meta_webhook_verification(self, **kwargs):
        """
        Meta Webhook verification challenge.
        Meta sends: hub.mode, hub.verify_token, hub.challenge
        """
        mode = kwargs.get('hub.mode') or request.params.get('hub.mode')
        verify_token = kwargs.get('hub.verify_token') or request.params.get('hub.verify_token')
        challenge = kwargs.get('hub.challenge') or request.params.get('hub.challenge')

        _logger.info("Meta Webhook Verification GET Request. Mode: %s, Token: %s", mode, verify_token)

        if mode and verify_token:
            # Check if any active AI Agent config has this verify token
            config = request.env['ai.agent.config'].sudo().search([
                ('active', '=', True),
                ('meta_verify_token', '=', verify_token)
            ], limit=1)

            if config and mode == 'subscribe':
                _logger.info("Meta Webhook Verification SUCCESSFUL for config: %s", config.name)
                return Response(challenge, status=200, content_type='text/plain')
            else:
                _logger.warning("Meta Webhook Verification FAILED: Invalid token %s", verify_token)
                return Response("Forbidden - Invalid Verify Token", status=403)

        return Response("Bad Request", status=400)

    # -------------------------------------------------------------------------
    # 2. Incoming Messages Webhook (POST)
    # -------------------------------------------------------------------------
    @http.route([
        '/ai_agent/webhook/meta',
        '/ai_agent/webhook/whatsapp',
        '/ai_agent/webhook/instagram',
        '/ai_agent/webhook/facebook'
    ], type='jsonrpc', auth='public', methods=['POST'], csrf=False)
    def meta_webhook_incoming(self, **kwargs):
        """
        Receive incoming message payload from Meta (WhatsApp Cloud API / Messenger / Instagram).
        """
        try:
            payload = request.get_json_data() or {}
        except Exception:
            payload = {}

        _logger.info("Meta Incoming Webhook Payload: %s", json.dumps(payload)[:500])

        object_type = payload.get('object')

        # Get active AI configuration
        config = request.env['ai.agent.config'].sudo().search([('active', '=', True)], limit=1)
        if not config:
            _logger.warning("No active AI Agent configuration found in Odoo.")
            return {'status': 'ignored_no_config'}

        # Process WhatsApp Webhook
        if object_type == 'whatsapp_business_account':
            self._handle_whatsapp_event(config, payload)
        # Process Facebook Messenger or Instagram Webhook
        elif object_type in ['page', 'instagram']:
            self._handle_meta_social_event(config, payload, object_type)
        else:
            _logger.info("Ignored unhandled Meta object type: %s", object_type)

        return {'status': 'success'}

    # -------------------------------------------------------------------------
    # WhatsApp Cloud API Processing
    # -------------------------------------------------------------------------
    def _handle_whatsapp_event(self, config, payload):
        entries = payload.get('entry', [])
        for entry in entries:
            changes = entry.get('changes', [])
            for change in changes:
                value = change.get('value', {})
                messages = value.get('messages', [])
                metadata = value.get('metadata', {})
                phone_number_id = metadata.get('phone_number_id') or config.whatsapp_phone_number_id

                for msg in messages:
                    msg_type = msg.get('type')
                    from_number = msg.get('from')  # Sender's WhatsApp phone number (e.g. 94771234567)
                    msg_id = msg.get('id')

                    # Extract text content
                    text_body = ""
                    if msg_type == 'text':
                        text_body = msg.get('text', {}).get('body', '').strip()
                    elif msg_type == 'interactive':
                        interactive = msg.get('interactive', {})
                        if interactive.get('type') == 'button_reply':
                            text_body = interactive.get('button_reply', {}).get('title', '')
                        elif interactive.get('type') == 'list_reply':
                            text_body = interactive.get('list_reply', {}).get('title', '')
                    elif msg_type == 'button':
                        text_body = msg.get('button', {}).get('text', '')
                    else:
                        # Non-text media message
                        text_body = f"[Sent a {msg_type} message]"

                    if not text_body or not from_number:
                        continue

                    # 1. Match employee by phone number
                    employee = request.env['hr.employee'].sudo().find_employee_by_phone(from_number)

                    # Check if employee has AI access enabled (if found)
                    if employee and not employee.enable_ai_agent:
                        self._send_whatsapp_message(
                            config,
                            phone_number_id,
                            from_number,
                            "Hello! AI Agent access is currently disabled for your employee account. Please contact HR."
                        )
                        continue

                    # 2. Get or create session
                    session = request.env['ai.agent.session'].sudo().get_or_create_session(
                        config=config,
                        channel='whatsapp',
                        sender_identifier=from_number,
                        employee=employee
                    )

                    # 3. Process Prompt with AI
                    ai_reply = session.sudo().process_incoming_prompt(
                        user_prompt=text_body,
                        external_message_id=msg_id
                    )

                    # 4. Send AI Reply back to employee via WhatsApp
                    if ai_reply and config.enable_whatsapp:
                        self._send_whatsapp_message(
                            config=config,
                            phone_number_id=phone_number_id,
                            to_number=from_number,
                            text=ai_reply
                        )

    # -------------------------------------------------------------------------
    # WhatsApp Outbound Message Sender
    # -------------------------------------------------------------------------
    def _send_whatsapp_message(self, config, phone_number_id, to_number, text):
        access_token = config.whatsapp_access_token
        p_id = phone_number_id or config.whatsapp_phone_number_id

        if not access_token or not p_id:
            _logger.error("WhatsApp Access Token or Phone Number ID not configured.")
            return False

        url = f"https://graph.facebook.com/v20.0/{p_id}/messages"
        headers = {
            "Authorization": f"Bearer {access_token.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": str(to_number),
            "type": "text",
            "text": {
                "preview_url": False,
                "body": text
            }
        }

        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                result = json.loads(resp.read().decode('utf-8'))
                _logger.info("WhatsApp message sent successfully to %s: %s", to_number, result)
                return True
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8')
            _logger.error("WhatsApp Send Error: HTTP %s - %s", e.code, err_body)
            return False
        except Exception as e:
            _logger.error("WhatsApp Send Exception: %s", str(e))
            return False

    # -------------------------------------------------------------------------
    # Facebook Messenger & Instagram Processing
    # -------------------------------------------------------------------------
    def _handle_meta_social_event(self, config, payload, object_type):
        channel = 'instagram' if object_type == 'instagram' else 'facebook'
        entries = payload.get('entry', [])

        for entry in entries:
            messaging_events = entry.get('messaging', [])
            for event in messaging_events:
                sender_id = event.get('sender', {}).get('id')
                recipient_id = event.get('recipient', {}).get('id')
                message = event.get('message', {})

                # Ignore echo messages or deliveries
                if message.get('is_echo') or not message.get('text') or not sender_id:
                    continue

                text_body = message.get('text', '').strip()
                msg_id = message.get('mid')

                # Find employee by PSID
                employee = request.env['hr.employee'].sudo().search([('meta_psid', '=', sender_id)], limit=1)

                session = request.env['ai.agent.session'].sudo().get_or_create_session(
                    config=config,
                    channel=channel,
                    sender_identifier=sender_id,
                    employee=employee
                )

                ai_reply = session.sudo().process_incoming_prompt(
                    user_prompt=text_body,
                    external_message_id=msg_id
                )

                if ai_reply:
                    self._send_meta_social_message(config, channel, sender_id, ai_reply)

    def _send_meta_social_message(self, config, channel, recipient_id, text):
        token = config.instagram_access_token if channel == 'instagram' else config.facebook_page_access_token
        if not token:
            _logger.warning("No token configured for %s", channel)
            return False

        url = "https://graph.facebook.com/v20.0/me/messages"
        headers = {
            "Authorization": f"Bearer {token.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"text": text}
        }

        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return True
        except Exception as e:
            _logger.error("Error sending %s message: %s", channel, str(e))
            return False
