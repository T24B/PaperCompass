import string
from datetime import datetime
import secrets

_RANDOM_PART_LENGTH = 12
_RANDOM_CHARACTERS = string.ascii_lowercase + string.digits

def create_readable_id() -> str:
    created_time = datetime.now().strftime("%Y%m%d%H%M%S")
    random_part = "".join(secrets.choice(_RANDOM_CHARACTERS) for _ in range(_RANDOM_PART_LENGTH))
    return f"{created_time}_{random_part}"