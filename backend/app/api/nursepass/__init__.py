"""
NursePass API Package
=====================
Combined router aggregating all NursePass endpoint modules.
Mounted under the root app.
"""
from fastapi import APIRouter

from ..nursepass_core import router as _core_router
from ..nursepass_auth import router as _auth_router
from ..nursepass_dashboard import router as _dashboard_router
from ..nursepass_mock_engine import router as _mock_router
from ..nursepass_planner import router as _planner_router
from ..nursepass_writing import router as _writing_router
from ..nursepass_tutor import router as _tutor_router
from ..nursepass_speaking import router as _speaking_router
from ..nursepass_analytics import router as _analytics_router
from ..nursepass_certificates import router as _certificates_router
from ..nursepass_payments import router as _payments_router
from ..nursepass_notifications import router as _notifications_router
from ..nursepass_institution import router as _institution_router
from ..nursepass_admin import router as _admin_router

nursepass_router = APIRouter(tags=["NursePass"])

nursepass_router.include_router(_core_router)
nursepass_router.include_router(_auth_router)
nursepass_router.include_router(_dashboard_router)
nursepass_router.include_router(_mock_router)
nursepass_router.include_router(_planner_router)
nursepass_router.include_router(_writing_router)
nursepass_router.include_router(_tutor_router)
nursepass_router.include_router(_speaking_router)
nursepass_router.include_router(_analytics_router)
nursepass_router.include_router(_certificates_router)
nursepass_router.include_router(_payments_router)
nursepass_router.include_router(_notifications_router)
nursepass_router.include_router(_institution_router)
nursepass_router.include_router(_admin_router)
