import psycopg2 # type: ignore
from pprint import pprint as pp
from prettytable import PrettyTable # type: ignore
import re
from datetime import date


def c(s):
    return re.sub(r'\s+', ', ', s)

def print_cmd(cmd):
    print(cmd.decode('utf-8'))

def show_table(rows, cols='', ncols=None):
    if ncols is not None:
        cols = [('c%d' % i) for i in range(1, ncols+1)]
    else:
        cols = cols.split()
    table = PrettyTable(cols)
    table.add_rows(rows)
    print(table)

conn = psycopg2.connect(database='project', user='isdb')
conn.autocommit = True
cur = conn.cursor()


us = '''
* US1: Register an account

   As a:  Customer
   I want: To create an account on Urban Point
So that: I can access available offers and redeem deals
'''

print(us)

def register_customer(p_cid, p_name, p_email, p_phone):
    
    cols = "cid name email phone registration_date status"

    print("\n--- BEFORE EXECUTION: CUSTOMER TABLE ---\n")

    cur.execute("SELECT * FROM Customer ORDER BY cid;")
    before_rows = cur.fetchall()
    show_table(before_rows, cols)

    tmpl = '''
    INSERT INTO Customer(cid, name, email, phone, registration_date, status)
    VALUES (%s, %s, %s, %s, %s, 'active');
    '''

    today = date.today()

    cmd = cur.mogrify(tmpl, (p_cid, p_name, p_email, p_phone, today))
    print_cmd(cmd)
    cur.execute(cmd)

    print("\n--- NEW USER SUCCESSFULLY ADDED when register_customer(452, Demo User, demo.user@example.com, 5012345) is executed ---\n")

    cur.execute("SELECT * FROM Customer ORDER BY cid;")

    after_rows = cur.fetchall()
    show_table(after_rows, cols)
