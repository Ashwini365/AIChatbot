import sqlite3


def create_db():
    conn = sqlite3.connect('alerts.db')
    cursor = conn.cursor()

     # Users Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE,
        role TEXT -- 'admin' or 'pm'
    )''')

    # Projects Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY,
        name TEXT
    )''')

    # Project mappings
    cursor.execute('''CREATE TABLE IF NOT EXISTS project_mappings (
        user_id INTEGER,
        project_id INTEGER,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(project_id) REFERENCES projects(id)
    )''')

    # Alerts Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY,
        project_id INTEGER,
        message TEXT,
        severity TEXT,
        created_at DATE,
        FOREIGN KEY(project_id) REFERENCES projects(id)
    )''')

    # Insert data

    # users
    users = [
        (1, 'admin', 'admin'),
        (2, 'pm_1', 'pm'),
        (3, 'pm_2', 'pm')
    ]
    cursor.executemany('INSERT OR IGNORE INTO users VALUES (?,?,?)', users)

    # Projects
    projects = [(1, 'Project_X'), (2, 'Project_Y'), (3, 'Project_Z')]
    cursor.executemany('INSERT OR IGNORE INTO projects VALUES (?,?)', projects)

    # mappings
    mappings = [
        (2, 1),
        (3, 2),
        (3, 3)
    ]
    cursor.executemany('INSERT OR IGNORE INTO project_mappings VALUES (?,?)', mappings)

    # Alerts
    alerts = [
        (1, 1, 'Project_X Server Down', 'High', '2023-10-01'),
        (2, 1, 'Project_X UI Bug', 'Low', '2023-10-02'),
        (3, 2, 'Project_Y Budget Overrun', 'High', '2023-10-03'),
        (4, 3, 'Project_Z Deployment Success', 'Low', '2023-10-04')
    ]
    cursor.executemany('INSERT OR IGNORE INTO alerts VALUES (?,?,?,?,?)', alerts)

    conn.commit()
    conn.close()
    print("RBAC Database created.")


if __name__ == "__main__":
    create_db()


