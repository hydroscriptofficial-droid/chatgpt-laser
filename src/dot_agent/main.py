from dot_agent.core.agent_core import AgentCore
from dot_agent.monitoring.resources import ResourceMonitor

def main():
    print("=" * 48)
    print(" DOT AI AGENT v0.0.1")
    print(" Independent Android Agent")
    print("=" * 48)

    monitor = ResourceMonitor()
    print("\n[Resource Monitor]")
    for key, value in monitor.snapshot().items():
        print(f"{key}: {value}")

    print("\n[Agent Core]")
    agent = AgentCore()
    print(agent.status())
    print("\nInitial scaffold is ready.")
    print("Android control is not active in this version.")
