from app import app, db

# This script creates the database file and tables based on the models in app.py.
# You only need to run this once.

with app.app_context():
    print("Creating database tables...")
    db.create_all()
    print("Database tables created successfully!")

