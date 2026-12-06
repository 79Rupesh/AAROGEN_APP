from fastapi import APIRouter
from app.api.v1 import clinical_entries, billing
from app.api.v1 import health, auth, laboratories, resources, patients, diagnostics, inventory, consent, qc, doctors

api_router = APIRouter()

api_router.include_router(billing.router, tags=["Laboratory billing"])
api_router.include_router(clinical_entries.router, tags=["Clinical care"])

# Mount health & monitoring probe
api_router.include_router(health.router, tags=["Health & Diagnostics"])

# Mount authentication endpoints
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication & Session"])

# Mount laboratory tenant & staff endpoints
api_router.include_router(laboratories.router, prefix="/laboratories", tags=["Laboratory Administration"])

# Mount tenant-owned resource endpoints
api_router.include_router(resources.router, prefix="/laboratories", tags=["Tenant Resources (RLS)"])

# Mount patient management endpoints
api_router.include_router(patients.router, prefix="/laboratories", tags=["Patient Management"])
api_router.include_router(patients.router, prefix="/patients", tags=["Patient Discovery"])

# Mount clinical diagnostic endpoints (catalog, orders, bench results, report signing)
api_router.include_router(diagnostics.router, prefix="/laboratories", tags=["Clinical Diagnostics"])

# Mount laboratory inventory & reagent endpoints
api_router.include_router(inventory.router, prefix="/laboratories", tags=["Inventory & Reagents"])

# Mount consent & emergency break-glass endpoints
api_router.include_router(consent.router, prefix="/consent", tags=["Consent & Medical Sharing"])

# Mount doctor portal endpoints
api_router.include_router(doctors.router, prefix="/doctors", tags=["Doctor Portal"])

# Mount Quality Control & Westgard analyzer monitoring endpoints
api_router.include_router(qc.router, prefix="/laboratories", tags=["Quality Control & Levey-Jennings"])
