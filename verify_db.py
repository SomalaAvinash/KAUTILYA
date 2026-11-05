import sqlite3

connection = sqlite3.connect("autopay_manager.db")
cursor = connection.cursor()

cursor.execute("""
    SELECT name FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
""")

tables = cursor.fetchall()

for table in tables:
    print(table[0])

print("Total tables:", len(tables))

connection.close()