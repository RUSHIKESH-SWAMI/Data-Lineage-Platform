import requests
import time
import json

BASE_URL = "http://localhost:5000/api"

# 1. The Dummy Payload (A simplified version of the HDFC banking example)
dummy_script = """
# PySpark Job: Calculate Net Deposit for UPI Transactions
df_transactions = spark.read.table("cbs_transactions")
df_customers = spark.read.table("cbs_accounts")

# Filter UPI only and add GST
df_upi = df_transactions.filter(df_transactions.type == 'UPI')
df_upi_taxed = df_upi.withColumn("amount_with_tax", df_upi.amount * 1.18)

# Join to get customer name and select final columns
df_final = df_upi_taxed.join(df_customers, "cust_id") \\
    .select(df_customers.customer_name, df_upi_taxed.amount_with_tax.alias("net_deposit"))

df_final.write.saveAsTable("daily_metrics")
"""

def run_test():
    print("--- Trace.IQ Engine Test ---")
    
    # Step A: Create a Project
    print("\n1. Creating Workspace...")
    proj_response = requests.post(f"{BASE_URL}/projects", json={
        "name": "HDFC_Lineage_Test",
        "description": "Testing the core LangChain extraction"
    })
    
    if proj_response.status_code not in [201, 409]:
        print(f"Failed to create project: {proj_response.text}")
        return
        
    project_id = proj_response.json().get('project_id', 1) # Fallback to 1 if it already exists
    print(f"Project ready. ID: {project_id}")

    # Step B: Trigger the Parsing Job
    print("\n2. Transmitting Script to AI Engine...")
    parse_response = requests.post(f"{BASE_URL}/projects/{project_id}/parse", json={
        "script": dummy_script
    })
    
    print(f"Server Response: {parse_response.json()}")
    print("\n3. Check your Flask terminal! The Gevent worker should be printing the extracted JSON lineage.")

if __name__ == "__main__":
    run_test()