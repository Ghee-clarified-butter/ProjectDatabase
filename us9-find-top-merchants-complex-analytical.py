import psycopg2 # type: ignore
from pprint import pprint as pp
from prettytable import PrettyTable # type: ignore

import re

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
* US: Identify top merchants by completed redemptions

   As an:  Administrator
   I want: To assess top performers by total redemptions and discounts
So that:  I can check which merchants are most popular on the platform.
'''

print(us)


def show_top_merchants(p_aid):

    cols = "mid aid name registration_date business_type address contact_number redemptions_completed total_discounts rank"

    print("\n--- BEFORE EXECUTION: MERCHANT TABLE ---\n")

    cur.execute("SELECT mid, aid, name, status, registration_date, business_type, pin_code, address, contact_number FROM Merchant ORDER BY mid;")
    before_rows = cur.fetchall()
    show_table(before_rows, "mid aid name status registration_date business_type pin_code address contact_number")

    tmpl = f'''
    WITH merchant_counts AS (
        SELECT 
            m.mid, m.aid, m.name, m.registration_date, m.business_type, m.address, m.contact_number,
            COUNT(r.rid) FILTER (WHERE r.status = 'completed') AS redemptions_completed,
            COALESCE(SUM(r.savings_amount) FILTER (WHERE r.status = 'completed'), 0) AS total_discounts
        FROM Merchant AS m
        LEFT JOIN Redemption AS r 
            ON m.mid = r.merchant_id
        WHERE m.status = 'active'
        AND m.aid = %s
        GROUP BY m.mid, m.name
    ),
    ranked AS (
        SELECT *,
            RANK() OVER (
                ORDER BY redemptions_completed DESC, total_discounts DESC
            ) AS rank
        FROM merchant_counts
    )
    SELECT mid, aid, name, registration_date, business_type, address, contact_number, redemptions_completed, total_discounts, rank
    FROM ranked
    ORDER BY rank, mid;
    '''

    cmd = cur.mogrify(tmpl, (p_aid,))
    print_cmd(cmd)
    cur.execute(cmd)
    rows = cur.fetchall()

    print("\n--- TOP MERCHANTS BY COMPLETED REDEMPTIONS when show_top_merchant(101) is executed ---")

    show_table(rows, cols)

show_top_merchants(101)
