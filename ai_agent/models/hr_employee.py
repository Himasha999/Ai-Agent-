# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    enable_ai_agent = fields.Boolean(
        string='Enable AI Agent Access',
        default=True,
        help="Allow this employee to interact with the enterprise AI Agent via WhatsApp/Meta."
    )
    whatsapp_number = fields.Char(
        string='WhatsApp Number (with Country Code)',
        help="E.g. +94771234567 or 94771234567. If empty, mobile_phone or work_phone will be checked."
    )
    meta_psid = fields.Char(
        string='Meta PSID / Instagram ID',
        help="Identifier linked when employee interacts through Facebook Messenger or Instagram."
    )
    ai_session_count = fields.Integer(
        string='AI Sessions',
        compute='_compute_ai_session_count'
    )

    def _compute_ai_session_count(self):
        session_obj = self.env['ai.agent.session']
        for emp in self:
            emp.ai_session_count = session_obj.search_count([('employee_id', '=', emp.id)])

    def action_view_ai_sessions(self):
        self.ensure_one()
        return {
            'name': f"AI Sessions - {self.name}",
            'type': 'ir.actions.act_window',
            'res_model': 'ai.agent.session',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id},
        }

    @api.model
    def find_employee_by_phone(self, phone_number):
        """
        Normalize and match phone number against whatsapp_number, mobile_phone, work_phone
        """
        if not phone_number:
            return False

        clean_phone = ''.join(filter(str.isdigit, phone_number))
        if not clean_phone:
            return False

        # Try exact matches first
        employees = self.search([
            '|', '|',
            ('whatsapp_number', '!=', False),
            ('mobile_phone', '!=', False),
            ('work_phone', '!=', False)
        ])

        for emp in employees:
            for field_val in [emp.whatsapp_number, emp.mobile_phone, emp.work_phone]:
                if field_val:
                    emp_clean = ''.join(filter(str.isdigit, field_val))
                    if emp_clean and (emp_clean == clean_phone or clean_phone.endswith(emp_clean) or emp_clean.endswith(clean_phone)):
                        return emp

        return False
