"""
FitSphere AI - Database Initialization Script
=================================================
Run this AFTER executing schema.sql to set up a working admin account
and seed sample data with proper bcrypt password hashing.

Usage:
    python seed_database.py
"""

import os
import bcrypt
import pymysql
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "fitsphere_ai"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@123"   # Change this immediately after first login!


def main():
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            hashed = bcrypt.hashpw(ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

            cur.execute("SELECT id FROM admin WHERE username=%s", (ADMIN_USERNAME,))
            existing = cur.fetchone()

            if existing:
                cur.execute(
                    "UPDATE admin SET password_hash=%s WHERE username=%s",
                    (hashed, ADMIN_USERNAME)
                )
                print(f"Updated existing admin user '{ADMIN_USERNAME}' with fresh password hash.")
            else:
                cur.execute(
                    "INSERT INTO admin (username, password_hash, full_name, email) VALUES (%s,%s,%s,%s)",
                    (ADMIN_USERNAME, hashed, "Super Admin", "admin@fitsphere.ai")
                )
                print(f"Created admin user '{ADMIN_USERNAME}'.")

        print("\n--------------------------------------------------")
        print(" Admin Login Credentials")
        print("--------------------------------------------------")
        print(f" Username : {ADMIN_USERNAME}")
        print(f" Password : {ADMIN_PASSWORD}")
        print(" URL      : /admin/login")
        print("--------------------------------------------------")
        print(" IMPORTANT: Change this password after first login!")
        print("--------------------------------------------------\n")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
