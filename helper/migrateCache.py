# don't use psycopg2
import yaml
from configparser import ConfigParser

import psycopg2
import os

def config(filename='../database.ini', section='postgresql'):
    parser = ConfigParser()
    parser.read(filename)

    db = {}
    if parser.has_section(section):
        params = parser.items(section)
        for param in params:
            db[param[0]] = param[1]
    else:
        raise Exception('Section {0} not found in the {1} file'.format(section, filename))

    return db


# print(YAML_FILE)

test = None

conn = psycopg2.connect(**config())
cur = conn.cursor()
# cur.execute("CREATE TABLE IF NOT EXISTS tracks (id TEXT PRIMARY KEY, title TEXT, weight INT)")
# cur.execute("DELETE FROM tracks")


# # REMEMBER: Title: id, weight -> id: title, weight


# with open(YAML_FILE, 'r') as f:
# 	test = yaml.safe_load(f)

# for title, details in test.items():
# 	identifier = details.get('ID')
# 	weight = details.get('weight')
# 	cur.execute("INSERT INTO tracks (id, title, weight) VALUES (%s, %s, %s)", [identifier, title, weight])

# conn.commit()


# cur.execute("SELECT * FROM tracks")
# rows = cur.fetchall()
# print("\nDatabase Contents:")
# for row in rows:
#     print(row)


uff = 'LORNA SHORE - To the Hellfire '

# query = "SELECT title, id, weight FROM tracks ORDER BY weight DESC LIMIT 25"

query = "SELECT id FROM tracks \
WHERE similarity(title, %s) > 0.8 \
LIMIT 1"


cur.execute(query, (uff,))  # Ensure string parameter is passed correctly
results = cur.fetchall()

# if result:
#     for row in result:
#         print(row)  # Print each row to check the output
# else:
#     print("No results found.")
if results:
	print(results[0])
else:
	print('None')

cur.close()
conn.close()
