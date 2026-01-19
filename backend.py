import logging
from datetime import date
from dotenv import load_dotenv
load_dotenv()

from postgres_driver import PostgresDriver
from models.user import User
from models.tables import Table
from models.booking import Booking


# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_tables():
    """
    Создание всех таблиц для системы бронирования
    """
    try:
        with PostgresDriver() as db:
            logger.info("Создание таблиц...")
            
            # Создаем таблицу пользователей
            user_table_created = db.create_table_from_model(User, "users")
            if user_table_created:
                logger.info("✓ Таблица 'users' создана успешно")
            
            # Создаем таблицу столов
            table_table_created = db.create_table_from_model(Table, "tables")
            if table_table_created:
                logger.info("✓ Таблица 'tables' создана успешно")
                
            # Создаем таблицу бронирований
            booking_table_created = db.create_table_from_model(Booking, "bookings")
            if booking_table_created:
                logger.info("✓ Таблица 'bookings' создана успешно")
            
            logger.info("Все таблицы успешно созданы!")
    except Exception as e:
        logger.error(f"Ошибка при создании таблиц: {e}")
        raise


# CRUD операции для модели User

def create_user(user_data: dict):
    """
    Создание нового пользователя
    """
    try:
        # Валидация данных перед вставкой
        user = User(**user_data)
        
        with PostgresDriver() as db:
            # Проверка на дублирование username
            existing_username = db.select_one(
                "users",
                where="username = %s",
                params=(user.username,),
                as_dict=True
            )
            if existing_username:
                raise ValueError(f"Пользователь с username '{user.username}' уже существует")
            
            # Проверка на дублирование email
            existing_email = db.select_one(
                "users",
                where="email = %s",
                params=(user.email,),
                as_dict=True
            )
            if existing_email:
                raise ValueError(f"Пользователь с email '{user.email}' уже существует")
            
            # Исключаем id из данных при создании новой записи
            user_data = user.to_dict(include_sensitive=True)
            if 'id' in user_data and user_data['id'] is None:
                del user_data['id']
            elif 'id' in user_data and user_data['id'] == '':
                del user_data['id']
            
            user_id = db.insert("users", user_data, return_id=True)
            logger.info(f"Пользователь создан с ID: {user_id}")
            return user_id
    except Exception as e:
        logger.error(f"Ошибка при создании пользователя: {e}")
        raise


def get_user(user_id: int):
    """
    Получение пользователя по ID
    """
    try:
        with PostgresDriver() as db:
            user_dict = db.select_by_id("users", user_id, as_dict=True)
            if user_dict:
                return User.from_dict(user_dict)
            return None
    except Exception as e:
        logger.error(f"Ошибка при получении пользователя с ID {user_id}: {e}")
        raise


def get_all_users():
    """
    Получение всех пользователей
    """
    try:
        with PostgresDriver() as db:
            users_dicts = db.select("users", as_dict=True)
            return [User.from_dict(user_dict) for user_dict in users_dicts]
    except Exception as e:
        logger.error(f"Ошибка при получении всех пользователей: {e}")
        raise


def update_user(user_id: int, user_data: dict):
    """
    Обновление пользователя по ID
    """
    try:
        # Получаем существующего пользователя
        existing_user = get_user(user_id)
        if not existing_user:
            raise ValueError(f"Пользователь с ID {user_id} не существует")
        
        # Обновляем данные
        updated_data = existing_user.to_dict(include_sensitive=True)
        updated_data.update(user_data)
        
        # Валидируем обновленные данные
        validated_user = User(**updated_data)
        
        with PostgresDriver() as db:
            rows_affected = db.update_by_id("users", user_id, validated_user.to_dict(include_sensitive=True))
            logger.info(f"Обновлено записей пользователя с ID {user_id}: {rows_affected}")
            return rows_affected
    except Exception as e:
        logger.error(f"Ошибка при обновлении пользователя с ID {user_id}: {e}")
        raise


def delete_user(user_id: int):
    """
    Удаление пользователя по ID
    """
    try:
        with PostgresDriver() as db:
            rows_affected = db.delete_by_id("users", user_id)
            logger.info(f"Удалено записей пользователя с ID {user_id}: {rows_affected}")
            return rows_affected
    except Exception as e:
        logger.error(f"Ошибка при удалении пользователя с ID {user_id}: {e}")
        raise


# CRUD операции для модели Table

def create_table(table_data: dict):
    """
    Создание нового стола
    """
    try:
        # Валидация данных перед вставкой
        table_obj = Table(**table_data)
        
        with PostgresDriver() as db:
            # Проверка на дублирование table_number
            existing_table = db.select_one(
                "tables",
                where="table_number = %s",
                params=(table_obj.table_number,),
                as_dict=True
            )
            if existing_table:
                raise ValueError(f"Стол с номером '{table_obj.table_number}' уже существует")
            
            # Исключаем id из данных при создании новой записи
            table_data = table_obj.to_dict()
            if 'id' in table_data and table_data['id'] is None:
                del table_data['id']
            elif 'id' in table_data and table_data['id'] == '':
                del table_data['id']
            
            table_id = db.insert("tables", table_data, return_id=True)
            logger.info(f"Стол создан с ID: {table_id}")
            return table_id
    except Exception as e:
        logger.error(f"Ошибка при создании стола: {e}")
        raise


def get_table(table_id: int):
    """
    Получение стола по ID
    """
    try:
        with PostgresDriver() as db:
            table_dict = db.select_by_id("tables", table_id, as_dict=True)
            if table_dict:
                return Table.from_dict(table_dict)
            return None
    except Exception as e:
        logger.error(f"Ошибка при получении стола с ID {table_id}: {e}")
        raise


def get_all_tables():
    """
    Получение всех столов
    """
    try:
        with PostgresDriver() as db:
            tables_dicts = db.select("tables", as_dict=True)
            return [Table.from_dict(table_dict) for table_dict in tables_dicts]
    except Exception as e:
        logger.error(f"Ошибка при получении всех столов: {e}")
        raise


def update_table(table_id: int, table_data: dict):
    """
    Обновление стола по ID
    """
    try:
        # Получаем существующий стол
        existing_table = get_table(table_id)
        if not existing_table:
            raise ValueError(f"Стол с ID {table_id} не существует")
        
        # Обновляем данные
        updated_data = existing_table.to_dict()
        updated_data.update(table_data)
        
        # Валидируем обновленные данные
        validated_table = Table(**updated_data)
        
        with PostgresDriver() as db:
            rows_affected = db.update_by_id("tables", table_id, validated_table.to_dict())
            logger.info(f"Обновлено записей стола с ID {table_id}: {rows_affected}")
            return rows_affected
    except Exception as e:
        logger.error(f"Ошибка при обновлении стола с ID {table_id}: {e}")
        raise


def delete_table(table_id: int):
    """
    Удаление стола по ID
    """
    try:
        with PostgresDriver() as db:
            rows_affected = db.delete_by_id("tables", table_id)
            logger.info(f"Удалено записей стола с ID {table_id}: {rows_affected}")
            return rows_affected
    except Exception as e:
        logger.error(f"Ошибка при удалении стола с ID {table_id}: {e}")
        raise


# CRUD операции для модели Booking

def create_booking(booking_data: dict):
    """
    Создание нового бронирования
    """
    try:
        user_id = booking_data.get('user_id')
        table_id = booking_data.get('table_id')
        
        with PostgresDriver() as db:
            # Начинаем транзакцию
            db.begin_transaction()
            try:
                # Проверка существования пользователя
                if user_id:
                    user_dict = db.select_by_id("users", user_id, as_dict=True)
                    if not user_dict:
                        raise ValueError(f"Пользователь с ID {user_id} не существует")
                    user = User.from_dict(user_dict)
                else:
                    user = None
                
                # Проверка существования стола
                if table_id:
                    table_dict = db.select_by_id("tables", table_id, as_dict=True)
                    if not table_dict:
                        raise ValueError(f"Стол с ID {table_id} не существует")
                    table = Table.from_dict(table_dict)
                else:
                    table = None
                
                # Валидация данных перед вставкой
                booking = Booking(**booking_data)
                
                # Проверка обязательных полей
                if not booking.start_time or not booking.end_time:
                    raise ValueError("Start time and end time are required for booking")
                
                # Проверка доступности стола
                if table and not table.is_available_for_reservation():
                    raise ValueError(f"Стол {table_id} недоступен для бронирования (статус: {table.status})")
                
                # Проверка вместимости стола
                if table and not table.can_fit_guests(booking.guest_count):
                    raise ValueError(f"Стол {table_id} не может вместить {booking.guest_count} гостей")
                
                # Проверка конфликта бронирований
                if booking.start_time and booking.end_time:
                    bookings_dicts = db.select(
                        "bookings", 
                        where="table_id = %s AND booking_date = %s AND status IN ('pending', 'confirmed', 'in_progress')",
                        params=(table_id, booking.booking_date),
                        as_dict=True
                    )
                    existing_bookings = [Booking.from_dict(booking_dict) for booking_dict in bookings_dicts]
                    
                    for existing_booking in existing_bookings:
                        if booking.conflicts_with(existing_booking):
                            raise ValueError(f"Конфликт бронирования: стол {table_id} уже забронирован на этот период")
                
                # Исключаем id из данных при создании новой записи
                booking_data = booking.to_dict()
                if 'id' in booking_data and booking_data['id'] is None:
                    del booking_data['id']
                elif 'id' in booking_data and booking_data['id'] == '':
                    del booking_data['id']
                
                # Вставка бронирования
                booking_id = db.insert("bookings", booking_data, return_id=True)
                db.commit()  # Коммитим транзакцию
                logger.info(f"Бронирование создано с ID: {booking_id}")
                return booking_id
            except Exception as e:
                db.rollback()  # Откатываем транзакцию при ошибке
                raise
    except Exception as e:
        logger.error(f"Ошибка при создании бронирования: {e}")
        raise


def get_bookings_by_table_and_date(table_id: int, booking_date: date):
    """
    Получение всех активных бронирований для стола на определенную дату
    """
    try:
        with PostgresDriver() as db:
            # Используем параметризованный запрос для безопасности
            # Фильтруем только активные бронирования
            bookings_dicts = db.select(
                "bookings", 
                where="table_id = %s AND booking_date = %s AND status IN ('pending', 'confirmed', 'in_progress')",
                params=(table_id, booking_date),
                as_dict=True
            )
            return [Booking.from_dict(booking_dict) for booking_dict in bookings_dicts]
    except Exception as e:
        logger.error(f"Ошибка при получении бронирований для стола {table_id} на дату {booking_date}: {e}")
        raise


def get_booking(booking_id: int):
    """
    Получение бронирования по ID
    """
    try:
        with PostgresDriver() as db:
            booking_dict = db.select_by_id("bookings", booking_id, as_dict=True)
            if booking_dict:
                return Booking.from_dict(booking_dict)
            return None
    except Exception as e:
        logger.error(f"Ошибка при получении бронирования с ID {booking_id}: {e}")
        raise


def get_all_bookings():
    """
    Получение всех бронирований
    """
    try:
        with PostgresDriver() as db:
            bookings_dicts = db.select("bookings", as_dict=True)
            return [Booking.from_dict(booking_dict) for booking_dict in bookings_dicts]
    except Exception as e:
        logger.error(f"Ошибка при получении всех бронирований: {e}")
        raise


def update_booking(booking_id: int, booking_data: dict):
    """
    Обновление бронирования по ID
    """
    try:
        # Получаем существующее бронирование
        existing_booking = get_booking(booking_id)
        if not existing_booking:
            raise ValueError(f"Бронирование с ID {booking_id} не существует")
        
        # Обновляем данные
        updated_data = existing_booking.to_dict()
        updated_data.update(booking_data)
        
        # Валидируем обновленные данные
        validated_booking = Booking(**updated_data)
        
        with PostgresDriver() as db:
            rows_affected = db.update_by_id("bookings", booking_id, validated_booking.to_dict())
            logger.info(f"Обновлено записей бронирования с ID {booking_id}: {rows_affected}")
            return rows_affected
    except Exception as e:
        logger.error(f"Ошибка при обновлении бронирования с ID {booking_id}: {e}")
        raise


def delete_booking(booking_id: int):
    """
    Удаление бронирования по ID
    """
    try:
        with PostgresDriver() as db:
            rows_affected = db.delete_by_id("bookings", booking_id)
            logger.info(f"Удалено записей бронирования с ID {booking_id}: {rows_affected}")
            return rows_affected
    except Exception as e:
        logger.error(f"Ошибка при удалении бронирования с ID {booking_id}: {e}")
        raise


def check_table_availability(table_id: int, booking_date, start_time, end_time):
    """
    Проверка доступности стола на указанное время
    
    Args:
        table_id: ID стола для проверки
        booking_date: Дата бронирования
        start_time: Время начала бронирования
        end_time: Время окончания бронирования
        
    Returns:
        dict: Словарь с результатами проверки
    """
    try:
        with PostgresDriver() as db:
            # Получаем стол
            table_dict = db.select_by_id("tables", table_id, as_dict=True)
            if not table_dict:
                raise ValueError(f"Стол с ID {table_id} не существует")
            
            table = Table.from_dict(table_dict)
            
            # Проверяем статус стола
            if not table.is_available_for_reservation():
                return {
                    "available": False,
                    "reason": f"Table is not available for reservation (status: {table.status})",
                    "table": table
                }
            
            # Получаем существующие бронирования для этого стола на ту же дату
            bookings_dicts = db.select(
                "bookings",
                where="table_id = %s AND booking_date = %s AND status IN ('pending', 'confirmed', 'in_progress')",
                params=(table_id, booking_date),
                as_dict=True
            )
            existing_bookings = [Booking.from_dict(booking_dict) for booking_dict in bookings_dicts]
            
            # Создаем временное бронирование для проверки конфликта
            # Используем фиктивный user_id для целей проверки конфликта
            # Убедимся, что все времена имеют одинаковый формат (с таймзоной или без)
            from datetime import datetime, timezone
            # Если start_time и end_time не имеют таймзоны, добавим UTC
            if start_time and start_time.tzinfo is None:
                start_time = start_time.replace(tzinfo=timezone.utc)
            if end_time and end_time.tzinfo is None:
                end_time = end_time.replace(tzinfo=timezone.utc)
            
            temp_booking = Booking(
                user_id=1,  # Фиктивный user_id для проверки конфликта
                table_id=table_id,
                booking_date=booking_date,
                start_time=start_time,
                end_time=end_time
            )
            
            # Проверяем на конфликты с существующими бронированиями
            conflicting_bookings = []
            for existing_booking in existing_bookings:
                if temp_booking.conflicts_with(existing_booking):
                    conflicting_bookings.append(existing_booking)
            
            if conflicting_bookings:
                return {
                    "available": False,
                    "reason": "Table is occupied for the specified time",
                    "conflicts": conflicting_bookings,
                    "table": table
                }
            
            # Если все проверки пройдены
            return {
                "available": True,
                "reason": "Table is available for reservation",
                "table": table
            }
    except Exception as e:
        logger.error(f"Ошибка при проверке доступности стола {table_id}: {e}")
        raise


if __name__ == "__main__":
    create_tables()