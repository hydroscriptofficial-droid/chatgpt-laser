class AccessibilityBridge:
    # Future bridge to a separately installed Android Accessibility Service.
    # The user must enable the service through Android Settings.
    def is_available(self):
        return False

    def connect(self):
        return {
            "connected": False,
            "reason": "Android companion service is not implemented."
        }
