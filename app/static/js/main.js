// Инициализация всех tooltips
document.addEventListener('DOMContentLoaded', function() {
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

// Автоматическое скрытие сообщений через 5 секунд
document.addEventListener('DOMContentLoaded', function() {
    var alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});

// Обработка форм через AJAX
$(document).ready(function() {
    $('form[data-ajax="true"]').on('submit', function(e) {
        e.preventDefault();
        var form = $(this);
        var url = form.attr('action');
        var method = form.attr('method') || 'POST';
        
        $.ajax({
            url: url,
            method: method,
            data: form.serialize(),
            headers: {
                'X-CSRFToken': $('meta[name="csrf-token"]').attr('content')
            },
            success: function(response) {
                if (response.redirect) {
                    window.location.href = response.redirect;
                } else if (response.message) {
                    showAlert(response.message, 'success');
                }
            },
            error: function(xhr) {
                var message = xhr.responseJSON?.message || 'Произошла ошибка';
                showAlert(message, 'danger');
            }
        });
    });
});

// Сброс формы при закрытии модального окна
$(document).ready(function() {
    $('.modal').on('hidden.bs.modal', function() {
        $(this).find('form').trigger('reset');
    });
});

// Функция для отображения уведомлений
function showAlert(message, type) {
    var alertHtml = `
        <div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    $('#alerts-container').append(alertHtml);
    
    setTimeout(function() {
        $('.alert').alert('close');
    }, 5000);
}

// Подтверждение действий
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
} 