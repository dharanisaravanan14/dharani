from db import get_connection
import json


# -------------------- GET SESSION --------------------
def get_user_session(user_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM user_sessions WHERE user_id = %s",
        (user_id,)
    )
    session = cursor.fetchone()

    cursor.close()
    conn.close()

    # If session exists → parse JSON
    if session:
        if session["last_poojas"]:
            session["last_poojas"] = json.loads(session["last_poojas"])
        else:
            session["last_poojas"] = []
        return session

    # If no session → create one
    return create_user_session(user_id)


# -------------------- CREATE SESSION --------------------
def create_user_session(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO user_sessions (user_id, state) VALUES (%s, %s)",
        (user_id, "awaiting_problem")
    )
    conn.commit()

    cursor.close()
    conn.close()

    # Return fresh session
    return {
        "user_id": user_id,
        "state": "awaiting_problem",
        "last_poojas": [],
        "booking_id": None
    }


# -------------------- UPDATE SESSION --------------------
def update_user_session(user_id, state=None, poojas=None, booking_id=None):
    conn = get_connection()
    cursor = conn.cursor()

    updates = []
    values = []

    if state is not None:
        updates.append("state = %s")
        values.append(state)

    if poojas is not None:
        updates.append("last_poojas = %s")
        values.append(json.dumps(poojas))

    if booking_id is not None:
        updates.append("booking_id = %s")
        values.append(booking_id)

    # Nothing to update
    if not updates:
        return

    values.append(user_id)

    query = f"""
        UPDATE user_sessions
        SET {', '.join(updates)}
        WHERE user_id = %s
    """

    cursor.execute(query, tuple(values))
    conn.commit()

    cursor.close()
    conn.close()