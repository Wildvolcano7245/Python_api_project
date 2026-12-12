"""
check_upi.py  -  runs the whole test checklist against a RUNNING UPI ID API
===========================================================================
You do NOT need to understand every line of this file. It does by machine what
you would otherwise do by hand in /docs: send a request, and compare the
status code (and sometimes the reply) with what we expect.

HOW TO USE IT
    1. Stop the server, delete users.json, transactions.json and requests.json
       (the script needs a CLEAN start), then start the server again:
            uvicorn upi_api_fixed:app          (use your own file name)
    2. In a second terminal (once):   pip install requests
    3. Run:                           python check_upi.py
       To test a server on another port:  python check_upi.py http://127.0.0.1:8010
    4. Every line says PASS or FAIL. To run it again, repeat from step 1.

NOTES
    - Run the script on the same computer as the server, on the same day. The
      date filters compare against today's date, and the daily spending limit
      and the one-reversal-per-day rule depend on it too.
    - The restart test cannot be automated here. Do it by hand at the end:
      stop the server, start it again, and call GET /transactions/query and
      GET /user/balance. The data must still be there.
"""
import sys
from datetime import date, timedelta

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
ADMIN = {"X-Role": "Admin"}
USR = {"X-Role": "User"}

passed = 0
failed = 0


def check(name, response, expected_status, test=None):
    """Compare the status code, and (if `test` is given) the reply body."""
    global passed, failed
    ok = response.status_code == expected_status
    if ok and test is not None:
        ok = test(response.json())
    if ok:
        passed = passed + 1
        print("PASS  " + name)
    else:
        failed = failed + 1
        print("FAIL  " + name + "   (got " + str(response.status_code) +
              ", expected " + str(expected_status) + ")   " + response.text[:150])


def check_value(name, actual, expected):
    """Compare a number or value that the script worked out itself."""
    global passed, failed
    if actual == expected:
        passed = passed + 1
        print("PASS  " + name)
    else:
        failed = failed + 1
        print("FAIL  " + name + "   (got " + str(actual) + ", expected " + str(expected) + ")")


def get(path, headers=None, params=None):
    return requests.get(BASE + path, headers=headers, params=params)


def post(path, body=None, headers=None, params=None):
    return requests.post(BASE + path, json=body, headers=headers, params=params)


def patch(path, body=None, headers=None, params=None):
    return requests.patch(BASE + path, json=body, headers=headers, params=params)


def delete(path, headers=None, params=None):
    return requests.delete(BASE + path, headers=headers, params=params)


def raw_post(path, text):
    """Send text that is NOT valid JSON, to see how the server copes."""
    return requests.post(BASE + path, data=text, headers={"Content-Type": "application/json"})


def balance(upi_id, pin):
    return get("/user/balance", params={"upi_id": upi_id, "pincode": pin})


def limit(upi_id, pin):
    return get("/user/limit", params={"upi_id": upi_id, "pincode": pin})


def pay(sender, receiver, amount, pin):
    return post("/transactions/create", {"From_upi_id": sender, "To_upi_id": receiver,
                                         "Transfer_amount": amount, "Pin_code_sender": pin})


def ask(requester, requestee, amount, pin):
    return post("/request", {"Requester_upi_id": requester, "Requestee_upi_id": requestee,
                             "Transfer_amount": amount, "Pin_code_requester": pin})


def act(request_id, action, pin):
    return post("/requests/action", params={"id": request_id, "action": action, "pin_code": pin})


def deposit(upi_id, amount, headers):
    return patch("/users/deposit", {"upi_id": upi_id, "Transfer_amount": amount}, headers)


def change_pin(upi_id, phone, old_pin, new_pin):
    return patch("/user/pin", params={"upi_id": upi_id, "phone_number": phone,
                                      "old_pin": old_pin, "new_pin": new_pin})


NNP = "nnp@iiitb"      # starter user 1, pin 1234, balance 20000
DA = "da@iiitb"        # starter user 2, pin 5678, balance 20000
MEERA = "meera@iiitb"  # created by this script
MEERA_PHONE = 9876543210
NNP_PHONE = 9181478045

today = date.today()
yesterday = (today - timedelta(days=1)).isoformat()
tomorrow = (today + timedelta(days=1)).isoformat()
today_str = today.isoformat()

# ---------------------------------------------------------------- clean start?
try:
    start_tx = get("/transactions/query").json()
    r_nnp = balance(NNP, 1234)
    r_da = balance(DA, 5678)
    r_meera = balance(MEERA, 4321)
except requests.exceptions.ConnectionError:
    print("Cannot reach the server at " + BASE + ". Is it running?")
    sys.exit(1)
clean = (len(start_tx) == 0
         and r_nnp.status_code == 200 and r_nnp.json()["Account Balance"] == 20000
         and r_da.status_code == 200 and r_da.json()["Account Balance"] == 20000
         and r_meera.status_code == 404)
if not clean:
    print("The data is not a clean start. Stop the server, delete users.json,")
    print("transactions.json and requests.json, start the server again, then re-run.")
    sys.exit(1)

print("\n--- 1. Health and about (no role needed) ---")
check("GET /health", get("/health"), 200, lambda d: d["status"] == "ok")
check("GET /about", get("/about"), 200, lambda d: "About" in d)
check("GET /docs opens", get("/docs"), 200)
check("openapi lists all 14 routes", get("/openapi.json"), 200, lambda d: len(d["paths"]) == 14)
check("unknown path -> 404", get("/nothing-here"), 404)
check("GET on a POST-only route -> 405", get("/transactions/create"), 405)
check("DELETE on /health -> 405", delete("/health"), 405)

print("\n--- 2. Creating users ---")
meera = {"Name": "Meera Nair", "phone_number": MEERA_PHONE, "Upi_id": MEERA, "Pin_code": 4321}
check("POST /user/create", post("/user/create", meera), 200)
check("duplicate Upi id -> 400",
      post("/user/create", {"Name": "Other", "phone_number": 9876500000, "Upi_id": MEERA, "Pin_code": 4321}), 400)
check("duplicate phone number -> 400",
      post("/user/create", {"Name": "Other", "phone_number": MEERA_PHONE, "Upi_id": "other@iiitb", "Pin_code": 4321}), 400)
check("phone number too short -> 422",
      post("/user/create", {"Name": "Z", "phone_number": 12345, "Upi_id": "z@iiitb", "Pin_code": 4321}), 422)
check("pin too short -> 422",
      post("/user/create", {"Name": "Z", "phone_number": 9000000009, "Upi_id": "z@iiitb", "Pin_code": 12}), 422)
check("empty name -> 422",
      post("/user/create", {"Name": "", "phone_number": 9000000009, "Upi_id": "z@iiitb", "Pin_code": 4321}), 422)
check("Upi id missing -> 422",
      post("/user/create", {"Name": "Z", "phone_number": 9000000009, "Pin_code": 4321}), 422)
check("Upi id too long (21 characters) -> 422",
      post("/user/create", {"Name": "Z", "phone_number": 9000000009, "Upi_id": "a" * 21, "Pin_code": 4321}), 422)

check("pin with 7 digits -> 422",
      post("/user/create", {"Name": "Z", "phone_number": 9000000009, "Upi_id": "z@iiitb", "Pin_code": 1000000}), 422)
check("phone number with 11 digits -> 422",
      post("/user/create", {"Name": "Z", "phone_number": 10000000000, "Upi_id": "z@iiitb", "Pin_code": 4321}), 422)
check("phone number with 9 digits -> 422",
      post("/user/create", {"Name": "Z", "phone_number": 999999999, "Upi_id": "z@iiitb", "Pin_code": 4321}), 422)
check("empty body -> 422", post("/user/create", {}), 422)
check("body that is not JSON -> 422", raw_post("/user/create", "{not json"), 422)

print("\n--- 3. Account balance ---")
check("starter user balance", balance(NNP, 1234), 200, lambda d: d["Account Balance"] == 20000)
check("wrong pin -> 401", balance(NNP, 9999), 401)
check("unknown user -> 404", balance("ghost@iiitb", 1234), 404)
check("pincode missing -> 422", get("/user/balance", params={"upi_id": NNP}), 422)
check("pincode that is not a number -> 422",
      get("/user/balance", params={"upi_id": NNP, "pincode": "abc"}), 422)
check("Upi ids are case sensitive -> 404", balance("NNP@IIITB", 1234), 404)
check("new user starts with 0", balance(MEERA, 4321), 200, lambda d: d["Account Balance"] == 0)

print("\n--- 4. Admin deposit (roles) ---")
check("deposit without a role -> 401", deposit(MEERA, 5000, None), 401)
check("deposit with an unknown role -> 401", deposit(MEERA, 5000, {"X-Role": "hacker"}), 401)
check("deposit with the role 'admin' in lowercase -> 401", deposit(MEERA, 5000, {"X-Role": "admin"}), 401)
check("deposit as User -> 403", deposit(MEERA, 5000, USR), 403)
check("deposit as Admin", deposit(MEERA, 5000, ADMIN), 200, lambda d: d["Account Balance"] == 5000)
check("deposit to unknown user -> 404", deposit("ghost@iiitb", 5000, ADMIN), 404)
check("deposit of 0 -> 422", deposit(MEERA, 0, ADMIN), 422)
check("deposit of a negative amount -> 422", deposit(MEERA, -5, ADMIN), 422)
check("deposit above 999999 -> 422", deposit(MEERA, 1000000, ADMIN), 422)
check("deposit with the amount missing -> 422", patch("/users/deposit", {"upi_id": MEERA}, ADMIN), 422)
check("deposit with an empty Upi id -> 422", deposit("", 100, ADMIN), 422)

print("\n--- 5. Sending money ---")
check("nnp sends 500 to da", pay(NNP, DA, 500, 1234), 200,
      lambda d: d["id"] == 1 and d["Sender Upi Id"] == NNP and d["Receiver Upi Id"] == DA
      and d["Transfer Amount"] == 500)
check("nnp balance is now 19500", balance(NNP, 1234), 200, lambda d: d["Account Balance"] == 19500)
check("da balance is now 20500", balance(DA, 5678), 200, lambda d: d["Account Balance"] == 20500)
check("send to yourself -> 400", pay(NNP, NNP, 10, 1234), 400)
check("wrong pin -> 401", pay(NNP, DA, 10, 9999), 401)
check("unknown receiver -> 404", pay(NNP, "ghost@iiitb", 10, 1234), 404)
check("unknown sender -> 404", pay("ghost@iiitb", DA, 10, 1234), 404)
check("not enough balance -> 400", pay(MEERA, NNP, 6000, 4321), 400)
check("amount 0 -> 422", pay(NNP, DA, 0, 1234), 422)
check("amount above 999999 -> 422", pay(NNP, DA, 1000000, 1234), 422)
check("pin with 3 digits -> 422", pay(NNP, DA, 10, 123), 422)
check("amount as text -> 422",
      post("/transactions/create", {"From_upi_id": NNP, "To_upi_id": DA, "Transfer_amount": "abc",
                                    "Pin_code_sender": 1234}), 422)
check("a field missing -> 422",
      post("/transactions/create", {"From_upi_id": NNP, "To_upi_id": DA, "Pin_code_sender": 1234}), 422)
check("empty body -> 422", post("/transactions/create", {}), 422)
check("Upi id longer than 20 characters -> 422", pay(NNP, "a" * 21, 10, 1234), 422)
check("Upi ids are case sensitive -> 404", pay("NNP@IIITB", DA, 10, 1234), 404)
check("balances did not change after the failed sends", balance(NNP, 1234), 200,
      lambda d: d["Account Balance"] == 19500)

print("\n--- 6. Daily spending limit (100000) ---")
check("limit after one 500 payment", limit(NNP, 1234), 200,
      lambda d: d["Amount Spent Today"] == 500 and d["Remaining Limit"] == 99500)
check("limit with a wrong pin -> 401", limit(NNP, 9999), 401)
check("limit for an unknown user -> 404", limit("ghost@iiitb", 1234), 404)
check("a user who spent nothing has the full limit", limit(MEERA, 4321), 200,
      lambda d: d["Amount Spent Today"] == 0 and d["Remaining Limit"] == 100000)
check("admin gives nnp 200000 so the limit can be tested", deposit(NNP, 200000, ADMIN), 200)
check("nnp sends 99500 (reaches exactly 100000)", pay(NNP, DA, 99500, 1234), 200,
      lambda d: d["id"] == 2)
check("one more rupee -> 400 (limit exceeded)", pay(NNP, DA, 1, 1234), 400)
check("limit now shows 0 remaining", limit(NNP, 1234), 200,
      lambda d: d["Amount Spent Today"] == 100000 and d["Remaining Limit"] == 0)

print("\n--- 7. Money requests ---")
check("meera asks da for 200", ask(MEERA, DA, 200, 4321), 200,
      lambda d: d["id"] == 1 and d["Status"] == "Pending" and d["Transfer Amount"] == 200)
check("request to yourself -> 400", ask(MEERA, MEERA, 200, 4321), 400)
check("unknown requester -> 404", ask("ghost@iiitb", DA, 200, 4321), 404)
check("unknown requestee -> 404", ask(MEERA, "ghost@iiitb", 200, 4321), 404)
check("wrong requester pin -> 401", ask(MEERA, DA, 200, 1111), 401)
check("request of 0 -> 422", ask(MEERA, DA, 0, 4321), 422)
check("request above 999999 -> 422", ask(MEERA, DA, 1000000, 4321), 422)
check("request with a 3 digit pin -> 422", ask(MEERA, DA, 200, 123), 422)
check("da sees 1 pending request", get("/request/pending/" + DA), 200,
      lambda d: len(d) == 1 and d[0]["id"] == 1)
check("the pending request holds the right details", get("/request/pending/" + DA), 200,
      lambda d: d[0]["Requester"] == MEERA and d[0]["Requestee"] == DA
      and d[0]["Transfer Amount"] == 200 and d[0]["Status"] == "Pending")
check("meera has no pending requests (empty list)", get("/request/pending/" + MEERA), 200,
      lambda d: d == [])
check("pending for an unknown user -> 404", get("/request/pending/ghost@iiitb"), 404)
check("accept with a wrong pin -> 401", act(1, "accept", 1111), 401)
check("an invalid action -> 400", act(1, "dance", 5678), 400)
check("unknown request id -> 404", act(99, "accept", 5678), 404)
check("action missing -> 422", post("/requests/action", params={"id": 1, "pin_code": 5678}), 422)
check("request id that is not a number -> 422", act("abc", "accept", 5678), 422)
check("meera makes a second request (100)", ask(MEERA, DA, 100, 4321), 200, lambda d: d["id"] == 2)
check("da declines request 2", act(2, "decline", 5678), 200, lambda d: d["message"] == "Request Declined")
check("declining moved no money: da still has 120000", balance(DA, 5678), 200,
      lambda d: d["Account Balance"] == 120000)
check("declining request 2 again -> 400", act(2, "decline", 5678), 400)
check("meera asks nnp for 10 (request 3)", ask(MEERA, NNP, 10, 4321), 200, lambda d: d["id"] == 3)
check("nnp cannot accept: spending limit reached -> 400", act(3, "accept", 1234), 400)
check("request 3 is still pending after the failure", get("/request/pending/" + NNP), 200,
      lambda d: len(d) == 1 and d[0]["id"] == 3)
check("nnp declines request 3", act(3, "decline", 1234), 200)
check("da accepts request 1", act(1, "accept", 5678), 200,
      lambda d: d["id"] == 3 and d["Sender Upi Id"] == DA and d["Receiver Upi Id"] == MEERA
      and d["Transfer Amount"] == 200)
check("accepting request 1 again -> 400", act(1, "accept", 5678), 400)
check("meera now has 5200", balance(MEERA, 4321), 200, lambda d: d["Account Balance"] == 5200)
check("accepting counted towards da's spending limit", limit(DA, 5678), 200,
      lambda d: d["Amount Spent Today"] == 200 and d["Remaining Limit"] == 99800)

print("\n--- 8. Searching transactions (3 exist so far) ---")
check("no filter returns all 3", get("/transactions/query"), 200, lambda d: len(d) == 3)
check("every transaction has an id, a date and a comment", get("/transactions/query"), 200,
      lambda d: all("id" in t and "Date" in t and "Comment" in t for t in d))
check("the first transaction is recorded correctly", get("/transactions/query", params={"upi_id1": NNP}), 200,
      lambda d: d[0]["Comment"] == "Transferred 500 from Navaneetha to Abhinav"
      and d[0]["Date"].startswith(today_str) and len(d[0]["Date"]) == 19)
check("upi_id1 = nnp -> 2", get("/transactions/query", params={"upi_id1": NNP}), 200, lambda d: len(d) == 2)
check("upi_id1 = meera -> 1", get("/transactions/query", params={"upi_id1": MEERA}), 200, lambda d: len(d) == 1)
check("upi_id1 = da and upi_id2 = nnp -> 2",
      get("/transactions/query", params={"upi_id1": DA, "upi_id2": NNP}), 200, lambda d: len(d) == 2)
check("upi_id1 = meera and upi_id2 = nnp -> 0",
      get("/transactions/query", params={"upi_id1": MEERA, "upi_id2": NNP}), 200, lambda d: len(d) == 0)
check("amount above 500 -> only the 99500 payment",
      get("/transactions/query", params={"Transfer_amount_above": 500}), 200,
      lambda d: len(d) == 1 and d[0]["Transfer Amount"] == 99500)
check("amount below 500 -> only the 200 payment",
      get("/transactions/query", params={"Transfer_amount_below": 500}), 200,
      lambda d: len(d) == 1 and d[0]["Transfer Amount"] == 200)
check("da with amount above 1000 -> 1",
      get("/transactions/query", params={"upi_id1": DA, "Transfer_amount_above": 1000}), 200, lambda d: len(d) == 1)
check("nnp with amount below 1000 -> 1",
      get("/transactions/query", params={"upi_id1": NNP, "Transfer_amount_below": 1000}), 200, lambda d: len(d) == 1)
check("amount between 100 and 1000 -> 2",
      get("/transactions/query", params={"Transfer_amount_above": 100, "Transfer_amount_below": 1000}), 200,
      lambda d: len(d) == 2)
check("an unknown user gives an empty list", get("/transactions/query", params={"upi_id1": "ghost@iiitb"}), 200,
      lambda d: d == [])
check("dates between yesterday and tomorrow -> 3",
      get("/transactions/query", params={"Date_after": yesterday, "Date_before": tomorrow}), 200,
      lambda d: len(d) == 3)
check("Date_before tomorrow -> 3", get("/transactions/query", params={"Date_before": tomorrow}), 200,
      lambda d: len(d) == 3)
check("Date_before today -> 0 (today itself is not before today)",
      get("/transactions/query", params={"Date_before": today_str}), 200, lambda d: len(d) == 0)
check("Date_after yesterday -> 3", get("/transactions/query", params={"Date_after": yesterday}), 200,
      lambda d: len(d) == 3)
check("Date_after today -> 0", get("/transactions/query", params={"Date_after": today_str}), 200,
      lambda d: len(d) == 0)
check("a date that is not YYYY-MM-DD -> 400",
      get("/transactions/query", params={"Date_before": "not-a-date"}), 400)
check("Date_after that is not a date -> 400",
      get("/transactions/query", params={"Date_after": "31-12-2026"}), 400)

print("\n--- 9. Admin reversal (one per day) ---")
check("reverse without a role -> 401", post("/transaction/reverse", params={"transaction_id": 1}), 401)
check("reverse as User -> 403", post("/transaction/reverse", headers=USR, params={"transaction_id": 1}), 403)
check("reverse an unknown transaction -> 404",
      post("/transaction/reverse", headers=ADMIN, params={"transaction_id": 99}), 404)
check("reverse with the role 'admin' in lowercase -> 401",
      post("/transaction/reverse", headers={"X-Role": "admin"}, params={"transaction_id": 1}), 401)
check("reverse without a transaction_id -> 422", post("/transaction/reverse", headers=ADMIN), 422)
check("admin reverses transaction 1 (500 from nnp to da)",
      post("/transaction/reverse", headers=ADMIN, params={"transaction_id": 1}), 200,
      lambda d: d["id"] == 4 and d["Is Reversal"] is True and d["Sender Upi Id"] == DA
      and d["Receiver Upi Id"] == NNP and d["Transfer Amount"] == 500 and "#1" in d["Comment"])
check("nnp got the 500 back", balance(NNP, 1234), 200, lambda d: d["Account Balance"] == 120500)
check("da gave the 500 back", balance(DA, 5678), 200, lambda d: d["Account Balance"] == 119300)
check("the reversal also gave nnp 500 of the daily limit back", limit(NNP, 1234), 200,
      lambda d: d["Amount Spent Today"] == 99500 and d["Remaining Limit"] == 500)
check("a second reversal today -> 400 (daily limit)",
      post("/transaction/reverse", headers=ADMIN, params={"transaction_id": 2}), 400)
check("reversing transaction 1 again -> 400",
      post("/transaction/reverse", headers=ADMIN, params={"transaction_id": 1}), 400)
check("the reversal shows up in the transaction list", get("/transactions/query"), 200,
      lambda d: len(d) == 4)

print("\n--- 10. Changing the pin (max 2 changes) ---")
check("pin change for an unknown user -> 404", change_pin("ghost@iiitb", MEERA_PHONE, 4321, 5555), 404)
check("pin change with a wrong phone number -> 401", change_pin(MEERA, 1234567890, 4321, 5555), 401)
check("pin change with a wrong old pin -> 401", change_pin(MEERA, MEERA_PHONE, 1111, 5555), 401)
check("new pin same as old -> 409", change_pin(MEERA, MEERA_PHONE, 4321, 4321), 409)
check("new pin out of range (999) -> 400", change_pin(MEERA, MEERA_PHONE, 4321, 999), 400)
check("a parameter missing -> 422",
      patch("/user/pin", params={"upi_id": MEERA, "phone_number": MEERA_PHONE, "old_pin": 4321}), 422)
check("first change 4321 -> 5555", change_pin(MEERA, MEERA_PHONE, 4321, 5555), 200)
check("the old pin stops working", balance(MEERA, 4321), 401)
check("the new pin works", balance(MEERA, 5555), 200)
check("second change 5555 -> 6666", change_pin(MEERA, MEERA_PHONE, 5555, 6666), 200)
check("third change -> 400 (maximum reached)", change_pin(MEERA, MEERA_PHONE, 6666, 7777), 400)
check("the pin is still 6666", balance(MEERA, 6666), 200)

print("\n--- 11. Deleting users ---")
temp = {"Name": "Temp User", "phone_number": 9000000001, "Upi_id": "temp@iiitb", "Pin_code": 1111}
check("create a temporary user", post("/user/create", temp), 200)
check("temp asks da for 50", ask("temp@iiitb", DA, 50, 1111), 200, lambda d: d["id"] == 4)
check("da sees that pending request", get("/request/pending/" + DA), 200, lambda d: len(d) == 1)
check("delete an unknown user -> 404",
      delete("/user/delete", params={"upi_id": "ghost@iiitb", "phone_number": 9000000001, "pin_code": 1111}), 404)
check("delete with a wrong phone number -> 401",
      delete("/user/delete", params={"upi_id": "temp@iiitb", "phone_number": 9999999999, "pin_code": 1111}), 401)
check("delete with a wrong pin -> 401",
      delete("/user/delete", params={"upi_id": "temp@iiitb", "phone_number": 9000000001, "pin_code": 2222}), 401)
check("delete meera while she has money -> 409",
      delete("/user/delete", params={"upi_id": MEERA, "phone_number": MEERA_PHONE, "pin_code": 6666}), 409)
check("delete temp (balance 0)",
      delete("/user/delete", params={"upi_id": "temp@iiitb", "phone_number": 9000000001, "pin_code": 1111}), 200)
check("temp is gone", balance("temp@iiitb", 1111), 404)
check("temp's pending request to da was declined", get("/request/pending/" + DA), 200, lambda d: d == [])
check("the same Upi id and phone can be used again after deletion", post("/user/create", temp), 200)
check("delete with a parameter missing -> 422", delete("/user/delete", params={"upi_id": "temp@iiitb"}), 422)
check("delete with a phone number that is not a number -> 422",
      delete("/user/delete", params={"upi_id": "temp@iiitb", "phone_number": "abc", "pin_code": 1111}), 422)
check("delete the re-created temp",
      delete("/user/delete", params={"upi_id": "temp@iiitb", "phone_number": 9000000001, "pin_code": 1111}), 200)

print("\n--- 12. Final balances ---")
check("nnp", balance(NNP, 1234), 200, lambda d: d["Account Balance"] == 120500)
check("da", balance(DA, 5678), 200, lambda d: d["Account Balance"] == 119300)
check("meera", balance(MEERA, 6666), 200, lambda d: d["Account Balance"] == 5200)

print("\n--- 13. Sending everything you have ---")
edge = {"Name": "Edge Case", "phone_number": 9000000005, "Upi_id": "edge@iiitb", "Pin_code": 1357}
check("create edge", post("/user/create", edge), 200)
check("admin gives edge 100", deposit("edge@iiitb", 100, ADMIN), 200)
check("edge sends exactly 100 (everything)", pay("edge@iiitb", DA, 100, 1357), 200, lambda d: d["id"] == 5)
check("edge now has 0", balance("edge@iiitb", 1357), 200, lambda d: d["Account Balance"] == 0)
check("one more rupee -> 400 (nothing left)", pay("edge@iiitb", DA, 1, 1357), 400)
check("the failed send did not count as spending", limit("edge@iiitb", 1357), 200,
      lambda d: d["Amount Spent Today"] == 100)
check("delete edge (balance 0)",
      delete("/user/delete", params={"upi_id": "edge@iiitb", "phone_number": 9000000005, "pin_code": 1357}), 200)

print("\n--- 14. One payment above the daily limit ---")
rich = {"Name": "Rich Person", "phone_number": 9000000006, "Upi_id": "rich@iiitb", "Pin_code": 2222}
check("create rich", post("/user/create", rich), 200)
check("admin gives rich 150000", deposit("rich@iiitb", 150000, ADMIN), 200)
check("a single payment of 100001 -> 400 even with enough money", pay("rich@iiitb", DA, 100001, 2222), 400)
check("the failed payment did not count as spending", limit("rich@iiitb", 2222), 200,
      lambda d: d["Amount Spent Today"] == 0)
check("a payment of exactly 100000 works", pay("rich@iiitb", DA, 100000, 2222), 200, lambda d: d["id"] == 6)
check("limit is now used up", limit("rich@iiitb", 2222), 200, lambda d: d["Remaining Limit"] == 0)
check("rich still has 50000", balance("rich@iiitb", 2222), 200, lambda d: d["Account Balance"] == 50000)

print("\n--- 15. Requests: not enough money, and upper/lower case actions ---")
poor = {"Name": "Poor Person", "phone_number": 9000000007, "Upi_id": "poor@iiitb", "Pin_code": 3579}
check("create poor", post("/user/create", poor), 200)
check("da asks poor for 100", ask(DA, "poor@iiitb", 100, 5678), 200, lambda d: d["id"] == 5)
check("poor accepts ('ACCEPT' in capitals) but has no money -> 400", act(5, "ACCEPT", 3579), 400)
check("the request is still pending", get("/request/pending/poor@iiitb"), 200,
      lambda d: len(d) == 1 and d[0]["id"] == 5 and d[0]["Status"] == "Pending")
check("poor declines ('Decline' in mixed case)", act(5, "Decline", 3579), 200)
check("da asks poor for 100 again", ask(DA, "poor@iiitb", 100, 5678), 200, lambda d: d["id"] == 6)
check("admin gives poor 100", deposit("poor@iiitb", 100, ADMIN), 200)
check("poor accepts ('Accept' in mixed case)", act(6, "Accept", 3579), 200,
      lambda d: d["id"] == 7 and d["Sender Upi Id"] == "poor@iiitb" and d["Receiver Upi Id"] == DA)
check("poor has 0 and 100 counted as spending", limit("poor@iiitb", 3579), 200,
      lambda d: d["Amount Spent Today"] == 100 and d["Remaining Limit"] == 99900)
check("delete poor (balance 0)",
      delete("/user/delete", params={"upi_id": "poor@iiitb", "phone_number": 9000000007, "pin_code": 3579}), 200)

print("\n--- 16. Smallest and largest allowed values ---")
b20 = "b" * 20
check("Upi id of exactly 20 characters, smallest phone and pin",
      post("/user/create", {"Name": "Low", "phone_number": 1000000000, "Upi_id": b20, "Pin_code": 1000}), 200)
check("shortest Upi id, largest phone and pin",
      post("/user/create", {"Name": "High", "phone_number": 9999999999, "Upi_id": "c", "Pin_code": 999999}), 200)
check("the 20 character user can be used", balance(b20, 1000), 200, lambda d: d["Account Balance"] == 0)
check("the 6 digit pin works", balance("c", 999999), 200, lambda d: d["Account Balance"] == 0)
check("delete the 20 character user",
      delete("/user/delete", params={"upi_id": b20, "phone_number": 1000000000, "pin_code": 1000}), 200)
check("delete the other one",
      delete("/user/delete", params={"upi_id": "c", "phone_number": 9999999999, "pin_code": 999999}), 200)

print("\n--- 17. Pin changes: edges ---")
pinuser = {"Name": "Pin User", "phone_number": 9000000004, "Upi_id": "pinuser@iiitb", "Pin_code": 1500}
check("create pinuser", post("/user/create", pinuser), 200)
check("a failed attempt (wrong phone) -> 401", change_pin("pinuser@iiitb", 1111111111, 1500, 2000), 401)
check("new pin that is not a number -> 422", change_pin("pinuser@iiitb", 9000000004, 1500, "abc"), 422)
check("new pin with 7 digits -> 400", change_pin("pinuser@iiitb", 9000000004, 1500, 1000000), 400)
check("change to the smallest pin (1000)", change_pin("pinuser@iiitb", 9000000004, 1500, 1000), 200)
check("the pin 1000 works", balance("pinuser@iiitb", 1000), 200)
check("change to the largest pin (999999): failed attempts did not use up a change",
      change_pin("pinuser@iiitb", 9000000004, 1000, 999999), 200)
check("a third change -> 400", change_pin("pinuser@iiitb", 9000000004, 999999, 5000), 400)
check("delete pinuser with the latest pin",
      delete("/user/delete", params={"upi_id": "pinuser@iiitb", "phone_number": 9000000004, "pin_code": 999999}), 200)

print("\n--- 18. A whole life of an account ---")
life = {"Name": "Life Cycle", "phone_number": 9000000002, "Upi_id": "life@iiitb", "Pin_code": 2468}
check("create", post("/user/create", life), 200)
check("deposit 1000", deposit("life@iiitb", 1000, ADMIN), 200)
check("balance is 1000", balance("life@iiitb", 2468), 200, lambda d: d["Account Balance"] == 1000)
check("send all 1000 to da", pay("life@iiitb", DA, 1000, 2468), 200, lambda d: d["id"] == 8)
check("balance is 0", balance("life@iiitb", 2468), 200, lambda d: d["Account Balance"] == 0)
check("delete",
      delete("/user/delete", params={"upi_id": "life@iiitb", "phone_number": 9000000002, "pin_code": 2468}), 200)
check("the account is gone", balance("life@iiitb", 2468), 404)
check("its payment is still in the history", get("/transactions/query", params={"upi_id1": "life@iiitb"}), 200,
      lambda d: len(d) == 1 and d[0]["Transfer Amount"] == 1000)

print("\n--- 19. Totals ---")
all_tx = get("/transactions/query").json()
check_value("8 transactions in total", len(all_tx), 8)
check_value("exactly 1 of them is a reversal", len([t for t in all_tx if t.get("Is Reversal")]), 1)
check_value("transaction ids are 1 to 8 with no repeats", sorted(t["id"] for t in all_tx), list(range(1, 9)))
total = (balance(NNP, 1234).json()["Account Balance"] + balance(DA, 5678).json()["Account Balance"]
         + balance(MEERA, 6666).json()["Account Balance"] + balance("rich@iiitb", 2222).json()["Account Balance"])
check_value("no money was created or lost (40000 starting + 356200 deposited)", total, 396200)

print("\nPassed: " + str(passed) + "   Failed: " + str(failed))
print("Now do the restart test by hand: stop the server, start it, call GET /transactions/query and GET /user/balance.")
sys.exit(1 if failed > 0 else 0)