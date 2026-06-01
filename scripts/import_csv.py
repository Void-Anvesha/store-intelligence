import csv
import os
from datetime import datetime
from supabase import create_client

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
CSV_PATH = os.getenv('CSV_PATH', 'data/Brigade_Bangalore_10_April_26.csv')


def parse_row(row):
    order_date = None
    order_time = None
    order_timestamp = None
    if row.get('order_date'):
        order_date = datetime.strptime(row['order_date'], '%Y-%m-%d').date()
    if row.get('order_time'):
        order_time = datetime.strptime(row['order_time'], '%H:%M:%S').time()
    if order_date and order_time:
        order_timestamp = datetime.combine(order_date, order_time)

    return {
        'order_id': row.get('order_id'),
        'invoice_number': row.get('order_id'),
        'order_date': order_date,
        'order_time': order_time,
        'order_timestamp': order_timestamp,
        'store_id': row.get('store_id', 'ST1008'),
        'customer_name': row.get('customer_name'),
        'customer_number': row.get('customer_number'),
        'product_name': row.get('product_name'),
        'brand_name': row.get('brand_name'),
        'dep_name': row.get('dep_name'),
        'sub_category': row.get('sub_category'),
        'brand_type': row.get('brand_type'),
        'salesperson_id': row.get('salesperson_id'),
        'salesperson_name': row.get('salesperson_name'),
        'qty': int(row.get('qty') or 0),
        'gmv': float(row.get('GMV') or 0.0),
        'nmv': float(row.get('NMV') or 0.0),
        'total_amount': float(row.get('total_amount') or 0.0),
    }


def main():
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError('SUPABASE_URL and SUPABASE_KEY must be set in the environment')

    client = create_client(SUPABASE_URL, SUPABASE_KEY)

    with open(CSV_PATH, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            payload = parse_row(row)
            response = client.table('transactions').upsert(payload, on_conflict='order_id').execute()
            if response.error:
                print(f"Failed to insert order {payload['order_id']}: {response.error}")
            else:
                print(f"Imported order {payload['order_id']}")


if __name__ == '__main__':
    main()
