import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime, date
import hashlib
import re
import logging

logger = logging.getLogger(__name__)

# Явные импорты функций
from backend import (
    create_user, get_user, get_all_users, update_user, delete_user,
    create_table, get_table, get_all_tables, update_table, delete_table,
    create_booking, get_booking, get_all_bookings, update_booking, delete_booking,
    get_bookings_by_table_and_date, check_table_availability
)
from models.user import User
from models.tables import Table
from models.booking import Booking


# Вспомогательные функции
def hash_password(password: str) -> str:
    """Хеширование пароля с использованием SHA256"""
    if not password:
        return ""
    return hashlib.sha256(password.encode()).hexdigest()

def validate_email(email: str) -> bool:
    """Проверка формата email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def safe_int(value, default=0):
    """Безопасное преобразование в целое число"""
    try:
        return int(value) if value else default
    except ValueError:
        raise ValueError(f"Неверное числовое значение: {value}")

def safe_float(value, default=0.0):
    """Безопасное преобразование в вещественное число"""
    try:
        return float(value) if value else default
    except ValueError:
        raise ValueError(f"Неверное числовое значение: {value}")

def parse_date(date_str):
    """Парсинг даты из строки"""
    if not date_str:
        return date.today()
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        raise ValueError(f"Неверный формат даты: {date_str}. Используйте формат YYYY-MM-DD")

def parse_datetime(datetime_str):
    """Парсинг даты и времени из строки"""
    if not datetime_str:
        return datetime.now()
    try:
        return datetime.strptime(datetime_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        raise ValueError(f"Неверный формат времени: {datetime_str}. Используйте формат YYYY-MM-DD HH:MM:SS")

def handle_db_connection_error(error):
    """Обработка ошибок подключения к базе данных"""
    logger.error(f"Ошибка подключения к базе данных: {error}")
    messagebox.showerror("Ошибка подключения", f"Не удалось подключиться к базе данных: {str(error)}")

DATE_FORMAT = '%Y-%m-%d'
DATETIME_FORMAT = '%Y-%m-%d %H:%M:%S'


class BookingSystemApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Система бронирования столиков")
        self.root.geometry("1000x700")
        self.root.configure(bg='#f0f0f0')
        
        # Кешированные данные
        self._users_cache = []
        self._tables_cache = []
        self._bookings_cache = []
        
        # Создаем стиль
        style = ttk.Style()
        style.theme_use('clam')
        
        # Создаем главные вкладки
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Вкладки
        self.users_frame = ttk.Frame(self.notebook)
        self.tables_frame = ttk.Frame(self.notebook)
        self.bookings_frame = ttk.Frame(self.notebook)
        self.reports_frame = ttk.Frame(self.notebook)
        
        # Добавляем вкладки
        self.notebook.add(self.users_frame, text="Пользователи")
        self.notebook.add(self.tables_frame, text="Столы")
        self.notebook.add(self.bookings_frame, text="Бронирования")
        self.notebook.add(self.reports_frame, text="Отчеты")
        
        # Создаем статусную строку
        self.status_var = tk.StringVar()
        self.status_var.set("Готово")
        status_bar = tk.Label(root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Инициализируем вкладки
        self.init_users_tab()
        self.init_tables_tab()
        self.init_bookings_tab()
        self.init_reports_tab()
    
    def init_users_tab(self):
        # Левая часть - форма создания/редактирования
        left_frame = ttk.Frame(self.users_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        # Заголовок
        tk.Label(left_frame, text="Управление пользователями", font=("Arial", 14, "bold")).pack(pady=10)
        
        # Поля ввода
        fields = [
            ("ID (для редактирования)", "user_id"),
            ("Имя пользователя", "username"),
            ("Email", "email"),
            ("Пароль", "password"),
            ("Имя", "first_name"),
            ("Фамилия", "last_name"),
            ("Телефон", "phone"),
            ("Роль", "role"),
            ("Статус", "status")
        ]
        
        self.user_entries = {}
        for label, field_name in fields:
            frame = ttk.Frame(left_frame)
            frame.pack(fill=tk.X, pady=2)
            tk.Label(frame, text=label, width=15, anchor='w').pack(side=tk.LEFT)
            entry = ttk.Entry(frame)
            if field_name in ['user_id']:  # Для полей ID добавим подсказку
                self.setup_placeholder(entry, "Для редактирования")
            entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            self.user_entries[field_name] = entry
        
        # Кнопки
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="Создать", command=self.create_user).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Обновить", command=self.update_user).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Удалить", command=self.delete_user).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Очистить", command=self.clear_user_fields).pack(side=tk.LEFT, padx=2)
        
        # Правая часть - список пользователей
        right_frame = ttk.Frame(self.users_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Поиск
        search_frame = ttk.Frame(right_frame)
        search_frame.pack(fill=tk.X, pady=5)
        tk.Label(search_frame, text="Поиск:").pack(side=tk.LEFT)
        self.user_search_var = tk.StringVar()
        self.user_search_var.trace('w', self.filter_users)
        search_entry = ttk.Entry(search_frame, textvariable=self.user_search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # Таблица пользователей
        columns = ("ID", "Имя пользователя", "Email", "Роль", "Статус")
        self.user_tree = ttk.Treeview(right_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.user_tree.heading(col, text=col)
            self.user_tree.column(col, width=120)
        
        # Прокрутка
        scrollbar_y = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.user_tree.yview)
        scrollbar_x = ttk.Scrollbar(right_frame, orient=tk.HORIZONTAL, command=self.user_tree.xview)
        self.user_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.user_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Двойной клик для редактирования
        self.user_tree.bind("<Double-1>", self.load_user_selection)
        
        # Загрузка пользователей
        self.refresh_users()
    
    def init_tables_tab(self):
        # Левая часть - форма создания/редактирования
        left_frame = ttk.Frame(self.tables_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        # Заголовок
        tk.Label(left_frame, text="Управление столами", font=("Arial", 14, "bold")).pack(pady=10)
        
        # Поля ввода
        fields = [
            ("ID (для редактирования)", "table_id"),
            ("Номер стола", "table_number"),
            ("Вместимость", "capacity"),
            ("Мин. вместимость", "min_capacity"),
            ("Макс. вместимость", "max_capacity"),
            ("Форма", "shape"),
            ("Статус", "status"),
            ("Расположение", "location"),
            ("Описание", "description"),
            ("Цена в час", "price_per_hour")
        ]
        
        self.table_entries = {}
        for label, field_name in fields:
            frame = ttk.Frame(left_frame)
            frame.pack(fill=tk.X, pady=2)
            tk.Label(frame, text=label, width=15, anchor='w').pack(side=tk.LEFT)
            entry = ttk.Entry(frame)
            if field_name in ['table_id']:  # Для полей ID добавим подсказку
                self.setup_placeholder(entry, "Для редактирования")
            entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            self.table_entries[field_name] = entry
        
        # Кнопки
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="Создать", command=self.create_table).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Обновить", command=self.update_table).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Удалить", command=self.delete_table).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Очистить", command=self.clear_table_fields).pack(side=tk.LEFT, padx=2)
        
        # Правая часть - список столов
        right_frame = ttk.Frame(self.tables_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Поиск
        search_frame = ttk.Frame(right_frame)
        search_frame.pack(fill=tk.X, pady=5)
        tk.Label(search_frame, text="Поиск:").pack(side=tk.LEFT)
        self.table_search_var = tk.StringVar()
        self.table_search_var.trace('w', self.filter_tables)
        search_entry = ttk.Entry(search_frame, textvariable=self.table_search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # Таблица столов
        columns = ("ID", "Номер", "Вместимость", "Форма", "Статус", "Расположение")
        self.table_tree = ttk.Treeview(right_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.table_tree.heading(col, text=col)
            self.table_tree.column(col, width=100)
        
        # Прокрутка
        scrollbar_y = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.table_tree.yview)
        scrollbar_x = ttk.Scrollbar(right_frame, orient=tk.HORIZONTAL, command=self.table_tree.xview)
        self.table_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.table_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Двойной клик для редактирования
        self.table_tree.bind("<Double-1>", self.load_table_selection)
        
        # Загрузка столов
        self.refresh_tables()
    
    def init_bookings_tab(self):
        # Левая часть - форма создания/редактирования
        left_frame = ttk.Frame(self.bookings_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        # Заголовок
        tk.Label(left_frame, text="Управление бронированиями", font=("Arial", 14, "bold")).pack(pady=10)
        
        # Поля ввода
        fields = [
            ("ID (для редактирования)", "booking_id"),
            ("ID пользователя", "user_id"),
            ("ID стола", "table_id"),
            ("Дата бронирования", "booking_date"),
            ("Время начала", "start_time"),
            ("Время окончания", "end_time"),
            ("Кол-во гостей", "guest_count"),
            ("Статус", "status"),
            ("Источник", "source"),
            ("Сумма", "total_amount")
        ]
        
        self.booking_entries = {}
        for label, field_name in fields:
            frame = ttk.Frame(left_frame)
            frame.pack(fill=tk.X, pady=2)
            tk.Label(frame, text=label, width=15, anchor='w').pack(side=tk.LEFT)
            entry = ttk.Entry(frame)
            if field_name in ['booking_date', 'start_time', 'end_time']:
                placeholder_text = "YYYY-MM-DD HH:MM:SS" if 'time' in field_name else "YYYY-MM-DD"
                self.setup_placeholder(entry, placeholder_text)
                # Также привязываем универсальные обработчики для валидации
                entry.bind('<FocusIn>', lambda event, e=entry: self.on_entry_click(event, e))
                entry.bind('<FocusOut>', lambda event, e=entry: self.on_focusout(event, e))
            entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            self.booking_entries[field_name] = entry
        
        # Кнопки
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="Создать", command=self.create_booking).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Обновить", command=self.update_booking).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Удалить", command=self.delete_booking).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Очистить", command=self.clear_booking_fields).pack(side=tk.LEFT, padx=2)
        
        # Правая часть - список бронирований
        right_frame = ttk.Frame(self.bookings_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Поиск
        search_frame = ttk.Frame(right_frame)
        search_frame.pack(fill=tk.X, pady=5)
        tk.Label(search_frame, text="Поиск:").pack(side=tk.LEFT)
        self.booking_search_var = tk.StringVar()
        self.booking_search_var.trace('w', self.filter_bookings)
        search_entry = ttk.Entry(search_frame, textvariable=self.booking_search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # Таблица бронирований
        columns = ("ID", "Пользователь", "Стол", "Дата", "Время", "Гости", "Статус")
        self.booking_tree = ttk.Treeview(right_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.booking_tree.heading(col, text=col)
            self.booking_tree.column(col, width=100)
        
        # Прокрутка
        scrollbar_y = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.booking_tree.yview)
        scrollbar_x = ttk.Scrollbar(right_frame, orient=tk.HORIZONTAL, command=self.booking_tree.xview)
        self.booking_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.booking_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Двойной клик для редактирования
        self.booking_tree.bind("<Double-1>", self.load_booking_selection)
        
        # Загрузка бронирований
        self.refresh_bookings()
    
    def init_reports_tab(self):
        # Простой отчет о бронированиях
        report_frame = ttk.Frame(self.reports_frame)
        report_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(report_frame, text="Отчеты и статистика", font=("Arial", 14, "bold")).pack(pady=10)
        
        # Кнопки для генерации отчетов
        buttons_frame = ttk.Frame(report_frame)
        buttons_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(buttons_frame, text="Активные бронирования", command=self.show_active_bookings).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Статистика по столам", command=self.show_table_stats).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Бронирования за день", command=self.show_daily_bookings).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Проверить доступность стола", command=self.check_table_availability).pack(side=tk.LEFT, padx=5)
        
        # Текстовая область для отчетов
        self.report_text = scrolledtext.ScrolledText(report_frame, wrap=tk.WORD)
        self.report_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Загрузка начального отчета
        self.show_active_bookings()
    
    # Функции для работы с пользователями
    def create_user(self):
        try:
            # Валидация обязательных полей
            username = self.user_entries['username'].get().strip() if self.user_entries['username'].get() else ''
            email = self.user_entries['email'].get().strip() if self.user_entries['email'].get() else ''
            password = self.user_entries['password'].get()
            
            if not username:
                messagebox.showerror("Ошибка", "Имя пользователя обязательно")
                return
            if not email:
                messagebox.showerror("Ошибка", "Email обязателен")
                return
            if not password:
                messagebox.showerror("Ошибка", "Пароль обязателен")
                return
            
            # Валидация формата email
            if email and not validate_email(email):
                messagebox.showerror("Ошибка", "Неверный формат email")
                return
            
            # Валидация телефона, если присутствует
            phone = self.user_entries['phone'].get().strip() if self.user_entries['phone'].get() else ''
            if phone and not re.match(r'^[\+]?[1-9][\d]{0,15}$', phone.replace('-', '').replace(' ', '').replace('(', '').replace(')', '')):
                messagebox.showerror("Ошибка", "Неверный формат телефона")
                return
            
            user_data = {
                'username': username,
                'email': email,
                'password_hash': hash_password(password),
                'first_name': self.user_entries['first_name'].get().strip() if self.user_entries['first_name'].get() else '',
                'last_name': self.user_entries['last_name'].get().strip() if self.user_entries['last_name'].get() else '',
                'phone': phone,
                'role': self.user_entries['role'].get().strip() if self.user_entries['role'].get() else 'client',
                'status': self.user_entries['status'].get().strip() if self.user_entries['status'].get() else 'pending'
            }
            
            # Убираем None значения, но оставляем пустые строки, 0 и False
            user_data = {k: v for k, v in user_data.items() if v is not None}
            
            self.status_var.set("Создание пользователя...")
            user_id = create_user(user_data)
            messagebox.showinfo("Успех", f"Пользователь создан с ID: {user_id}")
            self.status_var.set("Пользователь создан успешно")
            self.refresh_users()  # Это обновит кеш
            self.clear_user_fields()
        except Exception as e:
            self.status_var.set("Ошибка при создании пользователя")
            messagebox.showerror("Ошибка", f"Ошибка при создании пользователя: {str(e)}")
    
    def update_user(self):
        try:
            user_id_raw = self.user_entries['user_id'].get()
            user_id = user_id_raw if user_id_raw and user_id_raw != "Для редактирования" else None
            if not user_id:
                messagebox.showwarning("Предупреждение", "Выберите пользователя для обновления")
                return
            
            # Проверяем, что user_id - это число
            try:
                user_id = safe_int(user_id)
            except ValueError:
                messagebox.showerror("Ошибка", "ID пользователя должен быть числом")
                return
            
            # Валидация email, если он введен
            email = self.user_entries['email'].get().strip() if self.user_entries['email'].get() else ''
            if email and not validate_email(email):
                messagebox.showerror("Ошибка", "Неверный формат email")
                return
            
            # Валидация телефона, если присутствует
            phone = self.user_entries['phone'].get().strip() if self.user_entries['phone'].get() else ''
            if phone and not re.match(r'^[\+]?[1-9][\d]{0,15}$', phone.replace('-', '').replace(' ', '').replace('(', '').replace(')', '')):
                messagebox.showerror("Ошибка", "Неверный формат телефона")
                return
            
            # Проверяем пароль, если он был введен
            password = self.user_entries['password'].get()
            if password and len(password) < 6:
                messagebox.showerror("Ошибка", "Пароль должен содержать минимум 6 символов")
                return
                
            user_data = {
                'username': self.user_entries['username'].get().strip() if self.user_entries['username'].get() else None,
                'email': email if email else None,
                'password_hash': hash_password(password) if password else None,
                'first_name': self.user_entries['first_name'].get().strip() if self.user_entries['first_name'].get() else None,
                'last_name': self.user_entries['last_name'].get().strip() if self.user_entries['last_name'].get() else None,
                'phone': phone if phone else None,
                'role': self.user_entries['role'].get().strip() if self.user_entries['role'].get() else None,
                'status': self.user_entries['status'].get().strip() if self.user_entries['status'].get() else None
            }
            
            # Убираем None значения, но оставляем пустые строки, 0 и False
            user_data = {k: v for k, v in user_data.items() if v is not None}
            
            self.status_var.set("Обновление пользователя...")
            update_user(user_id, user_data)
            messagebox.showinfo("Успех", f"Пользователь с ID {user_id} обновлен")
            self.status_var.set("Пользователь обновлен успешно")
            self.refresh_users()  # Это обновит кеш
        except Exception as e:
            self.status_var.set("Ошибка при обновлении пользователя")
            messagebox.showerror("Ошибка", f"Ошибка при обновлении пользователя: {str(e)}")
    
    def delete_user(self):
        try:
            user_id_raw = self.user_entries['user_id'].get()
            user_id = user_id_raw if user_id_raw and user_id_raw != "Для редактирования" else None
            if not user_id:
                messagebox.showwarning("Предупреждение", "Выберите пользователя для удаления")
                return
            
            try:
                user_id = safe_int(user_id)
            except ValueError:
                messagebox.showerror("Ошибка", "ID пользователя должен быть числом")
                return
            
            if messagebox.askyesno("Подтверждение", f"Удалить пользователя с ID {user_id}?"):
                delete_user(user_id)
                messagebox.showinfo("Успех", f"Пользователь с ID {user_id} удален")
                self.refresh_users()  # Это обновит кеш
                self.clear_user_fields()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при удалении пользователя: {str(e)}")
    
    def load_user_selection(self, event):
        selected_item = self.user_tree.selection()
        if selected_item:
            item = self.user_tree.item(selected_item)
            user_id = item['values'][0]
            
            try:
                user = get_user(user_id)
                if user:
                    self.user_entries['user_id'].delete(0, tk.END)
                    self.user_entries['user_id'].insert(0, str(user.id))
                    self.user_entries['user_id'].config(foreground='black')
                    
                    self.user_entries['username'].delete(0, tk.END)
                    self.user_entries['username'].insert(0, str(user.username) if user.username else '')
                    
                    self.user_entries['email'].delete(0, tk.END)
                    self.user_entries['email'].insert(0, str(user.email) if user.email else '')
                    
                    self.user_entries['first_name'].delete(0, tk.END)
                    self.user_entries['first_name'].insert(0, str(user.first_name) if user.first_name else '')
                    
                    self.user_entries['last_name'].delete(0, tk.END)
                    self.user_entries['last_name'].insert(0, str(user.last_name) if user.last_name else '')
                    
                    self.user_entries['phone'].delete(0, tk.END)
                    self.user_entries['phone'].insert(0, str(user.phone) if user.phone else '')
                    
                    self.user_entries['role'].delete(0, tk.END)
                    self.user_entries['role'].insert(0, str(user.role) if user.role else 'client')
                    
                    self.user_entries['status'].delete(0, tk.END)
                    self.user_entries['status'].insert(0, str(user.status) if user.status else 'pending')
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при загрузке пользователя: {str(e)}")
    
    def clear_user_fields(self):
        for field_name, entry in self.user_entries.items():
            entry.delete(0, tk.END)
            if field_name == 'user_id':
                entry.insert(0, "Для редактирования")
                entry.config(foreground='gray')
    
    def refresh_users(self):
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        
        try:
            self.status_var.set("Загрузка пользователей...")
            users = get_all_users()
            self._users_cache = users  # Кешируем данные
            
            for user in users:
                self.user_tree.insert("", "end", values=(
                    user.id,
                    user.username,
                    user.email,
                    user.role,
                    user.status
                ))
            self.status_var.set(f"Загружено {len(users)} пользователей")
        except ConnectionError as e:
            self._users_cache = []  # Очистить кеш
            self.status_var.set("Ошибка подключения к базе данных")
            messagebox.showerror("Ошибка подключения", f"Не удалось подключиться к базе данных: {str(e)}")
        except Exception as e:
            self._users_cache = []  # Очистить кеш
            self.status_var.set("Ошибка при загрузке пользователей")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке пользователей: {str(e)}")
    
    def filter_users(self, *args):
        search_term = self.user_search_var.get().lower()
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        
        try:
            # Используем кешированные данные вместо загрузки из БД
            for user in self._users_cache:
                if (search_term in str(user.id) or 
                    search_term in (user.username or '').lower() or 
                    search_term in (user.email or '').lower() or 
                    search_term in (user.role or '').lower() or 
                    search_term in (user.status or '').lower()):
                    self.user_tree.insert("", "end", values=(
                        user.id,
                        user.username or '',
                        user.email or '',
                        user.role or '',
                        user.status or ''
                    ))
        except Exception as e:
            logger.error(f"Ошибка при фильтрации пользователей: {e}")
            self.status_var.set("Ошибка при фильтрации пользователей")
            # Не показываем messagebox для ошибок фильтрации
    
    # Функции для работы со столами
    def create_table(self):
        try:
            # Валидация обязательных полей
            table_number = self.table_entries['table_number'].get().strip() if self.table_entries['table_number'].get() else ''
            if not table_number:
                messagebox.showerror("Ошибка", "Номер стола обязателен")
                return
            
            # Проверка значений
            try:
                capacity = safe_int(self.table_entries['capacity'].get(), 2)
                if capacity <= 0:
                    messagebox.showerror("Ошибка", "Вместимость должна быть больше 0")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение вместимости: {str(e)}")
                return
            
            try:
                min_capacity = safe_int(self.table_entries['min_capacity'].get(), 1)
                if min_capacity <= 0:
                    messagebox.showerror("Ошибка", "Минимальная вместимость должна быть больше 0")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение минимальной вместимости: {str(e)}")
                return
            
            max_capacity = None
            if self.table_entries['max_capacity'].get():
                try:
                    max_capacity = safe_int(self.table_entries['max_capacity'].get())
                    if max_capacity < capacity:
                        messagebox.showerror("Ошибка", "Максимальная вместимость должна быть больше или равна вместимости")
                        return
                except ValueError as e:
                    messagebox.showerror("Ошибка", f"Неверное значение максимальной вместимости: {str(e)}")
                    return
            
            try:
                price_per_hour = safe_float(self.table_entries['price_per_hour'].get(), 0.0)
                if price_per_hour < 0:
                    messagebox.showerror("Ошибка", "Цена не может быть отрицательной")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение цены за час: {str(e)}")
                return
            
            # Валидация формы стола
            valid_shapes = ["round", "square", "rectangular", "oval", "irregular"]
            shape = self.table_entries['shape'].get().strip() if self.table_entries['shape'].get() else 'round'
            if shape and shape not in valid_shapes:
                messagebox.showerror("Ошибка", f"Неверная форма стола. Допустимые значения: {', '.join(valid_shapes)}")
                return
            
            # Валидация статуса стола
            valid_statuses = ["available", "reserved", "occupied", "unavailable", "cleaning"]
            status = self.table_entries['status'].get().strip() if self.table_entries['status'].get() else 'available'
            if status and status not in valid_statuses:
                messagebox.showerror("Ошибка", f"Неверный статус стола. Допустимые значения: {', '.join(valid_statuses)}")
                return
            
            table_data = {
                'table_number': table_number,
                'capacity': capacity,
                'min_capacity': min_capacity,
                'max_capacity': max_capacity,
                'shape': shape,
                'status': status,
                'location': self.table_entries['location'].get().strip() if self.table_entries['location'].get() else None,
                'description': self.table_entries['description'].get().strip() if self.table_entries['description'].get() else None,
                'price_per_hour': price_per_hour
            }
            
            self.status_var.set("Создание стола...")
            table_id = create_table(table_data)
            messagebox.showinfo("Успех", f"Стол создан с ID: {table_id}")
            self.status_var.set("Стол создан успешно")
            self.refresh_tables()  # Это обновит кеш
            self.clear_table_fields()
        except Exception as e:
            self.status_var.set("Ошибка при создании стола")
            messagebox.showerror("Ошибка", f"Ошибка при создании стола: {str(e)}")
    
    def update_table(self):
        try:
            table_id_raw = self.table_entries['table_id'].get()
            table_id = table_id_raw if table_id_raw and table_id_raw != "Для редактирования" else None
            if not table_id:
                messagebox.showwarning("Предупреждение", "Выберите стол для обновления")
                return
            
            # Проверяем, что table_id - это число
            try:
                table_id = safe_int(table_id)
            except ValueError:
                messagebox.showerror("Ошибка", "ID стола должен быть числом")
                return
            
            # Валидируем числовые значения
            try:
                capacity = safe_int(self.table_entries['capacity'].get(), 2)
                if capacity <= 0:
                    messagebox.showerror("Ошибка", "Вместимость должна быть положительным числом")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение вместимости: {str(e)}")
                return
            
            try:
                min_capacity = safe_int(self.table_entries['min_capacity'].get(), 1)
                if min_capacity <= 0:
                    messagebox.showerror("Ошибка", "Минимальная вместимость должна быть положительным числом")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение минимальной вместимости: {str(e)}")
                return
            
            max_capacity = None
            if self.table_entries['max_capacity'].get():
                try:
                    max_capacity = safe_int(self.table_entries['max_capacity'].get())
                    if max_capacity < capacity:
                        messagebox.showerror("Ошибка", "Максимальная вместимость должна быть больше или равна вместимости")
                        return
                except ValueError as e:
                    messagebox.showerror("Ошибка", f"Неверное значение максимальной вместимости: {str(e)}")
                    return
            
            try:
                price_per_hour = safe_float(self.table_entries['price_per_hour'].get(), 0.0)
                if price_per_hour < 0:
                    messagebox.showerror("Ошибка", "Цена не может быть отрицательной")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение цены за час: {str(e)}")
                return
            
            # Валидация формы стола
            valid_shapes = ["round", "square", "rectangular", "oval", "irregular"]
            shape = self.table_entries['shape'].get().strip() if self.table_entries['shape'].get() else 'round'
            if shape and shape not in valid_shapes:
                messagebox.showerror("Ошибка", f"Неверная форма стола. Допустимые значения: {', '.join(valid_shapes)}")
                return
            
            # Валидация статуса стола
            valid_statuses = ["available", "reserved", "occupied", "unavailable", "cleaning"]
            status = self.table_entries['status'].get().strip() if self.table_entries['status'].get() else 'available'
            if status and status not in valid_statuses:
                messagebox.showerror("Ошибка", f"Неверный статус стола. Допустимые значения: {', '.join(valid_statuses)}")
                return
            
            table_data = {
                'table_number': self.table_entries['table_number'].get().strip() if self.table_entries['table_number'].get() else None,
                'capacity': capacity,
                'min_capacity': min_capacity,
                'max_capacity': max_capacity,
                'shape': shape,
                'status': status,
                'location': self.table_entries['location'].get().strip() if self.table_entries['location'].get() else None,
                'description': self.table_entries['description'].get().strip() if self.table_entries['description'].get() else None,
                'price_per_hour': price_per_hour
            }
            
            # Убираем None значения, но оставляем 0 и False
            table_data = {k: v for k, v in table_data.items() if v is not None}
            
            self.status_var.set("Обновление стола...")
            update_table(table_id, table_data)
            messagebox.showinfo("Успех", f"Стол с ID {table_id} обновлен")
            self.status_var.set("Стол обновлен успешно")
            self.refresh_tables()  # Это обновит кеш
        except Exception as e:
            self.status_var.set("Ошибка при обновлении стола")
            messagebox.showerror("Ошибка", f"Ошибка при обновлении стола: {str(e)}")
    
    def delete_table(self):
        try:
            table_id_raw = self.table_entries['table_id'].get()
            table_id = table_id_raw if table_id_raw and table_id_raw != "Для редактирования" else None
            if not table_id:
                messagebox.showwarning("Предупреждение", "Выберите стол для удаления")
                return
            
            try:
                table_id = safe_int(table_id)
            except ValueError:
                messagebox.showerror("Ошибка", "ID стола должен быть числом")
                return
            
            if messagebox.askyesno("Подтверждение", f"Удалить стол с ID {table_id}?"):
                delete_table(table_id)
                messagebox.showinfo("Успех", f"Стол с ID {table_id} удален")
                self.refresh_tables()  # Это обновит кеш
                self.clear_table_fields()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при удалении стола: {str(e)}")
    
    def load_table_selection(self, event):
        selected_item = self.table_tree.selection()
        if selected_item:
            item = self.table_tree.item(selected_item)
            table_id = item['values'][0]
            
            try:
                # Загружаем полную информацию из БД
                table = get_table(table_id)
                if table:
                    self.table_entries['table_id'].delete(0, tk.END)
                    self.table_entries['table_id'].insert(0, str(table.id))
                    self.table_entries['table_id'].config(foreground='black')
                    
                    self.table_entries['table_number'].delete(0, tk.END)
                    self.table_entries['table_number'].insert(0, str(table.table_number) if table.table_number else '')
                    
                    self.table_entries['capacity'].delete(0, tk.END)
                    self.table_entries['capacity'].insert(0, str(table.capacity) if table.capacity is not None else '2')
                    
                    self.table_entries['min_capacity'].delete(0, tk.END)
                    self.table_entries['min_capacity'].insert(0, str(table.min_capacity) if table.min_capacity is not None else '1')
                    
                    self.table_entries['max_capacity'].delete(0, tk.END)
                    self.table_entries['max_capacity'].insert(0, str(table.max_capacity) if table.max_capacity is not None else '')
                    
                    self.table_entries['shape'].delete(0, tk.END)
                    self.table_entries['shape'].insert(0, str(table.shape) if table.shape else 'round')
                    
                    self.table_entries['status'].delete(0, tk.END)
                    self.table_entries['status'].insert(0, str(table.status) if table.status else 'available')
                    
                    self.table_entries['location'].delete(0, tk.END)
                    self.table_entries['location'].insert(0, str(table.location) if table.location else '')
                    
                    self.table_entries['description'].delete(0, tk.END)
                    self.table_entries['description'].insert(0, str(table.description) if table.description else '')
                    
                    self.table_entries['price_per_hour'].delete(0, tk.END)
                    self.table_entries['price_per_hour'].insert(0, str(table.price_per_hour) if table.price_per_hour is not None else '0.0')
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при загрузке полной информации стола: {str(e)}")
    
    def clear_table_fields(self):
        for field_name, entry in self.table_entries.items():
            entry.delete(0, tk.END)
            if field_name == 'table_id':
                entry.insert(0, "Для редактирования")
                entry.config(foreground='gray')
    
    def refresh_tables(self):
        for item in self.table_tree.get_children():
            self.table_tree.delete(item)
        
        try:
            self.status_var.set("Загрузка столов...")
            tables = get_all_tables()
            self._tables_cache = tables  # Кешируем данные
            
            for table in tables:
                self.table_tree.insert("", "end", values=(
                    table.id,
                    table.table_number,
                    table.capacity,
                    table.shape,
                    table.status,
                    table.location
                ))
            self.status_var.set(f"Загружено {len(tables)} столов")
        except ConnectionError as e:
            self._tables_cache = []  # Очистить кеш
            self.status_var.set("Ошибка подключения к базе данных")
            messagebox.showerror("Ошибка подключения", f"Не удалось подключиться к базе данных: {str(e)}")
        except Exception as e:
            self._tables_cache = []  # Очистить кеш
            self.status_var.set("Ошибка при загрузке столов")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке столов: {str(e)}")
    
    def filter_tables(self, *args):
        search_term = self.table_search_var.get().lower()
        for item in self.table_tree.get_children():
            self.table_tree.delete(item)
        
        try:
            # Используем кешированные данные вместо повторного запроса к БД
            for table in self._tables_cache:
                if (search_term in str(table.id) or 
                    search_term in (table.table_number or '').lower() or 
                    search_term in str(table.capacity or '') or 
                    search_term in (table.shape or '').lower() or 
                    search_term in (table.status or '').lower() or 
                    (table.location and search_term in (table.location or '').lower())):
                    self.table_tree.insert("", "end", values=(
                        table.id,
                        table.table_number or '',
                        table.capacity or 0,
                        table.shape or '',
                        table.status or '',
                        table.location or ''
                    ))
        except Exception as e:
            logger.error(f"Ошибка при фильтрации столов: {e}")
            self.status_var.set("Ошибка при фильтрации столов")
            # Не показываем messagebox для ошибок фильтрации
    
    # Функции для работы с бронированиями
    def create_booking(self):
        try:
            # Валидация обязательных полей
            user_id_raw = self.booking_entries['user_id'].get()
            user_id_str = user_id_raw.strip() if user_id_raw and user_id_raw != "Для редактирования" else ''
            table_id_raw = self.booking_entries['table_id'].get()
            table_id_str = table_id_raw.strip() if table_id_raw and table_id_raw != "Для редактирования" else ''
            
            if not user_id_str:
                messagebox.showerror("Ошибка", "ID пользователя обязателен")
                return
            if not table_id_str:
                messagebox.showerror("Ошибка", "ID стола обязателен")
                return
            
            # Валидация числовых значений
            try:
                user_id = safe_int(user_id_str)
                table_id = safe_int(table_id_str)
            except ValueError as e:
                messagebox.showerror("Ошибка", f"ID пользователя и ID стола должны быть числами: {str(e)}")
                return
            
            try:
                guest_count = safe_int(self.booking_entries['guest_count'].get(), 2)
                if guest_count <= 0:
                    messagebox.showerror("Ошибка", "Количество гостей должно быть больше 0")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение количества гостей: {str(e)}")
                return
            
            # Парсинг дат и времени
            try:
                booking_date_str = self.booking_entries['booking_date'].get()
                start_time_str = self.booking_entries['start_time'].get()
                end_time_str = self.booking_entries['end_time'].get()
                
                booking_date = parse_date(booking_date_str) if booking_date_str else date.today()
                start_time = parse_datetime(start_time_str) if start_time_str else datetime.now()
                end_time = parse_datetime(end_time_str) if end_time_str else datetime.now()
                
                # Проверка логики дат
                if start_time >= end_time:
                    messagebox.showerror("Ошибка", "Время окончания должно быть позже времени начала")
                    return
                    
                if booking_date != start_time.date():
                    messagebox.showerror("Ошибка", "Дата бронирования должна совпадать с датой начала")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Ошибка в формате даты/времени: {str(e)}")
                return
            
            try:
                total_amount = safe_float(self.booking_entries['total_amount'].get(), 0.0)
                if total_amount < 0:
                    messagebox.showerror("Ошибка", "Сумма не может быть отрицательной")
                    return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Неверное значение суммы: {str(e)}")
                return
            
            booking_data = {
                'user_id': user_id,
                'table_id': table_id,
                'booking_date': booking_date,
                'start_time': start_time,
                'end_time': end_time,
                'guest_count': guest_count,
                'status': self.booking_entries['status'].get().strip() if self.booking_entries['status'].get() else 'pending',
                'source': self.booking_entries['source'].get().strip() if self.booking_entries['source'].get() else 'online',
                'total_amount': total_amount
            }
            
            self.status_var.set("Создание бронирования...")
            booking_id = create_booking(booking_data)
            messagebox.showinfo("Успех", f"Бронирование создано с ID: {booking_id}")
            self.status_var.set("Бронирование создано успешно")
            self.refresh_bookings()
            self.clear_booking_fields()
        except Exception as e:
            self.status_var.set("Ошибка при создании бронирования")
            messagebox.showerror("Ошибка", f"Ошибка при создании бронирования: {str(e)}")
    
    def update_booking(self):
        try:
            booking_id_raw = self.booking_entries['booking_id'].get()
            booking_id = booking_id_raw if booking_id_raw and booking_id_raw != "Для редактирования" else None
            if not booking_id:
                messagebox.showwarning("Предупреждение", "Выберите бронирование для обновления")
                return
            
            # Проверяем, что booking_id - это число
            try:
                booking_id = safe_int(booking_id)
            except ValueError:
                messagebox.showerror("Ошибка", "ID бронирования должен быть числом")
                return
            
            # Валидируем числовые значения
            user_id = None
            if self.booking_entries['user_id'].get().strip() if self.booking_entries['user_id'].get() else '':
                try:
                    user_id = safe_int(self.booking_entries['user_id'].get())
                except ValueError:
                    messagebox.showerror("Ошибка", "Неверный ID пользователя")
                    return
            
            table_id = None
            if self.booking_entries['table_id'].get().strip() if self.booking_entries['table_id'].get() else '':
                try:
                    table_id = safe_int(self.booking_entries['table_id'].get())
                except ValueError:
                    messagebox.showerror("Ошибка", "Неверный ID стола")
                    return
            
            guest_count = 2  # значение по умолчанию
            if self.booking_entries['guest_count'].get().strip() if self.booking_entries['guest_count'].get() else '':
                try:
                    guest_count = safe_int(self.booking_entries['guest_count'].get(), 2)
                    if guest_count <= 0:
                        messagebox.showerror("Ошибка", "Количество гостей должно быть положительным числом")
                        return
                except ValueError:
                    messagebox.showerror("Ошибка", "Неверное значение количества гостей")
                    return
            
            total_amount = 0.0  # значение по умолчанию
            if self.booking_entries['total_amount'].get().strip() if self.booking_entries['total_amount'].get() else '':
                try:
                    total_amount = safe_float(self.booking_entries['total_amount'].get(), 0.0)
                    if total_amount < 0:
                        messagebox.showerror("Ошибка", "Сумма не может быть отрицательной")
                        return
                except ValueError:
                    messagebox.showerror("Ошибка", "Неверное значение суммы")
                    return
            
            # Валидируем даты
            booking_date = None
            start_time = None
            end_time = None
            try:
                if self.booking_entries['booking_date'].get().strip() if self.booking_entries['booking_date'].get() else '':
                    booking_date = parse_date(self.booking_entries['booking_date'].get())
                if self.booking_entries['start_time'].get().strip() if self.booking_entries['start_time'].get() else '':
                    start_time = parse_datetime(self.booking_entries['start_time'].get())
                if self.booking_entries['end_time'].get().strip() if self.booking_entries['end_time'].get() else '':
                    end_time = parse_datetime(self.booking_entries['end_time'].get())
                
                # Проверка логики дат
                if start_time and end_time:
                    if start_time >= end_time:
                        messagebox.showerror("Ошибка", "Время окончания должно быть позже времени начала")
                        return
                    
                    if booking_date and booking_date != start_time.date():
                        messagebox.showerror("Ошибка", "Дата бронирования должна совпадать с датой начала")
                        return
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Ошибка в формате даты/времени: {str(e)}")
                return
            
            # Валидация статуса бронирования
            valid_statuses = ['pending', 'confirmed', 'cancelled', 'completed', 'in_progress', 'no_show']
            status = self.booking_entries['status'].get().strip() if self.booking_entries['status'].get() else 'pending'
            if status and status not in valid_statuses:
                messagebox.showerror("Ошибка", f"Неверный статус бронирования. Допустимые значения: {', '.join(valid_statuses)}")
                return
            
            # Валидация источника бронирования
            valid_sources = ['online', 'phone', 'walk_in', 'mobile_app', 'third_party']
            source = self.booking_entries['source'].get().strip() if self.booking_entries['source'].get() else 'online'
            if source and source not in valid_sources:
                messagebox.showerror("Ошибка", f"Неверный источник бронирования. Допустимые значения: {', '.join(valid_sources)}")
                return
            
            booking_data = {
                'user_id': user_id,
                'table_id': table_id,
                'booking_date': booking_date,
                'start_time': start_time,
                'end_time': end_time,
                'guest_count': guest_count,
                'status': status,
                'source': source,
                'total_amount': total_amount
            }
            
            # Убираем None значения, но оставляем 0 и False
            booking_data = {k: v for k, v in booking_data.items() if v is not None}
            
            self.status_var.set("Обновление бронирования...")
            update_booking(booking_id, booking_data)
            messagebox.showinfo("Успех", f"Бронирование с ID {booking_id} обновлено")
            self.status_var.set("Бронирование обновлено успешно")
            self.refresh_bookings()  # Это обновит кеш
        except Exception as e:
            self.status_var.set("Ошибка при обновлении бронирования")
            messagebox.showerror("Ошибка", f"Ошибка при обновлении бронирования: {str(e)}")
    
    def delete_booking(self):
        try:
            booking_id_raw = self.booking_entries['booking_id'].get()
            booking_id = booking_id_raw if booking_id_raw and booking_id_raw != "Для редактирования" else None
            if not booking_id:
                messagebox.showwarning("Предупреждение", "Выберите бронирование для удаления")
                return
            
            try:
                booking_id = safe_int(booking_id)
            except ValueError:
                messagebox.showerror("Ошибка", "ID бронирования должен быть числом")
                return
            
            if messagebox.askyesno("Подтверждение", f"Удалить бронирование с ID {booking_id}?"):
                delete_booking(booking_id)
                messagebox.showinfo("Успех", f"Бронирование с ID {booking_id} удалено")
                self.refresh_bookings()  # Это обновит кеш
                self.clear_booking_fields()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при удалении бронирования: {str(e)}")
    
    def load_booking_selection(self, event):
        selected_item = self.booking_tree.selection()
        if selected_item:
            item = self.booking_tree.item(selected_item)
            booking_id = item['values'][0]
            
            try:
                booking = get_booking(booking_id)
                if booking:
                    self.booking_entries['booking_id'].delete(0, tk.END)
                    self.booking_entries['booking_id'].insert(0, str(booking.id))
                    self.booking_entries['booking_id'].config(foreground='black')
                    
                    self.booking_entries['user_id'].delete(0, tk.END)
                    self.booking_entries['user_id'].insert(0, str(booking.user_id) if booking.user_id else '')
                    
                    self.booking_entries['table_id'].delete(0, tk.END)
                    self.booking_entries['table_id'].insert(0, str(booking.table_id) if booking.table_id else '')
                    
                    self.booking_entries['booking_date'].delete(0, tk.END)
                    self.booking_entries['booking_date'].insert(0, str(booking.booking_date) if booking.booking_date else '')
                    
                    self.booking_entries['start_time'].delete(0, tk.END)
                    self.booking_entries['start_time'].insert(0, str(booking.start_time) if booking.start_time else '')
                    
                    self.booking_entries['end_time'].delete(0, tk.END)
                    self.booking_entries['end_time'].insert(0, str(booking.end_time) if booking.end_time else '')
                    
                    self.booking_entries['guest_count'].delete(0, tk.END)
                    self.booking_entries['guest_count'].insert(0, str(booking.guest_count) if booking.guest_count else '2')
                    
                    self.booking_entries['status'].delete(0, tk.END)
                    self.booking_entries['status'].insert(0, str(booking.status) if booking.status else 'pending')
                    
                    self.booking_entries['source'].delete(0, tk.END)
                    self.booking_entries['source'].insert(0, str(booking.source) if booking.source else 'online')
                    
                    self.booking_entries['total_amount'].delete(0, tk.END)
                    self.booking_entries['total_amount'].insert(0, str(booking.total_amount) if booking.total_amount is not None else '0.0')
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при загрузке бронирования: {str(e)}")
    
    def clear_booking_fields(self):
        for field_name, entry in self.booking_entries.items():
            entry.delete(0, tk.END)
            if field_name == 'booking_id':
                entry.insert(0, "Для редактирования")
                entry.config(foreground='gray')
            elif field_name in ['booking_date', 'start_time', 'end_time']:
                if 'time' in field_name:
                    entry.insert(0, "YYYY-MM-DD HH:MM:SS")
                else:
                    entry.insert(0, "YYYY-MM-DD")
                entry.config(foreground='gray')
    
    def refresh_bookings(self):
        for item in self.booking_tree.get_children():
            self.booking_tree.delete(item)
        
        try:
            self.status_var.set("Загрузка бронирований...")
            bookings = get_all_bookings()
            self._bookings_cache = bookings  # Кешируем данные
            
            for booking in bookings:
                start_time_str = booking.start_time.strftime('%H:%M') if booking.start_time else ''
                self.booking_tree.insert("", "end", values=(
                    booking.id,
                    booking.user_id,
                    booking.table_id,
                    booking.booking_date,
                    start_time_str,
                    booking.guest_count,
                    booking.status
                ))
            self.status_var.set(f"Загружено {len(bookings)} бронирований")
        except ConnectionError as e:
            self._bookings_cache = []  # Очистить кеш
            self.status_var.set("Ошибка подключения к базе данных")
            messagebox.showerror("Ошибка подключения", f"Не удалось подключиться к базе данных: {str(e)}")
        except Exception as e:
            self._bookings_cache = []  # Очистить кеш
            self.status_var.set("Ошибка при загрузке бронирований")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке бронирований: {str(e)}")
    
    def filter_bookings(self, *args):
        search_term = self.booking_search_var.get().lower()
        for item in self.booking_tree.get_children():
            self.booking_tree.delete(item)
        
        try:
            # Используем кешированные данные вместо повторного запроса к БД
            for booking in self._bookings_cache:
                if (search_term in str(booking.id) or 
                    search_term in str(booking.user_id or '') or 
                    search_term in str(booking.table_id or '') or 
                    search_term in str(booking.booking_date or '') or 
                    search_term in (booking.status or '').lower()):
                    start_time_str = booking.start_time.strftime('%H:%M') if booking.start_time else ''
                    self.booking_tree.insert("", "end", values=(
                        booking.id,
                        booking.user_id or 0,
                        booking.table_id or 0,
                        booking.booking_date or '',
                        start_time_str,
                        booking.guest_count or 0,
                        booking.status or ''
                    ))
        except Exception as e:
            logger.error(f"Ошибка при фильтрации бронирований: {e}")
            self.status_var.set("Ошибка при фильтрации бронирований")
            # Не показываем messagebox для ошибок фильтрации
    
    # Функции для отчетов
    def show_active_bookings(self):
        try:
            self.status_var.set("Загрузка активных бронирований...")
            bookings = get_all_bookings()
            active_bookings = [b for b in bookings if b.status in ['confirmed', 'pending', 'in_progress']]
            
            self.report_text.delete(1.0, tk.END)
            self.report_text.insert(tk.END, f"Активные бронирования ({len(active_bookings)}):\n\n")
            
            for booking in active_bookings:
                self.report_text.insert(tk.END, f"ID: {booking.id}, Пользователь: {booking.user_id}, Стол: {booking.table_id}, Дата: {booking.booking_date}, Статус: {booking.status}\n")
            
            self.status_var.set(f"Показано {len(active_bookings)} активных бронирований")
        except Exception as e:
            self.status_var.set("Ошибка при загрузке активных бронирований")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке отчета: {str(e)}")
    
    def show_table_stats(self):
        try:
            self.status_var.set("Загрузка статистики по столам...")
            tables = get_all_tables()
            bookings = get_all_bookings()
            
            self.report_text.delete(1.0, tk.END)
            self.report_text.insert(tk.END, f"Статистика по столам:\n\n")
            
            for table in tables:
                booked_count = sum(1 for b in bookings if b.table_id == table.id)
                self.report_text.insert(tk.END, f"Стол {table.table_number} (ID: {table.id}), Вместимость: {table.capacity}, Забронирован раз: {booked_count}, Статус: {table.status}\n")
            
            self.status_var.set(f"Показана статистика по {len(tables)} столам")
        except Exception as e:
            self.status_var.set("Ошибка при загрузке статистики по столам")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке отчета: {str(e)}")
    
    def show_daily_bookings(self):
        try:
            self.status_var.set("Загрузка бронирований за день...")
            bookings = get_all_bookings()
            today_bookings = [b for b in bookings if str(b.booking_date) == str(date.today())]
            
            self.report_text.delete(1.0, tk.END)
            self.report_text.insert(tk.END, f"Бронирования на сегодня ({date.today()}, {len(today_bookings)}):\n\n")
            
            for booking in today_bookings:
                self.report_text.insert(tk.END, f"ID: {booking.id}, Пользователь: {booking.user_id}, Стол: {booking.table_id}, Гости: {booking.guest_count}, Статус: {booking.status}\n")
            
            self.status_var.set(f"Показано {len(today_bookings)} бронирований на сегодня")
        except Exception as e:
            self.status_var.set("Ошибка при загрузке бронирований за день")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке отчета: {str(e)}")

    def check_table_availability(self):
        """Проверка доступности стола"""
        try:
            # Создаем диалоговое окно для ввода параметров проверки
            availability_window = tk.Toplevel(self.root)
            availability_window.title("Проверка доступности стола")
            availability_window.geometry("400x300")
            
            # Поля ввода
            tk.Label(availability_window, text="ID стола:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
            table_id_entry = ttk.Entry(availability_window)
            table_id_entry.grid(row=0, column=1, padx=5, pady=5)
            
            tk.Label(availability_window, text="Дата (ГГГГ-ММ-ДД):").grid(row=1, column=0, sticky='w', padx=5, pady=5)
            date_entry = ttk.Entry(availability_window)
            date_entry.grid(row=1, column=1, padx=5, pady=5)
            date_entry.insert(0, date.today().strftime('%Y-%m-%d'))
            
            tk.Label(availability_window, text="Время начала (ГГГГ-ММ-ДД ЧЧ:ММ:СС):").grid(row=2, column=0, sticky='w', padx=5, pady=5)
            start_time_entry = ttk.Entry(availability_window)
            start_time_entry.grid(row=2, column=1, padx=5, pady=5)
            start_time_entry.insert(0, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            
            tk.Label(availability_window, text="Время окончания (ГГГГ-ММ-ДД ЧЧ:ММ:СС):").grid(row=3, column=0, sticky='w', padx=5, pady=5)
            end_time_entry = ttk.Entry(availability_window)
            end_time_entry.grid(row=3, column=1, padx=5, pady=5)
            end_time = datetime.now().replace(hour=datetime.now().hour + 1)
            end_time_entry.insert(0, end_time.strftime('%Y-%m-%d %H:%M:%S'))
            
            result_text = tk.Text(availability_window, height=8, width=50)
            result_text.grid(row=4, column=0, columnspan=2, padx=5, pady=5)
            
            def perform_check():
                try:
                    table_id = int(table_id_entry.get())
                    booking_date = datetime.strptime(date_entry.get(), '%Y-%m-%d').date()
                    start_time = datetime.strptime(start_time_entry.get(), '%Y-%m-%d %H:%M:%S')
                    end_time = datetime.strptime(end_time_entry.get(), '%Y-%m-%d %H:%M:%S')
                    
                    result = check_table_availability(table_id, booking_date, start_time, end_time)
                    
                    result_text.delete(1.0, tk.END)
                    if result['available']:
                        result_text.insert(tk.END, f"✅ Стол доступен!\n")
                        result_text.insert(tk.END, f"Статус стола: {result['table'].status}\n")
                        result_text.insert(tk.END, f"Причина: {result['reason']}\n")
                    else:
                        result_text.insert(tk.END, f"❌ Стол недоступен!\n")
                        result_text.insert(tk.END, f"Причина: {result['reason']}\n")
                        
                        if 'conflicts' in result:
                            result_text.insert(tk.END, f"\nКонфликтующие бронирования:\n")
                            for conflict in result['conflicts']:
                                result_text.insert(tk.END, f"- Бронирование ID: {conflict.id}, "
                                                         f"время: {conflict.start_time} - {conflict.end_time}, "
                                                         f"гости: {conflict.guest_count}\n")
                except ValueError as ve:
                    messagebox.showerror("Ошибка", f"Неверный формат данных: {str(ve)}")
                except Exception as e:
                    messagebox.showerror("Ошибка", f"Ошибка при проверке доступности: {str(e)}")
            
            ttk.Button(availability_window, text="Проверить", command=perform_check).grid(row=5, column=0, columnspan=2, pady=10)
            
        except Exception as e:
            self.status_var.set("Ошибка при открытии окна проверки доступности")
            messagebox.showerror("Ошибка", f"Ошибка при открытии окна: {str(e)}")

    def on_entry_click(self, event, entry):
        """Обработка клика на поле ввода"""
        placeholder_texts = ["YYYY-MM-DD", "YYYY-MM-DD HH:MM:SS", "Для редактирования"]
        if entry.get() in placeholder_texts:
            entry.delete(0, "end")
            entry.config(foreground='black')

    def on_focusout(self, event, entry):
        """Обработка потери фокуса полем ввода"""
        if entry.get() == "":
            field_name = None
            # Проверяем, к какому словарю принадлежит элемент
            for name, widget in self.booking_entries.items():
                if widget == entry:
                    field_name = name
                    break
            
            if field_name:
                if 'time' in field_name:
                    entry.insert(0, "YYYY-MM-DD HH:MM:SS")
                elif 'date' in field_name:
                    entry.insert(0, "YYYY-MM-DD")
                entry.config(foreground='gray')
            else:
                # Проверяем, может быть это поле из user_entries
                for name, widget in self.user_entries.items():
                    if widget == entry:
                        field_name = name
                        break
                if field_name and field_name == 'user_id':
                    entry.insert(0, "Для редактирования")
                    entry.config(foreground='gray')
                else:
                    # Проверяем, может быть это поле из table_entries
                    for name, widget in self.table_entries.items():
                        if widget == entry:
                            field_name = name
                            break
                    if field_name and field_name == 'table_id':
                        entry.insert(0, "Для редактирования")
                        entry.config(foreground='gray')
        else:
            # Валидация формата, если поле заполнено
            field_name = None
            # Проверяем, к какому словарю принадлежит элемент
            for name, widget in self.booking_entries.items():
                if widget == entry:
                    field_name = name
                    break
            
            if field_name:
                if field_name == 'booking_date' and entry.get():
                    try:
                        parse_date(entry.get())
                    except ValueError:
                        messagebox.showerror("Ошибка", "Неверный формат даты. Используйте формат YYYY-MM-DD")
                        entry.focus_set()
                elif field_name in ['start_time', 'end_time'] and entry.get():
                    try:
                        parse_datetime(entry.get())
                    except ValueError:
                        messagebox.showerror("Ошибка", "Неверный формат времени. Используйте формат YYYY-MM-DD HH:MM:SS")
                        entry.focus_set()

    def on_entry_click_generic(self, event, entry, placeholder):
        """Обработка клика на поле ввода для общих случаев"""
        if entry.get() == placeholder:
            entry.delete(0, "end")
            entry.config(foreground='black')

    def on_focusout_generic(self, event, entry, placeholder):
        """Обработка потери фокуса полем ввода для общих случаев"""
        if entry.get() == "":
            entry.insert(0, placeholder)
            entry.config(foreground='gray')
    
    def setup_placeholder(self, entry, placeholder_text):
        """Настройка placeholder для поля ввода"""
        entry.insert(0, placeholder_text)
        entry.config(foreground='gray')
        entry.bind('<FocusIn>', lambda e: self.on_entry_click_generic(e, entry, placeholder_text))
        entry.bind('<FocusOut>', lambda e: self.on_focusout_generic(e, entry, placeholder_text))


def main():
    root = tk.Tk()
    app = BookingSystemApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()