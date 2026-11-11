import os
import json


from fastapi import FastAPI, Header , HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="UPI ID API")


MAX_REVERSE = 1
#STORAGE
DATA_FOLDER = os.environ.get("UPI_DATA",os.path.dirname(os.path.abspath(__file__)))
USER_FILE = os.path.join(DATA_FOLDER,"users.json")
TRANSACTIONS_FILE = os.path.join(DATA_FOLDER,"transactions.json")
REQUEST_FILE = os.path.join(DATA_FOLDER,"requests.json")

#startup data
STARTER_USERS =[
                {"id":1,"Name":"Navaneetha","Phone Number":9181478045,"Account Balance":20000,"Upi id":"nnp@iiitb","Pin Code": 1234},
                {"id":2,"Name":"Abhinav","Phone Number":9191931460,"Account Balance":20000,"Upi id":"da@iiitb","Pin Code":5678}
                ]
def save_data(path,data):
    with open(path,"w",encoding="utf-8") as file:
        json.dump(data,file,indent=2,ensure_ascii=False)

#LOAD AND SAVE FUNCTIONS   
def load_data(path,starter):
    if not os.path.exists(path):
        starting_list = []
        for item in starter:
            starting_list.append(dict(item))
        save_data(path,starting_list)
        return starting_list
    with open(path,"r",encoding="utf-8") as file:
        return json.load(file)

#INITIAL LOAD OF DATA FROM OS

Users = load_data(USER_FILE,STARTER_USERS)
Transactions = load_data(TRANSACTIONS_FILE,[])
Requests = load_data(REQUEST_FILE,[])

#Base User Model

class User(BaseModel):
    name: str = Field(min_length=1,max_length=100, examples=["Yo"])
    phone_number: int = Field(ge=10**9,le=10**10-1,examples=[9912345678])
    Account_balance: int = Field(ge =0,le=999999,examples=[1223])
    Upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id"])
    Pin_code: int = Field(ge =1000,le=999999,examples=[123456])

class User_transaction(BaseModel):
    From_upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id@iiitb"])
    To_upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id@iiitb"])
    Transfer_amount: int= Field(ge=0,le=999999,examples=[99999])
    Pin_code_sender: int= Field(ge=1000,le=999999,examples=[1234])

#System tags
@app.get("/health",tags=["system"], summary="server integrity")
def system_health():
    return {"status":"ok"}

@app.get("/about",tags=["system"],summary="About the API")
def about_app():
    return {"About":"TODO"}

#default functions

def check_role(x_role,allowed):
    if x_role not in ("User","Admin"):
        raise HTTPException(status_code=401,detail="Send the header X-Role with the value User or Admin")
    if x_role not in allowed:
        raise HTTPException(status_code=403,detail="The role '"+ x_role+"'is not allowed to do this")


@app.post("/request",tags=["Requests"])
def request(body: User_transaction):
    if not any(user["Upi id"] == body.To_upi_id for user in Users):
        raise HTTPException(status_code=404, detail="Receiver UPI id does not exist")

    new_request = {
        "From UPI": body.From_upi_id,
        "To UPI": body.To_upi_id,
        "Transfer Amount": body.Transfer_amount,
        "Status": "Pending"
    }
    Requests.append(new_request)
    save_data(REQUEST_FILE, Requests)
    return new_request

@app.get("/request/pending/{upi_id}",tags=["Requests"])
def view_pending_requests(upi_id: str):
    pending = []
    for r in Requests:
        if r["To UPI"] == upi_id and r["Status"] == "Pending":
            pending.append(r)
    if len(pending) == 0:
        raise HTTPException(status_code=404, detail="No pending requests")
    return pending










##fix the code later
@app.post("/user",tags=["Users"])
def add_user(body:User):
    #check if user already exists
    for user in Users:
        if (user["Upi id"] == body.Upi_id) or (user["Phone Number"] == body.phone_number):
            raise HTTPException(status_code=400,detail="User with this UPI ID already exists")
    #add user to the list
    new_user = {
        "id": max([user["id"] for user in Users], default=0) + 1,
        "Name": body.name,
        "Phone Number": body.phone_number,
        "Account Balance": body.Account_balance,
        "Upi id": body.Upi_id,
        "Pin Code": body.Pin_code
    }
    Users.append(new_user)
    save_data(USER_FILE,Users)
    return new_user








































@app.post("/transaction/create",tags=["transactions"])
def transaction(body:User_transaction):
    Reciever_found = False
    Sender_found = False
    Enough_Account_Balance = False
    correct_pin_code = False
    Transaction_SucessFull = False
    if body.From_upi_id == body.To_upi_id:
        raise HTTPException(status_code=400,detail = "cannot transfer money to yourself")
    for Reciever in Users:
        if Reciever["Upi id"] == body.To_upi_id:
            Reciever_found = True
            for sender in Users:
                if sender["Upi id"] == body.From_upi_id:
                    Sender_found = True
                    if sender["Account Balance"]>=body.Transfer_amount:
                        Enough_Account_Balance = True
                        if sender["Pin Code"]==body.Pin_code_sender:
                            Correct_pin_code = True
                            Reciever["Account Balance"] += body.Transfer_amount  
                            sender["Account Balance"] -= body.Transfer_amount
                            save_data(USER_FILE, Users)
    if Transaction_SucessFull:
        new_transaction ={
            "id": 1,
            "Sender User Id": body.From_upi_id,
            "Reciever User Id": body.To_upi_id,
            "Transfer Amount": body.Transfer_amount,
            "Comment": "Transaction SuccesFull",
            }    
    else:
        new_transaction ={
            "id":1,
            "Sender User Id": body.From_upi_id,
            "Receiever User Id": body.To_upi_id,
            "Transfer Amount": body.Transfer_amount,
            "Comment": "Transaction Failed",
            }    
     
    if not Reciever_found:
        raise HTTPException(status_code=404,detail="Reciever Upi Id not Found")
    if not Sender_found:
        raise HTTPException(status_code=404,detail="Sender Upi Id not Found")
    if not Enough_Account_Balance:
        raise HTTPException(status_code=400,detail="Not Enough Account Balance")
    if not correct_pin_code:                                
        raise HTTPException(status_code=400,detail="Incorrect Pin Code") 
    return {"message":"Transaction Succesfull"}

@app.delete("/delete/user/{upi_id}",tags=["Users"])
def delete_user(upi_id: str, phone_number: int, pin_code: int):
    for user in Users:
        if ((user["Upi id"] == upi_id) and (user["Phone Number"]==phone_number) and (user["Pin Code"]==pin_code)):
            if user["Account Balance"] != 0:
                raise HTTPException(status_code=400,detail="Cannot delete user with non-zero account balance")
            Users.remove(user)
            save_data(USER_FILE, Users)
            return {"message": "User deleted successfully"}
    raise HTTPException(status_code=404,detail="User not found")


 
    
    
    






