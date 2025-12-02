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
* US10: View Inactive Offers

   As a:  Administrator
   I want: To view offers that have not been redeemed in the past 30 days
So that: I can ask the concerned merchants to provide new offers
'''

print(us)

def setup_inactive_offers_tracking():
    """
    Set up the trigger and function to track inactive offers.
    Creates a table, function, and trigger to automatically mark offers as inactive
    when they haven't been redeemed in 30 days.
    """
    
    print("\n--- STEP 1: Creating inactive_offers_log table ---\n")
    
    # Create table to log inactive offers
    tmpl_create_table = '''
    CREATE TABLE IF NOT EXISTS inactive_offers_log (
        log_id SERIAL PRIMARY KEY,
        offer_id INT NOT NULL,
        merchant_id INT NOT NULL,
        last_redemption_date DATE,
        days_since_last_redemption INT,
        logged_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (offer_id) REFERENCES Offer(offer_id),
        FOREIGN KEY (merchant_id) REFERENCES Merchant(mid)
    );
    '''
    
    print(tmpl_create_table)
    cur.execute(tmpl_create_table)
    print("✅ Table created successfully!\n")
    
    print("\n--- STEP 2: Creating function to identify inactive offers ---\n")
    
    # Create function to identify inactive offers
    tmpl_create_function = '''
    CREATE OR REPLACE FUNCTION check_inactive_offers()
    RETURNS TRIGGER AS $$
    DECLARE
        days_inactive INT;
        last_redemption DATE;
    BEGIN
        -- Get the last redemption date for the offer
        SELECT MAX(r.redemption_date) INTO last_redemption
        FROM Redemption r
        WHERE r.offer_id = NEW.offer_id AND r.status = 'completed';
        
        -- Calculate days since last redemption
        IF last_redemption IS NOT NULL THEN
            days_inactive := CURRENT_DATE - last_redemption;
            
            -- If offer hasn't been redeemed in 30+ days, log it
            IF days_inactive >= 30 THEN
                INSERT INTO inactive_offers_log(offer_id, merchant_id, last_redemption_date, days_since_last_redemption)
                VALUES (NEW.offer_id, 
                        (SELECT mid FROM Offer WHERE offer_id = NEW.offer_id),
                        last_redemption,
                        days_inactive)
                ON CONFLICT DO NOTHING;
            END IF;
        END IF;
        
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    '''
    
    print(tmpl_create_function)
    cur.execute(tmpl_create_function)
    print("✅ Function created successfully!\n")
    
    print("\n--- STEP 3: Creating trigger on Redemption table ---\n")
    
    # Drop trigger if exists
    cur.execute("DROP TRIGGER IF EXISTS trigger_check_inactive_offers ON Redemption;")
    
    # Create trigger
    tmpl_create_trigger = '''
    CREATE TRIGGER trigger_check_inactive_offers
    AFTER INSERT OR UPDATE ON Redemption
    FOR EACH ROW
    EXECUTE FUNCTION check_inactive_offers();
    '''
    
    print(tmpl_create_trigger)
    cur.execute(tmpl_create_trigger)
    print("✅ Trigger created successfully!\n")
    
    print("\n✅ Setup complete! Trigger and function are now active.\n")


def view_inactive_offers(p_days_threshold=30):
    """
    View offers that have not been redeemed in the past N days.
    """
    
    print(f"\n--- Viewing offers inactive for {p_days_threshold}+ days ---\n")
    
    # Query to find inactive offers
    tmpl_inactive = '''
    WITH offer_last_redemption AS (
        SELECT 
            o.offer_id,
            o.title,
            o.mid,
            m.name as merchant_name,
            m.contact_number,
            o.status,
            o.valid_from,
            o.valid_to,
            o.max_redemptions,
            o.total_redemptions,
            MAX(r.redemption_date) as last_redemption_date,
            CASE 
                WHEN MAX(r.redemption_date) IS NOT NULL 
                THEN CURRENT_DATE - MAX(r.redemption_date)
                ELSE CURRENT_DATE - o.valid_from
            END as days_since_last_redemption
        FROM Offer o
        JOIN Merchant m ON o.mid = m.mid
        LEFT JOIN Redemption r ON o.offer_id = r.offer_id AND r.status = 'completed'
        WHERE o.status = 'active'
            AND o.valid_to >= CURRENT_DATE
        GROUP BY o.offer_id, o.title, o.mid, m.name, m.contact_number, o.status, 
                 o.valid_from, o.valid_to, o.max_redemptions, o.total_redemptions
        HAVING CASE 
                WHEN MAX(r.redemption_date) IS NOT NULL 
                THEN CURRENT_DATE - MAX(r.redemption_date)
                ELSE CURRENT_DATE - o.valid_from
               END >= %s
    )
    SELECT 
        offer_id,
        title,
        merchant_name,
        contact_number,
        last_redemption_date,
        days_since_last_redemption,
        total_redemptions,
        max_redemptions,
        valid_to
    FROM offer_last_redemption
    ORDER BY days_since_last_redemption DESC;
    '''
    
    cmd = cur.mogrify(tmpl_inactive, (p_days_threshold,))
    print_cmd(cmd)
    cur.execute(cmd)
    
    inactive_offers = cur.fetchall()
    
    if inactive_offers:
        cols_inactive = "offer_id title merchant_name contact_number last_redemption_date days_since_last_redemption total_redemptions max_redemptions valid_to"
        show_table(inactive_offers, cols_inactive)
        
        print(f"\n⚠️  Found {len(inactive_offers)} inactive offers that need attention!\n")
        
        # Summary by merchant
        print("\n--- MERCHANTS WITH INACTIVE OFFERS (Action Required) ---\n")
        
        tmpl_merchant_summary = '''
        WITH offer_last_redemption AS (
            SELECT 
                o.offer_id,
                o.mid,
                m.name as merchant_name,
                m.contact_number,
                m.address,
                MAX(r.redemption_date) as last_redemption_date,
                CASE 
                    WHEN MAX(r.redemption_date) IS NOT NULL 
                    THEN CURRENT_DATE - MAX(r.redemption_date)
                    ELSE CURRENT_DATE - o.valid_from
                END as days_since_last_redemption
            FROM Offer o
            JOIN Merchant m ON o.mid = m.mid
            LEFT JOIN Redemption r ON o.offer_id = r.offer_id AND r.status = 'completed'
            WHERE o.status = 'active'
                AND o.valid_to >= CURRENT_DATE
            GROUP BY o.offer_id, o.mid, m.name, m.contact_number, m.address, o.valid_from
            HAVING CASE 
                    WHEN MAX(r.redemption_date) IS NOT NULL 
                    THEN CURRENT_DATE - MAX(r.redemption_date)
                    ELSE CURRENT_DATE - o.valid_from
                   END >= %s
        )
        SELECT 
            mid,
            merchant_name,
            contact_number,
            address,
            COUNT(*) as inactive_offers_count,
            AVG(days_since_last_redemption)::INT as avg_days_inactive
        FROM offer_last_redemption
        GROUP BY mid, merchant_name, contact_number, address
        ORDER BY inactive_offers_count DESC, avg_days_inactive DESC;
        '''
        
        cmd = cur.mogrify(tmpl_merchant_summary, (p_days_threshold,))
        print_cmd(cmd)
        cur.execute(cmd)
        
        merchant_summary = cur.fetchall()
        cols_merchant = "mid merchant_name contact_number address inactive_offers_count avg_days_inactive"
        show_table(merchant_summary, cols_merchant)
        
        print("\n📞 Recommended Action: Contact these merchants to create new attractive offers.\n")
        
    else:
        print(f"✅ No inactive offers found! All active offers have been redeemed within the last {p_days_threshold} days.\n")
    
    # Show inactive offers log if exists
    print("\n--- INACTIVE OFFERS LOG (Historical Tracking) ---\n")
    
    cur.execute("""
        SELECT 
            log_id,
            offer_id,
            merchant_id,
            last_redemption_date,
            days_since_last_redemption,
            logged_date
        FROM inactive_offers_log
        ORDER BY logged_date DESC
        LIMIT 10;
    """)
    
    log_data = cur.fetchall()
    
    if log_data:
        cols_log = "log_id offer_id merchant_id last_redemption_date days_since_last_redemption logged_date"
        show_table(log_data, cols_log)
    else:
        print("No historical log data available yet.")


# Setup the trigger and function (uncomment to run)
# print("="*80)
# print("SETTING UP TRIGGER AND FUNCTION FOR INACTIVE OFFERS TRACKING")
# print("="*80)
# setup_inactive_offers_tracking()

# print("\n" + "="*80)
# print("VIEWING INACTIVE OFFERS")
# print("="*80)

# View inactive offers (30 days threshold)
# view_inactive_offers(30)
