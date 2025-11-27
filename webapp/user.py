from flask_login import UserMixin
import os
from werkzeug.security import generate_password_hash, check_password_hash

class User(UserMixin):
    def __init__(self, id, username, password_hash):
        self.id = id
        self.username = username
        self.password_hash = password_hash

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Pour cette version simple, on utilise un seul utilisateur défini dans les variables d'environnement
ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
# Le mot de passe en clair est lu, puis immédiatement haché.
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'password')
ADMIN_PASSWORD_HASH = generate_password_hash(ADMIN_PASSWORD)

users = {
    1: User(id=1, username=ADMIN_USERNAME, password_hash=ADMIN_PASSWORD_HASH)
}

def get_user_by_id(user_id):
    return users.get(int(user_id))

def get_user_by_username(username):
    for user in users.values():
        if user.username == username:
            return user
    return None
