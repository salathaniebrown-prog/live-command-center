# Dual Oracle + PostgreSQL 19 Telemetry Middleware Stub
import os
PG_DSN = os.getenv('PG_DSN', 'postgresql://salathanie@127.0.0.1:6432/telemetry_core')
ORA_DSN = os.getenv('ORA_DSN', '127.0.0.1:1521/FREEPDB1')
print({'postgres_pool': PG_DSN, 'oracle_pool': ORA_DSN, 'status': 'READY'})
