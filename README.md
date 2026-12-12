# UPI ID API

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![Storage](https://img.shields.io/badge/Storage-JSON-lightgrey)
![Purpose](https://img.shields.io/badge/Purpose-Educational-orange)

A FastAPI project that simulates a UPI-style payment system. Users can create accounts, transfer virtual money, request payments and view their transaction history. Admins can deposit funds and reverse transactions.

> **Disclaimer:** This project is for educational purposes only. It does not connect to the real UPI network, and all money is virtual.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [API Reference](#api-reference)
- [Usage Example](#usage-example)
- [Business Rules](#business-rules)
- [Limitations](#limitations)
- [Future Scope](#future-scope)

## Features

**For users**
- Create and delete accounts with unique phone numbers and UPI IDs
- Check account balance and remaining daily spending limit
- Transfer money to other UPI IDs
- Create, accept or decline payment requests
- Filter transaction history by UPI ID, amount and date
- Change account PIN (maximum two changes per account)

**For admins**
- Deposit virtual funds into accounts
- Reverse transactions

**Under the hood**
- Input validation with Pydantic
- Automatic interactive docs with Swagger UI
- Lightweight file-based storage (JSON), no database setup needed

## Tech Stack

| Component | Purpose |
|---|---|
| Python 3.10+ | Language |
| [FastAPI](https://fastapi.tiangolo.com/) | API framework and interactive documentation |
| [Pydantic](https://docs.pydantic.dev/) | Request validation |
| [Uvicorn](https://www.uvicorn.org/) | Local ASGI server |
| JSON files | Data storage |

## Project Structure

```text
Python_api_project/
├── main.py           # API logic, models and helper functions
├── requirements.txt  # Python dependencies
├── TODO.txt          # Original project requirements
├── .gitignore        # Files excluded from Git
└── README.md         # Project documentation
```

On first startup, the API automatically creates `users.json`, `transactions.json` and `requests.json` if they are missing. By default they are stored beside `main.py`. To store them elsewhere, set the `UPI_DATA` environment variable to an existing directory.

## Getting Started

### Prerequisites

- Python 3.10 or newer
- Git

### Installation

```bash
git clone https://github.com/Wildvolcano7245/Python_api_project.git
cd Python_api_project
```

Create and activate a virtual environment:

```bash
# Linux / macOS / WSL
python3 -m venv .venv
source .venv/bin/activate
```

```powershell
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies and start the server:

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

### Verify it works

- Interactive docs (Swagger UI): <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/health>

### Optional: custom data directory

```bash
# Linux / macOS / WSL
UPI_DATA=/path/to/existing/dir python -m uvicorn main:app --reload
```

## API Reference

### General

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check server status |
| GET | `/about` | About the API (placeholder) |

### Accounts

| Method | Endpoint | Description |
|---|---|---|
| POST | `/user/create` | Create an account |
| GET | `/user/balance` | Check account balance |
| GET | `/user/limit` | Check remaining daily spending limit |
| PATCH | `/user/pin` | Change PIN |
| DELETE | `/user/delete` | Delete an account |

### Transactions

| Method | Endpoint | Description |
|---|---|---|
| POST | `/transactions/create` | Transfer money |
| GET | `/transactions/query` | Filter transactions by UPI ID, amount and date |

### Payment Requests

| Method | Endpoint | Description |
|---|---|---|
| POST | `/request` | Create a payment request |
| GET | `/request/pending/{upi_id}` | View pending incoming requests |
| POST | `/requests/action` | Accept or decline a request |

### Admin

| Method | Endpoint | Description |
|---|---|---|
| PATCH | `/users/deposit` | Deposit virtual funds |
| POST | `/transaction/reverse` | Reverse a transaction |

> Full request and response schemas are available in Swagger UI at `/docs`.

## Usage Example

### Money transfer

First create two demo accounts and credit the sender with virtual funds using the admin deposit endpoint. Then send a `POST` request to `/transactions/create`:

```bash
curl -X POST http://127.0.0.1:8000/transactions/create \
  -H "Content-Type: application/json" \
  -d '{
    "From_upi_id": "alice@demo",
    "To_upi_id": "bob@demo",
    "Transfer_amount": 500,
    "Pin_code_sender": 1234
  }'
```

All values above are dummy data.

**On success:** the sender's balance decreases, the receiver's balance increases and a transaction receipt is recorded.

**Requirements:** the sender must have enough balance and must provide a valid PIN.

### Payment request flow

1. The requester creates a request with `POST /request`. Its status is `Pending`.
2. The payer checks incoming requests with `GET /request/pending/{upi_id}`.
3. The payer accepts or declines with `POST /requests/action`. The status becomes `Accepted` or `Declined`.

## Business Rules

**Transfers and requests**
- Amounts must be positive integers.
- Self-transfers and self-requests are not allowed.
- The daily spending limit is **100,000 virtual units**, covering both transfers and accepted payment requests.
- Payment requests start as `Pending` and can become `Accepted` or `Declined`.

**Accounts**
- Phone numbers and UPI IDs must be unique.
- An account can be deleted only if its balance is zero and the phone number and PIN match.
- A PIN can be changed at most twice per account.

**Admin**
- Admin endpoints are protected by a demo `X-Role` header check.
- Only one reversal is allowed per calendar day.
- A transaction cannot be reversed twice.

**Errors**
- The API returns HTTP errors for invalid inputs, missing records and failed business rules.

## Limitations

This is a learning project, so some things are intentionally simple:

- The `X-Role` header is a demo check, **not real authentication**. Anyone can send it.
- Data is stored in plain JSON files, which are not suitable for concurrent or production use.
- There is no real payment processing, encryption or audit logging.

Do not use real phone numbers, PINs or financial data with this project.

## Future Scope

- Replace JSON storage with a database (e.g. SQLite or PostgreSQL)
- Add proper authentication and authorization (e.g. JWT) and hash stored PINs
- Build an interactive web or mobile front end
- Add automated tests and CI
- Extend transaction management and filtering (pagination, sorting, export)