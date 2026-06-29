# Copyright (c) 2026, Ashmit and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class CampusWalletTransaction(Document):
    def on_submit(self):
        wallet = frappe.get_doc("Campus Wallet", self.campus_wallet)
        amount = flt(self.amount)

        if self.transaction_type == "Deposit":
            wallet.current_balance = flt(wallet.current_balance) + amount
        elif self.transaction_type == "Withdrawal":
            if getattr(self, "is_subsidized", 0):
                amount = amount * 0.8

            if flt(wallet.current_balance) < amount:
                frappe.throw("Insufficient wallet balance for this withdrawal")
            wallet.current_balance = flt(wallet.current_balance) - amount

        wallet.save()
