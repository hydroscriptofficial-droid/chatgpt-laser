class AndroidController:
    def __init__(self, accessibility_bridge=None):
        self.accessibility_bridge = accessibility_bridge

    def status(self):
        return {
            "connected": False,
            "reason": "Android integration is not implemented yet."
        }

    def tap(self, x, y):
        raise NotImplementedError("Accessibility bridge is not connected.")

    def swipe(self, x1, y1, x2, y2):
        raise NotImplementedError("Accessibility bridge is not connected.")

    def type_text(self, text):
        raise NotImplementedError("Accessibility bridge is not connected.")
