#!/usr/bin/env python3
"""
Sales Data Visualization Dashboard
=================================
Creates visualizations from the processed sales data to demonstrate key insights.
"""

import sqlite3
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Set style for better looking plots
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")


def connect_to_database(db_path: str = "sales_data.db") -> sqlite3.Connection:
    """Connect to the sales database"""
    return sqlite3.connect(db_path)


def create_sales_overview_dashboard(conn: sqlite3.Connection):
    """Create a comprehensive sales overview dashboard"""
    
    print("📊 Creating Sales Overview Dashboard...")
    
    # Create a figure with subplots
    fig, axes = plt.subplots(2, 3, figsize=(20, 12))
    fig.suptitle('Sales Data Analytics Dashboard', fontsize=20, fontweight='bold')
    
    # 1. Regional Performance
    regional_data = pd.read_sql_query("""
        SELECT region, SUM(sales) as total_sales, SUM(profit) as total_profit
        FROM sales_data 
        GROUP BY region 
        ORDER BY total_sales DESC
    """, conn)
    
    axes[0, 0].bar(regional_data['region'], regional_data['total_sales'], color='skyblue')
    axes[0, 0].set_title('Sales by Region', fontweight='bold')
    axes[0, 0].set_ylabel('Total Sales ($)')
    axes[0, 0].tick_params(axis='x', rotation=45)
    
    # Add value labels on bars
    for i, v in enumerate(regional_data['total_sales']):
        axes[0, 0].text(i, v + 10000, f'${v:,.0f}', ha='center', fontweight='bold')
    
    # 2. Category Performance
    category_data = pd.read_sql_query("""
        SELECT category, SUM(sales) as total_sales, COUNT(*) as order_count
        FROM sales_data 
        GROUP BY category
    """, conn)
    
    colors = ['lightcoral', 'lightskyblue', 'lightgreen']
    axes[0, 1].pie(category_data['total_sales'], labels=category_data['category'], 
                   autopct='%1.1f%%', startangle=90, colors=colors)
    axes[0, 1].set_title('Sales Distribution by Category', fontweight='bold')
    
    # 3. Monthly Sales Trend
    monthly_data = pd.read_sql_query("""
        SELECT order_year, order_month, SUM(sales) as monthly_sales
        FROM sales_data 
        GROUP BY order_year, order_month 
        ORDER BY order_year, order_month
    """, conn)
    
    # Create date column using string format first, then convert
    monthly_data['date_str'] = monthly_data['order_year'].astype(str) + '-' + monthly_data['order_month'].astype(str).str.zfill(2) + '-01'
    monthly_data['date'] = pd.to_datetime(monthly_data['date_str'])
    
    axes[0, 2].plot(monthly_data['date'], monthly_data['monthly_sales'], 
                    marker='o', linewidth=2, markersize=4, color='darkblue')
    axes[0, 2].set_title('Monthly Sales Trend', fontweight='bold')
    axes[0, 2].set_ylabel('Monthly Sales ($)')
    axes[0, 2].tick_params(axis='x', rotation=45)
    axes[0, 2].grid(True, alpha=0.3)
    
    # 4. Profit Margin Distribution
    profit_data = pd.read_sql_query("""
        SELECT profit_margin FROM sales_data WHERE profit_margin IS NOT NULL
    """, conn)
    
    axes[1, 0].hist(profit_data['profit_margin'], bins=50, color='gold', alpha=0.7, edgecolor='black')
    axes[1, 0].set_title('Profit Margin Distribution', fontweight='bold')
    axes[1, 0].set_xlabel('Profit Margin')
    axes[1, 0].set_ylabel('Frequency')
    axes[1, 0].axvline(profit_data['profit_margin'].mean(), color='red', linestyle='--', 
                       label=f'Mean: {profit_data["profit_margin"].mean():.3f}')
    axes[1, 0].legend()
    
    # 5. Top 10 Products by Sales
    top_products = pd.read_sql_query("""
        SELECT product_name, total_sales 
        FROM product_summary 
        ORDER BY total_sales DESC 
        LIMIT 10
    """, conn)
    
    # Truncate long product names
    top_products['short_name'] = top_products['product_name'].str[:30] + '...'
    
    axes[1, 1].barh(range(len(top_products)), top_products['total_sales'], color='lightseagreen')
    axes[1, 1].set_yticks(range(len(top_products)))
    axes[1, 1].set_yticklabels(top_products['short_name'])
    axes[1, 1].set_title('Top 10 Products by Sales', fontweight='bold')
    axes[1, 1].set_xlabel('Total Sales ($)')
    
    # 6. Customer Segment Analysis
    segment_data = pd.read_sql_query("""
        SELECT segment, COUNT(*) as order_count, SUM(sales) as total_sales
        FROM sales_data 
        GROUP BY segment
    """, conn)
    
    x = np.arange(len(segment_data))
    width = 0.35
    
    ax2 = axes[1, 2].twinx()
    bars1 = axes[1, 2].bar(x - width/2, segment_data['order_count'], width, 
                           label='Order Count', color='steelblue', alpha=0.7)
    bars2 = ax2.bar(x + width/2, segment_data['total_sales'], width, 
                    label='Total Sales', color='orange', alpha=0.7)
    
    axes[1, 2].set_title('Orders vs Sales by Customer Segment', fontweight='bold')
    axes[1, 2].set_ylabel('Order Count', color='steelblue')
    ax2.set_ylabel('Total Sales ($)', color='orange')
    axes[1, 2].set_xticks(x)
    axes[1, 2].set_xticklabels(segment_data['segment'])
    
    # Add legends
    axes[1, 2].legend(loc='upper left')
    ax2.legend(loc='upper right')
    
    plt.tight_layout()
    plt.savefig('sales_dashboard.png', dpi=300, bbox_inches='tight')
    plt.close()  # Close the figure to free memory
    
    print("✅ Sales overview dashboard created and saved as 'sales_dashboard.png'")


def create_profitability_analysis(conn: sqlite3.Connection):
    """Create detailed profitability analysis charts"""
    
    print("💰 Creating Profitability Analysis...")
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle('Profitability Analysis Dashboard', fontsize=18, fontweight='bold')
    
    # 1. Profit vs Sales Scatter Plot
    scatter_data = pd.read_sql_query("""
        SELECT sales, profit, category FROM sales_data 
        WHERE sales > 0 AND sales < 5000  -- Filter for better visualization
    """, conn)
    
    categories = scatter_data['category'].unique()
    colors = ['red', 'blue', 'green']
    
    for i, category in enumerate(categories):
        cat_data = scatter_data[scatter_data['category'] == category]
        axes[0, 0].scatter(cat_data['sales'], cat_data['profit'], 
                          alpha=0.5, label=category, c=colors[i], s=20)
    
    axes[0, 0].set_title('Sales vs Profit by Category', fontweight='bold')
    axes[0, 0].set_xlabel('Sales ($)')
    axes[0, 0].set_ylabel('Profit ($)')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)
    
    # Add trend line
    z = np.polyfit(scatter_data['sales'], scatter_data['profit'], 1)
    p = np.poly1d(z)
    axes[0, 0].plot(scatter_data['sales'], p(scatter_data['sales']), "r--", alpha=0.8)
    
    # 2. Profit Category Distribution
    profit_cat_data = pd.read_sql_query("""
        SELECT profit_category, COUNT(*) as count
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
    
    colors = ['darkred', 'red', 'yellow', 'lightgreen', 'darkgreen']
    axes[0, 1].bar(profit_cat_data['profit_category'], profit_cat_data['count'], color=colors)
    axes[0, 1].set_title('Orders by Profit Category', fontweight='bold')
    axes[0, 1].set_ylabel('Number of Orders')
    axes[0, 1].tick_params(axis='x', rotation=45)
    
    # 3. Monthly Profit Trend
    monthly_profit = pd.read_sql_query("""
        SELECT order_year, order_month, SUM(profit) as monthly_profit
        FROM sales_data 
        GROUP BY order_year, order_month 
        ORDER BY order_year, order_month
    """, conn)
    
    # Create date column using string format first, then convert
    monthly_profit['date_str'] = monthly_profit['order_year'].astype(str) + '-' + monthly_profit['order_month'].astype(str).str.zfill(2) + '-01'
    monthly_profit['date'] = pd.to_datetime(monthly_profit['date_str'])
    
    axes[1, 0].plot(monthly_profit['date'], monthly_profit['monthly_profit'], 
                    marker='s', linewidth=2.5, markersize=5, color='green')
    axes[1, 0].set_title('Monthly Profit Trend', fontweight='bold')
    axes[1, 0].set_ylabel('Monthly Profit ($)')
    axes[1, 0].tick_params(axis='x', rotation=45)
    axes[1, 0].grid(True, alpha=0.3)
    
    # Add zero line
    axes[1, 0].axhline(y=0, color='red', linestyle='--', alpha=0.7)
    
    # 4. Discount Impact on Profitability
    discount_impact = pd.read_sql_query("""
        SELECT 
            CASE 
                WHEN discount = 0 THEN 'No Discount'
                WHEN discount <= 0.2 THEN 'Low (≤20%)'
                WHEN discount <= 0.4 THEN 'Medium (21-40%)'
                WHEN discount <= 0.6 THEN 'High (41-60%)'
                ELSE 'Very High (>60%)'
            END as discount_range,
            AVG(profit_margin) as avg_profit_margin,
            COUNT(*) as order_count
        FROM sales_data 
        WHERE discount IS NOT NULL
        GROUP BY 
            CASE 
                WHEN discount = 0 THEN 'No Discount'
                WHEN discount <= 0.2 THEN 'Low (≤20%)'
                WHEN discount <= 0.4 THEN 'Medium (21-40%)'
                WHEN discount <= 0.6 THEN 'High (41-60%)'
                ELSE 'Very High (>60%)'
            END
        ORDER BY avg_profit_margin DESC
    """, conn)
    
    axes[1, 1].bar(discount_impact['discount_range'], discount_impact['avg_profit_margin'], 
                   color='coral', alpha=0.8)
    axes[1, 1].set_title('Average Profit Margin by Discount Level', fontweight='bold')
    axes[1, 1].set_ylabel('Average Profit Margin')
    axes[1, 1].tick_params(axis='x', rotation=45)
    axes[1, 1].axhline(y=0, color='red', linestyle='--', alpha=0.7)
    
    plt.tight_layout()
    plt.savefig('profitability_analysis.png', dpi=300, bbox_inches='tight')
    plt.close()  # Close the figure to free memory
    
    print("✅ Profitability analysis created and saved as 'profitability_analysis.png'")


def create_customer_insights(conn: sqlite3.Connection):
    """Create customer behavior and segmentation insights"""
    
    print("👥 Creating Customer Insights...")
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle('Customer Analytics Dashboard', fontsize=18, fontweight='bold')
    
    # 1. Customer Lifetime Value Distribution
    clv_data = pd.read_sql_query("""
        SELECT total_sales, customer_lifetime_days 
        FROM customer_summary 
        WHERE customer_lifetime_days > 0 AND total_sales > 0
    """, conn)
    
    axes[0, 0].scatter(clv_data['customer_lifetime_days'], clv_data['total_sales'], 
                       alpha=0.6, color='purple', s=30)
    axes[0, 0].set_title('Customer Lifetime Value vs Duration', fontweight='bold')
    axes[0, 0].set_xlabel('Customer Lifetime (Days)')
    axes[0, 0].set_ylabel('Total Sales ($)')
    axes[0, 0].grid(True, alpha=0.3)
    
    # 2. Customer Segment Analysis
    segment_analysis = pd.read_sql_query("""
        SELECT cs.segment, AVG(cs.total_sales) as avg_sales, AVG(cs.total_orders) as avg_orders
        FROM customer_summary cs
        GROUP BY cs.segment
    """, conn)
    
    x = np.arange(len(segment_analysis))
    width = 0.35
    
    axes[0, 1].bar(x - width/2, segment_analysis['avg_sales'], width, 
                   label='Avg Sales', color='teal', alpha=0.8)
    ax2 = axes[0, 1].twinx()
    ax2.bar(x + width/2, segment_analysis['avg_orders'], width, 
            label='Avg Orders', color='salmon', alpha=0.8)
    
    axes[0, 1].set_title('Average Performance by Customer Segment', fontweight='bold')
    axes[0, 1].set_ylabel('Average Sales ($)', color='teal')
    ax2.set_ylabel('Average Orders', color='salmon')
    axes[0, 1].set_xticks(x)
    axes[0, 1].set_xticklabels(segment_analysis['segment'])
    
    axes[0, 1].legend(loc='upper left')
    ax2.legend(loc='upper right')
    
    # 3. Order Frequency Distribution
    order_freq = pd.read_sql_query("""
        SELECT total_orders, COUNT(*) as customer_count
        FROM customer_summary 
        GROUP BY total_orders
        ORDER BY total_orders
    """, conn)
    
    axes[1, 0].bar(order_freq['total_orders'], order_freq['customer_count'], 
                   color='lightblue', alpha=0.8)
    axes[1, 0].set_title('Customer Order Frequency Distribution', fontweight='bold')
    axes[1, 0].set_xlabel('Number of Orders')
    axes[1, 0].set_ylabel('Number of Customers')
    axes[1, 0].grid(True, alpha=0.3)
    
    # 4. Top Customers by Value
    top_customers = pd.read_sql_query("""
        SELECT customer_name, total_sales 
        FROM customer_summary 
        ORDER BY total_sales DESC 
        LIMIT 15
    """, conn)
    
    # Truncate long customer names
    top_customers['short_name'] = top_customers['customer_name'].str[:15] + '...'
    
    axes[1, 1].barh(range(len(top_customers)), top_customers['total_sales'], 
                    color='gold', alpha=0.8)
    axes[1, 1].set_yticks(range(len(top_customers)))
    axes[1, 1].set_yticklabels(top_customers['short_name'])
    axes[1, 1].set_title('Top 15 Customers by Sales Value', fontweight='bold')
    axes[1, 1].set_xlabel('Total Sales ($)')
    
    plt.tight_layout()
    plt.savefig('customer_insights.png', dpi=300, bbox_inches='tight')
    plt.close()  # Close the figure to free memory
    
    print("✅ Customer insights created and saved as 'customer_insights.png'")


def create_summary_report():
    """Create a summary statistics report"""
    
    print("📋 Creating Summary Statistics Report...")
    
    conn = connect_to_database()
    
    # Get key metrics
    summary_stats = pd.read_sql_query("""
        SELECT 
            COUNT(*) as total_orders,
            COUNT(DISTINCT customer_id) as unique_customers,
            COUNT(DISTINCT product_id) as unique_products,
            ROUND(SUM(sales), 2) as total_revenue,
            ROUND(SUM(profit), 2) as total_profit,
            ROUND(AVG(profit_margin), 4) as avg_profit_margin,
            ROUND(AVG(sales), 2) as avg_order_value,
            MIN(order_date) as period_start,
            MAX(order_date) as period_end
        FROM sales_data
    """, conn)
    
    # Create a text summary
    stats = summary_stats.iloc[0]
    
    summary_text = f"""
SALES DATA ANALYTICS SUMMARY REPORT
===================================

📊 OVERVIEW METRICS
• Total Orders: {stats['total_orders']:,}
• Unique Customers: {stats['unique_customers']:,}
• Unique Products: {stats['unique_products']:,}
• Analysis Period: {stats['period_start']} to {stats['period_end']}

💰 FINANCIAL PERFORMANCE
• Total Revenue: ${stats['total_revenue']:,.2f}
• Total Profit: ${stats['total_profit']:,.2f}
• Average Profit Margin: {stats['avg_profit_margin']*100:.2f}%
• Average Order Value: ${stats['avg_order_value']:,.2f}

🏆 TOP PERFORMERS
"""
    
    # Add top performers
    top_customer = pd.read_sql_query("""
        SELECT customer_name, total_sales 
        FROM customer_summary 
        ORDER BY total_sales DESC LIMIT 1
    """, conn)
    
    top_product = pd.read_sql_query("""
        SELECT product_name, total_sales 
        FROM product_summary 
        ORDER BY total_sales DESC LIMIT 1
    """, conn)
    
    best_region = pd.read_sql_query("""
        SELECT region, SUM(sales) as total_sales 
        FROM sales_data 
        GROUP BY region 
        ORDER BY total_sales DESC LIMIT 1
    """, conn)
    
    summary_text += f"""• Top Customer: {top_customer.iloc[0]['customer_name']} (${top_customer.iloc[0]['total_sales']:,.2f})
• Top Product: {top_product.iloc[0]['product_name'][:50]}... (${top_product.iloc[0]['total_sales']:,.2f})
• Best Region: {best_region.iloc[0]['region']} (${best_region.iloc[0]['total_sales']:,.2f})

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
    
    # Save to file
    with open('sales_summary_report.txt', 'w') as f:
        f.write(summary_text)
    
    print(summary_text)
    print("✅ Summary report saved as 'sales_summary_report.txt'")
    
    conn.close()


def main():
    """Main function to create all visualizations"""
    
    print("🎨 SALES DATA VISUALIZATION DASHBOARD")
    print("=" * 60)
    print(f"📅 Generation Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("📊 Data Source: sales_data.db")
    print("=" * 60)
    
    try:
        # Check if database exists
        conn = connect_to_database()
        
        # Create all visualizations
        create_sales_overview_dashboard(conn)
        create_profitability_analysis(conn)
        create_customer_insights(conn)
        create_summary_report()
        
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ All visualizations created successfully!")
        print("📁 Generated Files:")
        print("   • sales_dashboard.png")
        print("   • profitability_analysis.png") 
        print("   • customer_insights.png")
        print("   • sales_summary_report.txt")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error creating visualizations: {str(e)}")


if __name__ == "__main__":
    main()