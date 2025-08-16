import os
import json
from datetime import datetime
from flask import Flask, jsonify, render_template, request, redirect, url_for, session
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, firestore

# --- Fix Firestore IPv4 issue ---
os.environ["GRPC_DNS_RESOLVER"] = "native"
os.environ["GRPC_ENABLE_FORK_SUPPORT"] = "false"

# Initialize Flask app
app = Flask(__name__)
app.secret_key = "supersecretkey"  # Required for sessions
CORS(app)

# Initialize Firebase admin SDK
cred = credentials.Certificate('cred.json')
firebase_admin.initialize_app(cred)
db = firestore.client()

# Predefined credentials
PREDEFINED_EMAIL = "admin@gmail.com"
PREDEFINED_PASSWORD = "admin123@glitchgods"

# Utility: Save locally if Firestore fails
def save_to_local_file(filename, data):
    try:
        if not os.path.exists(filename):
            with open(filename, "w") as f:
                json.dump([], f)
        with open(filename, "r+") as f:
            existing_data = json.load(f)
            existing_data.append(data)
            f.seek(0)
            json.dump(existing_data, f, indent=4)
        print(f"Data saved locally in {filename}")
    except Exception as e:
        print(f"Failed to save locally: {e}")

# ---------------- LOGIN ROUTES ----------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if email == PREDEFINED_EMAIL and password == PREDEFINED_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        else:
            error = "Invalid email or password"
            return render_template('login.html', error=error)
    return render_template('login.html', error=None)

@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('index.html')  # landing page after login

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

# ---------------- BLOOD BANK ----------------
@app.route('/bloodbank', methods=['GET'])
def add_blood_bank():
    return render_template('bloodbank.html')

@app.route('/bloodbank', methods=['POST'])
def add_blood_bank_data():
    try:
        data = request.get_json()
        required_fields = ['name', 'location', 'contact', 'bloodType']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'message': f'Missing required field: {field}'}), 400

        db.collection('blood_banks').add({
            'name': data['name'],
            'location': data['location'],
            'contact': data['contact'],
            'blood_type': data['bloodType']
        })
        return jsonify({'success': True, 'message': 'Blood bank added successfully!'}), 200

    except Exception as e:
        print(f"Error adding blood bank: {e}")
        save_to_local_file("blood_banks_backup.json", data)
        return jsonify({'success': False, 'message': 'Firestore failed, saved locally.'}), 500

# ---------------- DONORS ----------------
@app.route('/donors', methods=['GET'])
def get_donors():
    try:
        donors_ref = db.collection('donors')
        donors = donors_ref.stream()
        donor_list = [
            {
                'name': d.get('name', 'Unknown'),
                'bloodGroup': d.get('bloodGroup', 'Unknown'),
                'location': d.get('city', 'Unknown')
            }
            for d in (doc.to_dict() for doc in donors)
        ]
        return jsonify(donor_list)
    except Exception as e:
        print(f"Error fetching donors: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------- BLOOD CAMPS ----------------
@app.route('/camps', methods=['GET'])
def add_donation_camp():
    return render_template('camps.html')

@app.route('/camps', methods=['POST'])
def add_donation_camp_data():
    try:
        data = request.get_json()
        required_fields = ['name', 'location', 'contact', 'date']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'message': f'Missing required field: {field}'}), 400

        db.collection('donation_camps').add(data)
        return jsonify({'success': True, 'message': 'Donation camp added successfully!'}), 200

    except Exception as e:
        print(f"Error adding donation camp: {e}")
        save_to_local_file("donation_camps_backup.json", data)
        return jsonify({'success': False, 'message': 'Firestore failed, saved locally.'}), 500

# ---------------- BLOOD REQUIREMENTS ----------------
@app.route('/bloodRequirements', methods=['POST'])
def add_blood_request():
    try:
        data = request.get_json()
        required_fields = [
            'bloodGroup', 'bloodType', 'unitsRequired', 'status', 'patientName',
            'patientAge', 'gender', 'city', 'state', 'timestamp'
        ]
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'success': False, 'message': f'Missing required field: {field}'}), 400

        db.collection('bloodRequirements').add(data)
        return jsonify({'success': True, 'message': 'Blood request submitted successfully!'}), 200

    except Exception as e:
        print(f"Error adding blood request: {e}")
        data['savedAt'] = datetime.utcnow().isoformat()
        save_to_local_file("blood_requirements_backup.json", data)
        return jsonify({'success': False, 'message': 'Firestore failed, saved locally.'}), 500

# ---------------- OTHER PAGES ----------------
@app.route('/Hospital', methods=['GET'])
def hospital():
    return render_template('hospital.html')

@app.route('/BloodReq', methods=['GET'])
def blood_req():
    return render_template('BloodReq.html')

# ---------------- RUN APP ----------------
if __name__ == '__main__':
    app.run(debug=True)
