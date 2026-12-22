from datetime import timezone
from sqlalchemy import DateTime, TypeDecorator

class UTCDateTime(TypeDecorator):
    impl = DateTime
    cache_ok = True
    def process_bind_param(self, value, dialect):
        if value is None: return None
        if value.tzinfo is None: raise ValueError("UTC offset required")
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    def process_result_value(self,value,dialect):
        return value.replace(tzinfo=timezone.utc) if value else None
