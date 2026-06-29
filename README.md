# Student Campus Wallet

A secure, centralized, state-controlled digital wallet application designed for campus ecosystems. Built on top of the Frappe framework, this system provides real-time transactional integrity, a strict automated balance validation layer, and a robust programmatic subsidy deduction engine.

---

##  Key Features

* **Real-time Balance Synchronization:** Every submitted deposit or withdrawal instantly mutates the parent student wallet balance using strong transaction isolation levels.
* **Overdraft & Negative Balance Prevention:** A server-side python validation layer completely blocks transactions if a student's current wallet balance is insufficient to cover the withdrawal request.
* **Programmatic 20% Subsidy Engine:** Built-in support for subsidized campus transactions. Activating the "Is Subsidized" flag automatically intercepts the transactional event pipeline and applies a 20% discount on the total withdrawal amount.
* **Immutable Transaction History:** Implements a single-entry ledger structure where transactions transition cleanly from `Draft` states to an immutable `Submitted` state.

---

##  Architecture & Database Design

The application consists of two core decoupled DocTypes (schemas) mapping structurally to a MariaDB relational database:

### 1. Campus Wallet (Parent DocType)
* Tracks the root account belonging to an individual student.
* Fields: `student_name` (Data), `current_balance` (Currency).

### 2. Campus Wallet Transaction (Child Ledger DocType)
* Represents an individual transactional entry in the ledger.
* Fields: `campus_wallet` (Link to Parent), `transaction_type` (Select: Deposit/Withdrawal), `amount` (Currency), `transaction_date` (Date), `is_subsidized` (Check).

---

## 💻 Tech Stack

* **Backend Framework:** Frappe Framework v15
* **Primary Language:** Python 3 (Server-side validation and event-driven hooks)
* **Database Engine:** MariaDB (Relational transaction logging)
* **In-Memory Store:** Redis (Cache Management and task queuing)

---

## 🛠️ Code Implementation

The underlying transaction state machine hooks straight into the Frappe framework document lifecycle, intercepting the `on_submit` event to securely compute balances and reject invalid executions:

```python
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
