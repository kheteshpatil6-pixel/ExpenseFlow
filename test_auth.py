
from auth.authentication import register_user, login_user

# Test Registration
success, result = register_user(
    "Test User",
    "test@example.com",
    "Test@12345"
)

print("Registration:", success, result)

# Test Login
success, result = login_user(
    "test@example.com",
    "Test@12345"
)

print("Login:", success, result)
