import psycopg2 # type: ignore
from pprint import pprint as pp
from prettytable import PrettyTable # type: ignore
import re
from datetime import date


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
* US2: Search Offers

   As a:  Customer
   I want: To search for offers by category
So that: I can look for deals that match my needs
'''

print(us)

def search_offers_by_category(category_name):
    
    cols = "oid title brand_name"

    print(f"\n--- Searching for offers in category: {category_name} ---\n")

    tmpl = '''
    SELECT DISTINCT o.offer_id, o.title, b.brand_name
    FROM Offer o
    JOIN offerCategory oc ON o.offer_id = oc.offer_id
    JOIN Category c ON oc.category_id = c.category_id
    JOIN categoryBrand cb ON c.category_id = cb.category_id
    JOIN Brand b ON cb.brand_id = b.brand_id
    WHERE c.name = %s;
    '''

    cmd = cur.mogrify(tmpl, (category_name,))
    print_cmd(cmd)
    cur.execute(cmd)

    rows = cur.fetchall()
    show_table(rows, cols)


