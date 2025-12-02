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
* US3: Redeem Offer

   As a:  Customer
   I want: To redeem a selected offer by entering merchant PIN
So that: The system can validate my redemption and update my savings
'''

print(us)

def redeem_offer(p_customer_id, p_offer_id, p_merchant_id, p_pin_entered):
    
    print("\n--- BEFORE EXECUTION: REDEMPTION TABLE ---\n")
    
    cols_redemption = "rid merchant_id customer_id offer_id savings_amount redemption_date status pin_entered"
    cur.execute("SELECT * FROM Redemption ORDER BY rid;")
    before_redemptions = cur.fetchall()
    show_table(before_redemptions, cols_redemption)
    
    print("\n--- BEFORE EXECUTION: LOYALTY ACCOUNT (Customer's balance) ---\n")
    
    cols_loyalty = "method_id amount expiry_date"
    cur.execute("""
        SELECT la.method_id, la.amount, la.expiry_date
        FROM Loyalty_Account la
        JOIN Payment_method pm ON la.method_id = pm.method_id
        WHERE pm.customer_id = %s;
    """, (p_customer_id,))
    before_loyalty = cur.fetchall()
    show_table(before_loyalty, cols_loyalty)
    
    # Validate merchant PIN
    cur.execute("SELECT pin_code FROM Merchant WHERE mid = %s;", (p_merchant_id,))
    merchant_pin = cur.fetchone()
    
    if merchant_pin is None:
        print(f"\nERROR: Merchant ID {p_merchant_id} does not exist!")
        return
    
    if merchant_pin[0] != p_pin_entered:
        print(f"\nERROR: Invalid PIN entered! Redemption failed.")
        return
    
    # Get offer details
    cur.execute("""
        SELECT discount_value, max_redemptions, total_redemptions, max_per_customer, status
        FROM Offer
        WHERE offer_id = %s;
    """, (p_offer_id,))
    offer_details = cur.fetchone()
    
    if offer_details is None:
        print(f"\nERROR: Offer ID {p_offer_id} does not exist!")
        return
    
    discount_value, max_redemptions, total_redemptions, max_per_customer, offer_status = offer_details
    
    # Validate offer status
    if offer_status != 'active':
        print(f"\nERROR: Offer is not active!")
        return
    
    # Check if max redemptions reached
    if total_redemptions >= max_redemptions:
        print(f"\nERROR: Offer has reached maximum redemptions!")
        return
    
    # Check customer's redemption count for this offer
    cur.execute("""
        SELECT COUNT(*) FROM Redemption
        WHERE customer_id = %s AND offer_id = %s;
    """, (p_customer_id, p_offer_id))
    customer_redemptions = cur.fetchone()[0]
    
    if customer_redemptions >= max_per_customer:
        print(f"\nERROR: Customer has reached maximum redemptions for this offer!")
        return
    
    # Get next redemption ID
    cur.execute("SELECT COALESCE(MAX(rid), 0) + 1 FROM Redemption;")
    next_rid = cur.fetchone()[0]
    
    today = date.today()
    
    # Insert redemption record
    tmpl_redemption = '''
    INSERT INTO Redemption(rid, merchant_id, customer_id, offer_id, savings_amount, redemption_date, status, pin_entered)
    VALUES (%s, %s, %s, %s, %s, %s, 'completed', %s);
    '''
    
    cmd = cur.mogrify(tmpl_redemption, (next_rid, p_merchant_id, p_customer_id, p_offer_id, discount_value, today, p_pin_entered))
    print("\n--- Inserting Redemption Record ---\n")
    print_cmd(cmd)
    cur.execute(cmd)
    
    # Update total redemptions in Offer table
    tmpl_offer = '''
    UPDATE Offer
    SET total_redemptions = total_redemptions + 1
    WHERE offer_id = %s;
    '''
    
    cmd = cur.mogrify(tmpl_offer, (p_offer_id,))
    print("\n--- Updating Offer Total Redemptions ---\n")
    print_cmd(cmd)
    cur.execute(cmd)
    
    # Update customer's loyalty account balance
    tmpl_loyalty = '''
    UPDATE Loyalty_Account
    SET amount = amount + %s
    WHERE method_id IN (
        SELECT method_id FROM Payment_method WHERE customer_id = %s
    );
    '''
    
    cmd = cur.mogrify(tmpl_loyalty, (discount_value, p_customer_id))
    print("\n--- Updating Customer Loyalty Balance ---\n")
    print_cmd(cmd)
    cur.execute(cmd)
    
    print("\n--- AFTER EXECUTION: REDEMPTION TABLE ---\n")
    cur.execute("SELECT * FROM Redemption ORDER BY rid;")
    after_redemptions = cur.fetchall()
    show_table(after_redemptions, cols_redemption)
    
    print("\n--- AFTER EXECUTION: LOYALTY ACCOUNT (Customer's updated balance) ---\n")
    cur.execute("""
        SELECT la.method_id, la.amount, la.expiry_date
        FROM Loyalty_Account la
        JOIN Payment_method pm ON la.method_id = pm.method_id
        WHERE pm.customer_id = %s;
    """, (p_customer_id,))
    after_loyalty = cur.fetchall()
    show_table(after_loyalty, cols_loyalty)
    
    print(f"\n--- SUCCESS: Offer redeemed! Customer saved ${discount_value} ---\n")
