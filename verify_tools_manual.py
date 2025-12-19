import sys
import os
import json

# Ensure we can import from agent
sys.path.append(os.getcwd())

from agent.tools import get_source_code, validate_fix, deploy_fix, send_report

print("--- 1. Testing get_source_code ---")
code = get_source_code()
if "def generate_record" in code:
    print("SUCCESS: Code read successfully.")
else:
    print("FAILURE: Could not read code.")

print("\n--- 2. Testing validate_fix ---")
# Adjust to test heuristic with the new potential input format awareness 
# (though validate_fix is largely heuristic, we check basic string presence)
res_ok = validate_fix("price = price / 100") 
print(f"Fix (Simple String): {res_ok}")

print("\n--- 3. Testing deploy_fix (Search & Replace) ---")
# Check content first to ensure we have the target
with open(os.path.join('src', 'etl_simulator.py'), 'r', encoding='utf-8') as f:
    content = f.read()

# Define payload based on what's ACTUALLY in the file. 
# If the file is already patched, we might need to revert or find another target.
target = 'price = price * 100'
if target not in content:
    print("WARNING: Target 'price * 100' not found. It might be already patched.")
    # Attempt to REVERT the patch for the test
    target = 'price = price / 100 # Auto-remediated by Guardian'
    replacement = 'price = price * 100'
    print("Attempting to REVERT patch...")
else:
    replacement = 'price = price / 100 # New Generic Fix'

json_payload = json.dumps({
    "target_code": target,
    "replacement_code": replacement
})

deploy_res = deploy_fix(json_payload)
print(f"Deploy Result: {deploy_res}")

print("\n--- 4. Verify Content ---")
with open(os.path.join('src', 'etl_simulator.py'), 'r', encoding='utf-8') as f:
    new_content = f.read()
    if replacement in new_content:
        print(f"SUCCESS: Replacement found:\n{replacement}")
    else:
        print("FAILURE: Replacement NOT found.")
