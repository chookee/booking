from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class Table:
    """
    Модель стола для системы бронирования в ресторане
    
    Содержит информацию о столе, его вместимости, статусе и других характеристиках
    """
    
    def __init__(
        self,
        id: int = None,
        table_number: str = None,
        capacity: int = 2,
        min_capacity: int = 1,
        max_capacity: int = None,
        shape: str = "round",
        status: str = "available",
        location: str = None,  # где находится стол (например, "near_window", "terrace", "main_hall")
        description: str = None,
        features: list = None,  # особенности стола (например, "high_chairs", "accessible", "smoking_area")
        price_per_hour: float = 0.0,
        created_at: datetime = None,
        updated_at: datetime = None
    ):
        # Валидация обязательных полей
        if table_number is None:
            raise ValueError("Table number is required")
        
        # Валидация вместимости
        if min_capacity <= 0:
            raise ValueError("Min capacity must be positive")
        if capacity < min_capacity:
            raise ValueError("Capacity must be greater than or equal to min capacity")
        if max_capacity is not None and max_capacity < capacity:
            raise ValueError("Max capacity must be greater than or equal to capacity")
        
        # Валидация статуса
        valid_statuses = ["available", "reserved", "occupied", "unavailable", "cleaning"]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status: {status}. Valid statuses: {valid_statuses}")
        
        # Валидация формы
        valid_shapes = ["round", "square", "rectangular", "oval", "irregular"]
        if shape not in valid_shapes:
            raise ValueError(f"Invalid shape: {shape}. Valid shapes: {valid_shapes}")
        
        self.id = id
        self.table_number = table_number
        self.capacity = capacity
        self.min_capacity = min_capacity
        self.max_capacity = max_capacity or capacity
        self.shape = shape
        self.status = status
        self.location = location
        self.description = description
        self.features = features or []
        self.price_per_hour = price_per_hour
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)

    def __repr__(self):
        return f"<Table(id={self.id}, number='{self.table_number}', capacity={self.capacity}, status='{self.status}')>"

    def to_dict(self) -> dict:
        """Преобразование объекта стола в словарь"""
        return {
            'id': self.id,
            'table_number': self.table_number,
            'capacity': self.capacity,
            'min_capacity': self.min_capacity,
            'max_capacity': self.max_capacity,
            'shape': self.shape,
            'status': self.status,
            'location': self.location,
            'description': self.description,
            'features': self.features,  # psycopg2 автоматически обрабатывает списки как массивы PostgreSQL
            'price_per_hour': self.price_per_hour,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Создание объекта стола из словаря"""
        # Проверка обязательного поля
        if not data.get('table_number'):
            raise ValueError("Table number is required")
        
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
        
        return cls(
            id=data.get('id'),
            table_number=data.get('table_number'),
            capacity=data.get('capacity', 2),
            min_capacity=data.get('min_capacity', 1),
            max_capacity=data.get('max_capacity'),
            shape=data.get('shape', 'round'),
            status=data.get('status', 'available'),
            location=data.get('location'),
            description=data.get('description'),
            features=data.get('features', []),
            price_per_hour=data.get('price_per_hour', 0.0),
            created_at=safe_parse_datetime(data.get('created_at')),
            updated_at=safe_parse_datetime(data.get('updated_at'))
        )

    def update_timestamp(self):
        """Обновление времени последнего изменения"""
        self.updated_at = datetime.now(timezone.utc)

    def is_available_for_reservation(self) -> bool:
        """Проверка, доступен ли стол для бронирования"""
        return self.status == "available"

    def can_fit_guests(self, guest_count: int) -> bool:
        """Проверка, может ли стол вместить заданное количество гостей"""
        return self.min_capacity <= guest_count <= self.max_capacity

    def reserve_table(self):
        """Изменение статуса стола на зарезервирован"""
        self.status = "reserved"
        self.update_timestamp()

    def occupy_table(self):
        """Изменение статуса стола на занят"""
        self.status = "occupied"
        self.update_timestamp()

    def free_table(self):
        """Изменение статуса стола на доступен"""
        self.status = "available"
        self.update_timestamp()

    def mark_as_unavailable(self):
        """Изменение статуса стола на недоступен"""
        self.status = "unavailable"
        self.update_timestamp()

    def mark_as_cleaning(self):
        """Изменение статуса стола на уборка"""
        self.status = "cleaning"
        self.update_timestamp()