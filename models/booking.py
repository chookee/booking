from datetime import datetime, timezone, date
import logging

logger = logging.getLogger(__name__)


class Booking:
    """
    Модель бронирования для системы резервирования столиков в ресторане
    
    Содержит информацию о бронировании, включая пользователя, стол, дату и время,
    статус бронирования и другие параметры
    """
    
    def __init__(
        self,
        id: int = None,
        user_id: int = None,  # Внешний ключ на пользователя
        table_id: int = None,  # Внешний ключ на стол
        booking_date: date = None,
        start_time: datetime = None,
        end_time: datetime = None,
        duration_minutes: int = 120,  # Продолжительность бронирования в минутах
        guest_count: int = 2,
        status: str = "pending",
        source: str = "online",
        special_requests: str = None,  # Особые пожелания клиента
        notes: str = None,  # Заметки персонала
        total_amount: float = 0.0,  # Общая сумма бронирования (если применимо)
        deposit_amount: float = 0.0,  # Сумма депозита (если применимо)
        created_at: datetime = None,
        updated_at: datetime = None,
        confirmed_at: datetime = None,
        cancelled_at: datetime = None,
        cancellation_reason: str = None
    ):
        # Валидация обязательных полей
        if user_id is None:
            raise ValueError("User ID is required")
        if table_id is None:
            raise ValueError("Table ID is required")
        
        # Валидация дат и времени
        self.booking_date = booking_date or date.today()
        self.start_time = start_time
        self.end_time = end_time
        
        # Проверка, что start_time и end_time предоставлены вместе
        if start_time and not end_time:
            raise ValueError("Both start_time and end_time must be provided together")
        if end_time and not start_time:
            raise ValueError("Both start_time and end_time must be provided together")
        
        if start_time and end_time:
            if end_time <= start_time:
                raise ValueError("End time must be after start time")
            
            # Если booking_date не указана, берем из start_time
            if not booking_date:
                self.booking_date = start_time.date()
            else:
                # Проверка соответствия даты бронирования и времени
                if start_time.date() != self.booking_date:
                    raise ValueError("Start time date must match booking date")
                if end_time.date() != self.booking_date:
                    raise ValueError("End time date must match booking date")
        
        # Валидация статуса
        valid_statuses = ["pending", "confirmed", "cancelled", "completed", "no_show", "in_progress"]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status: {status}. Valid statuses: {valid_statuses}")
        
        # Валидация источника
        valid_sources = ["online", "phone", "walk_in", "mobile_app", "third_party"]
        if source not in valid_sources:
            raise ValueError(f"Invalid source: {source}. Valid sources: {valid_sources}")
        
        # Валидация вместимости
        if guest_count <= 0:
            raise ValueError("Guest count must be positive")
        
        self.id = id
        self.user_id = user_id  # Внешняя связь с пользователем
        self.table_id = table_id  # Внешняя связь со столом
        self.duration_minutes = duration_minutes
        self.guest_count = guest_count
        self.status = status
        self.source = source
        self.special_requests = special_requests
        self.notes = notes
        self.total_amount = total_amount
        self.deposit_amount = deposit_amount
        self.confirmed_at = confirmed_at
        self.cancelled_at = cancelled_at
        self.cancellation_reason = cancellation_reason
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)

    def __repr__(self):
        return f"<Booking(id={self.id}, user_id={self.user_id}, table_id={self.table_id}, date='{self.booking_date}', status='{self.status}')>"

    def to_dict(self) -> dict:
        """Преобразование объекта бронирования в словарь"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'table_id': self.table_id,
            'booking_date': self.booking_date.isoformat() if self.booking_date else None,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'duration_minutes': self.duration_minutes,
            'guest_count': self.guest_count,
            'status': self.status,
            'source': self.source,
            'special_requests': self.special_requests,
            'notes': self.notes,
            'total_amount': self.total_amount,
            'deposit_amount': self.deposit_amount,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'confirmed_at': self.confirmed_at.isoformat() if self.confirmed_at else None,
            'cancelled_at': self.cancelled_at.isoformat() if self.cancelled_at else None,
            'cancellation_reason': self.cancellation_reason
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Создание объекта бронирования из словаря"""
        # Проверка обязательных полей
        if data.get('user_id') is None:
            raise ValueError("User ID is required")
        if data.get('table_id') is None:
            raise ValueError("Table ID is required")
        
        # Функция для безопасного парсинга дат
        def safe_parse_datetime(date_str):
            if not date_str:
                return None
            
            # Если уже datetime объект, возвращаем его
            if isinstance(date_str, datetime):
                return date_str
            
            # Если date объект, конвертируем в datetime
            if isinstance(date_str, date):
                return datetime.combine(date_str, datetime.min.time())
            
            # Если строка, парсим её
            if isinstance(date_str, str):
                try:
                    # Попробуем стандартный isoformat
                    return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                except ValueError:
                    try:
                        # Попробуем формат с таймзоной
                        if '+' in date_str or date_str.endswith('Z'):
                            # Убираем Z и добавляем формат таймзоны
                            date_str = date_str.replace('Z', '+00:00')
                            # Разбиваем строку на дату и таймзону
                            if '+' in date_str or '-' in date_str[5:]:
                                parts = date_str.split()
                                if len(parts) > 1:
                                    # Если дата и таймзона разделены пробелом
                                    dt_part = parts[0]
                                    tz_part = parts[1]
                                    return datetime.fromisoformat(dt_part + tz_part)
                                else:
                                    # Ищем символ таймзоны внутри строки
                                    for i, char in enumerate(date_str):
                                        if char in ['+', '-'] and i > 10:  # таймзона обычно после времени
                                            dt_part = date_str[:i]
                                            tz_part = date_str[i:]
                                            return datetime.fromisoformat(dt_part.replace(' ', 'T') + tz_part)
                            return datetime.fromisoformat(date_str.replace(' ', 'T'))
                        else:
                            # Попробуем формат без таймзоны
                            return datetime.fromisoformat(date_str.replace(' ', 'T'))
                    except ValueError:
                        try:
                            # Пробуем формат 'YYYY-MM-DD HH:MM:SS'
                            return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                        except ValueError:
                            try:
                                # Пробуем формат 'YYYY-MM-DD'
                                return datetime.strptime(date_str, '%Y-%m-%d')
                            except ValueError:
                                # Если ничего не помогло, возвращаем None и логируем предупреждение
                                logger.warning(f"Не удалось распарсить дату '{date_str}': неподдерживаемый формат")
                                return None
            else:
                # Если не строка и не datetime, возвращаем None
                logger.warning(f"Неподдерживаемый тип даты: {type(date_str)}, значение: {date_str}")
                return None
        
        # Функция для безопасного парсинга даты
        def safe_parse_date(date_str):
            if not date_str:
                return None
            try:
                if isinstance(date_str, str):
                    return date.fromisoformat(date_str)
                elif isinstance(date_str, date):
                    return date_str
                else:
                    return None
            except ValueError:
                return None
        
        return cls(
            id=data.get('id'),
            user_id=data.get('user_id'),
            table_id=data.get('table_id'),
            booking_date=safe_parse_date(data.get('booking_date')),
            start_time=safe_parse_datetime(data.get('start_time')),
            end_time=safe_parse_datetime(data.get('end_time')),
            duration_minutes=data.get('duration_minutes', 120),
            guest_count=data.get('guest_count', 2),
            status=data.get('status', 'pending'),
            source=data.get('source', 'online'),
            special_requests=data.get('special_requests'),
            notes=data.get('notes'),
            total_amount=data.get('total_amount', 0.0),
            deposit_amount=data.get('deposit_amount', 0.0),
            created_at=safe_parse_datetime(data.get('created_at')),
            updated_at=safe_parse_datetime(data.get('updated_at')),
            confirmed_at=safe_parse_datetime(data.get('confirmed_at')),
            cancelled_at=safe_parse_datetime(data.get('cancelled_at')),
            cancellation_reason=data.get('cancellation_reason')
        )

    def update_timestamp(self):
        """Обновление времени последнего изменения"""
        self.updated_at = datetime.now(timezone.utc)

    def confirm_booking(self):
        """Подтверждение бронирования"""
        self.status = "confirmed"
        self.confirmed_at = datetime.now(timezone.utc)
        self.update_timestamp()

    def cancel_booking(self, reason: str = None):
        """Отмена бронирования"""
        self.status = "cancelled"
        self.cancelled_at = datetime.now(timezone.utc)
        self.cancellation_reason = reason
        self.update_timestamp()

    def start_booking(self):
        """Начало бронирования (когда клиент приходит)"""
        self.status = "in_progress"
        self.update_timestamp()

    def complete_booking(self):
        """Завершение бронирования"""
        self.status = "completed"
        self.update_timestamp()

    def mark_no_show(self):
        """Отметить как "не явился" (клиент не пришел)"""
        self.status = "no_show"
        self.update_timestamp()

    def is_confirmed(self) -> bool:
        """Проверка, подтверждено ли бронирование"""
        return self.status == "confirmed"

    def is_active(self) -> bool:
        """Проверка, активно ли бронирование"""
        return self.status in ["confirmed", "in_progress"]

    def is_cancelled(self) -> bool:
        """Проверка, отменено ли бронирование"""
        return self.status == "cancelled"

    def calculate_duration(self) -> int:
        """Расчет продолжительности бронирования в минутах"""
        if self.start_time and self.end_time:
            calculated_duration = int((self.end_time - self.start_time).total_seconds() / 60)
            # Синхронизируем с атрибутом duration_minutes
            self.duration_minutes = calculated_duration
            return calculated_duration
        return self.duration_minutes

    def conflicts_with(self, other_booking) -> bool:
        """
        Проверка конфликта с другим бронированием
        
        Args:
            other_booking: Другое бронирование для проверки конфликта
            
        Returns:
            True если есть конфликт, иначе False
        """
        if self.table_id != other_booking.table_id:
            return False  # Конфликты возможны только для одного стола
        
        if not self.start_time or not self.end_time or not other_booking.start_time or not other_booking.end_time:
            return False  # Не можем проверить без времени
        
        # Проверяем пересечение интервалов
        return (self.start_time < other_booking.end_time and 
                self.end_time > other_booking.start_time)