# Copyright (c) 2026, Ashmit and contributors
# For license information, please see license.txt
import frappe
from frappe.model.document import Document
from frappe.utils import flt

class CampusWallet(Document):
    def validate(self):
        if flt(self.current_balance) < 0:
            frappe.throw("Initial wallet balance cannot be negative")
