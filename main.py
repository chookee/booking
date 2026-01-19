#!/usr/bin/env python
"""
CLI interface for table reservation system
"""

from backend import (
    create_user, get_user, get_all_users, update_user, delete_user,
    create_table, get_table, get_all_tables, update_table, delete_table,
    create_booking, get_booking, get_all_bookings, update_booking, delete_booking,
    check_table_availability
)
from models.user import User
from models.tables import Table
from models.booking import Booking
import hashlib
from datetime import datetime, date


def hash_password(password: str) -> str:
    """Hash password using SHA256"""
    if not password:
        return ""
    return hashlib.sha256(password.encode()).hexdigest()


def cli_menu():
    """Main CLI menu"""
    while True:
        print("\n" + "="*50)
        print("TABLE RESERVATION SYSTEM")
        print("="*50)
        print("1. User Management")
        print("2. Table Management")
        print("3. Booking Management")
        print("4. Check Table Availability")
        print("5. Show All Records")
        print("0. Exit")
        print("-"*50)
        
        choice = input("Choose action: ").strip()
        
        if choice == "1":
            user_menu()
        elif choice == "2":
            table_menu()
        elif choice == "3":
            booking_menu()
        elif choice == "4":
            check_availability_cli()
        elif choice == "5":
            show_all_records()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Invalid choice, try again.")


def user_menu():
    """User management menu"""
    while True:
        print("\n--- USER MANAGEMENT ---")
        print("1. Create user")
        print("2. Show all users")
        print("3. Update user")
        print("4. Delete user")
        print("5. Back")
        
        choice = input("Choose action: ").strip()
        
        if choice == "1":
            create_user_cli()
        elif choice == "2":
            show_all_users_cli()
        elif choice == "3":
            update_user_cli()
        elif choice == "4":
            delete_user_cli()
        elif choice == "5":
            break
        else:
            print("Invalid choice")


def table_menu():
    """Table management menu"""
    while True:
        print("\n--- TABLE MANAGEMENT ---")
        print("1. Create table")
        print("2. Show all tables")
        print("3. Update table")
        print("4. Delete table")
        print("5. Back")
        
        choice = input("Choose action: ").strip()
        
        if choice == "1":
            create_table_cli()
        elif choice == "2":
            show_all_tables_cli()
        elif choice == "3":
            update_table_cli()
        elif choice == "4":
            delete_table_cli()
        elif choice == "5":
            break
        else:
            print("Invalid choice")


def booking_menu():
    """Booking management menu"""
    while True:
        print("\n--- BOOKING MANAGEMENT ---")
        print("1. Create booking")
        print("2. Show all bookings")
        print("3. Update booking")
        print("4. Delete booking")
        print("5. Back")
        
        choice = input("Choose action: ").strip()
        
        if choice == "1":
            create_booking_cli()
        elif choice == "2":
            show_all_bookings_cli()
        elif choice == "3":
            update_booking_cli()
        elif choice == "4":
            delete_booking_cli()
        elif choice == "5":
            break
        else:
            print("Invalid choice")


def create_user_cli():
    """Create user via CLI"""
    try:
        print("\n--- CREATE USER ---")
        username = input("Username: ").strip()
        email = input("Email: ").strip()
        password = input("Password: ").strip()
        first_name = input("First name (optional): ").strip() or None
        last_name = input("Last name (optional): ").strip() or None
        phone = input("Phone (optional): ").strip() or None
        role = input("Role (default client): ").strip() or "client"
        status = input("Status (default pending): ").strip() or "pending"
        
        user_data = {
            'username': username,
            'email': email,
            'password_hash': hash_password(password),
            'first_name': first_name,
            'last_name': last_name,
            'phone': phone,
            'role': role,
            'status': status
        }
        
        user_id = create_user(user_data)
        print(f"User created with ID: {user_id}")
    except Exception as e:
        print(f"Error creating user: {e}")


def show_all_users_cli():
    """Show all users"""
    try:
        users = get_all_users()
        print(f"\n--- ALL USERS ({len(users)}) ---")
        for user in users:
            print(f"ID: {user.id}, Username: {user.username}, Email: {user.email}, Role: {user.role}, Status: {user.status}")
    except Exception as e:
        print(f"Error getting users: {e}")


def update_user_cli():
    """Update user"""
    try:
        user_id = int(input("Enter user ID to update: "))
        user = get_user(user_id)
        
        if not user:
            print(f"User with ID {user_id} not found")
            return
            
        print(f"Current user: {user.username} ({user.email})")
        
        # Offer to enter new values or keep current ones
        username = input(f"New username (current: {user.username}): ").strip()
        if not username:
            username = user.username
            
        email = input(f"New email (current: {user.email}): ").strip()
        if not email:
            email = user.email
            
        first_name = input(f"New first name (current: {user.first_name or 'None'}): ").strip()
        if first_name == "":
            first_name = user.first_name
            
        last_name = input(f"New last name (current: {user.last_name or 'None'}): ").strip()
        if last_name == "":
            last_name = user.last_name
            
        phone = input(f"New phone (current: {user.phone or 'None'}): ").strip()
        if phone == "":
            phone = user.phone
            
        role = input(f"New role (current: {user.role}): ").strip()
        if not role:
            role = user.role
            
        status = input(f"New status (current: {user.status}): ").strip()
        if not status:
            status = user.status
        
        user_data = {
            'username': username,
            'email': email,
            'first_name': first_name,
            'last_name': last_name,
            'phone': phone,
            'role': role,
            'status': status
        }
        
        updated_rows = update_user(user_id, user_data)
        print(f"User updated: {updated_rows} records changed")
    except Exception as e:
        print(f"Error updating user: {e}")


def delete_user_cli():
    """Delete user"""
    try:
        user_id = int(input("Enter user ID to delete: "))
        deleted_rows = delete_user(user_id)
        print(f"Deleted: {deleted_rows} records")
    except Exception as e:
        print(f"Error deleting user: {e}")


def create_table_cli():
    """Create table via CLI"""
    try:
        print("\n--- CREATE TABLE ---")
        table_number = input("Table number: ").strip()
        capacity = int(input("Capacity (default 2): ") or "2")
        min_capacity = int(input("Min capacity (default 1): ") or "1")
        max_capacity_input = input("Max capacity (optional): ").strip()
        max_capacity = int(max_capacity_input) if max_capacity_input else None
        shape = input("Shape (round/square/rectangular/oval/irregular, default round): ").strip() or "round"
        status = input("Status (available/reserved/occupied/unavailable/cleaning, default available): ").strip() or "available"
        location = input("Location (optional): ").strip() or None
        description = input("Description (optional): ").strip() or None
        price_per_hour = float(input("Price per hour (default 0.0): ") or "0.0")
        
        table_data = {
            'table_number': table_number,
            'capacity': capacity,
            'min_capacity': min_capacity,
            'max_capacity': max_capacity,
            'shape': shape,
            'status': status,
            'location': location,
            'description': description,
            'price_per_hour': price_per_hour
        }
        
        table_id = create_table(table_data)
        print(f"Table created with ID: {table_id}")
    except Exception as e:
        print(f"Error creating table: {e}")


def show_all_tables_cli():
    """Show all tables"""
    try:
        tables = get_all_tables()
        print(f"\n--- ALL TABLES ({len(tables)}) ---")
        for table in tables:
            print(f"ID: {table.id}, Number: {table.table_number}, Capacity: {table.capacity}, Status: {table.status}, Location: {table.location}")
    except Exception as e:
        print(f"Error getting tables: {e}")


def update_table_cli():
    """Update table"""
    try:
        table_id = int(input("Enter table ID to update: "))
        table = get_table(table_id)
        
        if not table:
            print(f"Table with ID {table_id} not found")
            return
            
        print(f"Current table: {table.table_number} (capacity: {table.capacity})")
        
        table_number = input(f"New table number (current: {table.table_number}): ").strip()
        if not table_number:
            table_number = table.table_number
            
        capacity_input = input(f"New capacity (current: {table.capacity}): ").strip()
        capacity = int(capacity_input) if capacity_input else table.capacity
        
        min_capacity_input = input(f"New min capacity (current: {table.min_capacity}): ").strip()
        min_capacity = int(min_capacity_input) if min_capacity_input else table.min_capacity
        
        max_capacity_input = input(f"New max capacity (current: {table.max_capacity}): ").strip()
        max_capacity = int(max_capacity_input) if max_capacity_input else table.max_capacity
        
        shape = input(f"New shape (current: {table.shape}): ").strip()
        if not shape:
            shape = table.shape
            
        status = input(f"New status (current: {table.status}): ").strip()
        if not status:
            status = table.status
            
        location = input(f"New location (current: {table.location or 'None'}): ").strip()
        if location == "":
            location = table.location
            
        description = input(f"New description (current: {table.description or 'None'}): ").strip()
        if description == "":
            description = table.description
            
        price_per_hour_input = input(f"New price per hour (current: {table.price_per_hour}): ").strip()
        price_per_hour = float(price_per_hour_input) if price_per_hour_input else table.price_per_hour
        
        table_data = {
            'table_number': table_number,
            'capacity': capacity,
            'min_capacity': min_capacity,
            'max_capacity': max_capacity,
            'shape': shape,
            'status': status,
            'location': location,
            'description': description,
            'price_per_hour': price_per_hour
        }
        
        updated_rows = update_table(table_id, table_data)
        print(f"Table updated: {updated_rows} records changed")
    except Exception as e:
        print(f"Error updating table: {e}")


def delete_table_cli():
    """Delete table"""
    try:
        table_id = int(input("Enter table ID to delete: "))
        deleted_rows = delete_table(table_id)
        print(f"Deleted: {deleted_rows} records")
    except Exception as e:
        print(f"Error deleting table: {e}")


def create_booking_cli():
    """Create booking via CLI"""
    try:
        print("\n--- CREATE BOOKING ---")
        user_id = int(input("User ID: "))
        table_id = int(input("Table ID: "))
        booking_date = input("Booking date (YYYY-MM-DD): ")
        start_time = input("Start time (YYYY-MM-DD HH:MM:SS): ")
        end_time = input("End time (YYYY-MM-DD HH:MM:SS): ")
        guest_count = int(input("Number of guests (default 2): ") or "2")
        status = input("Status (pending/confirmed/cancelled/completed/in_progress/no_show, default pending): ").strip() or "pending"
        source = input("Source (online/phone/walk_in/mobile_app/third_party, default online): ").strip() or "online"
        special_requests = input("Special requests (optional): ").strip() or None
        total_amount = float(input("Total amount (default 0.0): ") or "0.0")
        
        booking_data = {
            'user_id': user_id,
            'table_id': table_id,
            'booking_date': datetime.strptime(booking_date, '%Y-%m-%d').date(),
            'start_time': datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S'),
            'end_time': datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S'),
            'guest_count': guest_count,
            'status': status,
            'source': source,
            'special_requests': special_requests,
            'total_amount': total_amount
        }
        
        booking_id = create_booking(booking_data)
        print(f"Booking created with ID: {booking_id}")
    except Exception as e:
        print(f"Error creating booking: {e}")


def show_all_bookings_cli():
    """Show all bookings"""
    try:
        bookings = get_all_bookings()
        print(f"\n--- ALL BOOKINGS ({len(bookings)}) ---")
        for booking in bookings:
            print(f"ID: {booking.id}, User: {booking.user_id}, Table: {booking.table_id}, "
                  f"Date: {booking.booking_date}, Time: {booking.start_time} - {booking.end_time}, "
                  f"Guests: {booking.guest_count}, Status: {booking.status}")
    except Exception as e:
        print(f"Error getting bookings: {e}")


def update_booking_cli():
    """Update booking"""
    try:
        booking_id = int(input("Enter booking ID to update: "))
        booking = get_booking(booking_id)
        
        if not booking:
            print(f"Booking with ID {booking_id} not found")
            return
            
        print(f"Current booking: table {booking.table_id}, user {booking.user_id}")
        
        user_id_input = input(f"New user ID (current: {booking.user_id}): ").strip()
        user_id = int(user_id_input) if user_id_input else booking.user_id
        
        table_id_input = input(f"New table ID (current: {booking.table_id}): ").strip()
        table_id = int(table_id_input) if table_id_input else booking.table_id
        
        booking_date_input = input(f"New date (current: {booking.booking_date}): ").strip()
        booking_date = datetime.strptime(booking_date_input, '%Y-%m-%d').date() if booking_date_input else booking.booking_date
        
        start_time_input = input(f"New start time (current: {booking.start_time}): ").strip()
        start_time = datetime.strptime(start_time_input, '%Y-%m-%d %H:%M:%S') if start_time_input else booking.start_time
        
        end_time_input = input(f"New end time (current: {booking.end_time}): ").strip()
        end_time = datetime.strptime(end_time_input, '%Y-%m-%d %H:%M:%S') if end_time_input else booking.end_time
        
        guest_count_input = input(f"New guest count (current: {booking.guest_count}): ").strip()
        guest_count = int(guest_count_input) if guest_count_input else booking.guest_count
        
        status = input(f"New status (current: {booking.status}): ").strip()
        if not status:
            status = booking.status
            
        source = input(f"New source (current: {booking.source}): ").strip()
        if not source:
            source = booking.source
            
        special_requests = input(f"New special requests (current: {booking.special_requests or 'None'}): ").strip()
        if special_requests == "":
            special_requests = booking.special_requests
            
        total_amount_input = input(f"New total amount (current: {booking.total_amount}): ").strip()
        total_amount = float(total_amount_input) if total_amount_input else booking.total_amount
        
        booking_data = {
            'user_id': user_id,
            'table_id': table_id,
            'booking_date': booking_date,
            'start_time': start_time,
            'end_time': end_time,
            'guest_count': guest_count,
            'status': status,
            'source': source,
            'special_requests': special_requests,
            'total_amount': total_amount
        }
        
        updated_rows = update_booking(booking_id, booking_data)
        print(f"Booking updated: {updated_rows} records changed")
    except Exception as e:
        print(f"Error updating booking: {e}")


def delete_booking_cli():
    """Delete booking"""
    try:
        booking_id = int(input("Enter booking ID to delete: "))
        deleted_rows = delete_booking(booking_id)
        print(f"Deleted: {deleted_rows} records")
    except Exception as e:
        print(f"Error deleting booking: {e}")


def check_availability_cli():
    """Check table availability via CLI"""
    try:
        print("\n--- CHECK TABLE AVAILABILITY ---")
        table_id = int(input("Table ID: "))
        booking_date = input("Booking date (YYYY-MM-DD): ")
        start_time = input("Start time (YYYY-MM-DD HH:MM:SS): ")
        end_time = input("End time (YYYY-MM-DD HH:MM:SS): ")
        
        parsed_date = datetime.strptime(booking_date, '%Y-%m-%d').date()
        parsed_start = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
        parsed_end = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
        
        result = check_table_availability(table_id, parsed_date, parsed_start, parsed_end)
        
        print(f"\n--- CHECK RESULT ---")
        if result['available']:
            print(f"✅ Table is available for booking!")
            print(f"Table status: {result['table'].status}")
            print(f"Reason: {result['reason']}")
        else:
            print(f"❌ Table is not available!")
            print(f"Reason: {result['reason']}")
            
            if 'conflicts' in result:
                print(f"\nConflicting bookings:")
                for conflict in result['conflicts']:
                    print(f"  - ID: {conflict.id}, time: {conflict.start_time} - {conflict.end_time}, guests: {conflict.guest_count}")
    except Exception as e:
        print(f"Error checking availability: {e}")


def show_all_records():
    """Show all records of all types"""
    try:
        users = get_all_users()
        tables = get_all_tables()
        bookings = get_all_bookings()
        
        print(f"\n--- ALL RECORDS ---")
        print(f"Users: {len(users)}")
        print(f"Tables: {len(tables)}")
        print(f"Bookings: {len(bookings)}")
        
        print("\n--- LAST USERS ---")
        for user in users[-3:]:  # last 3
            print(f"  ID: {user.id}, Username: {user.username}, Email: {user.email}")
            
        print("\n--- LAST TABLES ---")
        for table in tables[-3:]:  # last 3
            print(f"  ID: {table.id}, Number: {table.table_number}, Capacity: {table.capacity}")
            
        print("\n--- LAST BOOKINGS ---")
        for booking in bookings[-3:]:  # last 3
            print(f"  ID: {booking.id}, User: {booking.user_id}, Table: {booking.table_id}, Date: {booking.booking_date}")
    except Exception as e:
        print(f"Error getting records: {e}")


if __name__ == "__main__":
    cli_menu()