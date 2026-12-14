import os
import json

from typing import Literal
from datetime import date, datetime
from fastapi import Depends,FastAPI, Header , HTTPException
from pydantic import BaseModel, Field

MAX_PASSWORD_CHANGES = 2
MAX_REVERSE = 1
MAX_SPENDING_LIMIT = 100000

app = FastAPI(title="UPI ID API")


# ========== STORAGE ==========
DATA_FOLDER = os.environ.get("UPI_DATA",os.path.dirname(os.path.abspath(__file__)))
USER_FILE = os.path.join(DATA_FOLDER,"users.json")
TRANSACTIONS_FILE = os.path.join(DATA_FOLDER,"transactions.json")
REQUEST_FILE = os.path.join(DATA_FOLDER,"requests.json")

# startup data
STARTER_USERS =[
                {"id":1,"Name":"Navaneetha","Phone Number":9181478045,"Account Balance":20000,"Upi id":"nnp@iiitb","Pin Code": 1234,"Amount Spent Today": 0,"Last Spend Date":None,"Pin Code Changes":0},
                {"id":2,"Name":"Abhinav","Phone Number":9191931460,"Account Balance":20000,"Upi id":"da@iiitb","Pin Code":5678,"Amount Spent Today": 0,"Last Spend Date":None,"Pin Code Changes":0}
                ]


# load and save functions

def save_data(path,data):
    temp_path = path + ".tmp"
    with open(temp_path,"w",encoding="utf-8") as file:
        json.dump(data,file,indent=2,ensure_ascii=False)
    os.replace(temp_path,path)

def load_data(path,starter):
    if not os.path.exists(path):
        starting_list = []
        for item in starter:
            starting_list.append(dict(item))
        save_data(path,starting_list)
        return starting_list
    with open(path,"r",encoding="utf-8") as file:
        return json.load(file)

# initial load of data from disk

Users = load_data(USER_FILE,STARTER_USERS)
Transactions = load_data(TRANSACTIONS_FILE,[])
Requests = load_data(REQUEST_FILE,[])

# ========== MODELS ==========

class User(BaseModel):
    Name: str = Field(min_length=1,max_length=100, examples=["Yo"])
    phone_number: int = Field(ge=10**9,le=10**10-1,examples=[9912345678])
    Upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id"])
    Pin_code: int = Field(ge =1000,le=999999,examples=[123456])

class User_transaction(BaseModel):
    From_upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id@iiitb"])
    To_upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id@iiitb"])
    Transfer_amount: int= Field(gt=0,le=999999,examples=[1])
    Pin_code_sender: int= Field(ge=1000,le=999999,examples=[1234])

class Transaction_query(BaseModel):
    upi_id1: str |None = Field(default=None)
    upi_id2: str |None=  Field(default=None)
    Transfer_amount_above: int | None=Field(default=None)
    Transfer_amount_below: int | None=Field(default=None)
    Date_before:str|None=Field(default=None)
    Date_after:str|None = Field(default=None)

class User_Request(BaseModel):
    Requester_upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id@iiitb"])
    Requestee_upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id@iiitb"])
    Transfer_amount: int= Field(gt=0,le=999999,examples=[1])
    Pin_code_requester: int= Field(ge=1000,le=999999,examples=[1234])

class Admin_transaction(BaseModel):
    upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id@iiitb"])
    Transfer_amount:int = Field(gt=0,le=999999,examples=[1])

# ========== HELPER FUNCTIONS ==========

def check_role(x_role,allowed):
    if x_role not in ("User","Admin"):
        raise HTTPException(status_code=401,detail="Send the header X-Role with the value User or Admin")
    if x_role not in allowed:
        raise HTTPException(status_code=403,detail="The role '"+ x_role+"' is not allowed to do this")

def find_user(upi_id):
    for user in Users:
        if user["Upi id"] == upi_id:
            return user
    return None

def spending_limit_checker(user):
    Date_today=date.today().isoformat()
    if(Date_today!=user.get("Last Spend Date")):
        user["Last Spend Date"] = Date_today
        user["Amount Spent Today"] = 0
    save_data(USER_FILE,Users)
    return user.get("Amount Spent Today",0)

def edit_spending_limit(sender,Transfer_amount):
    sender["Amount Spent Today"] =sender.get("Amount Spent Today",0)+ Transfer_amount

def move_money(sender,receiver,Transfer_amount):
    #move the money
    if sender.get("Account Balance",0) < Transfer_amount:
        raise HTTPException(status_code=400,detail="Insufficient Account Balance")
    sender["Account Balance"] -= Transfer_amount
    receiver["Account Balance"] += Transfer_amount

    #record the transaction, with the time it happened
    new_transaction = {
        "id": max([Transaction.get("id",0) for Transaction in Transactions], default=0) + 1,
        "Sender Upi Id": sender["Upi id"],
        "Receiver Upi Id": receiver["Upi id"],
        "Transfer Amount": Transfer_amount,
        "Date": datetime.now().isoformat(timespec="seconds"),
        "Comment": f"Transferred {Transfer_amount} from {sender['Name']} to {receiver['Name']}",
    }
    Transactions.append(new_transaction)
    save_data(TRANSACTIONS_FILE, Transactions)
    return new_transaction

# ========== SYSTEM ROUTES ==========

@app.get("/health",tags=["system"], summary="server integrity")
def system_health():
    return {"status":"ok"}

@app.get("/about",tags=["system"],summary="About the API")
def about_app():
    return {"About":"UPI ID API: create users, send and request money, query transactions, admin deposits and reversals"}

# ========== USER ROUTES ==========

@app.post("/user/create",tags=["Users"])
def user_create(body:User):
    if find_user(body.Upi_id) is not None:
        raise HTTPException(status_code=400,detail="User Upi Id already Exists")
    for user in Users:
        if user["Phone Number"]==body.phone_number:
            raise HTTPException(status_code=400,detail="User with this Phone Number Already Exists")

    new_user = {
        "id": max([user.get("id",0) for user in Users], default=0) + 1,
        "Name": body.Name,
        "Phone Number": body.phone_number,
        "Account Balance": 0,
        "Upi id": body.Upi_id,
        "Pin Code": body.Pin_code,
        "Amount Spent Today": 0,
        "Last Spend Date": None,
        "Pin Code Changes":0
        }
    Users.append(new_user)
    save_data(USER_FILE,Users)
    return {"message" : f"User with name {body.Name} and Upi id {body.Upi_id} created"}

@app.get("/user/balance",tags=["Users"])
def Account_balance(upi_id: str,pincode:int):
    user = find_user(upi_id)
    if user is None:
        raise HTTPException(status_code=404,detail="User not Found")
    if user["Pin Code"] != pincode:
        raise HTTPException(status_code=401,detail="Incorrect Pin Code")
    return {"Account Balance":user["Account Balance"]}

@app.get("/user/limit",tags=["Users"])
def Limit_checker(upi_id:str,pincode:int):
    user = find_user(upi_id)
    if user is None:
        raise HTTPException(status_code=404,detail="User not Found")
    if user["Pin Code"] != pincode:
        raise HTTPException(status_code=401,detail="Incorrect Pin Code")
    spending_limit =spending_limit_checker(user)
    return {"Amount Spent Today": spending_limit,
            "Remaining Limit": MAX_SPENDING_LIMIT-spending_limit}

@app.patch("/user/pin",tags=["Users"])
def change_pin(upi_id: str, phone_number: int, old_pin: int, new_pin: int):
    user= find_user(upi_id)
    if user is None:
        raise HTTPException(status_code=404,detail="User not found")
    if user["Phone Number"] != phone_number:
        raise HTTPException(status_code=401,detail="Incorrect Phone Number")
    if user["Pin Code"] != old_pin:
        raise HTTPException(status_code=401,detail="Incorrect Old Pin Code")
    if user.get("Pin Code Changes",0) >= MAX_PASSWORD_CHANGES:
        raise HTTPException(status_code=400,detail="Max Password Changes")
    if new_pin < 1000 or new_pin > 999999:
        raise HTTPException(status_code=400,detail="New Pin Code must be between 1000 and 999999")
    if new_pin == old_pin:
        raise HTTPException(status_code=409,detail="New Pin Code cannot be the same as the old Pin Code")
    user["Pin Code"] = new_pin
    user["Pin Code Changes"] =user.get("Pin Code Changes",0)+1
    save_data(USER_FILE, Users)
    return {"message": "Pin code changed successfully"}

@app.delete("/user/delete",tags=["Users"])
def delete_user(upi_id: str, phone_number: int, pin_code: int):
    user = find_user(upi_id)
    if user is None:
        raise HTTPException(status_code=404,detail="User not found")
    if user["Phone Number"] != phone_number:
        raise HTTPException(status_code=401,detail="Incorrect Phone Number")
    if user["Pin Code"] != pin_code:
        raise HTTPException(status_code=401,detail="Incorrect Pin Code")
    if user["Account Balance"] != 0:
        raise HTTPException(status_code=409,detail="Cannot delete user with non-zero account balance")
    for request in Requests:
        if (request["Requester"] == upi_id or request["Requestee"] == upi_id) and request["Status"] == "Pending":
            request["Status"] = "Declined"
    save_data(REQUEST_FILE, Requests)
    Users.remove(user)
    save_data(USER_FILE, Users)
    return {"message": "User deleted successfully"}

# ========== TRANSACTION ROUTES ==========

@app.post("/transactions/process",tags=["Transactions"])
def transaction(body:User_transaction):
    if body.From_upi_id == body.To_upi_id:
        raise HTTPException(status_code=400,detail = "cannot transfer money to yourself")

    receiver = find_user(body.To_upi_id)
    sender = find_user(body.From_upi_id)

    if receiver is None:
        raise HTTPException(status_code=404,detail="Receiver Upi Id not Found")
    if sender is None:
        raise HTTPException(status_code=404,detail="Sender Upi Id not Found")
    if sender["Pin Code"] != body.Pin_code_sender:
        raise HTTPException(status_code=401,detail="Incorrect Pin Code")
    if sender["Account Balance"] < body.Transfer_amount:
        raise HTTPException(status_code=400,detail="Not Enough Account Balance")

    spent_today =spending_limit_checker(sender)
    if(spent_today+body.Transfer_amount > MAX_SPENDING_LIMIT):
        raise HTTPException(status_code=400,detail="Sender Spending Limit Exceeded")
    new_tx = move_money(sender,receiver,body.Transfer_amount)
    edit_spending_limit(sender,body.Transfer_amount)
    save_data(USER_FILE, Users)
    return new_tx

@app.get("/transactions/query", tags=["Transactions"])
def query_transactions(body: Transaction_query = Depends()):
    results = []

    for value in (body.Date_before, body.Date_after):
        if value is not None:
            try:
                date.fromisoformat(value)
            except ValueError:
                raise HTTPException(status_code=400,detail="Dates must be in YYYY-MM-DD format")

    for t in Transactions:
        if body.upi_id1 is not None:
            if t["Sender Upi Id"] != body.upi_id1 and t["Receiver Upi Id"] != body.upi_id1:
                continue

        if body.upi_id2 is not None:
            if t["Sender Upi Id"] != body.upi_id2 and t["Receiver Upi Id"] != body.upi_id2:
                continue

        if body.Transfer_amount_above is not None:
            if t["Transfer Amount"] <= body.Transfer_amount_above:
                continue

        if body.Transfer_amount_below is not None:
            if t["Transfer Amount"] >= body.Transfer_amount_below:
                continue

        if body.Date_before is not None:
            if (t.get("Date")or "") [:10]>= body.Date_before:
                continue

        if body.Date_after is not None:
            if (t.get("Date")or "")[:10] <= body.Date_after:
                continue

        results.append(t)

    return results

# ========== REQUEST ROUTES ==========

@app.post("/requests/process",tags=["Requests"])
def create_request(body: User_Request):
    if body.Requester_upi_id == body.Requestee_upi_id:
        raise HTTPException(status_code=400,detail="Requester and Requestee cannot be the same")
    Requester = find_user(body.Requester_upi_id)
    Requestee = find_user(body.Requestee_upi_id)

    if Requester is None:
        raise HTTPException(status_code=404,detail="Requester Upi Id not found")
    if Requestee is None:
        raise HTTPException(status_code=404,detail="Requestee Upi Id not found")
    if Requester["Pin Code"] != body.Pin_code_requester:
        raise HTTPException(status_code=401, detail="Incorrect Pin Code")

    new_request = {
        "id": max([request.get("id", 0) for request in Requests], default=0) + 1,
        "Requester": body.Requester_upi_id,
        "Requestee": body.Requestee_upi_id,
        "Transfer Amount": body.Transfer_amount,
        "Status": "Pending"
    }
    Requests.append(new_request)
    save_data(REQUEST_FILE, Requests)
    return new_request

@app.get("/requests/pending/{upi_id}", tags=["Requests"])
def view_pending_requests(upi_id: str):
    pending = []
    if find_user(upi_id) is None:
        raise HTTPException(status_code=404,detail="upi id not found")
    for request in Requests:
        if request["Requestee"] == upi_id and request["Status"] == "Pending":
            pending.append(request)
    return pending

@app.post("/requests/action", tags=["Requests"])
def request_action(id: int, action: Literal["Accept", "Decline"], pin_code: int):
    id_found = False
    for request in Requests:
        if request["id"] == id:
            id_found = True
            if request["Status"] != "Pending":
                raise HTTPException(status_code=400, detail="Request already processed")
            Requester = find_user(request["Requester"])
            Requestee = find_user(request["Requestee"])
            if Requester is None:
                raise HTTPException(status_code=400, detail="Requester User Id not found")
            if Requestee is None:
                raise HTTPException(status_code=400, detail="Requestee User Id not found")
            if Requestee["Pin Code"] != pin_code:
                raise HTTPException(status_code=401, detail="Incorrect Pin Code")

            if action == "Accept":
                spent_today = spending_limit_checker(Requestee)
                if spent_today + request["Transfer Amount"] > MAX_SPENDING_LIMIT:
                    raise HTTPException(status_code=400, detail="Spending Limit Exceeded")
                Transaction_receipt = move_money(Requestee, Requester, request["Transfer Amount"])
                edit_spending_limit(Requestee, request["Transfer Amount"])
                request["Status"] = "Accepted"
                save_data(REQUEST_FILE, Requests)
                save_data(USER_FILE, Users)
                return Transaction_receipt
            else:  # decline
                request["Status"] = "Declined"
                save_data(REQUEST_FILE, Requests)
                return {"message": "Request Declined"}
    if not id_found:
        raise HTTPException(status_code=404, detail="Request Id not found")

# ========== ADMIN ROUTES ==========

@app.patch("/users/deposit",tags=["Admin"])
def deposit(body:Admin_transaction,x_role: str | None = Header(default=None)):
    check_role(x_role, ("Admin",))
    receiver = find_user(body.upi_id)
    if receiver is None:
        raise HTTPException(status_code = 404,detail="User Not Found")
    if body.Transfer_amount <=0:
        raise HTTPException(status_code=400,detail="Amount cannot be negative")
    receiver["Account Balance"] += body.Transfer_amount
    save_data(USER_FILE,Users)
    return {
        "message": f"Deposited {body.Transfer_amount} to {body.upi_id}",
        "Account Balance": receiver["Account Balance"]
    }

@app.post("/transactions/reverse", tags=["Admin"])
def reverse_transaction(transaction_id: int, x_role: str | None = Header(default=None)):
    check_role(x_role, ("Admin",))

    # 1. Check if the 1 Admin already used their daily reversal today
    date_today = date.today().isoformat()
    reversals_today = sum(
        1 for t in Transactions
        if t.get("Is Reversal") and (t.get("Date") or "")[:10] == date_today
    )
    if reversals_today >= MAX_REVERSE:
        raise HTTPException(status_code=400, detail="Admin daily reversal limit reached")

    # 2. Find the original transaction
    target_tx = None
    for t in Transactions:
        if t["id"] == transaction_id:
            target_tx = t
            break

    if target_tx is None:
        raise HTTPException(status_code=404, detail="Transaction ID not found")

    if target_tx.get("Reversed", False):
        raise HTTPException(status_code=400, detail="Transaction has already been reversed")

    if target_tx.get("Is Reversal", False):
        raise HTTPException(status_code=400, detail="Cannot reverse a reversal transaction")

    # 3. Look up original sender and receiver
    sender = find_user(target_tx["Sender Upi Id"])
    receiver = find_user(target_tx["Receiver Upi Id"])

    if sender is None or receiver is None:
        raise HTTPException(status_code=404, detail="Sender or Receiver account no longer exists")

    # 4. Ensure receiver still has enough balance to return the funds
    amount = target_tx["Transfer Amount"]
    if receiver["Account Balance"] < amount:
        raise HTTPException(status_code=400, detail="Receiver has insufficient balance to reverse this transaction")

    # 5. Move money back & record the reversal
    reversal_tx = move_money(receiver, sender, amount)
    reversal_tx["Comment"] = f"Admin reversal of Transaction #{transaction_id}"
    reversal_tx["Is Reversal"] = True

    # give the sender back today's spending limit if the original payment was made today
    if (target_tx.get("Date") or "")[:10] == date_today and sender.get("Last Spend Date") == date_today:
        sender["Amount Spent Today"] = max(0, sender.get("Amount Spent Today",0) - amount)

    target_tx["Reversed"] = True

    save_data(USER_FILE, Users)
    save_data(TRANSACTIONS_FILE, Transactions)
    return reversal_tx