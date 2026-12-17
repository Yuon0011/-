class Invalid(Exception):
    def __init__(self, message, code="INVALID_REQUEST", status=400):
        super().__init__(message)
        self.code = code
        self.status = status


def string(value, key, limit=120):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise Invalid(f"{key} 需要 1 至 {limit} 个字符")
    return value.strip()


def strings(value, key):
    if not isinstance(value, list) or len(value) > 40:
        raise Invalid(f"{key} 应为最多 40 项的数组")
    return [string(item, key) for item in value]
