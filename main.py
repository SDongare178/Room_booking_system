from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import google.oauth2.id_token
from google.auth.transport import requests
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
import starlette.status as status
import datetime
from bson import ObjectId


#connection string to out MongoDB Nosql database
uri = "mongodb+srv://sudhanshdongare178_db_user:pjZRFup5KsigUq6@cluster0.7ubbhoc.mongodb.net/?appName=Cluster0"

#create a new client and connect to the server
client = MongoClient(uri, server_api=ServerApi('1'))

#send a ping to confirm a successful conncetion to the database
try:
    client.admin.command('ping')
    print("Pinged your deployment. You successfully connected to MongoDB!")
except Exception as e:
    print(e)

#define the app that will contain all of our routing for the FastAPI
app = FastAPI()

#open up a database in MongoDB and open the collections we will need
db = client["A1-3165686"]

rooms_collection = db["rooms"]
days_collection = db["days"]
bookings_collection = db["bookings"]

#we need a request object to be able to talk to firebase for verifying user logins
firebase_request_adapter = requests.Request()

#define the static and directories
app.mount('/static', StaticFiles(directory='static'), name='static')
templates = Jinja2Templates(directory='templates')

#function that we will use to retrieve and return the document that represents this user
#by using the ID of the firebase credentials. this function assumes that the credential =s have been checked first
"""
def getUser(user_token):
    #now that we have a user token we will try and retrieve a user documenr from MongoDB, if this is not a user document 
    #we will create one for the user
    user = user_collection.find_one({'user_id': user_token['user_id']})
    if not user:
        user_dict= {
            'user_id': user_token['user_id'],
            
            'address_list': []
           
        }   
        user_collection.insert_one(user_dict)

        #retrieve the user again so we have consistency from first signup to subsequent logibs
        user = user_collection.find_one({'user_id': user_token['user_id']})

    #return the user document
    print(user)
    return user
"""
#function that we will use to validate an id_token, will return the user_token if valid, None if not 
def validateFirebaseToken(id_token):
    #if we dont have a token then return None
    if not id_token:
        return None 

    #try to validate the token if this fails with an exception then this will remain None so just return at the end 
    # if we get an exception then log the exception before returning
    user_token = None  
    try:
        user_token = google.oauth2.id_token.verify_firebase_token(id_token, firebase_request_adapter)
    except ValueError as err:
        #dump this message to the console as it will be displayed on the template use for debugging Use for debugging but if you are 
        # building for production you should handle this more graefully
        print(str(err))

    #retutn the token to the caller
    return user_token

#root of the application that will be responsible for login and logout and display the details of the user 
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    #query firebase for the requesr token we will also decide a bunch if other variables here as we will need them 
    # for rendering the template at the end We have an error_messafe there is case you want to output an error to 
    # the user in the template
    id_token = request.cookies.get('token')
    user_token = None
    

    #check if we have a valid firebase login if not return the template with empty dara as we will show the login boc
    if id_token:
        user_token = validateFirebaseToken(id_token)
    if not user_token:
        return templates.TemplateResponse('main.html', {'request': request, 'user_token': None, 'error_message': None, 'user_info': None})

    rooms = list(rooms_collection.find())#list from rooms database 
    days = list(days_collection.find()) #lidt from day database

    bookings = []
    if user_token:
        bookings = list(bookings_collection.find({"user_id": user_token["user_id"]}))  

    
    return templates.TemplateResponse("main.html", {
        "request": request,
        "user_token": user_token,
        "rooms": rooms,
        "bookings": bookings,
        "days": days
    })

    #get the user document and render the template
    

#add in a second route to show us a form for updating the name and age of the user
@app.post('/add-room', response_class=HTMLResponse)
async def addroom(request: Request, room_name: str = Form(...)):
    id_token = request.cookies.get('token')
    user_token = validateFirebaseToken(id_token)

    if not user_token:
        return RedirectResponse('/', status_code = 303)
    if rooms_collection.find_one({"name": room_name}):
        return RedirectResponse("/", status_code=303)

    rooms_collection.insert_one({
        "name": room_name,
        "owner_id": user_token["user_id"]
         })
    return RedirectResponse("/", status_code=303)
#another version of the user route but this will accept a post request and will only redirect when finished
@app.post('/book-room', response_class=RedirectResponse)
async def updateFormPost(request: Request, room_id: str =Form(...), date: str = Form(...), start_time: str = Form(...), end_time = Form(...)):
    #there should be a token Validate it and if invalid then return to /
    id_token = request.cookies.get('token')
    user_token = validateFirebaseToken(id_token)
    if not user_token:
        return RedirectResponse('/', status_code=303)
    
    
    
    day = days_collection.find_one({
        "room_id": room_id,
        "date": date
    })

    if not day:
        day_id = days_collection.insert_one({
            "room_id": room_id,
            "date": date
        }).inserted_id
    else:
        day_id = day["_id"]

    ##to avoid race condition
    bookings = bookings_collection.find({"day_id": day_id})

    for booking in bookings:
        if not(end_time <= booking["start_time"] or start_time >= booking["end_time"]):
            return RedirectResponse("/", status_code=303)        
    
    #pull the user document and we will modify he name and age and update it

    bookings_collection.insert_one({
        "day_id": day_id,
        "user_id": user_token["user_id"],
        "start_time": start_time,
        "end_time": end_time
    })



    return RedirectResponse('/', status_code=status.HTTP_302_FOUND) 


@app.post("/delete-room")
async def delete_room(request: Request, room_id: str = Form(...)):
    # Get user token
    id_token = request.cookies.get("token")
    user_token = validateFirebaseToken(id_token)

    # If not logged in
    if not user_token:
        return RedirectResponse("/", status_code=303)

    # Get room
    room = rooms_collection.find_one({"_id": ObjectId(room_id)})

    # Check ownership
    if room["owner_id"] != user_token["uid"]:
        return RedirectResponse("/", status_code=303)

    # Get all days for room
    days = list(days_collection.find({"room_id": room_id}))

    # Check if any bookings exist
    for d in days:
        if bookings_collection.find_one({"day_id": d["_id"]}):
            return RedirectResponse("/", status_code=303)

    # Delete room
    rooms_collection.delete_one({"_id": ObjectId(room_id)})

    return RedirectResponse("/", status_code=303)






##delete booking
@app.post("/delete-booking")
async def delete_booking(request: Request, booking_id: str = Form(...)):

    id_token = request.cookies.get("token")
    user_token = validateFirebaseToken(id_token)

    if not user_token:
        return RedirectResponse("/", status_code=303)

    # Delete booking using ObjectId conversion
    bookings_collection.delete_one({
        "_id": ObjectId(booking_id)
    })

    return RedirectResponse("/", status_code=303)

##edit bookings
@app.get("/edit-booking/{booking_id}", response_class=HTMLResponse)
async def edit_booking(request: Request, booking_id: str):

    id_token = request.cookies.get("token")
    user_token = validateFirebaseToken(id_token)

    if not user_token:
        return RedirectResponse("/", status_code=303)

    
    booking = bookings_collection.find_one({"_id": ObjectId(booking_id)})

    day = days_collection.find_one({"_id": booking["day_id"]})

    return templates.TemplateResponse("editBooking.html", {
        "request": request,
        "booking": booking,
        "day": day
    })

##booking udate
@app.post('/edit-booking')
async def updateFormPost(request: Request, booking_id: str =Form(...), date: str = Form(...), start_time: str = Form(...), end_time = Form(...)):
    #there should be a token Validate it and if invalid then return to /
    id_token = request.cookies.get('token')
    user_token = validateFirebaseToken(id_token)
    if not user_token:
        return RedirectResponse('/', status_code=303)
    
    booking = bookings_collection.find_one({"_id": ObjectId(booking_id)})
    day = days_collection.find_one({"_id": booking["day_id"]})

    
    new_day = days_collection.find_one({
        "room_id": day["room_id"],
        "date": date
    })

    if not new_day:
        day_id = days_collection.insert_one({
            "room_id": day["room_id"],
            "date": date
        }).inserted_id
    else:
        new_day_id = new_day["_id"]

    
    bookings = bookings_collection.find({"day_id": new_day_id})
    ##to avoid race condition
    for booking in bookings:
        if not(end_time <= booking["start_time"] or start_time >= booking["end_time"]):
            return RedirectResponse("/", status_code=303)        
    
    #pull the user document and we will modify he name and age and update it

    # UPDATE booking
    bookings_collection.update_one(
        {"_id": ObjectId(booking_id)},
        {
            "$set": {
                "day_id": new_day_id,
                "start": start_time,
                "end": end_time
            }
        }
    )

    return RedirectResponse("/", status_code=303)    