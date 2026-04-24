from app import create_app
from app.extensions import db
from app.models import User


app = create_app()

with app.app_context():
    db.create_all()

    fixtures = [
        ("admin@example.com", "admin", 1000.0),
        ("customer@example.com", "customer", 500.0),
        ("worker@example.com", "worker", 0.0),
    ]

    for email, role, balance in fixtures:
        if not User.query.filter_by(email=email).first():
            user = User(email=email, role=role, balance=balance)
            user.set_password("changeme123")
            db.session.add(user)

    db.session.commit()
    print("Database initialized. Demo users were created with password: changeme123")
