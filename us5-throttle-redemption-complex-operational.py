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
* US5: Throttle Redemption

   As a:  Administrator
   I want: The system to remove an offer once it crosses a set redemption threshold
So that: Merchants don't suffer losses, and app maintains balanced usage
'''

print(us)

def throttle_redemption(p_offer_id, p_threshold_percentage=90):
    
    print(f"\n--- Checking redemption threshold for Offer ID: {p_offer_id} ---\n")
    print(f"Threshold: {p_threshold_percentage}% of max_redemptions\n")
    
    # Get offer details
    cur.execute("""
        SELECT 
            offer_id,
            title,
            status,
            max_redemptions,
            total_redemptions,
            mid
        FROM Offer
        WHERE offer_id = %s;
    """, (p_offer_id,))
    
    offer_info = cur.fetchone()
    
    if offer_info is None:
        print(f"\nERROR: Offer ID {p_offer_id} does not exist!")
        return
    
    offer_id, title, status, max_redemptions, total_redemptions, merchant_id = offer_info
    
    # Calculate redemption percentage
    redemption_percentage = (total_redemptions / max_redemptions * 100) if max_redemptions > 0 else 0
    
    print("--- BEFORE EXECUTION: OFFER STATUS ---\n")
    
    cols_offer = "offer_id title status max_redemptions total_redemptions redemption_percentage"
    offer_display = [(offer_id, title, status, max_redemptions, total_redemptions, f"{redemption_percentage:.2f}%")]
    show_table(offer_display, cols_offer)
    
    # Check if threshold is exceeded
    if redemption_percentage >= p_threshold_percentage:
        print(f"\n⚠️  THRESHOLD EXCEEDED: {redemption_percentage:.2f}% >= {p_threshold_percentage}%")
        print(f"Deactivating offer to prevent merchant losses...\n")
        
        # Deactivate the offer
        tmpl_deactivate = '''
        UPDATE Offer
        SET status = 'inactive'
        WHERE offer_id = %s;
        '''
        
        cmd = cur.mogrify(tmpl_deactivate, (p_offer_id,))
        print("--- Deactivating Offer ---\n")
        print_cmd(cmd)
        cur.execute(cmd)
        
        print("\n--- AFTER EXECUTION: OFFER STATUS ---\n")
        
        # Get updated offer info
        cur.execute("""
            SELECT 
                offer_id,
                title,
                status,
                max_redemptions,
                total_redemptions
            FROM Offer
            WHERE offer_id = %s;
        """, (p_offer_id,))
        
        updated_offer = cur.fetchone()
        updated_display = [(updated_offer[0], updated_offer[1], updated_offer[2], updated_offer[3], updated_offer[4], f"{redemption_percentage:.2f}%")]
        show_table(updated_display, cols_offer)
        
        # Log merchant notification
        print("\n--- MERCHANT NOTIFICATION ---\n")
        
        cur.execute("""
            SELECT m.name, m.contact_number, m.address
            FROM Merchant m
            WHERE m.mid = %s;
        """, (merchant_id,))
        
        merchant_info = cur.fetchone()
        
        if merchant_info:
            merchant_name, contact_number, address = merchant_info
            print(f"Merchant: {merchant_name}")
            print(f"Contact: {contact_number}")
            print(f"Address: {address}")
            print(f"Message: Offer '{title}' has been automatically deactivated after reaching {redemption_percentage:.2f}% redemption rate.")
        
        print(f"\n✅ SUCCESS: Offer deactivated to protect merchant from losses!\n")
        
    else:
        print(f"\n✅ THRESHOLD NOT EXCEEDED: {redemption_percentage:.2f}% < {p_threshold_percentage}%")
        print(f"Offer remains active. No action needed.\n")
        print(f"Remaining redemptions: {max_redemptions - total_redemptions} out of {max_redemptions}")
    
    # Show impact analysis
    print("\n--- IMPACT ANALYSIS ---\n")
    
    tmpl_impact = '''
    SELECT 
        COUNT(DISTINCT customer_id) as affected_customers,
        COALESCE(SUM(savings_amount), 0) as total_savings_generated
    FROM Redemption
    WHERE offer_id = %s AND status = 'completed';
    '''
    
    cmd = cur.mogrify(tmpl_impact, (p_offer_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    impact = cur.fetchone()
    cols_impact = "affected_customers total_savings_generated"
    show_table([impact], cols_impact)
