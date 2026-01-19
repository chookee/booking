import psycopg2
from psycopg2 import OperationalError, DatabaseError, Error
from psycopg2.extras import RealDictCursor
from typing import Optional, List, Dict, Any, Tuple
import os
import re
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class PostgresDriver:
    """
    Драйвер для работы с PostgreSQL базой данных.
    
    Поддерживает CRUD операции и управление соединениями.
    Использует переменные окружения для подключения.
    """
    
    # Регулярное выражение для валидации имен таблиц и колонок (только буквы, цифры, подчеркивания)
    _VALID_IDENTIFIER_PATTERN = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*$')
    
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        database: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Инициализация драйвера.
        
        Args:
            host: Хост базы данных (если None, берется из DB_HOST или POSTGRES_HOST)
            port: Порт базы данных (если None, берется из DB_PORT или POSTGRES_PORT)
            database: Имя базы данных (если None, берется из DB_NAME или POSTGRES_DB)
            user: Имя пользователя (если None, берется из DB_USER или POSTGRES_USER)
            password: Пароль (если None, берется из DB_PASSWORD или POSTGRES_PASSWORD)
        """
        self.host = host or os.getenv("DB_HOST") or os.getenv("POSTGRES_HOST", "localhost")
        port_str = port or os.getenv("DB_PORT") or os.getenv("POSTGRES_PORT", "5432")
        self.port = int(port_str) if isinstance(port_str, str) else port_str
        self.database = database or os.getenv("DB_NAME") or os.getenv("POSTGRES_DB", "postgres")
        self.user = user or os.getenv("DB_USER") or os.getenv("POSTGRES_USER", "postgres")
        self.password = password or os.getenv("DB_PASSWORD") or os.getenv("POSTGRES_PASSWORD", "postgres")
        
        self._connection: Optional[psycopg2.extensions.connection] = None
        self._is_connected = False
    
    @classmethod
    def _validate_identifier(cls, identifier: str, identifier_type: str = "идентификатор") -> None:
        """
        Валидирует имя таблицы или колонки для защиты от SQL-инъекций.
        
        Args:
            identifier: Имя для проверки
            identifier_type: Тип идентификатора (для сообщения об ошибке)
        
        Raises:
            ValueError: Если имя некорректно
        """
        if not identifier:
            raise ValueError(f"{identifier_type} не может быть пустым")
        
        if not isinstance(identifier, str):
            raise ValueError(f"{identifier_type} должен быть строкой")
        
        if not cls._VALID_IDENTIFIER_PATTERN.match(identifier):
            raise ValueError(
                f"Некорректное имя {identifier_type}: '{identifier}'. "
                f"Используйте только буквы, цифры и подчеркивания, начинайте с буквы или подчеркивания."
            )
    
    def connect(self) -> bool:
        """
        Устанавливает соединение с базой данных.
        
        Returns:
            True если подключение успешно, иначе False
        """
        try:
            self._connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                connect_timeout=10
            )
            self._connection.autocommit = False
            self._is_connected = True
            return True
            
        except OperationalError as e:
            logger.error(f"Ошибка подключения к базе данных: {e}")
            self._is_connected = False
            return False
            
        except Exception as e:
            logger.error(f"Неожиданная ошибка при подключении: {e}")
            self._is_connected = False
            return False
    
    def disconnect(self) -> None:
        """
        Закрывает соединение с базой данных.
        """
        if self._connection and not self._connection.closed:
            self._connection.close()
            self._is_connected = False
    
    def is_connected(self) -> bool:
        """
        Проверяет, установлено ли соединение.
        
        Returns:
            True если соединение активно, иначе False
        """
        return self._is_connected and self._connection and not self._connection.closed
    
    def _ensure_connection(self) -> None:
        """Проверяет и восстанавливает соединение при необходимости."""
        if not self.is_connected():
            if not self.connect():
                raise ConnectionError("Не удалось установить соединение с базой данных")
    
    @contextmanager
    def get_cursor(self, dict_cursor: bool = False):
        """
        Контекстный менеджер для работы с курсором.
        
        Args:
            dict_cursor: Если True, возвращает RealDictCursor для работы со словарями
        
        Yields:
            Курсор базы данных
        """
        self._ensure_connection()
        
        cursor_factory = RealDictCursor if dict_cursor else None
        cursor = self._connection.cursor(cursor_factory=cursor_factory)
        
        try:
            yield cursor
        finally:
            cursor.close()
    
    # ==================== CREATE METHODS ====================
    
    def insert(
        self,
        table: str,
        data: Dict[str, Any],
        return_id: bool = False
    ) -> Optional[Any]:
        """
        Вставляет новую запись в таблицу.
        
        Args:
            table: Имя таблицы
            data: Словарь с данными для вставки (ключ - имя колонки, значение - значение)
            return_id: Если True, возвращает ID вставленной записи
        
        Returns:
            ID вставленной записи, если return_id=True, иначе None
        """
        self._validate_identifier(table, "таблицы")
        
        if not data:
            raise ValueError("Данные для вставки не могут быть пустыми")
        
        # Валидация имен колонок
        for column in data.keys():
            self._validate_identifier(column, "колонки")
        
        columns = ", ".join(data.keys())
        placeholders = ", ".join([f"%s" for _ in data.keys()])
        
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        
        if return_id:
            query += " RETURNING id"
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, tuple(data.values()))
                self._connection.commit()
                
                if return_id:
                    return cursor.fetchone()[0]
                return None
                
        except Error as e:
            self._connection.rollback()
            raise DatabaseError(f"Ошибка при вставке данных: {e}")
    
    def insert_many(
        self,
        table: str,
        data_list: List[Dict[str, Any]],
        return_ids: bool = False
    ) -> Optional[List[Any]]:
        """
        Вставляет несколько записей в таблицу.
        
        Args:
            table: Имя таблицы
            data_list: Список словарей с данными для вставки
            return_ids: Если True, возвращает список ID вставленных записей
        
        Returns:
            Список ID вставленных записей, если return_ids=True, иначе None
        """
        self._validate_identifier(table, "таблицы")
        
        if not data_list:
            raise ValueError("Список данных для вставки не может быть пустым")
        
        # Получаем колонки из первого элемента
        first_row = data_list[0]
        columns = list(first_row.keys())
        
        # Валидация имен колонок
        for column in columns:
            self._validate_identifier(column, "колонки")
        
        # Проверка, что все словари имеют одинаковые ключи
        for i, data in enumerate(data_list):
            if set(data.keys()) != set(columns):
                raise ValueError(f"Элемент {i} имеет отличающиеся ключи: {set(data.keys())} vs {set(columns)}")
        
        columns_str = ", ".join(columns)
        placeholders = ", ".join(["%s" for _ in columns])
        
        query = f"INSERT INTO {table} ({columns_str}) VALUES ({placeholders})"
        
        if return_ids:
            query += " RETURNING id"
        
        try:
            with self.get_cursor() as cursor:
                if return_ids:
                    ids = []
                    for data in data_list:
                        cursor.execute(query, tuple(data[col] for col in columns))
                        ids.append(cursor.fetchone()[0])
                    self._connection.commit()
                    return ids
                else:
                    # Преобразуем словари в кортежи для executemany
                    values_list = [tuple(data[col] for col in columns) for data in data_list]
                    cursor.executemany(query, values_list)
                    self._connection.commit()
                    return None
                    
        except Error as e:
            self._connection.rollback()
            raise DatabaseError(f"Ошибка при массовой вставке данных: {e}")
    
    # ==================== READ METHODS ====================
    
    def select(
        self,
        table: str,
        columns: str = "*",
        where: Optional[str] = None,
        params: Optional[Tuple] = None,
        order_by: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        as_dict: bool = False
    ) -> List[Any]:
        """
        Выполняет SELECT запрос.
        
        Args:
            table: Имя таблицы
            columns: Список колонок для выборки (по умолчанию "*")
            where: Условие WHERE (без ключевого слова WHERE)
            params: Параметры для запроса
            order_by: Условие ORDER BY (без ключевого слова ORDER BY)
            limit: Лимит количества записей
            offset: Смещение для пагинации
            as_dict: Если True, возвращает список словарей, иначе список кортежей
        
        Returns:
            Список записей
        """
        self._validate_identifier(table, "таблицы")
        
        # Валидируем имена колонок в columns
        if columns != "*":
            # Разбиваем и проверяем каждую колонку
            col_list = [col.strip() for col in columns.split(',')]
            for col in col_list:
                # Удаляем возможные пробелы и алиасы (например, 'column AS alias')
                col_part = col.split(' AS ')[0].strip()
                # Если колонка содержит точку (таблица.колонка), проверяем обе части
                if '.' in col_part:
                    parts = col_part.split('.')
                    for part in parts:
                        self._validate_identifier(part.strip(), "колонки")
                else:
                    self._validate_identifier(col_part, "колонки")
        
        query = f"SELECT {columns} FROM {table}"
        
        if where:
            # where должен использовать параметризованные запросы, не валидируем его как идентификатор
            # Проверяем, что запрос использует параметризованные плейсхолдеры
            if where and '%s' not in where and '?' not in where:
                logger.warning("WHERE clause should use parameterized queries (%s placeholders)")
            query += f" WHERE {where}"
        
        if order_by:
            # Валидируем имена колонок в order_by
            # Поддерживаем простые случаи вроде 'column ASC', 'column DESC'
            order_parts = order_by.split()
            if len(order_parts) >= 1:
                col_part = order_parts[0]
                # Если колонка содержит точку (таблица.колонка), проверяем обе части
                if '.' in col_part:
                    parts = col_part.split('.')
                    for part in parts:
                        self._validate_identifier(part.strip(), "колонки")
                else:
                    self._validate_identifier(col_part, "колонки")
            query += f" ORDER BY {order_by}"
        
        if limit is not None:
            if not isinstance(limit, int) or limit < 0:
                raise ValueError("LIMIT должен быть неотрицательным целым числом")
            query += f" LIMIT {limit}"
        
        if offset is not None:
            if not isinstance(offset, int) or offset < 0:
                raise ValueError("OFFSET должен быть неотрицательным целым числом")
            query += f" OFFSET {offset}"
        
        try:
            with self.get_cursor(dict_cursor=as_dict) as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                if as_dict:
                    return [dict(row) for row in rows]
                return rows
                
        except Error as e:
            raise DatabaseError(f"Ошибка при выборке данных: {e}")
    
    def select_one(
        self,
        table: str,
        columns: str = "*",
        where: Optional[str] = None,
        params: Optional[Tuple] = None,
        as_dict: bool = False
    ) -> Optional[Any]:
        """
        Выполняет SELECT запрос и возвращает одну запись.
        
        Args:
            table: Имя таблицы
            columns: Список колонок для выборки (по умолчанию "*")
            where: Условие WHERE (без ключевого слова WHERE)
            params: Параметры для запроса
            as_dict: Если True, возвращает словарь, иначе кортеж
        
        Returns:
            Одна запись или None, если записей нет
        """
        results = self.select(
            table=table,
            columns=columns,
            where=where,
            params=params,
            limit=1,
            as_dict=as_dict
        )
        
        return results[0] if results else None
    
    def select_by_id(
        self,
        table: str,
        record_id: Any,
        columns: str = "*",
        id_column: str = "id",
        as_dict: bool = False
    ) -> Optional[Any]:
        """
        Выполняет выборку записи по ID.
        
        Args:
            table: Имя таблицы
            record_id: ID записи
            columns: Список колонок для выборки (по умолчанию "*")
            id_column: Имя колонки с ID (по умолчанию "id")
            as_dict: Если True, возвращает словарь, иначе кортеж
        
        Returns:
            Запись или None, если запись не найдена
        """
        self._validate_identifier(id_column, "колонки")
        
        return self.select_one(
            table=table,
            columns=columns,
            where=f"{id_column} = %s",
            params=(record_id,),
            as_dict=as_dict
        )
    
    # ==================== UPDATE METHODS ====================
    
    def update(
        self,
        table: str,
        data: Dict[str, Any],
        where: str,
        params: Optional[Tuple] = None
    ) -> int:
        """
        Обновляет записи в таблице.
        
        Args:
            table: Имя таблицы
            data: Словарь с данными для обновления (ключ - имя колонки, значение - новое значение)
            where: Условие WHERE (без ключевого слова WHERE), используйте %s для параметров
            params: Параметры для WHERE условия (кортеж)
        
        Returns:
            Количество обновленных записей
        """
        self._validate_identifier(table, "таблицы")
        
        if not data:
            raise ValueError("Данные для обновления не могут быть пустыми")
        
        # Валидация имен колонок
        for column in data.keys():
            self._validate_identifier(column, "колонки")
        
        # Создаем SET clause с позиционными параметрами
        set_placeholders = []
        set_values = []
        for key, value in data.items():
            set_placeholders.append(f"{key} = %s")
            set_values.append(value)
        
        set_clause = ", ".join(set_placeholders)
        query = f"UPDATE {table} SET {set_clause} WHERE {where}"
        
        # Объединяем значения SET и WHERE
        all_params = tuple(set_values) + (params if params else ())
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, all_params)
                rowcount = cursor.rowcount
                self._connection.commit()
                return rowcount
                
        except Error as e:
            self._connection.rollback()
            raise DatabaseError(f"Ошибка при обновлении данных: {e}")
    
    def update_by_id(
        self,
        table: str,
        record_id: Any,
        data: Dict[str, Any],
        id_column: str = "id"
    ) -> int:
        """
        Обновляет запись по ID.
        
        Args:
            table: Имя таблицы
            record_id: ID записи
            data: Словарь с данными для обновления
            id_column: Имя колонки с ID (по умолчанию "id")
        
        Returns:
            Количество обновленных записей
        """
        self._validate_identifier(id_column, "колонки")
        
        rowcount = self.update(
            table=table,
            data=data,
            where=f"{id_column} = %s",
            params=(record_id,)
        )
        return rowcount
    
    # ==================== DELETE METHODS ====================
    
    def delete(
        self,
        table: str,
        where: str,
        params: Optional[Tuple] = None
    ) -> int:
        """
        Удаляет записи из таблицы.
        
        Args:
            table: Имя таблицы
            where: Условие WHERE (без ключевого слова WHERE)
            params: Параметры для WHERE условия
        
        Returns:
            Количество удаленных записей
        """
        self._validate_identifier(table, "таблицы")
        
        query = f"DELETE FROM {table} WHERE {where}"
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, params)
                rowcount = cursor.rowcount
                self._connection.commit()
                return rowcount
                
        except Error as e:
            self._connection.rollback()
            raise DatabaseError(f"Ошибка при удалении данных: {e}")
    
    def delete_by_id(
        self,
        table: str,
        record_id: Any,
        id_column: str = "id"
    ) -> int:
        """
        Удаляет запись по ID.
        
        Args:
            table: Имя таблицы
            record_id: ID записи
            id_column: Имя колонки с ID (по умолчанию "id")
        
        Returns:
            Количество удаленных записей
        """
        self._validate_identifier(id_column, "колонки")
        
        rowcount = self.delete(
            table=table,
            where=f"{id_column} = %s",
            params=(record_id,)
        )
        return rowcount
    
    # ==================== UTILITY METHODS ====================
    
    def execute(
        self,
        query: str,
        params: Optional[Tuple] = None,
        commit: bool = True
    ) -> Any:
        """
        Выполняет произвольный SQL запрос.
        
        ВНИМАНИЕ: Этот метод не валидирует запрос, используйте с осторожностью!
        Для обычных операций используйте специализированные методы (insert, select и т.д.)
        
        Args:
            query: SQL запрос
            params: Параметры для запроса
            commit: Автоматически коммитить транзакцию
        
        Returns:
            Результат выполнения запроса (fetchall для SELECT, rowcount для остальных)
        """
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, params)
                
                # Определяем тип запроса (упрощенная проверка)
                query_upper = query.strip().upper()
                if query_upper.startswith("SELECT"):
                    result = cursor.fetchall()
                else:
                    result = cursor.rowcount
                    if commit:
                        self._connection.commit()
                
                return result
                
        except Error as e:
            if commit:
                self._connection.rollback()
            raise DatabaseError(f"Ошибка при выполнении запроса: {e}")
    
    def count(
        self,
        table: str,
        where: Optional[str] = None,
        params: Optional[Tuple] = None
    ) -> int:
        """
        Подсчитывает количество записей в таблице.
        
        Args:
            table: Имя таблицы
            where: Условие WHERE (без ключевого слова WHERE)
            params: Параметры для WHERE условия
        
        Returns:
            Количество записей
        """
        query = f"SELECT COUNT(*) FROM {table}"
        
        if where:
            query += f" WHERE {where}"
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, params)
                result = cursor.fetchone()
                return result[0] if result else 0
                
        except Error as e:
            raise DatabaseError(f"Ошибка при подсчете записей: {e}")
    
    def exists(
        self,
        table: str,
        where: str,
        params: Optional[Tuple] = None
    ) -> bool:
        """
        Проверяет существование записи по условию.
        
        Args:
            table: Имя таблицы
            where: Условие WHERE (без ключевого слова WHERE)
            params: Параметры для WHERE условия
        
        Returns:
            True если запись существует, иначе False
        """
        return self.count(table=table, where=where, params=params) > 0
    
    def begin_transaction(self) -> None:
        """Начинает транзакцию."""
        self._ensure_connection()
        self._connection.autocommit = False
    
    def commit(self) -> None:
        """Коммитит транзакцию."""
        if self._connection:
            self._connection.commit()
    
    def rollback(self) -> None:
        """Откатывает транзакцию."""
        if self._connection:
            self._connection.rollback()
    
    def __enter__(self):
        """Поддержка контекстного менеджера."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Поддержка контекстного менеджера."""
        self.disconnect()
        return False
    
    # ==================== SCHEMA MANAGEMENT METHODS ====================
    
    def create_table_from_model(self, model_class, table_name: str):
        """
        Создает таблицу в базе данных на основе класса модели.
        
        Args:
            model_class: Класс модели (например, User, Table, Booking)
            table_name: Имя таблицы для создания
            
        Returns:
            True если таблица создана успешно или уже существует, иначе False
        """
        self._validate_identifier(table_name, "таблицы")
        
        # Определение схемы таблицы в зависимости от класса модели
        if model_class.__name__ == 'User':
            schema = f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    first_name VARCHAR(100),
                    last_name VARCHAR(100),
                    phone VARCHAR(20),
                    role VARCHAR(20) DEFAULT 'client',
                    status VARCHAR(20) DEFAULT 'pending',
                    avatar_url TEXT,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    last_login_at TIMESTAMP WITH TIME ZONE,
                    is_verified BOOLEAN DEFAULT FALSE
                );
                
                -- Индексы для таблицы пользователей
                CREATE INDEX IF NOT EXISTS idx_users_username ON {table_name}(username);
                CREATE INDEX IF NOT EXISTS idx_users_email ON {table_name}(email);
                CREATE INDEX IF NOT EXISTS idx_users_status ON {table_name}(status);
                CREATE INDEX IF NOT EXISTS idx_users_created_at ON {table_name}(created_at);
            """
        elif model_class.__name__ == 'Table':
            schema = f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id SERIAL PRIMARY KEY,
                    table_number VARCHAR(50) UNIQUE NOT NULL,
                    capacity INTEGER DEFAULT 2,
                    min_capacity INTEGER DEFAULT 1,
                    max_capacity INTEGER,
                    shape VARCHAR(20) DEFAULT 'round',
                    status VARCHAR(20) DEFAULT 'available',
                    location VARCHAR(255),
                    description TEXT,
                    features TEXT[],
                    price_per_hour DECIMAL(10, 2) DEFAULT 0.00,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                );
                
                -- Индексы для таблицы столов
                CREATE INDEX IF NOT EXISTS idx_tables_table_number ON {table_name}(table_number);
                CREATE INDEX IF NOT EXISTS idx_tables_status ON {table_name}(status);
                CREATE INDEX IF NOT EXISTS idx_tables_capacity ON {table_name}(capacity);
                CREATE INDEX IF NOT EXISTS idx_tables_location ON {table_name}(location);
            """
        elif model_class.__name__ == 'Booking':
            schema = f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    table_id INTEGER REFERENCES tables(id) ON DELETE CASCADE,
                    booking_date DATE NOT NULL,
                    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
                    end_time TIMESTAMP WITH TIME ZONE NOT NULL,
                    duration_minutes INTEGER DEFAULT 120,
                    guest_count INTEGER DEFAULT 2,
                    status VARCHAR(20) DEFAULT 'pending',
                    source VARCHAR(20) DEFAULT 'online',
                    special_requests TEXT,
                    notes TEXT,
                    total_amount DECIMAL(10, 2) DEFAULT 0.00,
                    deposit_amount DECIMAL(10, 2) DEFAULT 0.00,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    confirmed_at TIMESTAMP WITH TIME ZONE,
                    cancelled_at TIMESTAMP WITH TIME ZONE,
                    cancellation_reason TEXT,
                    
                    -- Проверочное ограничение на даты
                    CONSTRAINT chk_booking_dates CHECK (end_time > start_time),
                    CONSTRAINT chk_guest_count CHECK (guest_count > 0)
                );
                
                -- Индексы для таблицы бронирований
                CREATE INDEX IF NOT EXISTS idx_bookings_user_id ON {table_name}(user_id);
                CREATE INDEX IF NOT EXISTS idx_bookings_table_id ON {table_name}(table_id);
                CREATE INDEX IF NOT EXISTS idx_bookings_booking_date ON {table_name}(booking_date);
                CREATE INDEX IF NOT EXISTS idx_bookings_status ON {table_name}(status);
                CREATE INDEX IF NOT EXISTS idx_bookings_start_time ON {table_name}(start_time);
                CREATE INDEX IF NOT EXISTS idx_bookings_end_time ON {table_name}(end_time);
            """
        else:
            raise ValueError(f"Неизвестный класс модели: {model_class.__name__}. Поддерживаются: User, Table, Booking")
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(schema)
                self._connection.commit()
                return True
                
        except Error as e:
            self._connection.rollback()
            raise DatabaseError(f"Ошибка при создании таблицы {table_name}: {e}")
