class Planner:
    def create_plan(self, goal):
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("A non-empty goal is required.")
        # Initial placeholder: later versions will use intent analysis,
        # dependency planning, tool selection and verification.
        return [
            {"step": 1, "action": "analyze_goal", "status": "PLANNED"},
            {"step": 2, "action": "select_tools", "status": "PLANNED"},
            {"step": 3, "action": "execute_with_permissions", "status": "PLANNED"},
            {"step": 4, "action": "verify_result", "status": "PLANNED"},
        ]
