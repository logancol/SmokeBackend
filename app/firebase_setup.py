import firebase_admin
from firebase_admin import credentials, firestore, storage


_db = None
_bucket = None


def initialize_firebase(service_account_path: str, storage_bucket: str):
    """Initialize the Firebase Admin SDK with Firestore and Cloud Storage clients.

    Future consideration: add support for multiple storage buckets or
    environment-based configuration for staging vs production projects.
    """
    global _db, _bucket

    cred = credentials.Certificate(service_account_path)
    firebase_admin.initialize_app(cred, {"storageBucket": storage_bucket})

    _db = firestore.client()
    _bucket = storage.bucket()

    return _db, _bucket


def get_db():
    """Return the initialized Firestore client instance.

    Could be extended to return an async-compatible client wrapper
    when migrating away from the synchronous firebase-admin SDK.
    """
    return _db


def get_bucket():
    """Return the initialized Cloud Storage bucket instance.

    Future consideration: support per-project or per-tenant buckets
    for multi-tenancy isolation.
    """
    return _bucket