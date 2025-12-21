import sqlite3

from google import genai
from google.genai.types import GenerateContentConfig
API_KEY = ""
client = genai.Client(
    api_key=API_KEY,
)
DB_FILE = 'alerts.db'




def get_db_connection():
    return sqlite3.connect(DB_FILE)


def login(username):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, role FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    if user:
        return {"id": user[0], "username": username, "role": user[1]}
    return None


def get_allowed_project_ids(user):
    if user['role'] == 'admin':
        return 'ALL'

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT project_id FROM project_mappings WHERE user_id = ?", (user['id'],))
    ids = [row[0] for row in cursor.fetchall()]
    conn.close()
    return ids



def generate_sql_with_ai(user_query, allowed_ids):
    schema_info = """
    Table: alerts
    Columns: id, project_id, message, severity, created_at

    Table: projects
    Columns: id, name
    """

    if allowed_ids == 'ALL':
        security_instruction = "The user is an ADMIN. They can access data for ANY project_id."
    else:
        id_list_str = ",".join(map(str, allowed_ids))
        if not id_list_str:
            return "SELECT 'No projects assigned' as message"

        security_instruction = f"""
        IMPORTANT SECURITY RULE: 
        The user is a Project Manager. They are ONLY allowed to see data where 
        alerts.project_id IN ({id_list_str}) OR projects.id IN ({id_list_str}).
        YOU MUST ADD THIS FILTER TO THE 'WHERE' CLAUSE OF EVERY QUERY.
        Do not show data for other projects.
        """

    system_prompt = f"""
    You are a SQLite expert. 
    Given the following database schema:
    {schema_info}

    And the following SECURITY RULE:
    {security_instruction}

    Generate a valid SQLite query to answer the user's question. 
    while generating query include all cases for keywords in where clause.
        e.g., if user asks for severity 'high',  include all cases HIGH, High, high in WHERE clause
    
    Return ONLY the raw SQL query **NOT Markdown formatting**.
    user query: {user_query}
    """

    try:

        response = client.models.generate_content(
            model="gemini-2.0-flash-001",
            contents=system_prompt,
            config=GenerateContentConfig(
                max_output_tokens=500,
                temperature=0,
            )
        )
        sql_query = response.text
        sql_query = sql_query.replace("```sqlite\n", "").replace("```", "")
        return sql_query
    except Exception as e:
        return f"AI Error: {e}"


def generate_response_with_ai(user_query, db_results):

    system_prompt = f"""
    You are a helpful Project Assistant.
    Answer the user's question based ONLY on the DB results data provided below.
    
    --- DATA START ---
    {db_results}
    --- DATA END ---
    
    If the answer is not in the data, say "I couldn't find that information in your alerts."
    Do not mention "DB result" or "Data structure" in your response, just talk naturally.
    
    User Question: {user_query}
    """

    try:

        response = client.models.generate_content(
            model="gemini-2.0-flash-001",
            contents=system_prompt,
            config=GenerateContentConfig(
                max_output_tokens=500,
                temperature=0,
            )
        )
        # print("system_prompt:")
        # print(system_prompt)
        response = response.text
        return response
    except Exception as e:
        return f"AI Error: {e}"


def execute_query(sql):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if "DROP" in sql.upper() or "DELETE" in sql.upper() or "UPDATE" in sql.upper() or "INSERT" in sql.upper():
            return None,None
        cursor.execute(sql)
        columns = [description[0] for description in cursor.description]
        results = cursor.fetchall()
        return columns, results
    except sqlite3.Error as e:
        print(f"SQL Error: {e}")
        return None,None
    finally:
        conn.close()



def start_chat():
    print("--- Secure AI Alert Chatbot ---")

    while True:
        username = input("Login (Enter username 'admin', 'pm_1', or 'pm_2'): ")
        user = login(username)
        if username.lower() in ['exit', 'quit']:
            break
        if not user:
            print("User not found, Please Provide Valid User")
            continue

        else:
            allowed_ids = get_allowed_project_ids(user)
            print(f"\nWelcome, {user['username']} ({user['role']}).")
            if user['role'] == 'pm':
                print(f"Authorized Project IDs: {allowed_ids}")
            else:
                print("Authorized: FULL ACCESS")

            while True:
                query = input("\nAsk about alerts: ")
                if query.lower() in ['logout']:
                    break

                print("...Thinking (Generating SQL)...")
                sql = generate_sql_with_ai(query, allowed_ids)

                # print("Query Generated:")
                # print(sql)

                columns, data = execute_query(sql)
                if not data:
                    print("Error: Read-only access! Please Provide Valid Query")
                else:
                    output = ["-" * 30, " | ".join(columns), "-" * 30]
                    for row in data:
                        output.append(" | ".join(map(str, row)))

                    output_str=  "\n".join(output)
                    # print("...Generating Response...")


                    final_response = generate_response_with_ai(query, output_str)
                    print("AI Response:")
                    print(final_response)


if __name__ == "__main__":
    start_chat()