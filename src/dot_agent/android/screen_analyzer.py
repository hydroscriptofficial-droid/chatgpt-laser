class ScreenAnalyzer:
    def capture(self):
        raise NotImplementedError("Screen capture integration is not connected.")

    def analyze(self, image):
        raise NotImplementedError("Screen analysis is not implemented.")
