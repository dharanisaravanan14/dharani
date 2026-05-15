from db import get_connection

def create_booking(user_id, pooja_name, booking_date):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO bookings (user_id, pooja_name, booking_date, booking_status, payment_status)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            user_id,
            pooja_name,
            booking_date,
            "PENDING",
            "PENDING"
        )
    )

    conn.commit()

    booking_id = cursor.lastrowid

    cursor.close()
    conn.close()

    return booking_id

def confirm_booking_payment(booking_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE bookings
        SET payment_status = 'SUCCESS',
            booking_status = 'CONFIRMED'
        WHERE id = %s
    """, (booking_id,))

    conn.commit()
    cursor.close()
    conn.close()