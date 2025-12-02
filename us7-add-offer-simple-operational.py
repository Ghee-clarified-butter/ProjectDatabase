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
* US7: Add Offer

   As a:  Merchant
   I want: To create a new offer or deal
So that: I can attract customers to avail my service
'''

print(us)

def add_offer(p_merchant_id, p_title, p_description, p_discount_value, p_original_price, 
              p_valid_from, p_valid_to, p_max_redemptions, p_max_per_customer, 
              p_daily_cap, p_terms_and_conditions, p_category_ids):
    
    print(f"\n--- Creating new offer for Merchant ID: {p_merchant_id} ---\n")
    
    # Validate merchant exists and is active
    cur.execute("""
        SELECT name, status
        FROM Merchant
        WHERE mid = %s;
    """, (p_merchant_id,))
    
    merchant_info = cur.fetchone()
    
    if merchant_info is None:
        print(f"\nERROR: Merchant ID {p_merchant_id} does not exist!")
        return
    
    merchant_name, merchant_status = merchant_info
    
    if merchant_status != 'active':
        print(f"\nERROR: Merchant {merchant_name} is not active. Only active merchants can create offers!")
        return
    
    print(f"Merchant: {merchant_name} (Status: {merchant_status})")
    
    # Get next offer ID
    cur.execute("SELECT COALESCE(MAX(offer_id), 0) + 1 FROM Offer;")
    next_offer_id = cur.fetchone()[0]
    
    print(f"\n--- BEFORE EXECUTION: Current offers for {merchant_name} ---\n")
    
    cur.execute("""
        SELECT offer_id, title, status, discount_value, max_redemptions, total_redemptions
        FROM Offer
        WHERE mid = %s
        ORDER BY offer_id DESC
        LIMIT 5;
    """, (p_merchant_id,))
    
    before_offers = cur.fetchall()
    
    if before_offers:
        cols_before = "offer_id title status discount_value max_redemptions total_redemptions"
        show_table(before_offers, cols_before)
    else:
        print("No existing offers for this merchant.")
    
    # Insert new offer
    tmpl_offer = '''
    INSERT INTO Offer(offer_id, mid, title, description, discount_value, original_price, 
                     status, valid_from, valid_to, max_redemptions, total_redemptions, 
                     max_per_customer, daily_cap, terms_and_conditions)
    VALUES (%s, %s, %s, %s, %s, %s, 'active', %s, %s, %s, 0, %s, %s, %s);
    '''
    
    cmd = cur.mogrify(tmpl_offer, (next_offer_id, p_merchant_id, p_title, p_description, 
                                   p_discount_value, p_original_price, p_valid_from, 
                                   p_valid_to, p_max_redemptions, p_max_per_customer, 
                                   p_daily_cap, p_terms_and_conditions))
    
    print("\n--- Inserting New Offer ---\n")
    print_cmd(cmd)
    cur.execute(cmd)
    
    # Link offer to categories
    if p_category_ids:
        print("\n--- Linking Offer to Categories ---\n")
        
        for category_id in p_category_ids:
            # Validate category exists
            cur.execute("SELECT name FROM Category WHERE category_id = %s;", (category_id,))
            category_info = cur.fetchone()
            
            if category_info is None:
                print(f"WARNING: Category ID {category_id} does not exist. Skipping.")
                continue
            
            tmpl_category = '''
            INSERT INTO OfferCategory(offer_id, category_id)
            VALUES (%s, %s);
            '''
            
            cmd = cur.mogrify(tmpl_category, (next_offer_id, category_id))
            print_cmd(cmd)
            cur.execute(cmd)
            print(f"Linked to category: {category_info[0]}")
    
    print(f"\n--- AFTER EXECUTION: Updated offers for {merchant_name} ---\n")
    
    cur.execute("""
        SELECT offer_id, title, status, discount_value, max_redemptions, total_redemptions
        FROM Offer
        WHERE mid = %s
        ORDER BY offer_id DESC
        LIMIT 5;
    """, (p_merchant_id,))
    
    after_offers = cur.fetchall()
    cols_after = "offer_id title status discount_value max_redemptions total_redemptions"
    show_table(after_offers, cols_after)
    
    # Show offer details with categories
    print("\n--- NEW OFFER DETAILS ---\n")
    
    tmpl_details = '''
    SELECT 
        o.offer_id,
        o.title,
        o.description,
        o.discount_value,
        o.original_price,
        o.valid_from,
        o.valid_to,
        o.max_redemptions,
        o.max_per_customer,
        o.daily_cap,
        STRING_AGG(c.name, ', ') as categories
    FROM Offer o
    LEFT JOIN OfferCategory oc ON o.offer_id = oc.offer_id
    LEFT JOIN Category c ON oc.category_id = c.category_id
    WHERE o.offer_id = %s
    GROUP BY o.offer_id;
    '''
    
    cmd = cur.mogrify(tmpl_details, (next_offer_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    offer_details = cur.fetchone()
    
    print(f"\nOffer ID: {offer_details[0]}")
    print(f"Title: {offer_details[1]}")
    print(f"Description: {offer_details[2]}")
    print(f"Discount: ${offer_details[3]}")
    print(f"Original Price: ${offer_details[4]}")
    print(f"Valid From: {offer_details[5]}")
    print(f"Valid To: {offer_details[6]}")
    print(f"Max Redemptions: {offer_details[7]}")
    print(f"Max Per Customer: {offer_details[8]}")
    print(f"Daily Cap: {offer_details[9]}")
    print(f"Categories: {offer_details[10] if offer_details[10] else 'None'}")
    
    print(f"\n✅ SUCCESS: New offer created with ID {next_offer_id}!\n")
    
    return next_offer_id
