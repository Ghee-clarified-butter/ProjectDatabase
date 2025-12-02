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
* US8: View Redemptions

   As a:  Merchant
   I want: To see total redemption and discounts given
So that: I can check which promos work best or cost highest to me
'''

print(us)

def view_merchant_redemptions(p_merchant_id):
    
    print(f"\n--- Viewing redemption analytics for Merchant ID: {p_merchant_id} ---\n")
    
    # Get merchant details
    cur.execute("""
        SELECT name, business_type, registration_date, status
        FROM Merchant
        WHERE mid = %s;
    """, (p_merchant_id,))
    
    merchant_info = cur.fetchone()
    
    if merchant_info is None:
        print(f"\nERROR: Merchant ID {p_merchant_id} does not exist!")
        return
    
    merchant_name, business_type, registration_date, status = merchant_info
    
    print(f"Merchant: {merchant_name}")
    print(f"Business Type: {business_type}")
    print(f"Registration Date: {registration_date}")
    print(f"Status: {status}")
    
    # Overall redemption summary
    print("\n--- OVERALL REDEMPTION SUMMARY ---\n")
    
    tmpl_summary = '''
    SELECT 
        COUNT(*) as total_redemptions,
        COUNT(DISTINCT offer_id) as total_offers_redeemed,
        COUNT(DISTINCT customer_id) as unique_customers,
        COALESCE(SUM(savings_amount), 0) as total_discounts_given,
        COALESCE(AVG(savings_amount), 0) as avg_discount_per_redemption,
        COALESCE(MIN(savings_amount), 0) as min_discount,
        COALESCE(MAX(savings_amount), 0) as max_discount
    FROM Redemption
    WHERE merchant_id = %s AND status = 'completed';
    '''
    
    cmd = cur.mogrify(tmpl_summary, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    summary = cur.fetchone()
    cols_summary = "total_redemptions total_offers_redeemed unique_customers total_discounts_given avg_discount_per_redemption min_discount max_discount"
    show_table([summary], cols_summary)
    
    # Offer-level performance analysis
    print("\n--- OFFER PERFORMANCE ANALYSIS (Top 10 by Redemptions) ---\n")
    
    tmpl_offers = '''
    SELECT 
        o.offer_id,
        o.title,
        o.status,
        COUNT(r.rid) as total_redemptions,
        COALESCE(SUM(r.savings_amount), 0) as total_cost,
        COALESCE(AVG(r.savings_amount), 0) as avg_cost_per_redemption,
        o.max_redemptions,
        ROUND((COUNT(r.rid)::numeric / NULLIF(o.max_redemptions, 0) * 100), 2) as redemption_rate
    FROM Offer o
    LEFT JOIN Redemption r ON o.offer_id = r.offer_id AND r.status = 'completed'
    WHERE o.mid = %s
    GROUP BY o.offer_id, o.title, o.status, o.max_redemptions
    ORDER BY total_redemptions DESC
    LIMIT 10;
    '''
    
    cmd = cur.mogrify(tmpl_offers, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    offers_performance = cur.fetchall()
    
    if offers_performance:
        cols_offers = "offer_id title status total_redemptions total_cost avg_cost_per_redemption max_redemptions redemption_rate"
        show_table(offers_performance, cols_offers)
    else:
        print("No offers found for this merchant.")
    
    # Most expensive offers (highest total discount given)
    print("\n--- MOST EXPENSIVE OFFERS (Top 5 by Total Discount Cost) ---\n")
    
    tmpl_expensive = '''
    SELECT 
        o.offer_id,
        o.title,
        COUNT(r.rid) as redemptions,
        COALESCE(SUM(r.savings_amount), 0) as total_cost,
        o.discount_value as offer_discount
    FROM Offer o
    LEFT JOIN Redemption r ON o.offer_id = r.offer_id AND r.status = 'completed'
    WHERE o.mid = %s
    GROUP BY o.offer_id, o.title, o.discount_value
    HAVING COUNT(r.rid) > 0
    ORDER BY total_cost DESC
    LIMIT 5;
    '''
    
    cmd = cur.mogrify(tmpl_expensive, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    expensive_offers = cur.fetchall()
    
    if expensive_offers:
        cols_expensive = "offer_id title redemptions total_cost offer_discount"
        show_table(expensive_offers, cols_expensive)
    else:
        print("No redemption data available for cost analysis.")
    
    # Best performing offers (highest redemption rate)
    print("\n--- BEST PERFORMING OFFERS (Top 5 by Redemption Rate) ---\n")
    
    tmpl_best = '''
    SELECT 
        o.offer_id,
        o.title,
        o.status,
        COUNT(r.rid) as redemptions,
        o.max_redemptions,
        ROUND((COUNT(r.rid)::numeric / NULLIF(o.max_redemptions, 0) * 100), 2) as redemption_rate,
        COALESCE(SUM(r.savings_amount), 0) as total_cost
    FROM Offer o
    LEFT JOIN Redemption r ON o.offer_id = r.offer_id AND r.status = 'completed'
    WHERE o.mid = %s AND o.max_redemptions > 0
    GROUP BY o.offer_id, o.title, o.status, o.max_redemptions
    HAVING COUNT(r.rid) > 0
    ORDER BY redemption_rate DESC
    LIMIT 5;
    '''
    
    cmd = cur.mogrify(tmpl_best, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    best_offers = cur.fetchall()
    
    if best_offers:
        cols_best = "offer_id title status redemptions max_redemptions redemption_rate total_cost"
        show_table(best_offers, cols_best)
    else:
        print("No offers with redemptions found.")
    
    # Monthly redemption trend
    print("\n--- MONTHLY REDEMPTION TREND (Last 12 Months) ---\n")
    
    tmpl_trend = '''
    SELECT 
        TO_CHAR(r.redemption_date, 'YYYY-MM') as month,
        COUNT(*) as redemptions,
        COALESCE(SUM(r.savings_amount), 0) as total_discount_cost,
        COUNT(DISTINCT r.customer_id) as unique_customers
    FROM Redemption r
    WHERE r.merchant_id = %s AND r.status = 'completed'
        AND r.redemption_date >= CURRENT_DATE - INTERVAL '12 months'
    GROUP BY TO_CHAR(r.redemption_date, 'YYYY-MM')
    ORDER BY month DESC;
    '''
    
    cmd = cur.mogrify(tmpl_trend, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    trend_data = cur.fetchall()
    
    if trend_data:
        cols_trend = "month redemptions total_discount_cost unique_customers"
        show_table(trend_data, cols_trend)
    else:
        print("No redemption data available for trend analysis.")
    
    # Category performance
    print("\n--- PERFORMANCE BY CATEGORY ---\n")
    
    tmpl_category = '''
    SELECT 
        c.name as category_name,
        COUNT(DISTINCT o.offer_id) as total_offers,
        COUNT(r.rid) as total_redemptions,
        COALESCE(SUM(r.savings_amount), 0) as total_cost,
        COALESCE(AVG(r.savings_amount), 0) as avg_cost_per_redemption
    FROM Offer o
    JOIN OfferCategory oc ON o.offer_id = oc.offer_id
    JOIN Category c ON oc.category_id = c.category_id
    LEFT JOIN Redemption r ON o.offer_id = r.offer_id AND r.status = 'completed'
    WHERE o.mid = %s
    GROUP BY c.name
    ORDER BY total_cost DESC;
    '''
    
    cmd = cur.mogrify(tmpl_category, (p_merchant_id,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    category_data = cur.fetchall()
    
    if category_data:
        cols_category = "category_name total_offers total_redemptions total_cost avg_cost_per_redemption"
        show_table(category_data, cols_category)
    else:
        print("No category data available.")
    
    print("\n✅ Redemption analytics report completed!\n")
