import string

BASE62 = string.ascii_letters + string.digits

def encode_base62(num: int) -> str:
    result = ""
    while num > 0:
        remainder = num % 62
        result += BASE62[remainder]
        num //= 62
    
    return result

# Ready to use snowflake ID generation