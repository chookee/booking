from datetime import datetime, timezone
import re
import logging

logger = logging.getLogger(__name__)


class User:
    """
    Модель пользователя для системы бронирования
    
    Содержит основные данные о пользователе и информацию для аутентификации
    """
    
    def __init__(
        self,
        id: int = None,
        username: str = None,
        email: str = None,
        password_hash: str = None,
        first_name: str = None,
        last_name: str = None,
        phone: str = None,
        role: str = "client",
        status: str = "pending",
        avatar_url: str = None,
        created_at: datetime = None,
        updated_at: datetime = None,
        last_login_at: datetime = None,
        is_verified: bool = False
    ):
        # Валидация обязательных полей
        if username is None:
            raise ValueError("Username is required")
        if email is None:
            raise ValueError("Email is required")
        if password_hash is None:
            raise ValueError("Password hash is required")
        
        # Валидация email
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise ValueError(f"Invalid email format: {email}")
        
        # Валидация телефона (простая проверка)
        if phone and not re.match(r'^[\+]?[1-9][\d]{0,15}$', phone.replace('-', '').replace(' ', '')):
            raise ValueError(f"Invalid phone number format: {phone}")
        
        # Валидация роли
        valid_roles = ["client", "admin", "manager", "staff"]
        if role not in valid_roles:
            raise ValueError(f"Invalid role: {role}. Valid roles: {valid_roles}")
        
        # Валидация статуса
        valid_statuses = ["pending", "active", "suspended", "deleted"]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status: {status}. Valid statuses: {valid_statuses}")
        
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.first_name = first_name
        self.last_name = last_name
        self.phone = phone
        self.role = role
        self.status = status
        self.avatar_url = avatar_url
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)
        self.last_login_at = last_login_at
        self.is_verified = is_verified

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}', role='{self.role}')>"

    def to_dict(self, include_sensitive: bool = False) -> dict:
        """Преобразование объекта пользователя в словарь
        
        Args:
            include_sensitive: Если True, включает чувствительные данные (password_hash)
        """
        result = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'phone': self.phone,
            'role': self.role,
            'status': self.status,
            'avatar_url': self.avatar_url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'is_verified': self.is_verified
        }
        
        if include_sensitive:
            result['password_hash'] = self.password_hash
            
        return result

    @classmethod
    def from_dict(cls, data: dict):
        """Создание объекта пользователя из словаря"""
        # Проверка обязательных полей
        if not data.get('username'):
            raise ValueError("Username is required")
        if not data.get('email'):
            raise ValueError("Email is required")
        if not data.get('password_hash'):
            raise ValueError("Password hash is required")
        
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
        
        # Получаем значения по умолчанию и проверяем их валидность
        role = data.get('role', 'client')
        status = data.get('status', 'pending')
        
        # Валидация роли
        valid_roles = ["client", "admin", "manager", "staff"]
        if role not in valid_roles:
            raise ValueError(f"Invalid role: {role}. Valid roles: {valid_roles}")
        
        # Валидация статуса
        valid_statuses = ["pending", "active", "suspended", "deleted"]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status: {status}. Valid statuses: {valid_statuses}")
        
        return cls(
            id=data.get('id'),
            username=data.get('username'),
            email=data.get('email'),
            password_hash=data.get('password_hash'),
            first_name=data.get('first_name'),
            last_name=data.get('last_name'),
            phone=data.get('phone'),
            role=role,
            status=status,
            avatar_url=data.get('avatar_url'),
            created_at=safe_parse_datetime(data.get('created_at')),
            updated_at=safe_parse_datetime(data.get('updated_at')),
            last_login_at=safe_parse_datetime(data.get('last_login_at')),
            is_verified=data.get('is_verified', False)
        )

    def update_timestamp(self):
        """Обновление времени последнего изменения"""
        self.updated_at = datetime.now(timezone.utc)

    def get_full_name(self) -> str:
        """Получение полного имени пользователя"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        elif self.last_name:
            return self.last_name
        else:
            return self.username or "Без имени"