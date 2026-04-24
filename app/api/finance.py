from flask import jsonify, request, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from app import db
from app.models import Transaction, WithdrawalRequest
from app.api import bp
from app.api.auth import token_auth
from app.api.errors import bad_request, error_response
from marshmallow import Schema, fields

class TransactionSchema(Schema):
    id = fields.Int(dump_only=True)
    type = fields.Str()
    amount = fields.Float()
    status = fields.Str()
    description = fields.Str()
    created_at = fields.DateTime()
    completed_at = fields.DateTime()

class WithdrawalRequestSchema(Schema):
    id = fields.Int(dump_only=True)
    amount = fields.Float()
    method = fields.Str()
    account = fields.Str()
    status = fields.Str()
    rejection_reason = fields.Str()
    created_at = fields.DateTime()
    completed_at = fields.DateTime()

@bp.route('/transactions', methods=['GET'])
@token_auth.login_required
def get_transactions():
    """Получение списка транзакций с фильтрацией"""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 10, type=int), 100)
    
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
    
    # Сериализуем данные
    schema = TransactionSchema(many=True)
    return jsonify({
        'items': schema.dump(transactions.items),
        'total': transactions.total,
        'pages': transactions.pages,
        'current_page': transactions.page
    })

@bp.route('/transactions/stats', methods=['GET'])
@token_auth.login_required
def get_transaction_stats():
    """Получение статистики по транзакциям"""
    query = Transaction.query.filter_by(user_id=current_user.id)
    
    return jsonify({
        'balance': current_user.balance,
        'total_deposits': sum(t.amount for t in query.filter_by(type='deposit').all()),
        'total_withdrawals': sum(t.amount for t in query.filter_by(type='withdrawal').all()),
        'total_earnings': sum(t.amount for t in query.filter_by(type='earning').all()),
        'total_spending': sum(t.amount for t in query.filter_by(type='spending').all())
    })

@bp.route('/deposit', methods=['POST'])
@token_auth.login_required
def create_deposit():
    """Создание заявки на пополнение баланса"""
    data = request.get_json()
    amount = data.get('amount')
    payment_method = data.get('payment_method')
    
    if not amount or amount < 100:
        return jsonify({'error': 'Минимальная сумма пополнения - 100 ₽'}), 400
    
    # Создаем транзакцию
    transaction = Transaction(
        user_id=current_user.id,
        type='deposit',
        amount=amount,
        status='pending',
        description=f'Пополнение через {payment_method}'
    )
    db.session.add(transaction)
    db.session.commit()
    
    # TODO: Интеграция с платежной системой
    payment_url = f'https://payment.system/pay/{transaction.id}'
    
    return jsonify({
        'id': transaction.id,
        'payment_url': payment_url
    })

@bp.route('/deposit/notify', methods=['POST'])
def deposit_notify():
    """Обработка уведомлений от платежной системы"""
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    status = data.get('status')
    signature = data.get('signature')
    
    # TODO: Проверка подписи
    
    transaction = Transaction.query.get_or_404(transaction_id)
    
    if status == 'completed':
        transaction.status = 'completed'
        transaction.completed_at = datetime.utcnow()
        current_user.balance += transaction.amount
        db.session.commit()
    
    return jsonify({'status': 'ok'})

@bp.route('/withdraw', methods=['POST'])
@token_auth.login_required
def create_withdrawal():
    """Создание заявки на вывод средств"""
    data = request.get_json()
    amount = data.get('amount')
    withdrawal_method = data.get('withdrawal_method')
    account = data.get('account')
    
    if not amount or amount < 100:
        return jsonify({'error': 'Минимальная сумма вывода - 100 ₽'}), 400
    
    if amount > current_user.balance:
        return jsonify({'error': 'Недостаточно средств на балансе'}), 400
    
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
        description=f'Вывод средств через {withdrawal_method}',
        withdrawal_request=withdrawal
    )
    db.session.add(transaction)
    
    # Обновляем баланс пользователя
    current_user.balance -= amount
    
    db.session.commit()
    
    return jsonify(WithdrawalRequestSchema().dump(withdrawal))

@bp.route('/withdrawal_requests', methods=['GET'])
@token_auth.login_required
def get_withdrawal_requests():
    """Получение списка заявок на вывод с фильтрацией"""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 10, type=int), 100)
    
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
    
    # Сериализуем данные
    schema = WithdrawalRequestSchema(many=True)
    return jsonify({
        'items': schema.dump(requests.items),
        'total': requests.total,
        'pages': requests.pages,
        'current_page': requests.page
    })

@bp.route('/withdrawal_requests/stats', methods=['GET'])
@token_auth.login_required
def get_withdrawal_stats():
    """Получение статистики по заявкам на вывод"""
    query = WithdrawalRequest.query.filter_by(user_id=current_user.id)
    
    return jsonify({
        'total_requests': query.count(),
        'pending_requests': query.filter_by(status='pending').count(),
        'completed_requests': query.filter_by(status='completed').count(),
        'rejected_requests': query.filter_by(status='rejected').count()
    })

@bp.route('/withdrawal_requests/<int:id>', methods=['GET'])
@token_auth.login_required
def get_withdrawal_request(id):
    """Получение информации о конкретной заявке на вывод"""
    withdrawal = WithdrawalRequest.query.get_or_404(id)
    
    if withdrawal.user_id != current_user.id:
        return jsonify({'error': 'У вас нет прав для просмотра этой заявки'}), 403
    
    return jsonify(WithdrawalRequestSchema().dump(withdrawal))

@bp.route('/withdrawal_requests/<int:id>/cancel', methods=['POST'])
@token_auth.login_required
def cancel_withdrawal_request(id):
    """Отмена заявки на вывод"""
    withdrawal = WithdrawalRequest.query.get_or_404(id)
    
    # Проверяем, что заявка принадлежит текущему пользователю
    if withdrawal.user_id != current_user.id:
        return jsonify({'error': 'У вас нет прав для отмены этой заявки'}), 403
    
    # Проверяем статус заявки
    if withdrawal.status != 'pending':
        return jsonify({'error': 'Можно отменить только заявки в статусе "В обработке"'}), 400
    
    # Проверяем время создания заявки
    if withdrawal.created_at < datetime.utcnow() - timedelta(hours=1):
        return jsonify({'error': 'Заявку можно отменить только в течение часа после создания'}), 400
    
    # Отменяем заявку
    withdrawal.status = 'rejected'
    withdrawal.rejection_reason = 'Отменено пользователем'
    
    # Находим и отменяем соответствующую транзакцию
    if withdrawal.transaction:
        withdrawal.transaction.status = 'cancelled'
        # Возвращаем средства на баланс
        current_user.balance += abs(withdrawal.transaction.amount)
    
    db.session.commit()
    
    return jsonify(WithdrawalRequestSchema().dump(withdrawal)) 