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
