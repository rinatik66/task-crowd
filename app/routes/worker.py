from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Task, User, TaskSubmission
from app.decorators import worker_required

bp = Blueprint('worker', __name__, url_prefix='/worker')

@bp.route('/dashboard')
@login_required
@worker_required
def dashboard():
    active_tasks = Task.query.filter_by(worker_id=current_user.id, status='in_progress').all()
    completed_tasks = Task.query.filter_by(worker_id=current_user.id, status='completed').all()
    return render_template('worker/dashboard.html', 
                         active_tasks=active_tasks,
                         completed_tasks=completed_tasks)

@bp.route('/available_tasks')
@login_required
@worker_required
def available_tasks():
    tasks = Task.query.filter_by(status='pending').all()
    return render_template('worker/available_tasks.html', tasks=tasks)

@bp.route('/task/<int:task_id>')
@login_required
@worker_required
def task_details(task_id):
    task = Task.query.get_or_404(task_id)
    return render_template('worker/task_details.html', task=task)

@bp.route('/task/<int:task_id>/take')
@login_required
@worker_required
def take_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    if task.status != 'pending':
        flash('Это задание уже взято другим исполнителем', 'danger')
        return redirect(url_for('worker.available_tasks'))
    
    task.status = 'in_progress'
    task.worker_id = current_user.id
    db.session.commit()
    
    flash('Вы успешно взяли задание в работу', 'success')
    return redirect(url_for('worker.task_details', task_id=task.id))

@bp.route('/task/<int:task_id>/submit', methods=['GET', 'POST'])
@login_required
@worker_required
def submit_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    if task.worker_id != current_user.id:
        flash('У вас нет доступа к этому заданию', 'danger')
        return redirect(url_for('worker.dashboard'))
    
    if request.method == 'POST':
        submission = TaskSubmission(
            task_id=task.id,
            worker_id=current_user.id,
            content=request.form.get('content'),
            status='pending'
        )
        db.session.add(submission)
        task.status = 'review'
        db.session.commit()
        
        flash('Задание отправлено на проверку', 'success')
        return redirect(url_for('worker.dashboard'))
    
    return render_template('worker/submit_task.html', task=task)

@bp.route('/task/<int:task_id>/cancel')
@login_required
@worker_required
def cancel_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    if task.worker_id != current_user.id:
        flash('У вас нет доступа к этому заданию', 'danger')
        return redirect(url_for('worker.dashboard'))
    
    if task.status != 'in_progress':
        flash('Нельзя отказаться от задания в текущем статусе', 'danger')
        return redirect(url_for('worker.task_details', task_id=task.id))
    
    task.status = 'pending'
    task.worker_id = None
    db.session.commit()
    
    flash('Вы отказались от задания', 'success')
    return redirect(url_for('worker.dashboard')) 