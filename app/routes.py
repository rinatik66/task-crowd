from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from app.models import Transaction, WithdrawalRequest
from app.extensions import db

@bp.route('/transactions')
@login_required
def transactions():
    """Страница истории транзакций"""
    page = request.args.get('page', 1, type=int)
    transaction_type = request.args.get('type')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    # Получаем статистику
    stats = {
        'balance': current_user.balance,
        'total_deposits': Transaction.query.filter_by(
            user_id=current_user.id, type='deposit').sum(Transaction.amount) or 0,
        'total_withdrawals': Transaction.query.filter_by(
            user_id=current_user.id, type='withdrawal').sum(Transaction.amount) or 0,
        'total_earned': Transaction.query.filter_by(
            user_id=current_user.id, type='payment').sum(Transaction.amount) or 0,
        'total_spent': Transaction.query.filter_by(
            user_id=current_user.id, type='refund').sum(Transaction.amount) or 0
    }
    
    # Получаем транзакции
    query = Transaction.query.filter_by(user_id=current_user.id)
    
    if transaction_type:
        query = query.filter_by(type=transaction_type)
    if date_from:
        query = query.filter(Transaction.created_at >= datetime.fromisoformat(date_from))
    if date_to:
        query = query.filter(Transaction.created_at <= datetime.fromisoformat(date_to))
    
    transactions = query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=10, error_out=False)
    
    return render_template('transactions.html', 
                         transactions=transactions,
                         stats=stats,
                         current_page='transactions')

@bp.route('/deposit', methods=['GET', 'POST'])
@login_required
def deposit():
    """Страница пополнения баланса"""
    if request.method == 'POST':
        amount = float(request.form.get('amount', 0))
        payment_method = request.form.get('payment_method')
        
        if amount < 100:
            flash('Минимальная сумма пополнения - 100 ₽', 'danger')
            return redirect(url_for('main.deposit'))
        
        # Создаем транзакцию
        transaction = Transaction(
            user_id=current_user.id,
            type='deposit',
            amount=amount,
            status='pending',
            payment_method=payment_method
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        # Здесь должна быть логика интеграции с платёжной системой
        # и перенаправление на страницу оплаты
        
        flash('Заявка на пополнение создана', 'success')
        return redirect(url_for('main.transactions'))
    
    return render_template('deposit.html', current_page='deposit')

@bp.route('/withdraw', methods=['GET', 'POST'])
@login_required
def withdraw():
    """Страница вывода средств"""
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
        
        # Создаем транзакцию
        transaction = Transaction(
            user_id=current_user.id,
            type='withdrawal',
            amount=-amount,
            status='pending',
            withdrawal_request=withdrawal
        )
        
        db.session.add(withdrawal)
        db.session.add(transaction)
        db.session.commit()
        
        flash('Заявка на вывод создана', 'success')
        return redirect(url_for('main.withdrawal_requests'))
    
    return render_template('withdraw.html', current_page='withdraw')

@bp.route('/withdrawal_requests')
@login_required
def withdrawal_requests():
    """Страница заявок на вывод"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status')
    method = request.args.get('method')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    # Получаем статистику
    stats = {
        'total_requests': WithdrawalRequest.query.filter_by(user_id=current_user.id).count(),
        'pending_requests': WithdrawalRequest.query.filter_by(
            user_id=current_user.id, status='pending').count(),
        'completed_requests': WithdrawalRequest.query.filter_by(
            user_id=current_user.id, status='completed').count(),
        'rejected_requests': WithdrawalRequest.query.filter_by(
            user_id=current_user.id, status='rejected').count()
    }
    
    # Получаем заявки
    query = WithdrawalRequest.query.filter_by(user_id=current_user.id)
    
    if status:
        query = query.filter_by(status=status)
    if method:
        query = query.filter_by(method=method)
    if date_from:
        query = query.filter(WithdrawalRequest.created_at >= datetime.fromisoformat(date_from))
    if date_to:
        query = query.filter(WithdrawalRequest.created_at <= datetime.fromisoformat(date_to))
    
    requests = query.order_by(WithdrawalRequest.created_at.desc()).paginate(
        page=page, per_page=10, error_out=False)
    
    return render_template('withdrawal_requests.html',
                         requests=requests,
                         stats=stats,
                         current_page='withdrawal_requests')

@bp.route('/withdrawal_requests/<int:id>/cancel', methods=['POST'])
@login_required
def cancel_withdrawal_request(id):
    """Отмена заявки на вывод"""
    withdrawal = WithdrawalRequest.query.filter_by(
        id=id, user_id=current_user.id).first_or_404()
    
    if withdrawal.status != 'pending':
        flash('Невозможно отменить заявку в текущем статусе', 'danger')
        return redirect(url_for('main.withdrawal_requests'))
    
    if withdrawal.created_at < datetime.utcnow() - timedelta(hours=1):
        flash('Заявку можно отменить только в течение часа после создания', 'danger')
        return redirect(url_for('main.withdrawal_requests'))
    
    withdrawal.status = 'cancelled'
    withdrawal.transaction.status = 'cancelled'
    
    db.session.commit()
    
    flash('Заявка отменена', 'success')
    return redirect(url_for('main.withdrawal_requests')) 