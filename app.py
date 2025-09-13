from flask import Flask, jsonify, request, send_from_directory, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import json
import os
import bcrypt

# --- APP CONFIGURATION ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'a_very_secret_key_that_should_be_changed'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///../instance/codex.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# --- DATABASE MODELS ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(100), nullable=False)
    task_data = db.relationship('TaskData', backref='user', uselist=False)

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

class TaskData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    data = db.Column(db.Text, nullable=False, default='{}')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- AUTHENTICATION ROUTES ---
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if User.query.filter_by(username=username).first():
        return jsonify({"message": "Username already exists"}), 409

    new_user = User(username=username)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.flush() # Assign an ID to new_user
    
    # Create initial empty data for the new user, now including userName
    initial_data = TaskData(user_id=new_user.id, data=json.dumps({
        "projects": {}, "completedTasks": [], "todayTaskIds": [],
        "taskCounter": 0, "activeTab": "Today", "userName": None
    }))
    db.session.add(initial_data)
    
    db.session.commit()
    
    login_user(new_user)
    return jsonify({"message": "Registration successful"}), 201

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            return jsonify({"message": "Login successful"}), 200
        
        return jsonify({"message": "Invalid username or password"}), 401
    
    return send_from_directory('static', 'login.html')


@app.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "Logout successful"}), 200

# --- API ROUTES FOR TASK DATA ---
@app.route('/api/data', methods=['GET', 'POST'])
@login_required
def handle_data():
    task_data_entry = TaskData.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        if not task_data_entry:
            task_data_entry = TaskData(user_id=current_user.id)
            db.session.add(task_data_entry)
        
        new_data = request.get_json()
        task_data_entry.data = json.dumps(new_data)
        db.session.commit()
        return jsonify({"message": "Data saved successfully"}), 200

    if request.method == 'GET':
        if task_data_entry and task_data_entry.data:
            return jsonify(json.loads(task_data_entry.data))
        else:
            # Return default structure if no data exists for the user
            return jsonify({
                "projects": {}, "completedTasks": [], "todayTaskIds": [],
                "taskCounter": 0, "activeTab": "Today", "userName": None
            })

# --- FRONTEND SERVING ROUTE ---
@app.route('/')
@login_required
def index():
    response = send_from_directory('static', 'index.html')
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

if __name__ == '__main__':
    app.run(debug=True)

