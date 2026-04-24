from app import db
from app.models import User
from flask_jwt_extended import create_access_token
from datetime import timedelta

class AuthService:
    @staticmethod
    def register_user(email, password, role):
        if User.query.filter_by(email=email).first():
            return None, "Пользователь с таким email уже существует"
        
        user = User(email=email, role=role)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        return user, None
    
    @staticmethod
    def login_user(email, password):
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            return None, "Неверный email или пароль"
        
        access_token = create_access_token(
            identity=user.id,
            additional_claims={"role": user.role},
            expires_delta=timedelta(days=1)
        )
        
        return {"access_token": access_token, "user_id": user.id, "role": user.role}, None 