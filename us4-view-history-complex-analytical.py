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
* US4: View History

   As a:  Customer
   I want: To view my total past redemptions and savings
So that: I can track my usage and app history
'''

print(us)

def view_customer_history(p_customer_id):
    
    print(f"\n--- Viewing redemption history for Customer ID: {p_customer_id} ---\n")
    
    # Get customer details
    cur.execute("""
        SELECT name, email, registration_date, status
        FROM Customer
        WHERE cid = %s;
    """, (p_customer_id,))
    
    customer_info = cur.fetchone()
    
    if customer_info is None:
        print(f"\nERROR: Customer ID {p_customer_id} does not exist!")
        return
    
    customer_name, customer_email, registration_date, status = customer_info
    
    print(f"Customer: {customer_name}")
    print(f"Email: {customer_email}")
    print(f"Registration Date: {registration_date}")
    print(f"Status: {status}")
    
    # Get total redemptions and savings summary
    print("\n--- SUMMARY: Total Redemptions and Savings ---\n")
    
    tmpl_summary = '''
    SELECT 
        COUNT(*) as total_redemptions,
        COALESCE(SUM(savings_amount), 0) as total_savings,
        COALESCE(AVG(savings_amount), 0) as avg_savings
    FROM Redemption
    WHERE customer_id = %s AND status = 'completed';
    '''
    
    cmd = cur.mogrify(tmpl_summary, (p_customer_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    summary = cur.fetchone()
    cols_summary = "total_redemptions total_savings avg_savings"
    show_table([summary], cols_summary)
    
    # Get detailed redemption history
    print("\n--- DETAILED REDEMPTION HISTORY ---\n")
    
    tmpl_details = '''
    SELECT 
        r.rid,
        r.redemption_date,
        o.title as offer_title,
        m.name as merchant_name,
        r.savings_amount,
        r.status
    FROM Redemption r
    JOIN Offer o ON r.offer_id = o.offer_id
    JOIN Merchant m ON r.merchant_id = m.mid
    WHERE r.customer_id = %s
    ORDER BY r.redemption_date DESC;
    '''
    
    cmd = cur.mogrify(tmpl_details, (p_customer_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    details = cur.fetchall()
    
    if details:
        cols_details = "rid redemption_date offer_title merchant_name savings_amount status"
        show_table(details, cols_details)
    else:
        print("No redemption history found for this customer.")
    
    # Get savings breakdown by category
    print("\n--- SAVINGS BREAKDOWN BY CATEGORY ---\n")
    
    tmpl_category = '''
    SELECT 
        c.name as category_name,
        COUNT(DISTINCT r.rid) as redemptions,
        COALESCE(SUM(r.savings_amount), 0) as total_savings
    FROM Redemption r
    JOIN Offer o ON r.offer_id = o.offer_id
    JOIN OfferCategory oc ON o.offer_id = oc.offer_id
    JOIN Category c ON oc.category_id = c.category_id
    WHERE r.customer_id = %s AND r.status = 'completed'
    GROUP BY c.name
    ORDER BY total_savings DESC;
    '''
    
    cmd = cur.mogrify(tmpl_category, (p_customer_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    category_breakdown = cur.fetchall()
    
    if category_breakdown:
        cols_category = "category_name redemptions total_savings"
        show_table(category_breakdown, cols_category)
    else:
        print("No category breakdown available.")
    
    # Get current loyalty balance
    print("\n--- CURRENT LOYALTY ACCOUNT BALANCE ---\n")
    
    tmpl_loyalty = '''
    SELECT 
        la.method_id,
        la.amount,
        la.expiry_date
    FROM Loyalty_Account la
    JOIN Payment_method pm ON la.method_id = pm.method_id
    WHERE pm.customer_id = %s;
    '''
    
    cmd = cur.mogrify(tmpl_loyalty, (p_customer_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    loyalty_info = cur.fetchall()
    
    if loyalty_info:
        cols_loyalty = "method_id balance expiry_date"
        show_table(loyalty_info, cols_loyalty)
    else:
        print("No loyalty account found for this customer.")

# Example usage: view_customer_history(customer_id)
view_customer_history(305)
