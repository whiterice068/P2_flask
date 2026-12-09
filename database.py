import sqlite3
from datetime import datetime


class UserNotFound(Exception):
    """Raise when user does not exist in database"""
    pass

class EventIdRepeated(Exception):
    """Raise when repeated event id insert into database"""
    pass


def init_db():

    conn = sqlite3.connect("P2_flask/database.db")

    with conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_info(
            user_id INTEGER PRIMARY KEY,
            username TEXT UNIQUE,
            hashed_password TEXT,
            is_vip BOOLEAN
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS event_id_table(
            date TEXT,
            event_id TEXT PRIMARY KEY
            )
        """)

        cursor.close()

    conn.close()


def insert_user(username, hashed_password, is_vip=False):

    conn = sqlite3.connect("P2_flask/database.db")

    try:
    
        with conn:
            cursor = conn.cursor()

            insert = ("""
                INSERT INTO user_info (username, hashed_password, is_vip)
                VALUES (?, ?, ?)
            """)

            cursor.execute(insert, (username, hashed_password, is_vip))
            cursor.close()

    finally:

        conn.close()


def search_user(username):

    conn = sqlite3.connect("P2_flask/database.db")
    conn.row_factory  = sqlite3.Row

    with conn:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM user_info WHERE username == ?", (username,))
        user_info = cursor.fetchone()

        cursor.close()

    conn.close()

    return user_info


def change_vip(user_id, event_id):

    conn = sqlite3.connect("P2_flask/database.db")

    try:
        
        with conn:

            cursor = conn.cursor()
            try:

                insert = ("""
                            INSERT INTO event_id_table (date, event_id)
                            VALUES (?,?)
                        """)
            
                cursor.execute(insert, (datetime.now().isoformat(), event_id))

            except sqlite3.IntegrityError as e:
                raise EventIdRepeated from e


            update = ("""
                        UPDATE user_info
                        SET is_vip = True
                        WHERE user_id = ?
                     """)

            cursor.execute(update, (user_id,))
            changed_row = cursor.rowcount

            if changed_row == 0:
                raise UserNotFound("Changed 'is_vip' row is 0")

            cursor.close()
    
    finally:

        conn.close()

    return changed_row

def check_vip(user_id):

    conn = sqlite3.connect("P2_flask/database.db")
    conn.row_factory  = sqlite3.Row
    
    try:
        
        with conn:

            cursor = conn.cursor()

            cursor.execute("SELECT is_vip FROM user_info WHERE user_id = ?", (user_id,))

            result = cursor.fetchone()

            if result:
                vip_state = result[0]

            else:

                cursor.close()
                return 0

            cursor.close()

    finally:
    
            conn.close()

    return vip_state






    