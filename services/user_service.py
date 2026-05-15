from db import get_connection

def get_or_create_user(phone_number):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Check if user exists
    cursor.execute(
        "SELECT * FROM users WHERE phone_number = %s",
        (phone_number,)
    )
    user = cursor.fetchone()

    if user:
        cursor.close()
        conn.close()
        return user

    # Create new user
    cursor.execute(
        "INSERT INTO users (phone_number) VALUES (%s)",
        (phone_number,)
    )
    conn.commit()

    # Fetch newly created user
    cursor.execute(
        "SELECT * FROM users WHERE phone_number = %s",
        (phone_number,)
    )
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    return user