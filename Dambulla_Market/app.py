from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dambulla_secure_key_123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///market.db'

db = SQLAlchemy(app)
socketio = SocketIO(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- Tables ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

class MarketPrice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item = db.Column(db.String(100), nullable=False)
    wholesale = db.Column(db.String(20), nullable=False)
    retail = db.Column(db.String(20), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---
@app.route('/')
def index():
    prices = MarketPrice.query.all()
    return render_template('market.html', prices=prices)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form.get('username')
        pwd = request.form.get('password')
        user = User.query.filter_by(username=uname).first()
        if user and user.password == pwd:
            login_user(user)
            return redirect(url_for('admin'))
        else:
            flash('වැරදි නමක් හෝ මුරපදයක්!')
    return render_template('login.html')

@app.route('/admin')
@login_required
def admin():
    prices = MarketPrice.query.all()
    return render_template('admin.html', prices=prices)

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@socketio.on('update_price')
def handle_price_update(data):
    if not current_user.is_authenticated:
        return False
    price_entry = MarketPrice.query.get(data['id'])
    if price_entry:
        price_entry.wholesale = data['wholesale']
        price_entry.retail = data['retail']
        db.session.commit()
        emit('price_changed', data, broadcast=True)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            db.session.add(User(username='admin', password='123'))
            db.session.add(MarketPrice(item="බෝංචි", wholesale="250", retail="300"))
            db.session.add(MarketPrice(item="තක්කාලි", wholesale="120", retail="180"))
            db.session.commit()
    socketio.run(app, debug=True)