
# SOLID Violations Test Code
class BadExample:
    def __init__(self):
        self.database = Database()  # Dependency Inversion violation
        self.email_service = EmailService()  # Dependency Inversion violation
        
    def process_user(self, user_data):
        # Single Responsibility violation - doing too many things
        user = self.validate_user(user_data)
        self.save_to_database(user)
        self.send_welcome_email(user)
        self.update_analytics(user)
        self.generate_report(user)
        return user
        
    def validate_user(self, data):
        # Open/Closed violation - hard to extend
        if data["type"] == "regular":
            return self.validate_regular_user(data)
        elif data["type"] == "admin":
            return self.validate_admin_user(data)
        # Adding new types requires modifying this method
        
    # ... more SOLID violations
