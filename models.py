from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class DailyReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    cashiers = db.Column(db.Integer)
    customers_served = db.Column(db.Integer)
    # Storing wait time in seconds for high precision
    avg_wait_time = db.Column(db.Integer)
