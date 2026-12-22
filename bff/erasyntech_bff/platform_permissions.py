"""Isolated Platform CMS RBAC permissions (SEC-01).

Never shares the tenant ERP Permission enum and never uses frozenset(Enum)
wildcard grants so tenant administrators cannot inherit platform CMS rights.
"""

from __future__ import annotations

from enum import Enum


class PlatformPermission(str, Enum):
    CMS_PAGE_READ = "cms:page:read"
    CMS_PAGE_WRITE = "cms:page:write"
    CMS_PAGE_SUBMIT_REVIEW = "cms:page:submit_review"
    CMS_PAGE_REVIEW = "cms:page:review"
    CMS_PAGE_PUBLISH = "cms:page:publish"
    CMS_PAGE_ARCHIVE = "cms:page:archive"
    CMS_PAGE_EMERGENCY_UNPUBLISH = "cms:page:emergency_unpublish"
    CMS_NAV_WRITE = "cms:nav:write"
    CMS_NAV_PUBLISH = "cms:nav:publish"
    CMS_MEDIA_UPLOAD = "cms:media:upload"
    CMS_MEDIA_MANAGE = "cms:media:manage"
    CMS_LOCALIZATION_WRITE = "cms:localization:write"
    CMS_LOCALIZATION_REVIEW = "cms:localization:review"
    CMS_PREVIEW_CREATE = "cms:preview:create"
    CMS_AUDIT_READ = "cms:audit:read"
    SECURITY_AUDIT_READ = "platform:audit:read"


# Explicit allowlists only — never frozenset(PlatformPermission)
PLATFORM_ROLE_PERMISSIONS: dict[str, frozenset[PlatformPermission]] = {
    "cms_author": frozenset(
        {
            PlatformPermission.CMS_PAGE_READ,
            PlatformPermission.CMS_PAGE_WRITE,
            PlatformPermission.CMS_PAGE_SUBMIT_REVIEW,
            PlatformPermission.CMS_MEDIA_UPLOAD,
            PlatformPermission.CMS_LOCALIZATION_WRITE,
            PlatformPermission.CMS_PREVIEW_CREATE,
        }
    ),
    "cms_editor": frozenset(
        {
            PlatformPermission.CMS_PAGE_READ,
            PlatformPermission.CMS_PAGE_WRITE,
            PlatformPermission.CMS_PAGE_SUBMIT_REVIEW,
            PlatformPermission.CMS_NAV_WRITE,
            PlatformPermission.CMS_MEDIA_UPLOAD,
            PlatformPermission.CMS_MEDIA_MANAGE,
            PlatformPermission.CMS_LOCALIZATION_WRITE,
            PlatformPermission.CMS_PREVIEW_CREATE,
        }
    ),
    "cms_reviewer": frozenset(
        {
            PlatformPermission.CMS_PAGE_READ,
            PlatformPermission.CMS_PAGE_REVIEW,
            PlatformPermission.CMS_LOCALIZATION_REVIEW,
            PlatformPermission.CMS_PREVIEW_CREATE,
        }
    ),
    "cms_publisher": frozenset(
        {
            PlatformPermission.CMS_PAGE_READ,
            PlatformPermission.CMS_PAGE_PUBLISH,
            PlatformPermission.CMS_PAGE_ARCHIVE,
            PlatformPermission.CMS_PAGE_EMERGENCY_UNPUBLISH,
            PlatformPermission.CMS_NAV_PUBLISH,
            PlatformPermission.CMS_PREVIEW_CREATE,
            PlatformPermission.CMS_AUDIT_READ,
        }
    ),
    "super_admin": frozenset(
        {
            PlatformPermission.CMS_PAGE_READ,
            PlatformPermission.CMS_PAGE_WRITE,
            PlatformPermission.CMS_PAGE_SUBMIT_REVIEW,
            PlatformPermission.CMS_PAGE_REVIEW,
            PlatformPermission.CMS_PAGE_PUBLISH,
            PlatformPermission.CMS_PAGE_ARCHIVE,
            PlatformPermission.CMS_PAGE_EMERGENCY_UNPUBLISH,
            PlatformPermission.CMS_NAV_WRITE,
            PlatformPermission.CMS_NAV_PUBLISH,
            PlatformPermission.CMS_MEDIA_UPLOAD,
            PlatformPermission.CMS_MEDIA_MANAGE,
            PlatformPermission.CMS_LOCALIZATION_WRITE,
            PlatformPermission.CMS_LOCALIZATION_REVIEW,
            PlatformPermission.CMS_PREVIEW_CREATE,
            PlatformPermission.CMS_AUDIT_READ,
            PlatformPermission.SECURITY_AUDIT_READ,
        }
    ),
    # Tenant-scoped and customer roles explicitly receive zero platform CMS permissions.
    "tenant_admin": frozenset(),
    "platform_operator": frozenset(),
    "erp_operator": frozenset(),
    "read_only_viewer": frozenset(),
    "customer_user": frozenset(),
}


def resolve_platform_permissions(role_name: str) -> frozenset[PlatformPermission]:
    """Return explicit platform CMS permissions for a role, failing closed to empty."""
    return PLATFORM_ROLE_PERMISSIONS.get(role_name.strip().lower(), frozenset())
