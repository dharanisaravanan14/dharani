from db import get_connection
import json

def save_interaction(user_id, user_query, recommended_poojas, selected_pooja=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO interactions (user_id, user_query, recommended_poojas, selected_pooja)
        VALUES (%s, %s, %s, %s)
        """,
        (
            user_id,
            user_query,
            json.dumps(recommended_poojas),  # convert list → string
            selected_pooja
        )
    )

    conn.commit()
    cursor.close()
    conn.close()