from dot_agent.planning.planner import Planner
from dot_agent.execution.dispatcher import ToolDispatcher
from dot_agent.tasks.manager import TaskManager

class AgentCore:
    def __init__(self):
        self.planner = Planner()
        self.dispatcher = ToolDispatcher()
        self.tasks = TaskManager()

    def status(self):
        return {
            "agent": "DOT AI AGENT",
            "version": "0.0.1",
            "state": "READY",
            "execution": "SAFE_DEMO",
            "android_control": "NOT_CONNECTED",
        }

    def create_task(self, goal):
        steps = self.planner.create_plan(goal)
        return self.tasks.create(goal, steps)
