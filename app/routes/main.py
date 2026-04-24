from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Transaction, WithdrawalRequest
from datetime import datetime, timedelta

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    return render_template('index.html')

@bp.route('/about')
def about():
    return render_template('about.html')

@bp.route('/contact')
def contact():
    return render_template('contact.html')

@bp.route('/transactions')
@login_required
def transactions():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Фильтры
    transaction_type = request.args.get('type')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    # Базовый запрос
    query = Transaction.query.filter_by(user_id=current_user.id)
    
    # Применяем фильтры
    if transaction_type:
        query = query.filter_by(type=transaction_type)
    if date_from:
        query = query.filter(Transaction.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(Transaction.created_at <= datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1))
    
    # Получаем транзакции с пагинацией
    transactions = query.order_by(Transaction.created_at.desc()).paginate(page=page, per_page=per_page)
    
    # Получаем статистику
    stats = {
        'balance': current_user.balance,
        'total_deposits': sum(t.amount for t in query.filter_by(type='deposit').all()),
        'total_withdrawals': sum(t.amount for t in query.filter_by(type='withdrawal').all()),
        'total_earnings': sum(t.amount for t in query.filter_by(type='earning').all()),
        'total_spending': sum(t.amount for t in query.filter_by(type='spending').all())
    }
    
    return render_template('transactions.html', transactions=transactions, stats=stats)

@bp.route('/deposit')
@login_required
def deposit():
    return render_template('deposit.html')

@bp.route('/withdraw', methods=['GET', 'POST'])
@login_required
def withdraw():
    if request.method == 'POST':
        amount = float(request.form.get('amount', 0))
        withdrawal_method = request.form.get('withdrawal_method')
        account = request.form.get('account')
        
        if amount < 100:
            flash('Минимальная сумма вывода - 100 ₽', 'danger')
            return redirect(url_for('main.withdraw'))
        
        if amount > current_user.balance:
            flash('Недостаточно средств на балансе', 'danger')
            return redirect(url_for('main.withdraw'))
        
        # Создаем заявку на вывод
        withdrawal = WithdrawalRequest(
            user_id=current_user.id,
            amount=amount,
            method=withdrawal_method,
            account=account,
            status='pending'
        )
        db.session.add(withdrawal)
        
        # Создаем транзакцию
        transaction = Transaction(
            user_id=current_user.id,
            type='withdrawal',
            amount=-amount,
            status='pending',
            description=f'Вывод средств через {withdrawal_method}'
        )
        db.session.add(transaction)
        
        # Обновляем баланс пользователя
        current_user.balance -= amount
        
        db.session.commit()
        
        flash('Заявка на вывод средств успешно создана', 'success')
        return redirect(url_for('main.withdrawal_requests'))
    
    return render_template('withdraw.html')

@bp.route('/withdrawal_requests')
@login_required
def withdrawal_requests():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Фильтры
    status = request.args.get('status')
    method = request.args.get('method')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    # Базовый запрос
    query = WithdrawalRequest.query.filter_by(user_id=current_user.id)
    
    # Применяем фильтры
    if status:
        query = query.filter_by(status=status)
    if method:
        query = query.filter_by(method=method)
    if date_from:
        query = query.filter(WithdrawalRequest.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(WithdrawalRequest.created_at <= datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1))
    
    # Получаем заявки с пагинацией
    requests = query.order_by(WithdrawalRequest.created_at.desc()).paginate(page=page, per_page=per_page)
    
    # Получаем статистику
    stats = {
        'total_requests': query.count(),
        'pending_requests': query.filter_by(status='pending').count(),
        'completed_requests': query.filter_by(status='completed').count(),
        'rejected_requests': query.filter_by(status='rejected').count()
    }
    
    # Время для проверки возможности отмены заявки (1 час)
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    
    return render_template('withdrawal_requests.html', requests=requests, stats=stats, one_hour_ago=one_hour_ago)

@bp.route('/withdrawal_requests/<int:request_id>/cancel', methods=['POST'])
@login_required
def cancel_withdrawal(request_id):
    withdrawal = WithdrawalRequest.query.get_or_404(request_id)
    
    # Проверяем, что заявка принадлежит текущему пользователю
    if withdrawal.user_id != current_user.id:
        flash('У вас нет прав для отмены этой заявки', 'danger')
        return redirect(url_for('main.withdrawal_requests'))
    
    # Проверяем статус заявки
    if withdrawal.status != 'pending':
        flash('Можно отменить только заявки в статусе "В обработке"', 'danger')
        return redirect(url_for('main.withdrawal_requests'))
    
    # Проверяем время создания заявки
    if withdrawal.created_at < datetime.utcnow() - timedelta(hours=1):
        flash('Заявку можно отменить только в течение часа после создания', 'danger')
        return redirect(url_for('main.withdrawal_requests'))
    
    # Отменяем заявку
    withdrawal.status = 'rejected'
    withdrawal.rejection_reason = 'Отменено пользователем'
    
    # Находим и отменяем соответствующую транзакцию
    transaction = Transaction.query.filter_by(
        user_id=current_user.id,
        type='withdrawal',
        amount=-withdrawal.amount,
        status='pending'
    ).first()
    
    if transaction:
        transaction.status = 'cancelled'
        # Возвращаем средства на баланс
        current_user.balance += abs(transaction.amount)
    
    db.session.commit()
    
    flash('Заявка на вывод успешно отменена', 'success')
    return redirect(url_for('main.withdrawal_requests')) 