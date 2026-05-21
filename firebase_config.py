import firebase_admin
from firebase_admin import credentials, firestore

# Use your actual JSON filename
cred = credentials.Certificate("helmet-system-6dfbd-firebase-adminsdk-fbsvc-45e87de355.json")
firebase_admin.initialize_app(cred)

db = firestore.client()
