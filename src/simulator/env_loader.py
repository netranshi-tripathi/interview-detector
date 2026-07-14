import os

def load_env():
    """
    Zero-dependency loader for .env files.
    Reads key-value pairs and assigns them to os.environ.
    """
    # Locate .env in CWD or up in project root
    possible_paths = [
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")
    ]
    for path in possible_paths:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, val = line.split("=", 1)
                            os.environ[key.strip()] = val.strip().strip("'").strip('"')
                break
            except Exception:
                pass  # Suppress file read issues to prevent crash
