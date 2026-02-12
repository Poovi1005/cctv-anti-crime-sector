from flask import Flask, render_template, Response, jsonify, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import check_password_hash
from app.camera import VideoCamera
from app.database import init_db, get_events, update_event_status, get_user, get_user_by_pk, add_user, get_all_users

app = Flask(__name__)
app.secret_key = 'super_secret_cyber_key_change_in_prod' # Required for session

# Setup Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User Model for Flask-Login
class User(UserMixin):
    def __init__(self, id, officer_id, role):
        self.id = id
        self.officer_id = officer_id
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    user_data = get_user_by_pk(user_id)
    if user_data:
        return User(user_data['id'], user_data['officer_id'], user_data['role'])
    return None

# Initialize DB on startup
init_db()

# Global camera instance (simple singleton for demo)
camera = None

def get_camera():
    global camera
    if camera is None:
        camera = VideoCamera()
    return camera

# --- AUTH ROUTES ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        officer_id = request.form['officer_id']
        password = request.form['password']
        
        user_data = get_user(officer_id)
        
        if user_data and check_password_hash(user_data['password_hash'], password):
            user_obj = User(user_data['id'], user_data['officer_id'], user_data['role'])
            login_user(user_obj)
            return redirect(url_for('index'))
        else:
            flash('Invalid Officer ID or Password. Access Denied.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Session Terminated. Securely logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin_panel():
    if current_user.role != 'admin':
        flash('Unauthorized: Admin Access Required.', 'warning')
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        new_id = request.form['new_officer_id']
        new_pass = request.form['new_password']
        if add_user(new_id, new_pass):
            flash(f'Officer {new_id} created successfully.', 'success')
        else:
            flash(f'Error: Officer ID {new_id} may already exist.', 'danger')
            
    users = get_all_users()
    return render_template('admin.html', users=users)

# --- PROTECTED ROUTES ---

@app.route('/')
@login_required
def index():
    return render_template('index.html', user=current_user)

@app.route('/history')
@login_required
def history():
    events = get_events() 
    return render_template('history.html', events=events, user=current_user)

@app.route('/settings')
@login_required
def settings():
    return render_template('settings.html', user=current_user)

def gen(camera):
    """Video streaming generator function."""
    while True:
        frame, detections = camera.get_frame()
        if frame is None:
            continue
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')

@app.route('/video_feed')
@login_required
def video_feed():
    """Video streaming route. Put this in the src attribute of an img tag."""
    return Response(gen(get_camera()),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/events')
@login_required
def api_events():
    """Get recent events for the dashboard table."""
    events = get_events()
    return jsonify(events)

@app.route('/api/verify/<int:event_id>', methods=['POST'])
@login_required
def verify_event(event_id):
    update_event_status(event_id, 'Confirmed')
    return jsonify({'success': True})

@app.route('/api/dismiss/<int:event_id>', methods=['POST'])
@login_required
def dismiss_event(event_id):
    update_event_status(event_id, 'Ignored')
    return jsonify({'success': True})

@app.route('/api/settings', methods=['POST'])
@login_required
def update_settings():
    """Update system configuration dynamically."""
    data = request.json
    if 'threshold' in data:
        # Access the global camera's detector and update it
        cam = get_camera()
        if cam and cam.detector:
            cam.detector.set_config(data['threshold'])
            print(f"[SYSTEM] Sensitivity updated to {data['threshold']}%")
            
    return jsonify({'success': True})
