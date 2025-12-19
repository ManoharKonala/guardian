import json
import os
from agent.remediation_graph import app, AgentState # Import the compiled graph and state

ALERT_FILE = os.path.join('agent', 'alert_trigger.json')

def run_remediation_agent():
    """Reads the alert file and runs the LangGraph workflow."""
    if not os.path.exists(ALERT_FILE):
        print(f"❌ ERROR: Alert file not found at {ALERT_FILE}. Run src/etl_simulator.py first.")
        return

    # 1. Load the alert payload
    with open(ALERT_FILE, 'r') as f:
        alert_payload = json.load(f)
    
    print("\n=======================================================")
    print(f"✅ ANOMALY DETECTED: Running autonomous remediation for {alert_payload.get('anomaly_type')}")
    print("=======================================================")

    # 2. Define the initial state for the graph
    initial_state: AgentState = {
        'alert_payload': alert_payload,
        'current_code_snippet': "",
        'generated_fix': "",
        'chat_history': [],
        'validation_status': False,
        'next_action': ''
    }

    # 3. Run the compiled graph (workflow)
    final_state = app.invoke(initial_state)

    print("\n=======================================================")
    print("✅ Autonomous Remediation Complete.")
    print(f"Final Status: {final_state['next_action']}")
    print("=======================================================")

if __name__ == '__main__':
    run_remediation_agent()