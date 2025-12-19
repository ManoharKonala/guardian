import os
import shutil

# Define the target file that the agent monitors and fixes
PIPELINE_FILE = os.path.join('src', 'etl_simulator.py')

def get_source_code():
    """
    Reads the current ETL pipeline code.
    Used by the Triage Agent to understand the code context.
    """
    if os.path.exists(PIPELINE_FILE):
        with open(PIPELINE_FILE, 'r', encoding='utf-8') as f:
            return f.read()
    return "Error: Source file not found."

def validate_fix(code_fix):
    """
    Simulates validating the fix in a sandbox environment.
    In a real system, this would spin up a Docker container and run tests.
    Here, we use heuristics to verify the fix addresses the known 'price' anomaly.
    """
    print(f"[Tool: Validate] Testing patch: {code_fix}")
    
    # 1. Check for valid Python syntax (basic check)
    if not code_fix or not isinstance(code_fix, str):
         return "FAILED: Empty or invalid code block."

    # 2. Heuristic validation for the specific demo scenario
    # We expect the agent to divide the price or multiply by a small factor.
    if "price" in code_fix and ("/ 100" in code_fix or "* 0.01" in code_fix):
        return "SUCCEEDED: Fix verified against test set. Anomaly resolved."
    
    # 3. Reject other attempts (to simulate a strict test environment)
    return f"FAILED: The fix '{code_fix}' did not resolve the data drift in the sandbox."

import subprocess
import uuid

def deploy_fix(fix_payload):
    """
    Applies the fix via GitOps:
    1. Creates a new branch.
    2. Applies the fix to the file.
    3. Commits the change.
    Input: JSON string with scope 'target_code', 'replacement_code', 'file_path'.
    """
    print(f"[Tool: Deploy] Received payload: {fix_payload}")
    
    # Parse payload
    try:
        clean_payload = fix_payload.replace("```json", "").replace("```", "").strip()
        data = json.loads(clean_payload)
        target = data.get('target_code', '').strip()
        replacement = data.get('replacement_code', '').strip()
        target_file = data.get('file_path', PIPELINE_FILE).strip()
    except Exception as e:
        return f"FAILED: Could not parse fix payload. Error: {e}"

    if not os.path.exists(target_file):
        return f"Error: Target file not found at {target_file}"

    # --- GitOps Integration ---
    try:
        # 1. Create unique branch name
        run_id = str(uuid.uuid4())[:8]
        branch_name = f"fix/auto-remediation-{run_id}"
        print(f"[GitOps] Creating branch: {branch_name}")
        
        subprocess.check_call(["git", "checkout", "-b", branch_name])
        
        # 2. Read & Apply Fix
        with open(target_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if target not in content:
            # Revert branch if fail
            subprocess.check_call(["git", "checkout", "master"])
            subprocess.check_call(["git", "branch", "-D", branch_name])
            return f"WARNING: Target code not found. File unchanged. Branch '{branch_name}' deleted."
            
        new_content = content.replace(target, replacement)
        
        with open(target_file, 'w', encoding='utf-8') as f:
            f.write(new_content)
            
        # 3. Commit Changes
        print("[GitOps] Committing changes...")
        subprocess.check_call(["git", "add", target_file])
        subprocess.check_call(["git", "commit", "-m", f"Auto-fix: Remediation {run_id}"])
        
        return f"SUCCESS: Fix deployed to branch '{branch_name}'. Commit created. Ready f