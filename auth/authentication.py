
import re
import bcrypt

from database.connection import get_connection, close_connection


# ==================================
# EMAIL VALIDATION
# ==================================

def validate_email(email):

    pattern = r"^[\w\.+-]+@[\w\.-]+\.[A-Za-z]{2,}$"

    return re.match(pattern, email) is not None


# ==================================
# PASSWORD HASHING
# ==================================

def hash_password(password):

    password_bytes = password.encode("utf-8")

    salt = bcrypt.gensalt()

    hashed = bcrypt.hashpw(password_bytes, salt)

    return hashed.decode("utf-8")


# ==================================
# PASSWORD VERIFICATION
# ==================================

def verify_password(password, hashed_password):

    if not password or not hashed_password:
        return False

    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


# ==================================
# USER REGISTRATION
# ==================================

def register_user(full_name, email, password):

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name or not email or not password:
        return False, "All fields are required!"

    if not validate_email(email):
        return False, "Please enter a valid email!"

    if len(password) < 8:
        return False, "Password must be at least 8 characters!"

    if len(password.encode("utf-8")) > 72:
        return False, "Password is too long!"

    connection = get_connection()

    if not connection:
        return False, "Database connection failed!"

    cursor = None

    try:

        cursor = connection.cursor()

        # Check existing email
        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return False, "Email already registered!"

        # Hash password
        password_hash = hash_password(password)

        # Insert user
        query = """
        INSERT INTO users
        (full_name, email, password_hash)
        VALUES (%s, %s, %s)
        """

        cursor.execute(
            query,
            (full_name, email, password_hash)
        )

        connection.commit()

        return True, "Registration successful!"

    except Exception as e:

        if connection.is_connected():
            connection.rollback()

        print("Registration Error:", e)

        return False, "Registration failed!"

    finally:

        close_connection(connection, cursor)


# ==================================
# USER LOGIN
# ==================================

def login_user(email, password):

    email = email.strip().lower()

    if not email or not password:
        return False, "Email and password are required!"

    connection = get_connection()

    if not connection:
        return False, "Database connection failed!"

    cursor = None

    try:

        cursor = connection.cursor(dictionary=True)

        query = """
        SELECT id, full_name, email, password_hash
        FROM users
        WHERE email = %s
        """

        cursor.execute(query, (email,))

        user = cursor.fetchone()

        if not user:
            return False, "Invalid email or password!"

        if verify_password(password, user["password_hash"]):

            user.pop("password_hash")

            return True, user

        return False, "Invalid email or password!"

    except Exception as e:

        print("Login Error:", e)

        return False, "Login failed!"

    finally:

        close_connection(connection, cursor)


# ==================================
# PROFILE & PASSWORD MANAGEMENT
# ==================================

def get_user_profile(user_id):
    """Fetch non-sensitive user profile details for the logged-in user."""
    connection = get_connection()
    if not connection:
        return False, "Database connection failed!"

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, full_name, email, created_at FROM users WHERE id = %s",
            (user_id,),
        )
        user = cursor.fetchone()
        if not user:
            return False, "User account not found."
        return True, user
    except Exception as e:
        print("Profile Fetch Error:", e)
        return False, "Unable to load profile."
    finally:
        close_connection(connection, cursor)


def update_user_profile(user_id, full_name):
    """Update the logged-in user's full name."""
    clean_name = " ".join((full_name or "").strip().split())
    if not clean_name:
        return False, "Full name cannot be empty."
    if len(clean_name) > 100:
        return False, "Full name must be 100 characters or fewer."

    connection = get_connection()
    if not connection:
        return False, "Database connection failed!"

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE users SET full_name = %s WHERE id = %s",
            (clean_name, user_id),
        )
        connection.commit()
        if cursor.rowcount == 0:
            return False, "User account not found."
        return True, clean_name
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Profile Update Error:", e)
        return False, "Unable to update profile."
    finally:
        close_connection(connection, cursor)


def change_user_password(user_id, current_password, new_password):
    """Verify current password with bcrypt and update to a new bcrypt hash."""
    if not current_password or not new_password:
        return False, "All password fields are required."

    if len(new_password) < 8:
        return False, "New password must be at least 8 characters."

    if len(new_password.encode("utf-8")) > 72:
        return False, "New password is too long (max 72 bytes)."

    if current_password == new_password:
        return False, "New password must be different from your current password."

    connection = get_connection()
    if not connection:
        return False, "Database connection failed!"

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT password_hash FROM users WHERE id = %s",
            (user_id,),
        )
        row = cursor.fetchone()
        if not row:
            return False, "User account not found."

        if not verify_password(current_password, row["password_hash"]):
            return False, "Current password is incorrect."

        new_hash = hash_password(new_password)
        cursor.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (new_hash, user_id),
        )
        connection.commit()
        return True, "Password updated successfully!"
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Password Change Error:", e)
        return False, "Unable to change password."
    finally:
        close_connection(connection, cursor)
