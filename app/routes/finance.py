from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Transaction, WithdrawalRequest
from datetime import datetime, timedelta

bp = Blueprint('finance', __name__, url_prefix='/finance')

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
    
    return render_template('finance/transactions.html', transactions=transactions, stats=stats)

@bp.route('/deposit')
@login_required
def deposit():
    return render_template('finance/deposit.html')

@bp.route('/withdraw')
@login_required
def withdraw():
    return render_template('finance/withdraw.html')

@bp.route('/withdrawal_requests')
@login_required
def withdrawal_requests():
    return render_template('finance/withdrawal_requests.html')

@bp.route('/withdrawal_requests/<int:request_id>/cancel', methods=['POST'])
@login_required
def cancel_withdrawal(request_id):
    withdrawal = WithdrawalRequest.query.get_or_404(request_id)
    
    # Проверяем, что заявка принадлежит текущему пользователю
    if withdrawal.user_id != current_user.id:
        flash('У вас нет прав для отмены этой заявки', 'danger')
        return redirect(url_for('finance.withdrawal_requests'))
    
    # Проверяем статус заявки
    if withdrawal.status != 'pending':
        flash('Можно отменить только заявки в статусе "В обработке"', 'danger')
        return redirect(url_for('finance.withdrawal_requests'))
    
    # Проверяем время создания заявки
    if withdrawal.created_at < datetime.utcnow() - timedelta(hours=1):
        flash('Заявку можно отменить только в течение часа после создания', 'danger')
        return redirect(url_for('finance.withdrawal_requests'))
    
    # Отменяем заявку
    withdrawal.status = 'rejected'
    withdrawal.rejection_reason = 'Отменено пользователем'
    
    # Находим и отменяем соответствующую транзакцию
    if withdrawal.transaction:
        withdrawal.transaction.status = 'cancelled'
        # Возвращаем средства на баланс
        current_user.balance += abs(withdrawal.transaction.amount)
    
    db.session.commit()
    
    flash('Заявка на вывод успешно отменена', 'success')
    return redirect(url_for('finance.withdrawal_requests')) 