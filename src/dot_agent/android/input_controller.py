class InputController:
    def tap(self, x, y):
        raise NotImplementedError("Input bridge is not connected.")

    def swipe(self, start, end):
        raise NotImplementedError("Input bridge is not connected.")

    def enter_text(self, text):
        raise NotImplementedError("Input bridge is not connected.")
