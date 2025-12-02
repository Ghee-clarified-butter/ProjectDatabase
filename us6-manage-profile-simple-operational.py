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
* US6: Manage Profile

   As a:  Merchant
   I want: Add or change details about my business
So that: Customers can find my outlet and see up-to-date information
'''

print(us)

def manage_merchant_profile(p_merchant_id, p_name=None, p_address=None, p_contact_number=None, p_business_type=None, p_status=None):
    
    print(f"\n--- Managing profile for Merchant ID: {p_merchant_id} ---\n")
    
    # Get current merchant details using window function to show ranking by registration date
    print("--- BEFORE EXECUTION: MERCHANT PROFILE WITH RANKING ---\n")
    
    tmpl_before = '''
    SELECT 
        mid,
        name,
        business_type,
        address,
        contact_number,
        status,
        registration_date,
        RANK() OVER (PARTITION BY business_type ORDER BY registration_date) as type_rank,
        ROW_NUMBER() OVER (ORDER BY registration_date) as registration_order
    FROM Merchant
    WHERE mid = %s;
    '''
    
    cmd = cur.mogrify(tmpl_before, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    before_data = cur.fetchone()
    
    if before_data is None:
        print(f"\nERROR: Merchant ID {p_merchant_id} does not exist!")
        return
    
    cols_merchant = "mid name business_type address contact_number status registration_date type_rank registration_order"
    show_table([before_data], cols_merchant)
    
    current_name, current_business_type, current_address, current_contact, current_status = before_data[1], before_data[2], before_data[3], before_data[4], before_data[5]
    
    # Build update query dynamically based on provided parameters
    updates = []
    params = []
    
    if p_name is not None:
        updates.append("name = %s")
        params.append(p_name)
    
    if p_address is not None:
        updates.append("address = %s")
        params.append(p_address)
    
    if p_contact_number is not None:
        updates.append("contact_number = %s")
        params.append(p_contact_number)
    
    if p_business_type is not None:
        updates.append("business_type = %s")
        params.append(p_business_type)
    
    if p_status is not None:
        updates.append("status = %s")
        params.append(p_status)
    
    if not updates:
        print("\nNo updates provided. Profile remains unchanged.")
        return
    
    # Update merchant profile
    params.append(p_merchant_id)
    tmpl_update = f'''
    UPDATE Merchant
    SET {", ".join(updates)}
    WHERE mid = %s;
    '''
    
    cmd = cur.mogrify(tmpl_update, params)
    print("\n--- Updating Merchant Profile ---\n")
    print_cmd(cmd)
    cur.execute(cmd)
    
    # Show updated profile with window functions
    print("\n--- AFTER EXECUTION: UPDATED MERCHANT PROFILE WITH RANKING ---\n")
    
    tmpl_after = '''
    SELECT 
        mid,
        name,
        business_type,
        address,
        contact_number,
        status,
        registration_date,
        RANK() OVER (PARTITION BY business_type ORDER BY registration_date) as type_rank,
        ROW_NUMBER() OVER (ORDER BY registration_date) as registration_order
    FROM Merchant
    WHERE mid = %s;
    '''
    
    cmd = cur.mogrify(tmpl_after, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    after_data = cur.fetchone()
    show_table([after_data], cols_merchant)
    
    # Show comparison with other merchants of same business type using window functions
    print("\n--- COMPARISON: MERCHANTS IN SAME BUSINESS TYPE ---\n")
    
    tmpl_comparison = '''
    SELECT 
        mid,
        name,
        status,
        contact_number,
        RANK() OVER (PARTITION BY business_type ORDER BY registration_date) as seniority_rank,
        COUNT(*) OVER (PARTITION BY business_type) as total_in_type,
        CASE 
            WHEN status = 'active' THEN COUNT(*) FILTER (WHERE status = 'active') OVER (PARTITION BY business_type)
            ELSE COUNT(*) FILTER (WHERE status = 'inactive') OVER (PARTITION BY business_type)
        END as status_count_in_type
    FROM Merchant
    WHERE business_type = (SELECT business_type FROM Merchant WHERE mid = %s)
    ORDER BY seniority_rank
    LIMIT 10;
    '''
    
    cmd = cur.mogrify(tmpl_comparison, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    comparison_data = cur.fetchall()
    cols_comparison = "mid name status contact_number seniority_rank total_in_type status_count_in_type"
    show_table(comparison_data, cols_comparison)
    
    # Show merchant's offers with analytics using window functions
    print("\n--- MERCHANT'S OFFERS WITH PERFORMANCE ANALYTICS ---\n")
    
    tmpl_offers = '''
    SELECT 
        offer_id,
        title,
        status,
        total_redemptions,
        max_redemptions,
        ROUND((total_redemptions::numeric / NULLIF(max_redemptions, 0) * 100), 2) as redemption_rate,
        RANK() OVER (ORDER BY total_redemptions DESC) as popularity_rank,
        PERCENT_RANK() OVER (ORDER BY total_redemptions) as performance_percentile
    FROM Offer
    WHERE mid = %s
    ORDER BY total_redemptions DESC;
    '''
    
    cmd = cur.mogrify(tmpl_offers, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    offers_data = cur.fetchall()
    
    if offers_data:
        cols_offers = "offer_id title status total_redemptions max_redemptions redemption_rate popularity_rank performance_percentile"
        show_table(offers_data, cols_offers)
    else:
        print("No offers found for this merchant.")
    
    print(f"\n✅ SUCCESS: Merchant profile updated!\n")
