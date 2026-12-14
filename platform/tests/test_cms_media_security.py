"""CMS M1 Media Security & Antivirus Scanner Fail-Closed Verification Tests."""

from __future__ import annotations

import pytest

from erasyntech_control.cms import CmsError, CmsService

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _create_and_submit_page(cms: CmsService, asset_id: str, slug: str) -> str:
    page = cms.create_page(
        page_type="standard",
        slug=slug,
        title_en="Media Test",
        blocks=[{"type": "image", "asset_id": asset_id}],
        actor_id="author1",
        actor_role="cms_author",
    )
    cms.submit_for_review(page_id=page["id"], actor_id="author1", actor_role="cms_author")
    return page["id"]


def test_01_scanner_clean_allows_publish_and_public_delivery() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    media = cms.upload_and_scan_media(
        filename="hero.png",
        declared_mime="image/png",
        payload=PNG_BYTES,
        alt_text_en="Hero image",
        actor_id="author1",
        actor_role="cms_author",
    )
    assert media["scan_status"] == "CLEAN"
    assert media["exif_stripped"] is True
    assert cms.get_public_media_dto(media["id"])["cdn_url"] is not None

    pid = _create_and_submit_page(cms, media["id"], "clean-page")
    cms.approve_page(page_id=pid, actor_id="reviewer1", actor_role="cms_reviewer")
    pub = cms.publish_page(page_id=pid, actor_id="publisher1", actor_role="cms_publisher")
    assert pub["status"] == "PUBLISHED"


def test_02_scanner_rejected_blocks_publish() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "REJECTED")
    with pytest.raises(CmsError, match="rejected"):
        cms.upload_and_scan_media(
            filename="bad.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="Bad",
            actor_id="author1",
            actor_role="cms_author",
        )
    asset_id = next(iter(cms.media))
    assert cms.media[asset_id].scan_status == "REJECTED"
    assert cms.get_media_dto(asset_id)["cdn_url"] is None


@pytest.mark.parametrize(
    "exc",
    [
        ConnectionError("scanner unavailable"),
        TimeoutError("scanner timeout"),
        RuntimeError("unexpected scanner error"),
    ],
)
def test_03_04_05_scanner_unavailable_timeout_exception_fail_closed(exc: Exception) -> None:
    def _broken_scanner(_d: bytes, _m: str) -> str:
        raise exc

    cms = CmsService(scanner_fn=_broken_scanner)
    with pytest.raises(CmsError, match="failed closed"):
        cms.upload_and_scan_media(
            filename="fail.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="Fail",
            actor_id="author1",
            actor_role="cms_author",
        )
    asset_id = next(iter(cms.media))
    assert cms.media[asset_id].scan_status == "REJECTED"
    assert cms.get_media_dto(asset_id)["cdn_url"] is None


@pytest.mark.parametrize("unknown_result", ["UNKNOWN", "clean", "", "INFECTED", "PENDING"])
def test_06_unknown_scanner_result_fails_closed(unknown_result: str) -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: unknown_result)
    with pytest.raises(CmsError, match="rejected"):
        cms.upload_and_scan_media(
            filename="ambiguous.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="Ambiguous",
            actor_id="author1",
            actor_role="cms_author",
        )
    asset_id = next(iter(cms.media))
    assert cms.media[asset_id].scan_status == "REJECTED"


def test_07_missing_scanner_config_fails_closed_never_clean() -> None:
    cms = CmsService()  # scanner_fn=None
    with pytest.raises(CmsError, match="not configured"):
        cms.upload_and_scan_media(
            filename="noscan.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="NoScan",
            actor_id="author1",
            actor_role="cms_author",
        )
    asset_id = next(iter(cms.media))
    assert cms.media[asset_id].scan_status == "QUARANTINED"
    assert cms.get_media_dto(asset_id)["cdn_url"] is None


def test_08_09_direct_publish_of_quarantined_or_rejected_media_rejected() -> None:
    # Quarantined (missing scanner)
    cms_q = CmsService()
    with pytest.raises(CmsError):
        cms_q.upload_and_scan_media(
            filename="q.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="Q",
            actor_id="author1",
            actor_role="cms_author",
        )
    q_id = next(iter(cms_q.media))
    pid_q = _create_and_submit_page(cms_q, q_id, "q-page")
    with pytest.raises(CmsError, match="not CLEAN"):
        cms_q.approve_page(page_id=pid_q, actor_id="reviewer1", actor_role="cms_reviewer")

    # Rejected
    cms_r = CmsService(scanner_fn=lambda _d, _m: "REJECTED")
    with pytest.raises(CmsError):
        cms_r.upload_and_scan_media(
            filename="r.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="R",
            actor_id="author1",
            actor_role="cms_author",
        )
    r_id = next(iter(cms_r.media))
    pid_r = _create_and_submit_page(cms_r, r_id, "r-page")
    with pytest.raises(CmsError, match="not CLEAN"):
        cms_r.approve_page(page_id=pid_r, actor_id="reviewer1", actor_role="cms_reviewer")


def test_10_public_delivery_of_non_clean_or_admin_only_media_denied() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    admin_only = cms.upload_and_scan_media(
        filename="internal.png",
        declared_mime="image/png",
        payload=PNG_BYTES,
        alt_text_en="Internal",
        visibility="ADMIN_ONLY",
        actor_id="author1",
        actor_role="cms_author",
    )
    with pytest.raises(CmsError, match="not publicly available"):
        cms.get_public_media_dto(admin_only["id"])

    cms_q = CmsService()
    with pytest.raises(CmsError):
        cms_q.upload_and_scan_media(
            filename="q.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="Q",
            actor_id="author1",
            actor_role="cms_author",
        )
    q_id = next(iter(cms_q.media))
    with pytest.raises(CmsError, match="not publicly available"):
        cms_q.get_public_media_dto(q_id)


def test_11_mime_validation_and_svg_prohibition_intact() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    with pytest.raises(CmsError, match="SVG"):
        cms.upload_and_scan_media(
            filename="xss.svg",
            declared_mime="image/svg+xml",
            payload=b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
            alt_text_en="SVG",
            actor_id="author1",
            actor_role="cms_author",
        )
    with pytest.raises(CmsError, match="magic bytes"):
        cms.upload_and_scan_media(
            filename="fake.png",
            declared_mime="image/png",
            payload=b"not-a-png-file",
            alt_text_en="Fake",
            actor_id="author1",
            actor_role="cms_author",
        )


def test_12_media_deletion_quarantines_and_blocks_delivery_and_publish() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    media = cms.upload_and_scan_media(
        filename="del.png",
        declared_mime="image/png",
        payload=PNG_BYTES,
        alt_text_en="Delete test",
        actor_id="author1",
        actor_role="cms_author",
    )
    deleted = cms.quarantine_or_delete_media(
        asset_id=media["id"], actor_id="editor1", actor_role="cms_editor"
    )
    assert deleted["is_deleted"] is True
    assert deleted["scan_status"] == "QUARANTINED"
    assert deleted["cdn_url"] is None
    with pytest.raises(CmsError, match="not publicly available"):
        cms.get_public_media_dto(media["id"])
    pid = _create_and_submit_page(cms, media["id"], "deleted-media-page")
    with pytest.raises(CmsError, match="not CLEAN"):
        cms.approve_page(page_id=pid, actor_id="reviewer1", actor_role="cms_reviewer")
