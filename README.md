# Campus Wallet

A student wallet ledger built on the [Frappe Framework](https://frappeframework.com) (Python). Students hold a prepaid balance; every deposit and withdrawal is a submittable transaction document that updates the balance safely, including under concurrent requests and cancellations.

The focus of this project is **transactional correctness**: no overdrafts, no double spends, and balances that stay consistent when a transaction is cancelled.

## Features

- **Wallet per student** with a running balance and a scholarship flag.
- **Deposit and withdrawal transactions** that apply to the balance only when submitted.
- **Insufficient-funds protection:** a withdrawal larger than the balance is rejected.
- **Input validation:** amounts must be greater than zero; a wallet cannot be created with a negative balance.
- **Subsidized withdrawals:** scholarship wallets can mark a withdrawal as subsidized and are charged 80% of the amount (rate set in one constant).
- **Concurrency-safe balance updates:** the wallet row is locked (`SELECT ... FOR UPDATE`) while a transaction is applied, so two simultaneous withdrawals cannot both pass the balance check.
- **Reversible transactions:** cancelling a submitted transaction restores the balance by exactly the amount that was originally applied.
- **REST access** through Frappe's built-in resource and method APIs.
- **Automated tests** covering the rules above.

## Data model

### Campus Wallet

| Field | Type | Notes |
|---|---|---|
| `student_name` | Data | Owner of the wallet |
| `current_balance` | Currency | Never allowed to go below zero |
| `is_scholarship_user` | Check | Required for subsidized withdrawals |

### Campus Wallet Transaction (submittable)

| Field | Type | Notes |
|---|---|---|
| `campus_wallet` | Link | The wallet being changed |
| `transaction_type` | Select | `Deposit` or `Withdrawal` |
| `amount` | Currency | Requested amount, must be > 0 |
| `is_subsidized` | Check | Only valid on scholarship wallets, withdrawals only |
| `effective_amount` | Currency (read-only) | Amount actually applied to the balance, stored at submit time |
| `transaction_date` | Date | |
| `amended_from` | Link | Standard Frappe amendment link |

`effective_amount` is stored so a cancellation can reverse exactly what was applied, even if the subsidy rate changes later.

## How a transaction is processed

1. **Validate (`validate`)**
   - `amount` must be greater than zero.
   - `is_subsidized` is only allowed on withdrawals from a scholarship wallet.
2. **Submit (`on_submit`)**
   - The wallet row is read with a row lock (`for_update=True`).
   - Deposit: `effective_amount = amount`; balance increases.
   - Withdrawal: `effective_amount = amount` (or `amount * 0.8` when subsidized). If the balance is lower than `effective_amount`, the submit is rejected and nothing changes.
   - The new balance and `effective_amount` are written in the same database transaction. If anything fails, Frappe rolls the whole request back.
3. **Cancel (`on_cancel`)**
   - The wallet row is locked again.
   - A cancelled deposit subtracts `effective_amount`. If that would make the balance negative (the money has already been spent), the cancellation is rejected.
   - A cancelled withdrawal adds `effective_amount` back.

## Design decisions

- **Row locking instead of application-level checks.** A plain read-check-write on the balance has a race: two withdrawals can both read the same balance, both pass the check, and both write. Locking the wallet row serializes them, so the second one sees the updated balance.
- **Submittable documents as a ledger.** Frappe's submit/cancel lifecycle gives an audit trail: submitted transactions are immutable, and corrections happen through cancel and amend rather than edits.
- **Store the applied amount.** Reversals use `effective_amount` instead of recomputing from the current rules.
- **Single constant for the subsidy rate.** `SUBSIDY_RATE = 0.20` lives in one place instead of a magic number inside the logic.

## API usage

Frappe exposes the doctypes over REST. Replace the host and credentials with your own.

Create a wallet:

```bash
curl -X POST http://localhost:8000/api/resource/Campus%20Wallet \
  -H "Authorization: token API_KEY:API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"student_name": "Asha", "current_balance": 0, "is_scholarship_user": 1}'
```

Create a deposit (saved as a draft):

```bash
curl -X POST http://localhost:8000/api/resource/Campus%20Wallet%20Transaction \
  -H "Authorization: token API_KEY:API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"campus_wallet": "WALLET_NAME", "transaction_type": "Deposit", "amount": 500, "transaction_date": "2026-12-01"}'
```

Submit it (this applies it to the balance):

```bash
curl -X POST http://localhost:8000/api/method/frappe.client.submit \
  -H "Authorization: token API_KEY:API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"doc": {"doctype": "Campus Wallet Transaction", "name": "TRANSACTION_NAME"}}'
```

Cancel it (this reverses it):

```bash
curl -X POST http://localhost:8000/api/method/frappe.client.cancel \
  -H "Authorization: token API_KEY:API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"doctype": "Campus Wallet Transaction", "name": "TRANSACTION_NAME"}'
```

## Setup

Requires a working [Frappe bench](https://github.com/frappe/bench) (Frappe v15, Python 3.10+).

```bash
bench get-app https://github.com/YOUR-USERNAME/Student-Campus-Wallet
bench new-site wallet.localhost
bench --site wallet.localhost install-app campus_wallet
bench start
```

## Running tests

```bash
bench --site wallet.localhost set-config allow_tests true
bench --site wallet.localhost run-tests --app campus_wallet
```

The tests cover:

- Deposit increases the balance; withdrawal decreases it.
- Withdrawal above the balance is rejected and the balance is unchanged.
- Zero and negative amounts are rejected.
- Subsidized withdrawal charges 80%, and is rejected for non-scholarship wallets and for deposits.
- Cancelling a deposit and a withdrawal restores the correct balance, including for subsidized withdrawals.
- Cancelling a deposit whose funds were already spent is rejected.
- Two concurrent withdrawals against one wallet cannot overdraw it.

## Project structure

```
campus_wallet/
  campus_wallet/doctype/
    campus_wallet/               # wallet doctype and validation
    campus_wallet_transaction/   # submit/cancel logic, tests
  hooks.py
```

## Known limitations

- No per-day spending limits or refunds beyond cancellation.
- Balances are stored as a running total; there is no separate append-only ledger table or periodic reconciliation job.
- Authentication and permissions use Frappe's defaults and have not been customized.

## License

MIT
