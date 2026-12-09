class ApprovalPolicy:
    def requires_approval(self, action):
        category = action.get("category", "unknown")
        return category in {
            "destructive",
            "external_data_transfer",
            "account_change",
            "system_security_change",
            "installation",
        }

    def authorize(self, action, user_approved=False):
        if self.requires_approval(action) and not user_approved:
            return False
        return True
