from fastapi import FastAPI, Request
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
db = client["A1-3165686"]

rooms = db["rooms"]
days = db["days"]
bookings = db["bookings"]
#send a ping to confirm a successful conncetion to the database
try:
    client.admin.command('ping')
    print("Pinged your deployment. You successfully connected to MongoDB!")
except Exception as e:
    print(e)

#define the app that will contain all of our routing for the FastAPI
app = FastAPI()

#open up a database in MongoDB and open the collections we will need
db = client['linking-object-id']
user_collection = db['users']
address_collection = db['address']

#we need a request object to be able to talk to firebase for verifying user logins
firebase_request_adapter = requests.Request()

#define the static and directories
app.mount('/static', StaticFiles(directory='static'), name='static')
templates = Jinja2Templates(directory='templates')

#function that we will use to retrieve and return the document that represents this user
#by using the ID of the firebase credentials. this function assumes that the credential =s have been checked first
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
    error_message = 'No error here'
    user_token = None
    user = None

    #check if we have a valid firebase login if not return the template with empty dara as we will show the login boc
    user_token = validateFirebaseToken(id_token)
    if not user_token:
        return templates.TemplateResponse('main.html', {'request': request, 'user_token': None, 'error_message': None, 'user_info': None})

    #get the user document and render the template
    user = getUser(user_token)
    addresses = []
    for address in user['address_list']:
        address.append[address_collection.find_one({'_id' : address})]
    return templates.TemplateResponse('main.html', {'request': request, 'user_token': user_token, 'error_message': error_message, 'user_info': user})

#add in a second route to show us a form for updating the name and age of the user
@app.get('/update-user', response_class=HTMLResponse)
async def updateForm(request: Request):
    id_token = request.cookies.get('token')
    user_token = validateFirebaseToken(id_token)

    if not user_token:
        return RedirectResponse('/')
    
    #get the user document and send it to the template that will show a basic form for updating this data

    user = getUser(user_token)
    return templates.TemplateResponse('update.html', {'request': request, 'user_token': user_token, 'error_message': None, 'user_info': user})

#another version of the user route but this will accept a post request and will only redirect when finished
@app.post('/update-user', response_class=RedirectResponse)
async def updateFormPost(request: Request):
    #there should be a token Validate it and if invalid then return to /
    id_token = request.cookies.get('token')
    user_token = validateFirebaseToken(id_token)
    if not user_token:
        return RedirectResponse('/')
    
    #pull the user document and we will modify he name and age and update it
    user = getUser(user_token)
    form = await request.form()
    user_collection.update_one(
        {'user_id': user['user_id']},
        {'$set': {'name': form['name'], 'age': form['age']}}
    )
    return RedirectResponse('/', status_code=status.HTTP_302_FOUND)
