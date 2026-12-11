# AAROGEN BRANCH-002-VERIFY — Production Isolation Evidence

## Isolation Verification Command & Output
```powershell
cd c:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend
python -c "from app.main import create_application; from app.models.base import Base; import app.models
spec=create_application().openapi()
prod_ops=sum(1 for p,ms in spec['paths'].items() for m in ms if m.lower() in {'get','post','put','patch','delete'})
sb_routes=[p for p in spec['paths'] if 'sandbox' in p or 'branch' in p]
sb_tables=[t for t in Base.metadata.tables if 'branch_sandbox' in t or 'branch_' in t]
print('PROD_OPS:', prod_ops, 'SB_ROUTES_IN_PROD:', sb_routes, 'SB_TABLES_IN_PROD_METADATA:', sb_tables)"
```
**Actual Output:**
```text
PROD_OPS: 127 SB_ROUTES_IN_PROD: [] SB_TABLES_IN_PROD_METADATA: []
```

## Confirmed Production Guarantees
- **Production Routers:** Zero sandbox or branch routes mounted in `app/main.py` or `app/api/v1/router.py`.
- **Production Database Metadata:** `SandboxBase` is completely isolated from `app.models.base.Base`; zero `branch_sandbox` or `branch_*` tables exist in `Base.metadata.tables`.
- **Production Permissions & Migrations:** `app/api/deps.py` (`ROLE_PERMISSIONS`, `TenantSecurityDependency`) and `alembic/versions/` remain unchanged; no production branch authorization is enabled.
