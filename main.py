import os
import json


from fastapi import FastAPI, Header , HTTPException
from darkui import dark_mode
from pydantic import BaseModel, Field

app = FastAPI(title="UPI ID API", docs_url=None)

dark_mode(app)

MAX_REVERSE = 1
#STORAGE
DATA_FOLDER = os.environ.get("UPI_DATA",os.path.dirname(os.path.abspath(__file__)))
USER_FILE = os.path.join(DATA_FOLDER,"users.json")
TRANSACTIONS_FILE = os.path.join(DATA_FOLDER,"transactions.json")
REQUEST_FILE = os.path.join(DATA_FOLDER,"requests.json")

#startup data
STARTER_USERS =[
                {"id":1,"Name":"Navaneetha","Phone Number":9181478045,"Account Balance":20000,"Upi id":"nnp@iiitb","Pin Code": 1234}
                ]
def save_data(path,data):
    with open(path,"w",encoding="utf-8") as file:
        json.dump(data,file,indent=2,ensure_ascii=False)

#LOAD AND SAVE FUNCTIONS   
def load_data(path,starter):
    if not os.path.exists(path):
        starting_list =[]
        for item in starter:
            starting_list.append(dict(item))
        save_data(path,starting_list)
        return starting_list
    with open(path,"r",encoding="utf-8") as file:
        return json.load(file)

#INITIAL LOAD OF DATA FROM OS

User = load_data(USER_FILE,STARTER_USERS)
transactions = load_data(TRANSACTIONS_FILE,[])
requests = load_data(REQUEST_FILE,[])

#Base User Model

class User(BaseModel):
    name: str = Field(min_length=1,max_length=100, examples=["Yo"])
    phone_number: int = Field(min_length=10,max_length=10,examples=[9912345678])
    Account_balance: int = Field(min_length =1,max_length=999999,examples=[1223])
    Upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id"])
    Pin_code: int = Field(min_length =6,max_length=6,examples=[123456])

Class User_transaction(BaseModel)
    From_upi_id: str = Field(min_length=1,max_length=20,examples=["upi_id"])
    To_upi_id: 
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








































@app.post("/transaction/create",tags=["transactions"])
def transaction():


    






