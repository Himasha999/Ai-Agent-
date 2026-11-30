# -*- coding: utf-8 -*-
import json
import logging
import urllib.request
import urllib.error
from odoo import models, api, fields, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class AiAgentService(models.AbstractModel):
    _name = 'ai.agent.service'
    _description = 'AI Agent Backend Service Dispatcher'

    @api.model
    def generate_response(self, config, messages, employee=None, persona='general'):
        """
        Generate AI response based on the selected AI provider.
        messages: list of dicts: [{'role': 'system'|'user'|'assistant', 'content': '...'}]
        """
        # Fetch dynamic Odoo live context summary
        latest_user_prompt = ""
        for m in reversed(messages):
            if m.get('role') == 'user':
                latest_user_prompt = m.get('content', '')
                break

        erp_context_info = self._get_odoo_erp_context(latest_user_prompt)

        provider = config.ai_provider if config else 'smart'

        # Prepend system prompt if not present
        if not any(m.get('role') == 'system' for m in messages):
            system_content = (config.system_prompt if config else "") or "You are an intelligent Odoo AI Agent & Business Copilot."
            if persona == 'erp':
                system_content += "\nPersona: You are a Senior Odoo ERP Consultant & Business Analyst. Provide structured insights, workflow guidance, and data analysis."
            elif persona == 'hr':
                system_content += "\nPersona: You are an HR Specialist. Assist with employee policies, leaves, attendance, and team dynamics."
            elif persona == 'code':
                system_content += "\nPersona: You are an Odoo Senior Developer. Provide clean Python, XML, OWL JavaScript code snippets and best practices."

            if employee:
                system_content += f"\n\nCurrent user context: Employee: {employee.name}, Job Title: {employee.job_title or 'Staff'}, Department: {employee.department_id.name if employee.department_id else 'General'}."

            if erp_context_info:
                system_content += f"\n\n[Live Odoo ERP System Data]:\n{erp_context_info}"

            messages = [{'role': 'system', 'content': system_content}] + messages

        # Check provider and resolve API Key / Agent Key
        key = None
        if config:
            if provider == 'openai':
                key = config.openai_api_key or config.agent_key
            elif provider == 'deepseek':
                key = config.deepseek_api_key or config.agent_key
            elif provider == 'gemini':
                key = config.gemini_api_key or config.agent_key
            elif provider == 'anthropic':
                key = config.anthropic_api_key or config.custom_api_key or config.agent_key
            elif provider == 'custom':
                key = config.custom_endpoint_url

        if not key:
            # Use Built-in Smart Odoo Assistant Engine
            return self._call_smart_engine(latest_user_prompt, erp_context_info, messages)

        try:
            if provider == 'openai':
                return self._call_openai(config, messages)
            elif provider == 'deepseek':
                return self._call_deepseek(config, messages)
            elif provider == 'gemini':
                return self._call_gemini(config, messages)
            elif provider == 'anthropic':
                return self._call_anthropic(config, messages)
            elif provider == 'custom':
                return self._call_custom_llm(config, messages)
            else:
                return self._call_smart_engine(latest_user_prompt, erp_context_info, messages)
        except Exception as e:
            _logger.warning("Cloud AI Provider call failed (%s). Falling back to Smart Engine.", e)
            return self._call_smart_engine(latest_user_prompt, erp_context_info, messages, error_note=str(e))

    # -------------------------------------------------------------------------
    # Live Odoo ERP Context Helper
    # -------------------------------------------------------------------------
    @api.model
    def _get_odoo_erp_context(self, prompt):
        """Fetch live metrics based on prompt keywords"""
        ctx_parts = []
        prompt_lower = (prompt or '').lower()

        # Food Orders (if food_market installed)
        if 'food' in prompt_lower or 'order' in prompt_lower or 'sale' in prompt_lower or 'revenue' in prompt_lower or 'market' in prompt_lower:
            if 'food.order' in self.env:
                orders = self.env['food.order'].sudo().search([], limit=10, order='create_date desc')
                total_food_orders = self.env['food.order'].sudo().search_count([])
                total_rev = sum(self.env['food.order'].sudo().search([]).mapped('total_amount'))
                ctx_parts.append(f"Food Market: Total {total_food_orders} orders placed, Total revenue ${total_rev:.2f}.")
                if orders:
                    recent = ", ".join([f"{o.name} ({o.customer_name}, ${o.total_amount:.2f}, {o.state})" for o in orders[:5]])
                    ctx_parts.append(f"Recent Orders: {recent}")

        # Employees / HR
        if 'employee' in prompt_lower or 'hr' in prompt_lower or 'staff' in prompt_lower or 'team' in prompt_lower or 'leave' in prompt_lower:
            if 'hr.employee' in self.env:
                emp_count = self.env['hr.employee'].sudo().search_count([])
                depts = self.env['hr.department'].sudo().search([])
                dept_names = ", ".join([d.name for d in depts]) if depts else "General"
                ctx_parts.append(f"HR: Total {emp_count} active employees across departments: {dept_names}.")

        # Sales Orders
        if 'sale' in prompt_lower or 'quotation' in prompt_lower or 'customer' in prompt_lower:
            if 'sale.order' in self.env:
                so_count = self.env['sale.order'].sudo().search_count([])
                ctx_parts.append(f"Sales: Total {so_count} sales orders recorded in system.")

        # Library & Books (if library installed)
        if any(w in prompt_lower for w in ['book', 'books', 'library', 'poth', 'potha', 'author', 'borrow', 'member']):
            if 'library.book' in self.env:
                books = self.env['library.book'].sudo().search([])
                total_titles = len(books)
                total_copies = sum(books.mapped('total_qty'))
                avail_copies = sum(books.mapped('available_qty'))
                borrowed_copies = total_copies - avail_copies
                members_count = self.env['library.member'].sudo().search_count([]) if 'library.member' in self.env else 0
                active_borrows = self.env['library.borrow'].sudo().search_count([('state', '=', 'issued')]) if 'library.borrow' in self.env else 0
                ctx_parts.append(f"Library: Total {total_titles} book titles, {total_copies} total copies, {avail_copies} available, {borrowed_copies} borrowed. Members: {members_count}, Active borrows: {active_borrows}.")

        # Musicians & Shows (if my_bookings installed)
        if any(w in prompt_lower for w in ['musician', 'music', 'artist', 'show', 'concert', 'singer']):
            if 'musician.profile' in self.env:
                m_count = self.env['musician.profile'].sudo().search_count([])
                shows_count = self.env['musician.annual.show'].sudo().search_count([]) if 'musician.annual.show' in self.env else 0
                ctx_parts.append(f"Musicians: Total {m_count} artist profiles, {shows_count} annual concerts & shows recorded.")

        # Products
        if 'product' in prompt_lower or 'item' in prompt_lower or 'menu' in prompt_lower:
            if 'food.item' in self.env:
                food_items = self.env['food.item'].sudo().search([('is_available', '=', True)])
                ctx_parts.append(f"Food Items Menu: {len(food_items)} dishes available (e.g. {', '.join(food_items[:4].mapped('name'))}).")

        return "\n".join(ctx_parts)

    # -------------------------------------------------------------------------
    # Built-in Smart Assistant Engine (Works 100% offline & out-of-the-box)
    # -------------------------------------------------------------------------
    @api.model
    def _call_smart_engine(self, prompt, erp_context, messages, error_note=None):
        prompt_lower = (prompt or '').lower().strip()

        # Handle greetings
        import re
        tokens = set(re.findall(r'\b\w+\b', prompt_lower))
        if tokens.intersection({'hello', 'hi', 'hey', 'ayubowan', 'kohomada'}) or any(g in prompt_lower for g in ['good morning', 'good evening', 'good afternoon']):
            content = """👋 **Hello! I am your Odoo AI Copilot.**

I can assist you with:
* 📊 **Live ERP Insights**: Sales, Orders, Revenue, Customer Metrics
* 👥 **HR & Employee Data**: Departments, Staff count, Leave policies
* 🍔 **Food Market & Catalog**: Items, pricing, reservation tracking
* 💻 **Odoo Development**: Python models, XML views, controllers, workflows
* ✍️ **Business Writing**: Drafting emails, summaries, announcements

How can I help you today?"""
            return {'content': content, 'total_tokens': 150, 'model': 'Odoo-Smart-Agent'}

        # Handle Library / Books questions
        if any(w in prompt_lower for w in ['book', 'books', 'library', 'poth', 'potha', 'author', 'copies', 'isbn']):
            if 'library.book' in self.env:
                books = self.env['library.book'].sudo().search([])
                total_titles = len(books)
                total_copies = sum(books.mapped('total_qty'))
                avail_copies = sum(books.mapped('available_qty'))
                borrowed_copies = total_copies - avail_copies
                members_count = self.env['library.member'].sudo().search_count([]) if 'library.member' in self.env else 0
                issued_borrows = self.env['library.borrow'].sudo().search_count([('state', '=', 'issued')]) if 'library.borrow' in self.env else 0
                expired_borrows = self.env['library.borrow'].sudo().search_count([('state', '=', 'expired')]) if 'library.borrow' in self.env else 0

                content = f"""📚 **Library System Intelligence & Overview**

* **Total Book Titles:** `{total_titles}`
* **Total Inventory Copies:** `{total_copies}`
* **✅ Available Copies for Borrowing:** `{avail_copies}`
* **📖 Currently Borrowed / Issued:** `{borrowed_copies}`
* **👥 Registered Members:** `{members_count}`
* **⚠️ Overdue / Expired Borrows:** `{expired_borrows}`
"""
                if any(w in prompt_lower for w in ['list', 'available', 'titles', 'show', 'what are', 'details', 'name']):
                    sample_books = books[:8]
                    table = "\n| Title | Total | Available | Status |\n| :--- | :---: | :---: | :--- |\n"
                    for b in sample_books:
                        table += f"| **{b.name}** | {b.total_qty} | {b.available_qty} | `{b.state}` |\n"
                    content += "\n#### 📖 Available Books Sample:\n" + table

                content += "\n> 💡 *You can manage circulation, members, and catalog under the **Library** app.*"
                return {'content': content, 'total_tokens': 250, 'model': 'Odoo-Smart-Agent'}

        # Handle Library Members questions
        if any(w in prompt_lower for w in ['member', 'members', 'student', 'students', 'membership', 'sishya']):
            if 'library.member' in self.env:
                total_members = self.env['library.member'].sudo().search_count([])
                members = self.env['library.member'].sudo().search([], limit=6, order='create_date desc')
                m_table = "\n| Member # | Name | Email | Phone |\n| :--- | :--- | :--- | :--- |\n"
                for m in members:
                    m_table += f"| `{m.member_number or '-'}` | **{m.name}** | {m.email or '-'} | {m.phone or '-'} |\n"
                content = f"""👥 **Library Members Intelligence**

* **Total Registered Members:** `{total_members}`

#### 📋 Recent Members:
{m_table}

> 💡 *Manage member registrations under **Library > Members**.*"""
                return {'content': content, 'total_tokens': 220, 'model': 'Odoo-Smart-Agent'}

        # Handle Library Borrows & Overdue
        if any(w in prompt_lower for w in ['borrow', 'borrows', 'borrowed', 'overdue', 'expired', 'issue', 'issued']):
            if 'library.borrow' in self.env:
                total_borrows = self.env['library.borrow'].sudo().search_count([])
                issued = self.env['library.borrow'].sudo().search_count([('state', '=', 'issued')])
                expired = self.env['library.borrow'].sudo().search_count([('state', '=', 'expired')])
                returned = self.env['library.borrow'].sudo().search_count([('state', '=', 'returned')])
                content = f"""🔄 **Library Circulation & Borrowing Status**

* **Total Borrow Transactions:** `{total_borrows}`
* **Currently Active / Issued:** `{issued}`
* **⚠️ Overdue / Expired Records:** `{expired}`
* **Successfully Returned:** `{returned}`

> 💡 *View circulation desk under **Library > Borrows** or use the **Barcode Scan Terminal**.*"""
                return {'content': content, 'total_tokens': 200, 'model': 'Odoo-Smart-Agent'}

        # Handle Musicians / Concerts questions
        if any(w in prompt_lower for w in ['musician', 'music', 'artist', 'song', 'show', 'concert', 'band']):
            if 'musician.profile' in self.env:
                m_count = self.env['musician.profile'].sudo().search_count([])
                shows_count = self.env['musician.annual.show'].sudo().search_count([]) if 'musician.annual.show' in self.env else 0
                content = f"""🎵 **Musicians & Concerts Intelligence**

* **Total Artist Profiles:** `{m_count}`
* **Annual Major Shows & Concerts:** `{shows_count}`

> 💡 *Manage profiles and setlists under **Musician Bookings** app.*"""
                return {'content': content, 'total_tokens': 160, 'model': 'Odoo-Smart-Agent'}

        # Handle Food Market / Orders questions
        if 'food' in prompt_lower or 'order' in prompt_lower or 'revenue' in prompt_lower:
            if 'food.order' in self.env:
                total_orders = self.env['food.order'].sudo().search_count([])
                orders = self.env['food.order'].sudo().search([], limit=5, order='create_date desc')
                total_rev = sum(self.env['food.order'].sudo().search([]).mapped('total_amount'))
                
                rows = ""
                for o in orders:
                    rows += f"| `{o.name}` | {o.customer_name} | ${o.total_amount:.2f} | `{o.state}` |\n"
                
                content = f"""📊 **Food Market Overview & Orders Summary**

* **Total Orders Recorded:** `{total_orders}`
* **Total Revenue:** `${total_rev:,.2f}`

#### 🕒 Recent Orders:
| Order Ref | Customer | Amount | Status |
| :--- | :--- | :--- | :--- |
{rows}

> 💡 *You can view all orders under **Food Market > Operations > Food Orders**.*"""
                return {'content': content, 'total_tokens': 200, 'model': 'Odoo-Smart-Agent'}

        # ---------------------------------------------------------------------
        # Department Management & Creation Guide
        # ---------------------------------------------------------------------
        if any(w in prompt_lower for w in ['department', 'depatment', 'dpt', 'dep ']):
            depts = self.env['hr.department'].sudo().search([]) if 'hr.department' in self.env else []
            dept_names = ", ".join([f"`{d.name}`" for d in depts]) if depts else "None"
            if any(w in prompt_lower for w in ['add', 'create', 'new', 'how', 'step', 'view', 'form', 'hadanne', 'danna', 'hadanna', 'danna oni', 'procedure']):
                content = f"""🏢 **How to Add a New Department in Odoo (Step-by-Step Guide)**

Follow these simple steps to create a new department:

---

### 📌 Step 1: Open the Employees App
1. Go to your Odoo main dashboard.
2. Click on the **Employees** app.

### 📌 Step 2: Open Departments Menu
* In the top navigation bar, click on **Configuration > Departments** (or go to **Departments** menu).

### 📌 Step 3: Open the New Department Form
* In the top-left corner, click the **"New"** button (or **Create**).

### 📌 Step 4: Enter Department Details
* **Department Name**: Enter the title (e.g. *Marketing*, *Finance*, *Quality Assurance*, *R&D*).
* **Manager**: Select the designated Head of Department (HOD) or Supervisor from your employees list.
* **Parent Department**: (Optional) If this is a sub-department, select its parent (e.g. *Digital Marketing* under *Marketing*).
* **Company**: Select company entity if running multi-company.

### 📌 Step 5: Save
* Click the **Save** icon (cloud icon) or click outside; the department is immediately available when creating employees!

---
#### 📋 Current Departments in System:
{dept_names}

💡 **Direct Shortcut:** Go to **Employees > Configuration > Departments** and click **"New"**!"""
                return {'content': content, 'total_tokens': 350, 'model': 'Odoo-Smart-Agent'}

        # ---------------------------------------------------------------------
        # Time Off / Leave Application Guide
        # ---------------------------------------------------------------------
        if any(w in prompt_lower for w in ['leave', 'leaave', 'leav', 'time off', 'timeoff', 'niwadu', 'holiday', 'vacation']):
            content = """🏖️ **How to Apply for a Leave / Time Off in Odoo (Step-by-Step Guide)**

Follow these simple steps to request leave in Odoo:

---

### 📌 Step 1: Open the Time Off App
1. Go to your Odoo main menu.
2. Click on the **Time Off** app.

### 📌 Step 2: Start a New Time Off Request
* Under **My Time Off > My Time Off**, click the **"New"** button (or click directly on your desired date on the calendar).

### 📌 Step 3: Select Leave Type & Duration
* **Time Off Type**: Select the type of leave:
  * *Paid Time Off* / *Annual Leave*
  * *Sick Leave*
  * *Casual Leave* / *Compensatory Days*
* **Dates**:
  * Set the **From** date and **To** date.
  * (Optional) Check **Half Day** if you only need morning or afternoon off.
  * Odoo will automatically compute the total working days requested.

### 📌 Step 4: Add Reason & Supporting Documents
* **Description**: Enter the reason (e.g. *Family event*, *Medical appointment*).
* **Attachment**: Attach a medical certificate or letter if required.

### 📌 Step 5: Submit for Approval
* Click **Save** & **Submit**. Your request status becomes **"To Approve"**.
* Your Department Manager or HR Officer will be notified to review and approve it!

---
💡 **Direct Shortcut:** Navigate to **Time Off > My Time Off** and click **"New"**!"""
            return {'content': content, 'total_tokens': 360, 'model': 'Odoo-Smart-Agent'}

        # ---------------------------------------------------------------------
        # Attendance Check In / Check Out Guide
        # ---------------------------------------------------------------------
        if any(w in prompt_lower for w in ['attendance', 'attendances', 'check in', 'check out', 'check-in', 'check-out', 'clock in', 'clock out']):
            content = """⏱️ **How to Check In / Check Out (Attendance) in Odoo**

---

### 📌 Method 1: Top Systray Icon (Fastest)
1. Look at the **top-right navigation bar** (systray) in Odoo.
2. Click on the **Attendance Circle / Badge Icon**.
3. Click **"Check In"** (icon status turns green 🟢).
4. At the end of your shift, click it again to **"Check Out"** (status turns red 🔴).

### 📌 Method 2: Attendances Kiosk Mode (Reception / Tablet)
1. Open the **Attendances** app from the main menu.
2. Click **Kiosk Mode**.
3. Scan employee RFID card / barcode badge, or enter your Employee PIN.

---
💡 **Tip:** Work hours, break times, and overtime are calculated automatically!"""
            return {'content': content, 'total_tokens': 260, 'model': 'Odoo-Smart-Agent'}

        # ---------------------------------------------------------------------
        # Sales Quotation & Orders Guide
        # ---------------------------------------------------------------------
        if any(w in prompt_lower for w in ['quotation', 'sale order', 'sales order', 'vikinum']) and any(w in prompt_lower for w in ['how', 'step', 'create', 'new', 'add', 'hadanne', 'danna', 'make']):
            content = """💼 **How to Create a Sales Quotation / Order in Odoo**

---

### 📌 Step 1: Open Sales App
* From the main menu, click **Sales**.

### 📌 Step 2: Start a New Quotation
* Go to **Orders > Quotations** and click the **"New"** button.

### 📌 Step 3: Fill in Customer Details
* **Customer**: Select an existing customer or type a new name to create on the fly.
* **Expiration Date**: Set validity duration of quotation.
* **Payment Terms**: (e.g. *Immediate Payment*, *30 Days*).

### 📌 Step 4: Add Products / Services
* In the **Order Lines** tab, click **"Add a product"**.
* Choose the product, quantity, unit price, and verify sales tax.

### 📌 Step 5: Send or Confirm
* Click **Send by Email** to email a professional PDF quotation to your customer.
* When the customer approves, click **Confirm**; it automatically becomes a confirmed **Sales Order**!

---
💡 **Direct Shortcut:** Open **Sales > Orders > Quotations > New**!"""
            return {'content': content, 'total_tokens': 320, 'model': 'Odoo-Smart-Agent'}

        # ---------------------------------------------------------------------
        # Customer Invoice Guide
        # ---------------------------------------------------------------------
        if any(w in prompt_lower for w in ['invoice', 'invoicing', 'bill', 'customer invoice']) and any(w in prompt_lower for w in ['how', 'step', 'create', 'new', 'add', 'hadanne', 'make']):
            content = """🧾 **How to Create a Customer Invoice in Odoo**

---

### 📌 Step 1: Open Invoicing / Accounting
* Go to the main menu and click **Invoicing** (or **Accounting**).

### 📌 Step 2: Open Invoices
* Go to **Customers > Invoices** and click **"New"**.

### 📌 Step 3: Enter Invoice Details
* **Customer**: Select the client to be invoiced.
* **Invoice Date & Due Date**: Set billing and payment due dates.
* **Invoice Lines**: Click **"Add a line"**, choose product/service, quantity, and unit price.

### 📌 Step 4: Confirm & Register Payment
* Click **Confirm** to post the invoice (generates invoice reference e.g., `INV/2026/0001`).
* Click **Send & Print** to deliver the invoice to the customer.
* When payment is received, click **Register Payment** to mark it as Paid.

---
💡 **Direct Shortcut:** Go to **Invoicing > Customers > Invoices > New**!"""
            return {'content': content, 'total_tokens': 300, 'model': 'Odoo-Smart-Agent'}

        # ---------------------------------------------------------------------
        # Customers / Contacts Guide
        # ---------------------------------------------------------------------
        if any(w in prompt_lower for w in ['customer', 'contact', 'client']) and any(w in prompt_lower for w in ['how', 'step', 'create', 'new', 'add', 'hadanne']):
            content = """👥 **How to Add a Customer / Contact in Odoo**

---

### 📌 Step 1: Open Contacts App
* Click on **Contacts** from the Odoo home menu.

### 📌 Step 2: Create New Contact
* In the top-left corner, click **"New"**.

### 📌 Step 3: Fill in Details
* Choose **Individual** (person) or **Company** (business organization).
* Enter **Name**, **Address**, **Phone / Mobile**, **Email**, and **Website**.
* In **Sales & Purchase Tab**, set Salesperson, Payment Terms, and Customer Status.

### 📌 Step 4: Save
* Click **Save**; the contact is now instantly available across Sales, Invoicing, and CRM!

---
💡 **Direct Shortcut:** Open **Contacts > New**!"""
            return {'content': content, 'total_tokens': 260, 'model': 'Odoo-Smart-Agent'}

        # ---------------------------------------------------------------------
        # Products / Inventory Items Guide
        # ---------------------------------------------------------------------
        if any(w in prompt_lower for w in ['product', 'products', 'inventory item']) and any(w in prompt_lower for w in ['how', 'step', 'create', 'new', 'add', 'hadanne']):
            content = """📦 **How to Create a New Product in Odoo**

---

### 📌 Step 1: Open Inventory or Sales App
* Open **Inventory** (or **Sales**) from the main menu.

### 📌 Step 2: Open Products Form
* Go to **Products > Products** and click **"New"**.

### 📌 Step 3: Enter Product Details
* **Product Name**: Enter title of the product.
* **Product Type**:
  * *Goods / Storable*: Tracked in stock inventory.
  * *Consumable*: Not quantity-tracked.
  * *Service*: Consulting, delivery, labor.
* **Sales Price**: Customer retail price.
* **Cost**: Purchase or manufacturing cost.
* **Barcode / Internal Reference**: SKU or Barcode for POS / Scanner.

### 📌 Step 4: Save
* Click **Save**; the product is ready to be purchased, sold, and tracked!

---
💡 **Direct Shortcut:** Open **Inventory > Products > Products > New**!"""
            return {'content': content, 'total_tokens': 280, 'model': 'Odoo-Smart-Agent'}

        # Handle Employee / HR questions
        if any(w in prompt_lower for w in ['employee', 'hr', 'staff', 'team', 'sevaka']):
            if 'hr.employee' in self.env:
                # Check if user is asking HOW TO ADD / CREATE / VIEW a new employee
                if any(w in prompt_lower for w in ['add', 'create', 'new', 'how', 'step', 'view', 'form', 'hadanne', 'danna', 'hadanna', 'danna oni', 'procedure']):
                    content = """👤 **How to Add a New Employee in Odoo (Step-by-Step Guide)**

Follow these simple steps to register a new employee in your system:

---

### 📌 Step 1: Open the Employees App
1. Go to the Odoo main application menu.
2. Click on the **Employees** app.

### 📌 Step 2: Open the New Employee Form
* In the top-left corner of the Employees view, click the **"New"** button (or **Create**).

### 📌 Step 3: Enter Basic & Organizational Details
* **Name**: Type the full name of the employee (e.g. *Kasun Perera*).
* **Job Position**: Specify their job title (e.g. *Sales Executive*, *Software Developer*, *HR Officer*).
* **Department**: Select the appropriate department from the dropdown (e.g. *Sales*, *HR*, *Administration*).
* **Manager**: Select their direct supervisor / manager.
* **Coach**: (Optional) Assign a mentor or trainer.

### 📌 Step 4: Fill in Work & Contact Information
* **Work Email**: Official work email address.
* **Work Mobile / Phone**: Business contact phone number.
* **Work Location / Address**: Office premises or branch.
* **Working Hours**: Standard work schedule (e.g. *Standard 40 hours/week*).

### 📌 Step 5: (Optional) Private Information & HR Settings
* **Private Information Tab**: Enter home address, private email, bank account number, and emergency contact details.
* **HR Settings Tab**:
  * **Employee Type**: Employee, Trainee, Contractor, or Freelancer.
  * **Related User**: If this employee needs to log into this Odoo system, select or create their Odoo User account here.

### 📌 Step 6: Save the Employee Record
* Click the **Save manually** icon (cloud with an arrow) or click outside; Odoo will automatically save the new employee.

---
💡 **Direct Shortcut:** In the top navigation bar, open **Employees > Employees** and click the **"New"** button!"""
                    return {'content': content, 'total_tokens': 380, 'model': 'Odoo-Smart-Agent'}

                total_emp = self.env['hr.employee'].sudo().search_count([])
                depts = self.env['hr.department'].sudo().search([])
                dept_list = "\n".join([f"* **{d.name}**: {len(d.member_ids)} staff" for d in depts]) if depts else "* No specific departments configured."

                content = f"""👥 **HR & Team Intelligence**

* **Total Active Employees:** `{total_emp}`

#### 🏢 Departments Breakdown:
{dept_list}

> 💡 *To add a new employee, click **Employees > New**.*"""
                return {'content': content, 'total_tokens': 180, 'model': 'Odoo-Smart-Agent'}

        # Handle Code / Development questions
        if 'python' in prompt_lower or 'model' in prompt_lower or 'xml' in prompt_lower or 'controller' in prompt_lower or 'code' in prompt_lower:
            content = f"""💻 **Odoo Development Guide**

Here is a standard example of an Odoo model and XML view structure:

```python
# -*- coding: utf-8 -*-
from odoo import models, fields, api

class CustomModel(models.Model):
    _name = 'custom.model'
    _description = 'Custom Feature'
    _order = 'create_date desc'

    name = fields.Char(string='Title', required=True)
    active = fields.Boolean(default=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
    ], default='draft')
```

```xml
<record id="view_custom_model_form" model="ir.ui.view">
    <field name="name">custom.model.form</field>
    <field name="model">custom.model</field>
    <field name="arch" type="xml">
        <form>
            <sheet>
                <field name="name" placeholder="Title..."/>
            </sheet>
        </form>
    </field>
</record>
```

Let me know what specific model or logic you want me to write!"""
            return {'content': content, 'total_tokens': 260, 'model': 'Odoo-Smart-Agent'}

        # General intelligent response
        content = f"""🤖 **AI Copilot Response**

Regarding your query: *"{prompt}"*

{('Here is the latest live context from your system:\n' + erp_context + '\n\n') if erp_context else ''}
1. **Insights**: Your Odoo instance is running version 19.0.
2. **Next Action**: You can configure your **OpenAI API Key** or **Google Gemini API Key** under **AI Agent > Configuration > Agent Settings** to enable full multi-turn generative conversational capabilities.

Feel free to ask me anything about your Odoo modules, business operations, data summaries, or programming!"""
        return {'content': content, 'total_tokens': 200, 'model': 'Odoo-Smart-Agent'}

    # -------------------------------------------------------------------------
    # Cloud AI Providers
    # -------------------------------------------------------------------------
    @api.model
    def _call_openai(self, config, messages):
        api_key = config.openai_api_key or config.agent_key
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key.strip()}",
        }
        payload = {
            "model": config.openai_model or "gpt-4o-mini",
            "messages": messages,
            "temperature": config.temperature or 0.7,
            "max_tokens": config.max_tokens or 1024,
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        with urllib.request.urlopen(req, timeout=30) as resp:
            resp_data = json.loads(resp.read().decode('utf-8'))
            choice = resp_data.get('choices', [{}])[0]
            content = choice.get('message', {}).get('content', '')
            usage = resp_data.get('usage', {})
            return {
                'content': content.strip(),
                'prompt_tokens': usage.get('prompt_tokens', 0),
                'completion_tokens': usage.get('completion_tokens', 0),
                'total_tokens': usage.get('total_tokens', 0),
                'model': resp_data.get('model', config.openai_model),
            }

    @api.model
    def _call_deepseek(self, config, messages):
        api_key = config.deepseek_api_key or config.agent_key
        url = "https://api.deepseek.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key.strip()}",
        }
        payload = {
            "model": config.deepseek_model or "deepseek-chat",
            "messages": messages,
            "temperature": config.temperature or 0.7,
            "max_tokens": config.max_tokens or 1024,
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        with urllib.request.urlopen(req, timeout=40) as resp:
            resp_data = json.loads(resp.read().decode('utf-8'))
            choice = resp_data.get('choices', [{}])[0]
            content = choice.get('message', {}).get('content', '')
            usage = resp_data.get('usage', {})
            return {
                'content': content.strip(),
                'prompt_tokens': usage.get('prompt_tokens', 0),
                'completion_tokens': usage.get('completion_tokens', 0),
                'total_tokens': usage.get('total_tokens', 0),
                'model': resp_data.get('model', config.deepseek_model),
            }

    @api.model
    def _call_gemini(self, config, messages):
        api_key = config.gemini_api_key or config.agent_key
        model_name = config.gemini_model or "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key.strip()}"
        headers = {"Content-Type": "application/json"}

        gemini_contents = []
        system_instruction_text = ""

        for m in messages:
            role = m.get('role')
            content = m.get('content', '')
            if role == 'system':
                system_instruction_text += content + "\n"
            elif role == 'assistant':
                gemini_contents.append({"role": "model", "parts": [{"text": content}]})
            else:
                gemini_contents.append({"role": "user", "parts": [{"text": content}]})

        payload = {
            "contents": gemini_contents,
            "generationConfig": {
                "temperature": config.temperature or 0.7,
                "maxOutputTokens": config.max_tokens or 1024,
            }
        }
        if system_instruction_text:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction_text.strip()}]
            }

        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        with urllib.request.urlopen(req, timeout=30) as resp:
            resp_data = json.loads(resp.read().decode('utf-8'))
            candidates = resp_data.get('candidates', [{}])
            if not candidates:
                return {'content': _("No response generated by Gemini."), 'total_tokens': 0}
            parts = candidates[0].get('content', {}).get('parts', [{}])
            content = "".join([p.get('text', '') for p in parts])
            usage = resp_data.get('usageMetadata', {})
            return {
                'content': content.strip(),
                'prompt_tokens': usage.get('promptTokenCount', 0),
                'completion_tokens': usage.get('candidatesTokenCount', 0),
                'total_tokens': usage.get('totalTokenCount', 0),
                'model': model_name,
            }

    @api.model
    def _call_anthropic(self, config, messages):
        api_key = config.anthropic_api_key or config.custom_api_key or config.agent_key
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key.strip(),
            "anthropic-version": "2023-06-01",
        }
        claude_messages = []
        system_text = ""
        for m in messages:
            if m.get('role') == 'system':
                system_text += m.get('content', '') + "\n"
            else:
                claude_messages.append({
                    "role": "assistant" if m.get('role') == 'assistant' else "user",
                    "content": m.get('content', '')
                })

        payload = {
            "model": "claude-3-5-sonnet-20241022",
            "max_tokens": config.max_tokens or 1024,
            "messages": claude_messages,
        }
        if system_text:
            payload["system"] = system_text.strip()

        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        with urllib.request.urlopen(req, timeout=30) as resp:
            resp_data = json.loads(resp.read().decode('utf-8'))
            content_blocks = resp_data.get('content', [])
            content = "".join([b.get('text', '') for b in content_blocks if b.get('type') == 'text'])
            usage = resp_data.get('usage', {})
            return {
                'content': content.strip(),
                'prompt_tokens': usage.get('input_tokens', 0),
                'completion_tokens': usage.get('output_tokens', 0),
                'total_tokens': usage.get('input_tokens', 0) + usage.get('output_tokens', 0),
                'model': resp_data.get('model', 'claude-3-5-sonnet'),
            }

    @api.model
    def _call_custom_llm(self, config, messages):
        url = config.custom_endpoint_url
        headers = {"Content-Type": "application/json"}
        if config.custom_api_key:
            headers["Authorization"] = f"Bearer {config.custom_api_key.strip()}"

        payload = {
            "model": config.custom_model_name or "llama3",
            "messages": messages,
            "temperature": config.temperature or 0.7,
            "max_tokens": config.max_tokens or 1024,
        }

        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        with urllib.request.urlopen(req, timeout=45) as resp:
            resp_data = json.loads(resp.read().decode('utf-8'))
            choice = resp_data.get('choices', [{}])[0]
            content = choice.get('message', {}).get('content', '')
            return {
                'content': content.strip(),
                'prompt_tokens': 0,
                'completion_tokens': 0,
                'total_tokens': 0,
                'model': config.custom_model_name,
            }
