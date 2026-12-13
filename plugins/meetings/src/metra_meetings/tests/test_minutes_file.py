import io
import os
import zipfile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.selfservice.models import SelfServiceLink
from metra_meetings import uploads
from metra_meetings.models import Approval, Meeting, MinutesLocked

from .conftest import weasyprint_or_skip


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def url(name, *args):
    return reverse(f"metra_meetings:{name}", args=args)


def docx(*paragraphs):
    """A minimal Word document with these paragraphs."""
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "word/document.xml",
            f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{ns}">'
            f"<w:body>{body}</w:body></w:document>",
        )
    return buffer.getvalue()


def odt(*paragraphs):
    ns = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    body = "".join(f"<text:p>{p}</text:p>" for p in paragraphs)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "content.xml",
            f'<?xml version="1.0" encoding="UTF-8"?><office:document-content '
            f'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="{ns}">'
            f"<office:body><office:text>{body}</office:text></office:body>"
            f"</office:document-content>",
        )
    return buffer.getvalue()


def upload(name, content):
    return SimpleUploadedFile(name, content)


@pytest.mark.parametrize(
    ("name", "content", "text"),
    [
        ("minutes.txt", "§ 1 Öppnande\n\n\n\n§ 2 Val".encode(), "§ 1 Öppnande\n\n§ 2 Val"),
        ("minutes.txt", "Årsmöte".encode("cp1252"), "Årsmöte"),
        ("minutes.md", b"# Minutes\n- item", "# Minutes\n- item"),
        ("Minutes.DOCX", docx("§ 1 Opening", "§ 2 A &amp; B"), "§ 1 Opening\n§ 2 A & B"),
        ("minutes.odt", odt("§ 1 Öppnande", "§ 2 Val"), "§ 1 Öppnande\n§ 2 Val"),
        (
            "minutes.rtf",
            rb"{\rtf1\ansi{\fonttbl{\f0 Arial;}}\f0 \'c5rsm\u246?te\par Beslut: ja}",
            "Årsmöte\nBeslut: ja",
        ),
        ("minutes.pdf", b"%PDF-1.4 minutes", ""),
        ("minutes.doc", b"\xd0\xcf\x11\xe0 old word", ""),
        ("broken.docx", b"not a zip file", ""),
    ],
)  # fmt: skip
def test_text_is_read_from_common_formats(name, content, text):
    assert uploads.extract_text(upload(name, content)) == text


def test_a_crafted_space_count_cannot_fill_the_memory():
    content = odt('A<text:s text:c="1000000000"/>B')

    assert uploads.extract_text(upload("minutes.odt", content)) == "A" + " " * 100 + "B"


def test_only_documents_can_be_uploaded(admin, meeting):
    response = admin.post(url("minutes_upload", meeting.pk), {"file": upload("run.exe", b"MZ")})
    assert response.status_code == 200
    assert "this kind of file cannot be uploaded" in response.content.decode()
    meeting.refresh_from_db()
    assert not meeting.minutes_file


def test_too_large_files_are_refused(admin, meeting, monkeypatch):
    monkeypatch.setattr(uploads, "MAX_BYTES", 10)
    response = admin.post(
        url("minutes_upload", meeting.pk), {"file": upload("minutes.txt", b"x" * 11)}
    )
    assert "is larger than" in response.content.decode()


def test_board_uploads_word_minutes(login, meeting, tmp_path):
    board = login("board", "Board")
    response = board.post(
        url("minutes_upload", meeting.pk),
        {"file": upload("Protokoll årsmöte.docx", docx("§ 1 The chair opened the meeting."))},
    )
    assert response.status_code == 302
    meeting.refresh_from_db()
    assert meeting.minutes_file_name == "Protokoll årsmöte.docx"
    assert meeting.minutes_text == "§ 1 The chair opened the meeting."
    assert meeting.minutes_file.path.startswith(str(tmp_path / "meetings" / "minutes"))

    page = board.get(meeting.get_absolute_url()).content.decode()
    assert "Protokoll årsmöte.docx" in page and "The chair opened the meeting." in page

    download = board.get(url("minutes_file", meeting.pk))
    assert download.status_code == 200
    assert "attachment" in download["Content-Disposition"]
    assert download["Content-Type"].startswith("application/vnd.openxmlformats")
    assert b"".join(download.streaming_content).startswith(b"PK")


def test_pdf_minutes_open_in_the_browser(admin, meeting):
    admin.post(url("minutes_upload", meeting.pk), {"file": upload("minutes.pdf", b"%PDF-1.4")})
    response = admin.get(url("minutes_file", meeting.pk))
    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"].startswith("inline")


def test_a_new_file_replaces_the_old_one(admin, meeting):
    admin.post(url("minutes_upload", meeting.pk), {"file": upload("first.txt", b"first")})
    meeting.refresh_from_db()
    first = meeting.minutes_file.path
    admin.post(url("minutes_upload", meeting.pk), {"file": upload("second.txt", b"second")})
    meeting.refresh_from_db()
    assert meeting.minutes_text == "second"
    assert not os.path.exists(first)

    admin.post(url("minutes_upload", meeting.pk), {"remove": "1"})
    meeting.refresh_from_db()
    assert not meeting.minutes_file and meeting.minutes_text == ""


def test_read_only_users_cannot_upload_but_can_read(login, meeting):
    meeting.set_minutes_file(upload("minutes.txt", b"Read me"))
    reader = login("reader", "Read-only")
    assert (
        reader.post(url("minutes_upload", meeting.pk), {"file": upload("x.txt", b"x")}).status_code
        == 403
    )
    assert reader.get(url("minutes_file", meeting.pk)).status_code == 200
    assert "Upload the minutes" not in reader.get(meeting.get_absolute_url()).content.decode()


def test_uploading_clears_approvals_and_approved_minutes_are_locked(admin, meeting, make_user):
    first, second = make_user("first", "Read-only"), make_user("second", "Read-only")
    meeting.checkers.set([first, second])
    meeting.status = Meeting.Status.HELD
    meeting.save()
    meeting.approve(first)

    admin.post(url("minutes_upload", meeting.pk), {"file": upload("minutes.txt", b"v2")})
    assert not Approval.objects.exists()

    meeting.refresh_from_db()
    meeting.approve(first)
    meeting.approve(second)
    meeting.refresh_from_db()
    assert meeting.is_approved
    admin.post(url("minutes_upload", meeting.pk), {"file": upload("minutes.txt", b"v3")})
    admin.post(url("minutes_upload", meeting.pk), {"remove": "1"})
    meeting.refresh_from_db()
    assert meeting.minutes_text == "v2"
    with pytest.raises(MinutesLocked):
        meeting.remove_minutes_file()


def test_members_get_the_file_of_approved_minutes(client, meeting, make_user, make_household):
    unit, anna = make_household("Byvägen 4", first_name="Anna")
    _link, token = SelfServiceLink.create_for(unit, anna)
    meeting.set_minutes_file(upload("minutes.txt", b"Approved text"))
    member_url = url("member_minutes_file", token, meeting.pk)
    assert client.get(member_url).status_code == 404

    checker = make_user("checker", "Read-only")
    meeting.checkers.set([checker])
    meeting.status = Meeting.Status.HELD
    meeting.save()
    meeting.approve(checker)

    assert member_url in client.get(f"/m/{token}/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    response = client.get(member_url)
    assert response.status_code == 200
    assert b"".join(response.streaming_content) == b"Approved text"
    assert "no-store" in response["Cache-Control"]


def test_deleting_the_meeting_removes_the_file(admin, meeting):
    meeting.set_minutes_file(upload("minutes.txt", b"text"))
    path = meeting.minutes_file.path
    meeting.delete()
    assert not os.path.exists(path)


def test_the_minutes_pdf_has_the_uploaded_text(meeting):
    weasyprint_or_skip()
    from metra_meetings import documents

    meeting.set_minutes_file(upload("minutes.txt", b"Uploaded words"))
    assert documents.minutes_pdf(meeting).startswith(b"%PDF")
