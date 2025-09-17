# Sales Data ETL Pipeline

A comprehensive Extract, Transform, Load (ETL) pipeline for processing sales data from CSV format into a structured SQL database with advanced data enrichment and analytics.

## 🚀 Features

### Data Processing
- **Extract**: Robust CSV reading with automatic encoding detection
- **Transform**: Comprehensive data cleaning, validation, and enrichment
- **Load**: Structured database creation with optimized schema and indexing

### Data Cleaning & Transformation
- ✅ Missing value handling with intelligent defaults
- ✅ Date standardization and parsing
- ✅ Text field normalization and cleanup
- ✅ Data type conversions and validation
- ✅ Invalid record identification and removal
- ✅ Duplicate detection and handling

### Data Enrichment
- 📊 **Calculated Metrics**: Profit margin, sales per unit, order processing time
- 📅 **Time-based Features**: Year, month, quarter, day of week extraction
- 🏷️ **Performance Categories**: Profit and sales performance groupings
- 👥 **Customer Analytics**: Order frequency, lifetime value, purchase patterns
- 📦 **Product Insights**: Sales performance, profitability analysis
- 🔍 **Data Quality Flags**: Discount indicators, profitability markers

### Database Design
- **Main Tables**: 
  - `sales_data`: Complete enriched dataset
  - `customer_summary`: Aggregated customer metrics
  - `product_summary`: Product performance analytics
- **Optimization**: Strategic indexing for query performance
- **Integrity**: Proper data types and constraints

### Analytics & Reporting
- 📈 **Performance Metrics**: Sales, profit, and margin analysis
- 🌍 **Regional Analysis**: Geographic performance breakdown
- 📦 **Category Insights**: Product category comparisons
- 👥 **Customer Segmentation**: Value-based customer analysis
- 📅 **Trend Analysis**: Time-based performance patterns

## 📁 Project Structure

```
SalesData/
├── data/
│   └── sales.csv              # Source data file (2.2 MB)
├── etl.py                     # Main ETL pipeline (29 KB)
├── analyze_data.py            # Data analysis and reporting (9 KB)
├── visualize_data.py          # Data visualization (17 KB)
├── sales_data.db             # Generated SQLite database (5.2 MB)
├── sales_summary_report.csv  # Exported analysis report (3.7 MB)
├── sales_dashboard.png       # Sales overview charts (741 KB)
├── profitability_analysis.png # Profit analysis charts (732 KB)
├── customer_insights.png     # Customer analytics charts (675 KB)
├── sales_summary_report.txt  # Executive summary
└── README.md                 # This documentation
```

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Virtual environment (recommended)

### Dependencies
```bash
pip install pandas numpy sqlite3
```

### Quick Start
1. **Clone/Download** the project files
2. **Prepare your data**: Place your sales CSV file in the `data/` directory
3. **Run the ETL pipeline**:
   ```bash
   python etl.py
   ```
4. **Analyze the results**:
   ```bash
   python analyze_data.py
   ```

## 📊 Data Schema

### Input Data (sales.csv)
Expected columns:
- `Row ID`, `Order ID`, `Order Date`, `Ship Date`
- `Customer ID`, `Customer Name`, `Segment`
- `Product ID`, `Product Name`, `Category`, `Sub-Category`
- `Sales`, `Quantity`, `Discount`, `Profit`
- Geographic: `Country`, `City`, `State`, `Region`, `Postal Code`
- `Ship Mode`

### Output Database Schema

#### sales_data table
```sql
CREATE TABLE sales_data (
    row_id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL,
    order_date DATE,
    ship_date DATE,
    -- ... original columns ...
    -- Enriched columns:
    profit_margin REAL,
    sales_per_unit REAL,
    processing_days INTEGER,
    order_year INTEGER,
    order_month INTEGER,
    order_quarter INTEGER,
    profit_category TEXT,
    sales_category TEXT,
    -- ... additional enriched fields ...
);
```

#### customer_summary table
```sql
CREATE TABLE customer_summary (
    customer_id TEXT PRIMARY KEY,
    customer_name TEXT,
    total_orders INTEGER,
    total_sales REAL,
    total_profit REAL,
    avg_order_value REAL,
    customer_lifetime_days INTEGER,
    -- ... additional metrics ...
);
```

#### product_summary table
```sql
CREATE TABLE product_summary (
    product_id TEXT PRIMARY KEY,
    product_name TEXT,
    category TEXT,
    total_quantity_sold INTEGER,
    total_sales REAL,
    avg_profit_margin REAL,
    -- ... additional metrics ...
);
```

## 🔧 Configuration Options

### ETL Pipeline Configuration
```python
config = {
    'csv_path': 'data/sales.csv',        # Input CSV file path
    'db_path': 'sales_data.db',          # Output database path
    'log_level': 'INFO'                  # Logging level
}
```

### Customizable Parameters
- **Encoding Detection**: Automatic fallback through multiple encodings
- **Data Validation Rules**: Configurable thresholds for data quality
- **Enrichment Features**: Toggle additional calculated fields
- **Database Optimization**: Adjustable indexing and partitioning

## 📈 Usage Examples

### Running the ETL Pipeline
```python
from etl import SalesETL

# Initialize ETL pipeline
etl = SalesETL(
    csv_path="data/sales.csv",
    db_path="my_sales.db",
    log_level="INFO"
)

# Run complete pipeline
results = etl.run_etl_pipeline()

# Check results
if results['status'] == 'SUCCESS':
    print(f"Processed {results['records_processed']:,} records")
    print(f"Database: {results['database_path']}")
```

### Querying the Database
```python
import sqlite3
import pandas as pd

# Connect to database
conn = sqlite3.connect('sales_data.db')

# Example queries
top_customers = pd.read_sql_query("""
    SELECT customer_name, total_sales, total_profit 
    FROM customer_summary 
    ORDER BY total_sales DESC 
    LIMIT 10
""", conn)

monthly_trends = pd.read_sql_query("""
    SELECT order_year, order_month, 
           SUM(sales) as monthly_sales,
           AVG(profit_margin) as avg_margin
    FROM sales_data 
    GROUP BY order_year, order_month 
    ORDER BY order_year, order_month
""", conn)
```

## 🔍 Data Quality Features

### Automated Data Cleaning
- **Missing Values**: Intelligent filling based on data type and context
- **Date Standardization**: Consistent date parsing and formatting
- **Text Normalization**: Whitespace cleanup and standardization
- **Outlier Detection**: Identification of anomalous values
- **Constraint Validation**: Business rule enforcement

### Quality Metrics Tracking
- Record counts at each stage
- Data completeness measures
- Transformation success rates
- Error logging and reporting
- Performance benchmarking

### Data Validation Rules
- Sales amounts must be non-negative
- Quantities must be positive
- Discount rates should not exceed 100%
- Date consistency checks
- Reference integrity validation

## 📊 Analytics Capabilities

### Built-in Analysis Features
1. **Sales Performance**: Revenue, profit, and margin analysis
2. **Customer Analytics**: Segmentation, lifetime value, purchasing patterns
3. **Product Analysis**: Performance ranking, category insights
4. **Geographic Analysis**: Regional performance comparison
5. **Temporal Analysis**: Trends, seasonality, growth patterns
6. **Operational Metrics**: Processing times, shipping analysis

### Sample Analysis Outputs
- Top performing products and customers
- Regional and category performance
- Profit distribution analysis
- Customer lifetime value calculations
- Shipping mode efficiency
- Discount impact assessment

## 🚀 Performance Optimizations

### Database Optimizations
- Strategic indexing on frequently queried columns
- Appropriate data types for storage efficiency
- Query optimization for large datasets
- Memory-efficient data loading

### Processing Optimizations
- Chunked data processing for large files
- Efficient pandas operations
- Memory usage monitoring
- Progress tracking and logging

## 🔧 Troubleshooting

### Common Issues

**Encoding Errors**
- The pipeline automatically tries multiple encodings
- Supports UTF-8, Latin-1, ISO-8859-1, and CP1252

**Memory Issues**
- Use chunked processing for very large files
- Monitor memory usage through built-in metrics

**Data Quality Issues**
- Check the quality report for detailed diagnostics
- Review error logs for specific data problems

**Database Issues**
- Ensure write permissions for database location
- Check disk space availability

### Logging
- Comprehensive logging at all pipeline stages
- Configurable log levels (DEBUG, INFO, WARNING, ERROR)
- Separate log files with timestamps
- Error tracking and quality metrics

## 📈 Extension Opportunities

### Additional Features
- **Data Visualization**: Integration with plotting libraries
- **Real-time Processing**: Streaming data support
- **Cloud Storage**: AWS S3, Azure Blob integration
- **Advanced Analytics**: Machine learning integration
- **API Integration**: REST API for data access
- **Scheduling**: Automated pipeline execution

### Custom Enrichments
- Industry-specific KPIs
- Advanced customer segmentation
- Predictive analytics features
- External data source integration

## 🤝 Contributing

Feel free to enhance this ETL pipeline with:
- Additional data sources
- Enhanced validation rules
- Performance optimizations
- New analytical features
- Visualization components

## 📄 License

This project is provided as-is for educational and commercial use.

---

**Generated by Sales Data ETL Pipeline v1.0**  
*For questions or support, refer to the inline documentation and logging outputs.*