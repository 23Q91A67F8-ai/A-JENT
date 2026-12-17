"""Tests for optional infrastructure fallbacks and local vectorization."""
from a_jent import infrastructure


def test_optional_adapters_fall_back_without_provider_configuration(monkeypatch, tmp_path):
    for name in (
        "REDIS_URL", "S3_BUCKET", "S3_ENDPOINT_URL", "CHROMA_HOST",
        "CHROMA_PORT", "CHROMA_PERSIST_DIR", "CELERY_BROKER_URL",
        "CELERY_RESULT_BACKEND",
    ):
        monkeypatch.delenv(name, raising=False)

    assert infrastructure.cache_get("missing") is None
    assert infrastructure.cache_set("key", {"ok": True}) is False
    assert infrastructure.acquire_lock("lock", "token") is True
    assert infrastructure.lock_exists("lock") is False
    assert infrastructure.upload_object(str(tmp_path / "missing"), "key") is None
    assert infrastructure.index_user_documents("user-1", ["python"], ["resume:1"]) is False
    assert infrastructure.query_user_documents("user-1", "python") == []


def test_hashing_vectors_are_deterministic_and_normalized():
    vectors = infrastructure._vectorize(["python data engineering", "python data engineering"])
    assert len(vectors) == 2
    assert len(vectors[0]) == 384
    assert vectors[0] == vectors[1]
    assert abs(sum(value * value for value in vectors[0]) - 1.0) < 1e-6



def test_delete_object_rejects_bucket_mismatch_before_client_creation(monkeypatch):
    monkeypatch.setenv("S3_BUCKET", "owned-bucket")
    try:
        infrastructure.delete_object("s3://other-bucket/users/u/resumes/r/file.pdf")
    except ValueError as exc:
        assert str(exc) == "object_storage_bucket_mismatch"
    else:
        raise AssertionError("bucket mismatch must be rejected")


def test_delete_object_requires_configured_bucket(monkeypatch):
    monkeypatch.delenv("S3_BUCKET", raising=False)
    try:
        infrastructure.delete_object("s3://bucket/users/u/resumes/r/file.pdf")
    except RuntimeError as exc:
        assert str(exc) == "object_storage_not_configured"
    else:
        raise AssertionError("missing bucket configuration must be rejected")


def test_delete_user_documents_is_safe_when_chroma_is_disabled(monkeypatch):
    monkeypatch.delenv("CHROMA_HOST", raising=False)
    monkeypatch.delenv("CHROMA_PERSIST_DIR", raising=False)
    assert infrastructure.delete_user_documents("user-1", ["resume-skills:res-1"]) is True


def test_delete_object_uses_configured_bucket_and_exact_key(monkeypatch):
    from types import SimpleNamespace
    calls = []
    fake_client = SimpleNamespace(
        delete_object=lambda **kwargs: calls.append(kwargs)
    )
    monkeypatch.setenv("S3_BUCKET", "owned-bucket")
    monkeypatch.setitem(
        __import__("sys").modules,
        "boto3",
        SimpleNamespace(client=lambda *args, **kwargs: fake_client),
    )

    assert infrastructure.delete_object(
        "s3://owned-bucket/users/user-1/resumes/res-1/resume.pdf"
    ) is True
    assert calls == [{
        "Bucket": "owned-bucket",
        "Key": "users/user-1/resumes/res-1/resume.pdf",
    }]


def test_delete_user_documents_scopes_delete_by_user_and_ids(monkeypatch, tmp_path):
    from types import SimpleNamespace
    calls = []
    collection = SimpleNamespace(delete=lambda **kwargs: calls.append(kwargs))
    client = SimpleNamespace(get_or_create_collection=lambda **kwargs: collection)
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(tmp_path / "chroma"))
    monkeypatch.delenv("CHROMA_HOST", raising=False)
    monkeypatch.setattr(infrastructure, "_chroma_client", lambda: client)

    assert infrastructure.delete_user_documents(
        "user-1", ["resume-skills:res-1"]
    ) is True
    assert calls == [{
        "ids": ["resume-skills:res-1"],
        "where": {"user_id": "user-1"},
    }]
