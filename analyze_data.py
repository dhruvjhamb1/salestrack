import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime


def connect_to_database(db_path: str = "sales_data.db") -> sqlite3.Connection:
    """Connect to the sales database"""
    return sqlite3.connect(db_path)


def run_sales_analysis(conn: sqlite3.Connection):
    """Run comprehensive sales analysis queries"""
    
    print("🔍 SALES DATA ANALYSIS")
    print("=" * 60)
    
    #Basic Statistics
    print("\n📊 BASIC STATISTICS")
    print("-" * 30)
    
    basic_stats = pd.read_sql_query("""
        SELECT 
            COUNT(*) as total_orders,
            COUNT(DISTINCT customer_id) as unique_customers,
            COUNT(DISTINCT product_id) as unique_products,
            ROUND(SUM(sales), 2) as total_sales,
            ROUND(SUM(profit), 2) as total_profit,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin,
            MIN(order_date) as earliest_order,
            MAX(order_date) as latest_order
        FROM sales_data
    """, conn)
    
    for col in basic_stats.columns:
        print(f"• {col.replace('_', ' ').title()}: {basic_stats[col].iloc[0]}")
    
    #Top Performing Products
    print("\n🏆 TOP 10 MOST PROFITABLE PRODUCTS")
    print("-" * 40)
    
    top_products = pd.read_sql_query("""
        SELECT 
            product_name,
            category,
            total_sales,
            total_profit,
            ROUND(avg_profit_margin, 4) as avg_profit_margin,
            order_count
        FROM product_summary 
        ORDER BY total_profit DESC 
        LIMIT 10
    """, conn)
    
    print(top_products.to_string(index=False))
    
    #Customer Analysis
    print("\n👥 TOP 10 CUSTOMERS BY SALES")
    print("-" * 35)
    
    top_customers = pd.read_sql_query("""
        SELECT 
            customer_name,
            segment,
            total_orders,
            ROUND(total_sales, 2) as total_sales,
            ROUND(total_profit, 2) as total_profit,
            ROUND(avg_order_value, 2) as avg_order_value
        FROM customer_summary 
        ORDER BY total_sales DESC 
        LIMIT 10
    """, conn)
    
    print(top_customers.to_string(index=False))
    
    # 4. Regional Performance
    print("\n🌍 REGIONAL PERFORMANCE")
    print("-" * 25)
    
    regional_perf = pd.read_sql_query("""
        SELECT 
            region,
            COUNT(*) as orders,
            COUNT(DISTINCT customer_id) as customers,
            ROUND(SUM(sales), 2) as total_sales,
            ROUND(SUM(profit), 2) as total_profit,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin
        FROM sales_data 
        GROUP BY region 
        ORDER BY total_sales DESC
    """, conn)
    
    print(regional_perf.to_string(index=False))
    
    #Category Analysis
    print("\n📦 CATEGORY PERFORMANCE")
    print("-" * 25)
    
    category_perf = pd.read_sql_query("""
        SELECT 
            category,
            COUNT(*) as orders,
            ROUND(SUM(sales), 2) as total_sales,
            ROUND(SUM(profit), 2) as total_profit,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin,
            ROUND(AVG(processing_days), 1) as avg_processing_days
        FROM sales_data 
        GROUP BY category 
        ORDER BY total_sales DESC
    """, conn)
    
    print(category_perf.to_string(index=False))
    
    #Time-based Analysis
    print("\n📅 YEARLY TRENDS")
    print("-" * 20)
    
    yearly_trends = pd.read_sql_query("""
        SELECT 
            order_year,
            COUNT(*) as orders,
            ROUND(SUM(sales), 2) as total_sales,
            ROUND(SUM(profit), 2) as total_profit,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin
        FROM sales_data 
        GROUP BY order_year 
        ORDER BY order_year
    """, conn)
    
    print(yearly_trends.to_string(index=False))
    
    #Profit Analysis
    print("\n💰 PROFIT DISTRIBUTION")
    print("-" * 25)
    
    profit_dist = pd.read_sql_query("""
        SELECT 
            profit_category,
            COUNT(*) as orders,
            ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM sales_data), 2) as percentage,
            ROUND(SUM(sales), 2) as total_sales,
            ROUND(SUM(profit), 2) as total_profit
        FROM sales_data 
        GROUP BY profit_category 
        ORDER BY 
            CASE profit_category 
                WHEN 'High Loss' THEN 1
                WHEN 'Loss' THEN 2
                WHEN 'Break Even' THEN 3
                WHEN 'Low Profit' THEN 4
                WHEN 'High Profit' THEN 5
            END
    """, conn)
    
    print(profit_dist.to_string(index=False))
    
    #Shipping Analysis
    print("\n🚚 SHIPPING MODE ANALYSIS")
    print("-" * 30)
    
    shipping_analysis = pd.read_sql_query("""
        SELECT 
            ship_mode,
            COUNT(*) as orders,
            ROUND(AVG(processing_days), 1) as avg_processing_days,
            ROUND(SUM(sales), 2) as total_sales,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin
        FROM sales_data 
        GROUP BY ship_mode 
        ORDER BY orders DESC
    """, conn)
    
    print(shipping_analysis.to_string(index=False))


def run_advanced_queries(conn: sqlite3.Connection):
    """Run advanced analytical queries"""
    
    print("\n\n🔬 ADVANCED ANALYTICS")
    print("=" * 60)
    
    #Customer Lifetime Value Analysis
    print("\n📈 CUSTOMER LIFETIME VALUE (Top 10)")
    print("-" * 40)
    
    clv_analysis = pd.read_sql_query("""
        SELECT 
            customer_name,
            customer_lifetime_days,
            total_orders,
            ROUND(total_sales, 2) as total_sales,
            ROUND(total_profit, 2) as total_profit,
            ROUND(total_sales / NULLIF(customer_lifetime_days, 0), 2) as daily_sales_rate
        FROM customer_summary 
        WHERE customer_lifetime_days > 0
        ORDER BY total_sales DESC 
        LIMIT 10
    """, conn)
    
    print(clv_analysis.to_string(index=False))
    
    #Product Performance with Discounts
    print("\n🏷️ DISCOUNT IMPACT ANALYSIS")
    print("-" * 30)
    
    discount_impact = pd.read_sql_query("""
        SELECT 
            CASE 
                WHEN has_discount = 1 THEN 'With Discount'
                ELSE 'No Discount'
            END as discount_status,
            COUNT(*) as orders,
            ROUND(AVG(discount), 4) as avg_discount_rate,
            ROUND(AVG(sales), 2) as avg_sales,
            ROUND(AVG(profit), 2) as avg_profit,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin
        FROM sales_data 
        GROUP BY has_discount
    """, conn)
    
    print(discount_impact.to_string(index=False))
    
    #High-Value Order Analysis
    print("\n💎 HIGH-VALUE ORDER ANALYSIS")
    print("-" * 35)
    
    high_value_orders = pd.read_sql_query("""
        SELECT 
            CASE 
                WHEN high_quantity_order = 1 THEN 'High Quantity'
                ELSE 'Normal Quantity'
            END as order_type,
            COUNT(*) as orders,
            ROUND(AVG(quantity), 1) as avg_quantity,
            ROUND(AVG(sales), 2) as avg_sales,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin,
            ROUND(AVG(processing_days), 1) as avg_processing_days
        FROM sales_data 
        GROUP BY high_quantity_order
    """, conn)
    
    print(high_value_orders.to_string(index=False))


def export_summary_report(conn: sqlite3.Connection, filename: str = "sales_summary_report.csv"):
    """Export a comprehensive summary report"""
    
    print(f"\n📄 EXPORTING SUMMARY REPORT: {filename}")
    print("-" * 50)
    
    # Create comprehensive summary
    summary_query = """
        SELECT 
            s.*,
            c.total_orders as customer_total_orders,
            c.total_sales as customer_total_sales,
            p.total_sales as product_total_sales,
            p.avg_profit_margin as product_avg_profit_margin
        FROM sales_data s
        LEFT JOIN customer_summary c ON s.customer_id = c.customer_id
        LEFT JOIN product_summary p ON s.product_id = p.product_id
        ORDER BY s.order_date DESC
    """
    
    summary_df = pd.read_sql_query(summary_query, conn)
    summary_df.to_csv(filename, index=False)
    
    print(f"✅ Exported {len(summary_df):,} records to {filename}")
    print(f"📊 Columns included: {len(summary_df.columns)}")


def main():
    """Main function to run all analyses"""
    
    print("🚀 SALES DATA ANALYSIS DASHBOARD")
    print("=" * 60)
    print(f"📅 Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("📊 Data Source: sales_data.db")
    print("=" * 60)
    
    # Connect to database
    try:
        conn = connect_to_database()
        
        # Run analyses
        run_sales_analysis(conn)
        run_advanced_queries(conn)
        export_summary_report(conn)
        
        # Close connection
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ Analysis completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error during analysis: {str(e)}")


if __name__ == "__main__":
    main()