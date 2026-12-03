
from security import hash_password, verify_password

password = "mypassword123"

hashed = hash_password(password)

print("Original password:", password)
print("Stored password:", hashed)

print("Correct password:", verify_password("mypassword123", hashed))

print("Wrong password:", verify_password("wrongpassword", hashed))
