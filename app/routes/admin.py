from flask import Blueprint, render_template
from app.decorators import admin_required

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.route('/dashboard')
@admin_required
def dashboard():
    return render_template('admin/dashboard.html') 