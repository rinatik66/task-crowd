from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.decorators import customer_required
from app.models import Task
from app import db

bp = Blueprint('customer', __name__, url_prefix='/customer')

@bp.route('/dashboard')
@customer_required
def dashboard():
    tasks = Task.query.filter_by(creator_id=current_user.id).all()
    return render_template('customer/dashboard.html', tasks=tasks)

@bp.route('/create_task', methods=['GET', 'POST'])
@customer_required
def create_task():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        price = float(request.form.get('price', 0))
        deadline = request.form.get('deadline')
        
        task = Task(
            title=title,
            description=description,
            category=category,
            price=price,
            deadline=deadline,
            creator_id=current_user.id
        )
        db.session.add(task)
        db.session.commit()
        
        flash('Задание успешно создано', 'success')
        return redirect(url_for('customer.task_details', task_id=task.id))
    
    return render_template('customer/create_task.html')

@bp.route('/task/<int:task_id>')
@customer_required
def task_details(task_id):
    task = Task.query.get_or_404(task_id)
    if task.creator_id != current_user.id:
        flash('У вас нет доступа к этому заданию', 'danger')
        return redirect(url_for('customer.dashboard'))
    return render_template('customer/task_details.html', task=task)

@bp.route('/task/<int:task_id>/edit', methods=['GET', 'POST'])
@customer_required
def edit_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.creator_id != current_user.id:
        flash('У вас нет доступа к этому заданию', 'danger')
        return redirect(url_for('customer.dashboard'))
    
    if request.method == 'POST':
        task.title = request.form.get('title')
        task.description = request.form.get('description')
        task.category = request.form.get('category')
        task.price = float(request.form.get('price', 0))
        task.deadline = request.form.get('deadline')
        
        db.session.commit()
        flash('Задание успешно обновлено', 'success')
        return redirect(url_for('customer.task_details', task_id=task.id))
    
    return render_template('customer/edit_task.html', task=task)

@bp.route('/task/<int:task_id>/delete', methods=['POST'])
@customer_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.creator_id != current_user.id:
        flash('У вас нет доступа к этому заданию', 'danger')
        return redirect(url_for('customer.dashboard'))
    
    if task.status != 'pending':
        flash('Нельзя удалить задание, которое уже взято в работу', 'danger')
        return redirect(url_for('customer.task_details', task_id=task.id))
    
    db.session.delete(task)
    db.session.commit()
    flash('Задание успешно удалено', 'success')
    return redirect(url_for('customer.dashboard')) 