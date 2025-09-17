import pandas as pd
import sqlite3
import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import numpy as np


class SalesETL:
    
    def __init__(self, 
                 csv_path: str = "data/sales.csv", 
                 db_path: str = "sales_data.db",
                 log_level: str = "INFO"):
        """
        Initialize the ETL pipeline
        
        Args:
            csv_path: Path to the CSV file
            db_path: Path to the SQLite database
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        """
        self.csv_path = Path(csv_path)
        self.db_path = Path(db_path)
        self.setup_logging(log_level)
        self.raw_data = None
        self.cleaned_data = None
        self.enriched_data = None
        
        # Data quality metrics
        self.quality_metrics = {
            'total_rows': 0,
            'cleaned_rows': 0,
            'enriched_rows': 0,
            'errors': []
        }
    
    def setup_logging(self, log_level: str) -> None:
        """Set up logging configuration"""
        logging.basicConfig(
            level=getattr(logging, log_level.upper()),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f'etl_pipeline_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("ETL Pipeline initialized")
    
    def extract_data(self) -> pd.DataFrame:
        """
        Extract data from CSV file
        
        Returns:
            Raw pandas DataFrame
        """
        self.logger.info(f"Starting data extraction from {self.csv_path}")
        
        try:
            if not self.csv_path.exists():
                raise FileNotFoundError(f"CSV file not found: {self.csv_path}")
            
            # Try different encodings to handle various file formats
            encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
            self.raw_data = None
            
            for encoding in encodings:
                try:
                    self.logger.info(f"Trying encoding: {encoding}")
                    self.raw_data = pd.read_csv(
                        self.csv_path,
                        encoding=encoding,
                        low_memory=False
                    )
                    self.logger.info(f"Successfully read CSV with encoding: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
            
            if self.raw_data is None:
                raise ValueError("Could not read CSV file with any of the attempted encodings")
            
            self.quality_metrics['total_rows'] = len(self.raw_data)
            self.logger.info(f"Successfully extracted {len(self.raw_data):,} rows and {len(self.raw_data.columns)} columns")
            self.logger.info(f"Column names: {list(self.raw_data.columns)}")
            
            return self.raw_data
            
        except Exception as e:
            self.logger.error(f"Error during data extraction: {str(e)}")
            self.quality_metrics['errors'].append(f"Extraction error: {str(e)}")
            raise
    
    def clean_and_transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and transform the raw data
        
        Args:
            df: Raw DataFrame
            
        Returns:
            Cleaned DataFrame
        """
        self.logger.info("Starting data cleaning and transformation")
        
        try:
            # Create a copy to work with
            cleaned_df = df.copy()
            
            # 1. Handle missing values
            self.logger.info("Handling missing values...")
            missing_before = cleaned_df.isnull().sum().sum()
            
            # Fill missing string columns with 'Unknown'
            string_columns = ['Customer Name', 'Product Name', 'Category', 'Sub-Category', 'Segment']
            for col in string_columns:
                if col in cleaned_df.columns:
                    cleaned_df[col] = cleaned_df[col].fillna('Unknown')
            
            # Fill missing numeric columns with 0 or median
            numeric_columns = ['Sales', 'Quantity', 'Discount', 'Profit']
            for col in numeric_columns:
                if col in cleaned_df.columns:
                    cleaned_df[col] = cleaned_df[col].fillna(0)
            
            missing_after = cleaned_df.isnull().sum().sum()
            self.logger.info(f"Reduced missing values from {missing_before:,} to {missing_after:,}")
            
            # 2. Clean and standardize date columns
            self.logger.info("Processing date columns...")
            date_columns = ['Order Date', 'Ship Date']
            for col in date_columns:
                if col in cleaned_df.columns:
                    cleaned_df[col] = pd.to_datetime(cleaned_df[col], errors='coerce')
            
            # 3. Standardize text fields
            self.logger.info("Standardizing text fields...")
            text_columns = ['Customer Name', 'Product Name', 'Category', 'Sub-Category', 'Segment', 'Ship Mode']
            for col in text_columns:
                if col in cleaned_df.columns:
                    # Trim whitespace and standardize case
                    cleaned_df[col] = cleaned_df[col].astype(str).str.strip()
                    # Remove extra spaces
                    cleaned_df[col] = cleaned_df[col].str.replace(r'\s+', ' ', regex=True)
            
            # 4. Data type conversions
            self.logger.info("Converting data types...")
            
            # Ensure numeric columns are proper numeric types
            numeric_conversions = {
                'Sales': 'float64',
                'Quantity': 'int64',
                'Discount': 'float64',
                'Profit': 'float64',
                'Row ID': 'int64'
            }
            
            for col, dtype in numeric_conversions.items():
                if col in cleaned_df.columns:
                    try:
                        if dtype.startswith('int'):
                            cleaned_df[col] = pd.to_numeric(cleaned_df[col], errors='coerce').astype('Int64')
                        else:
                            cleaned_df[col] = pd.to_numeric(cleaned_df[col], errors='coerce')
                    except Exception as e:
                        self.logger.warning(f"Could not convert {col} to {dtype}: {str(e)}")
            
            # 5. Remove invalid records
            self.logger.info("Removing invalid records...")
            initial_count = len(cleaned_df)
            
            # Remove records with invalid sales (negative sales that don't make sense)
            cleaned_df = cleaned_df[cleaned_df['Sales'] >= 0]
            
            # Remove records with invalid quantities
            cleaned_df = cleaned_df[cleaned_df['Quantity'] > 0]
            
            # Remove records with discount > 1 (assuming discount is a percentage/decimal)
            cleaned_df = cleaned_df[cleaned_df['Discount'] <= 1]
            
            final_count = len(cleaned_df)
            removed_count = initial_count - final_count
            self.logger.info(f"Removed {removed_count:,} invalid records ({removed_count/initial_count*100:.2f}%)")
            
            self.quality_metrics['cleaned_rows'] = len(cleaned_df)
            self.cleaned_data = cleaned_df
            
            self.logger.info(f"Data cleaning completed. Final dataset: {len(cleaned_df):,} rows")
            return cleaned_df
            
        except Exception as e:
            self.logger.error(f"Error during data cleaning: {str(e)}")
            self.quality_metrics['errors'].append(f"Cleaning error: {str(e)}")
            raise
    
    def enrich_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Enrich the data with calculated fields and additional insights
        
        Args:
            df: Cleaned DataFrame
            
        Returns:
            Enriched DataFrame
        """
        self.logger.info("Starting data enrichment")
        
        try:
            enriched_df = df.copy()
            
            # 1. Calculate profit margin
            self.logger.info("Calculating profit margin...")
            enriched_df['Profit_Margin'] = np.where(
                enriched_df['Sales'] > 0,
                enriched_df['Profit'] / enriched_df['Sales'],
                0
            )
            
            # 2. Calculate sales per unit
            self.logger.info("Calculating sales per unit...")
            enriched_df['Sales_Per_Unit'] = np.where(
                enriched_df['Quantity'] > 0,
                enriched_df['Sales'] / enriched_df['Quantity'],
                0
            )
            
            # 3. Calculate order processing time (ship date - order date)
            self.logger.info("Calculating order processing time...")
            if 'Order Date' in enriched_df.columns and 'Ship Date' in enriched_df.columns:
                enriched_df['Processing_Days'] = (
                    enriched_df['Ship Date'] - enriched_df['Order Date']
                ).dt.days
                
                # Fill negative processing days with 0 (same day or data errors)
                enriched_df['Processing_Days'] = enriched_df['Processing_Days'].fillna(0)
                enriched_df['Processing_Days'] = np.where(
                    enriched_df['Processing_Days'] < 0, 0, enriched_df['Processing_Days']
                )
            
            # 4. Add date-based features
            self.logger.info("Adding date-based features...")
            if 'Order Date' in enriched_df.columns:
                enriched_df['Order_Year'] = enriched_df['Order Date'].dt.year
                enriched_df['Order_Month'] = enriched_df['Order Date'].dt.month
                enriched_df['Order_Quarter'] = enriched_df['Order Date'].dt.quarter
                enriched_df['Order_Day_of_Week'] = enriched_df['Order Date'].dt.day_name()
                enriched_df['Order_Month_Name'] = enriched_df['Order Date'].dt.month_name()
            
            # 5. Create sales performance categories
            self.logger.info("Creating performance categories...")
            
            # Profit performance categories
            enriched_df['Profit_Category'] = pd.cut(
                enriched_df['Profit_Margin'],
                bins=[-np.inf, -0.1, 0, 0.1, 0.2, np.inf],
                labels=['High Loss', 'Loss', 'Break Even', 'Low Profit', 'High Profit']
            )
            
            # Sales amount categories
            sales_quartiles = enriched_df['Sales'].quantile([0.25, 0.5, 0.75])
            enriched_df['Sales_Category'] = pd.cut(
                enriched_df['Sales'],
                bins=[0, sales_quartiles[0.25], sales_quartiles[0.5], sales_quartiles[0.75], np.inf],
                labels=['Low', 'Medium', 'High', 'Very High']
            )
            
            # 6. Customer and product aggregations
            self.logger.info("Creating customer and product insights...")
            
            # Customer metrics
            customer_metrics = enriched_df.groupby('Customer ID').agg({
                'Sales': ['count', 'sum', 'mean'],
                'Profit': 'sum',
                'Order Date': ['min', 'max']
            }).round(2)
            
            customer_metrics.columns = [
                'Total_Orders', 'Total_Sales', 'Avg_Order_Value', 
                'Total_Profit', 'First_Order', 'Last_Order'
            ]
            
            # Calculate customer lifetime (days between first and last order)
            customer_metrics['Customer_Lifetime_Days'] = (
                customer_metrics['Last_Order'] - customer_metrics['First_Order']
            ).dt.days
            
            # Merge customer metrics back to main dataset
            enriched_df = enriched_df.merge(
                customer_metrics[['Total_Orders', 'Avg_Order_Value', 'Customer_Lifetime_Days']], 
                left_on='Customer ID', 
                right_index=True, 
                how='left'
            )
            
            # 7. Add data quality flags
            self.logger.info("Adding data quality flags...")
            enriched_df['Has_Discount'] = enriched_df['Discount'] > 0
            enriched_df['Is_Profitable'] = enriched_df['Profit'] > 0
            enriched_df['High_Quantity_Order'] = enriched_df['Quantity'] >= enriched_df['Quantity'].quantile(0.9)
            
            self.quality_metrics['enriched_rows'] = len(enriched_df)
            self.enriched_data = enriched_df
            
            self.logger.info(f"Data enrichment completed. Added {len(enriched_df.columns) - len(df.columns)} new columns")
            self.logger.info(f"New columns: {list(set(enriched_df.columns) - set(df.columns))}")
            
            return enriched_df
            
        except Exception as e:
            self.logger.error(f"Error during data enrichment: {str(e)}")
            self.quality_metrics['errors'].append(f"Enrichment error: {str(e)}")
            raise
    
    def create_database_schema(self, conn: sqlite3.Connection) -> None:
        """
        Create the database schema
        
        Args:
            conn: SQLite connection object
        """
        self.logger.info("Creating database schema...")
        
        try:
            cursor = conn.cursor()
            
            # Drop existing tables if they exist
            cursor.execute("DROP TABLE IF EXISTS sales_data")
            cursor.execute("DROP TABLE IF EXISTS customer_summary")
            cursor.execute("DROP TABLE IF EXISTS product_summary")
            
            # Create main sales data table
            create_sales_table = """
            CREATE TABLE sales_data (
                row_id INTEGER PRIMARY KEY,
                order_id TEXT NOT NULL,
                order_date DATE,
                ship_date DATE,
                ship_mode TEXT,
                customer_id TEXT,
                customer_name TEXT,
                segment TEXT,
                country TEXT,
                city TEXT,
                state TEXT,
                postal_code TEXT,
                region TEXT,
                product_id TEXT,
                category TEXT,
                sub_category TEXT,
                product_name TEXT,
                sales REAL,
                quantity INTEGER,
                discount REAL,
                profit REAL,
                profit_margin REAL,
                sales_per_unit REAL,
                processing_days INTEGER,
                order_year INTEGER,
                order_month INTEGER,
                order_quarter INTEGER,
                order_day_of_week TEXT,
                order_month_name TEXT,
                profit_category TEXT,
                sales_category TEXT,
                total_orders INTEGER,
                avg_order_value REAL,
                customer_lifetime_days INTEGER,
                has_discount BOOLEAN,
                is_profitable BOOLEAN,
                high_quantity_order BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            
            cursor.execute(create_sales_table)
            
            # Create customer summary table
            create_customer_table = """
            CREATE TABLE customer_summary (
                customer_id TEXT PRIMARY KEY,
                customer_name TEXT,
                segment TEXT,
                total_orders INTEGER,
                total_sales REAL,
                total_profit REAL,
                avg_order_value REAL,
                customer_lifetime_days INTEGER,
                first_order_date DATE,
                last_order_date DATE,
                most_frequent_category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            
            cursor.execute(create_customer_table)
            
            # Create product summary table
            create_product_table = """
            CREATE TABLE product_summary (
                product_id TEXT PRIMARY KEY,
                product_name TEXT,
                category TEXT,
                sub_category TEXT,
                total_quantity_sold INTEGER,
                total_sales REAL,
                total_profit REAL,
                avg_profit_margin REAL,
                avg_sales_per_unit REAL,
                order_count INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            
            cursor.execute(create_product_table)
            
            # Create indexes for better query performance
            indexes = [
                "CREATE INDEX idx_sales_customer_id ON sales_data(customer_id)",
                "CREATE INDEX idx_sales_product_id ON sales_data(product_id)",
                "CREATE INDEX idx_sales_order_date ON sales_data(order_date)",
                "CREATE INDEX idx_sales_category ON sales_data(category)",
                "CREATE INDEX idx_sales_region ON sales_data(region)"
            ]
            
            for index in indexes:
                cursor.execute(index)
            
            conn.commit()
            self.logger.info("Database schema created successfully")
            
        except Exception as e:
            self.logger.error(f"Error creating database schema: {str(e)}")
            self.quality_metrics['errors'].append(f"Schema creation error: {str(e)}")
            raise
    
    def load_to_database(self, df: pd.DataFrame) -> None:
        """
        Load the enriched data to SQLite database
        
        Args:
            df: Enriched DataFrame to load
        """
        self.logger.info(f"Starting data load to database: {self.db_path}")
        
        try:
            # Create database connection
            conn = sqlite3.connect(self.db_path)
            
            # Create schema
            self.create_database_schema(conn)
            
            # Prepare data for database insertion
            db_df = df.copy()
            
            # Convert column names to snake_case for database
            db_df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in db_df.columns]
            
            # Handle boolean columns for SQLite
            bool_columns = ['has_discount', 'is_profitable', 'high_quantity_order']
            for col in bool_columns:
                if col in db_df.columns:
                    db_df[col] = db_df[col].astype(int)
            
            # Load main sales data
            self.logger.info("Loading main sales data...")
            db_df.to_sql(
                'sales_data', 
                conn, 
                if_exists='append', 
                index=False,
                method='multi',
                chunksize=1000
            )
            
            # Create and load customer summary
            self.logger.info("Creating customer summary...")
            customer_summary = df.groupby('Customer ID').agg({
                'Customer Name': 'first',
                'Segment': 'first',
                'Sales': ['count', 'sum'],
                'Profit': 'sum',
                'Sales_Per_Unit': 'mean',
                'Customer_Lifetime_Days': 'first',
                'Order Date': ['min', 'max'],
                'Category': lambda x: x.mode().iloc[0] if not x.mode().empty else 'Unknown'
            }).round(2)
            
            customer_summary.columns = [
                'customer_name', 'segment', 'total_orders', 'total_sales',
                'total_profit', 'avg_order_value', 'customer_lifetime_days',
                'first_order_date', 'last_order_date', 'most_frequent_category'
            ]
            
            customer_summary.reset_index(inplace=True)
            customer_summary.columns = [col.lower().replace(' ', '_') for col in customer_summary.columns]
            
            customer_summary.to_sql(
                'customer_summary', 
                conn, 
                if_exists='append', 
                index=False
            )
            
            # Create and load product summary
            self.logger.info("Creating product summary...")
            product_summary = df.groupby('Product ID').agg({
                'Product Name': 'first',
                'Category': 'first',
                'Sub-Category': 'first',
                'Quantity': 'sum',
                'Sales': 'sum',
                'Profit': 'sum',
                'Profit_Margin': 'mean',
                'Sales_Per_Unit': 'mean',
                'Order ID': 'nunique'
            }).round(2)
            
            product_summary.columns = [
                'product_name', 'category', 'sub_category', 'total_quantity_sold',
                'total_sales', 'total_profit', 'avg_profit_margin', 
                'avg_sales_per_unit', 'order_count'
            ]
            
            product_summary.reset_index(inplace=True)
            product_summary.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in product_summary.columns]
            
            product_summary.to_sql(
                'product_summary', 
                conn, 
                if_exists='append', 
                index=False
            )
            
            # Commit and close connection
            conn.commit()
            conn.close()
            
            self.logger.info(f"Successfully loaded {len(df):,} records to database")
            self.logger.info(f"Database created at: {self.db_path.absolute()}")
            
        except Exception as e:
            self.logger.error(f"Error during data loading: {str(e)}")
            self.quality_metrics['errors'].append(f"Loading error: {str(e)}")
            raise
    
    def run_data_quality_checks(self) -> Dict[str, Any]:
        self.logger.info("Running data quality checks...")
        
        try:
            if self.enriched_data is None:
                raise ValueError("No enriched data available for quality checks")
            
            df = self.enriched_data
            
            # Basic statistics
            quality_report = {
                'total_records': len(df),
                'total_columns': len(df.columns),
                'missing_values': df.isnull().sum().sum(),
                'duplicate_rows': df.duplicated().sum(),
                'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024**2,
                'date_range': {
                    'start_date': str(df['Order Date'].min()) if 'Order Date' in df.columns else None,
                    'end_date': str(df['Order Date'].max()) if 'Order Date' in df.columns else None
                },
                'numerical_summary': {},
                'categorical_summary': {},
                'data_issues': []
            }
            
            # Numerical columns analysis
            numerical_cols = df.select_dtypes(include=[np.number]).columns
            for col in numerical_cols:
                quality_report['numerical_summary'][col] = {
                    'mean': float(df[col].mean()),
                    'std': float(df[col].std()),
                    'min': float(df[col].min()),
                    'max': float(df[col].max()),
                    'null_count': int(df[col].isnull().sum())
                }
            
            # Categorical columns analysis
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns
            for col in categorical_cols:
                if len(df[col].unique()) < 50:  # Only for columns with reasonable number of categories
                    quality_report['categorical_summary'][col] = {
                        'unique_values': int(df[col].nunique()),
                        'most_frequent': str(df[col].mode().iloc[0]) if not df[col].mode().empty else None,
                        'null_count': int(df[col].isnull().sum())
                    }
            
            # Data quality issues detection
            if df['Sales'].min() < 0:
                quality_report['data_issues'].append("Negative sales values detected")
            
            if df['Quantity'].min() <= 0:
                quality_report['data_issues'].append("Zero or negative quantities detected")
            
            if df['Discount'].max() > 1:
                quality_report['data_issues'].append("Discount values greater than 100% detected")
            
            # Add processing metrics
            quality_report.update(self.quality_metrics)
            
            self.logger.info("Data quality checks completed")
            return quality_report
            
        except Exception as e:
            self.logger.error(f"Error during quality checks: {str(e)}")
            return {'error': str(e)}
    
    def run_etl_pipeline(self) -> Dict[str, Any]:
        """
        Run the complete ETL pipeline
        
        Returns:
            Dictionary with pipeline results and metrics
        """
        self.logger.info("=" * 60)
        self.logger.info("STARTING ETL PIPELINE")
        self.logger.info("=" * 60)
        
        start_time = datetime.now()
        
        try:
            # Extract
            self.logger.info("PHASE 1: EXTRACTION")
            raw_data = self.extract_data()
            
            # Transform
            self.logger.info("PHASE 2: TRANSFORMATION")
            cleaned_data = self.clean_and_transform_data(raw_data)
            enriched_data = self.enrich_data(cleaned_data)
            
            # Load
            self.logger.info("PHASE 3: LOADING")
            self.load_to_database(enriched_data)
            
            # Quality checks
            self.logger.info("PHASE 4: QUALITY VALIDATION")
            quality_report = self.run_data_quality_checks()
            
            end_time = datetime.now()
            execution_time = end_time - start_time
            
            # Final results
            results = {
                'status': 'SUCCESS',
                'execution_time_seconds': execution_time.total_seconds(),
                'records_processed': len(enriched_data),
                'database_path': str(self.db_path.absolute()),
                'quality_report': quality_report,
                'pipeline_metrics': self.quality_metrics
            }
            
            self.logger.info("=" * 60)
            self.logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")
            self.logger.info(f"Execution time: {execution_time}")
            self.logger.info(f"Records processed: {len(enriched_data):,}")
            self.logger.info(f"Database location: {self.db_path.absolute()}")
            self.logger.info("=" * 60)
            
            return results
            
        except Exception as e:
            self.logger.error(f"ETL Pipeline failed: {str(e)}")
            return {
                'status': 'FAILED',
                'error': str(e),
                'pipeline_metrics': self.quality_metrics
            }


def main():
    """Main function to run the ETL pipeline"""
    
    # Configuration
    config = {
        'csv_path': 'data/sales.csv',
        'db_path': 'sales_data.db',
        'log_level': 'INFO'
    }
    
    print("🚀 Sales Data ETL Pipeline")
    print("=" * 50)
    print(f"CSV Source: {config['csv_path']}")
    print(f"Database Target: {config['db_path']}")
    print(f"Log Level: {config['log_level']}")
    print("=" * 50)
    
    # Initialize and run ETL
    etl = SalesETL(**config)
    results = etl.run_etl_pipeline()
    
    # Print results summary
    print("\n📊 PIPELINE RESULTS SUMMARY")
    print("=" * 50)
    
    if results['status'] == 'SUCCESS':
        print(f"✅ Status: {results['status']}")
        print(f"⏱️  Execution Time: {results['execution_time_seconds']:.2f} seconds")
        print(f"📦 Records Processed: {results['records_processed']:,}")
        print(f"💾 Database: {results['database_path']}")
        
        # Quality metrics
        qr = results['quality_report']
        print(f"\n🔍 DATA QUALITY METRICS:")
        print(f"   • Total Records: {qr.get('total_records', 'N/A'):,}")
        print(f"   • Total Columns: {qr.get('total_columns', 'N/A')}")
        print(f"   • Missing Values: {qr.get('missing_values', 'N/A'):,}")
        print(f"   • Duplicate Rows: {qr.get('duplicate_rows', 'N/A'):,}")
        print(f"   • Memory Usage: {qr.get('memory_usage_mb', 0):.2f} MB")
        
        if qr.get('date_range'):
            print(f"   • Date Range: {qr['date_range']['start_date']} to {qr['date_range']['end_date']}")
        
        if qr.get('data_issues'):
            print(f"\n⚠️  DATA ISSUES DETECTED:")
            for issue in qr['data_issues']:
                print(f"   • {issue}")
        else:
            print(f"\n✅ No data quality issues detected!")
            
    else:
        print(f"❌ Status: {results['status']}")
        print(f"💥 Error: {results['error']}")
    
    print("=" * 50)
    print("Pipeline execution completed.")


if __name__ == "__main__":
    main()
