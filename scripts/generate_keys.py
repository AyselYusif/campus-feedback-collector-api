"""Generate transient local demo keys; stdout only, never write them into the repo."""
import json
import secrets


def new_keys():
    return {secrets.token_hex(32): {"user_id": name, "role": role}
            for name, role in [("student", "user"), ("reviewer", "admin")]}

if __name__ == "__main__":
    print(json.dumps(new_keys()))
