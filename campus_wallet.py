import frappe
from frappe.model.document import Document
from frappe.utils import flt


class CampusWallet(Document):
    def validate(self):
        if flt(self.current_balance) < 0:
            frappe.throw("Initial wallet balance cannot be negative")
