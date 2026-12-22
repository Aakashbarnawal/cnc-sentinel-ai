"""Database Connection and Session Management for MongoDB Atlas and PyMongo."""

import os
import logging
from typing import Generator, Optional, Any, Tuple, Dict
from dotenv import load_dotenv
import pymongo
from pymongo.errors import ConfigurationError, ConnectionFailure, ServerSelectionTimeoutError

logger = logging.getLogger(__name__)

# Load environment variables from .env if present
load_dotenv(override=True)


def get_mongo_uri() -> Optional[str]:
    """Retrieve MONGODB_URI from environment variables."""
    load_dotenv(override=True)
    return os.environ.get("MONGODB_URI")


def get_mongo_db_name() -> str:
    """Retrieve MONGODB_DATABASE from environment variables with fallback."""
    load_dotenv(override=True)
    return os.environ.get("MONGODB_DATABASE", "predictive_maintenance")


_mongo_client: Optional[Any] = None
_mongo_db: Optional[Any] = None


def is_production_mode() -> bool:
    """Return whether the application is running in a production environment."""
    app_env = os.environ.get("APP_ENV", os.environ.get("ENVIRONMENT", "")).strip().lower()
    return app_env in {"production", "prod"} or os.environ.get("RENDER", "").strip() == "true"


def is_test_mode() -> bool:
    """Return whether an isolated test runner explicitly requests test behavior."""
    app_env = os.environ.get("APP_ENV", os.environ.get("ENVIRONMENT", "")).strip().lower()
    if app_env in {"production", "prod"}:
        return False
    return app_env in {"test", "testing"} or bool(os.environ.get("PYTEST_CURRENT_TEST"))


def allow_mock_database() -> bool:
    """Allow an in-memory database only outside production and only when explicitly configured."""
    return (
        not is_production_mode()
        and os.environ.get("MONGODB_ALLOW_MOCK", "").strip().lower() in {"1", "true", "yes", "on"}
    )


def _validate_remote_mongo_uri(uri: str) -> None:
    """Validate URI syntax and reject local/loopback hosts in production."""
    if uri.startswith("mongodb+srv://"):
        scheme = "mongodb+srv"
    elif uri.startswith("mongodb://"):
        scheme = "mongodb"
    else:
        raise RuntimeError("Invalid MONGODB_URI: expected mongodb:// or mongodb+srv://.")

    if is_production_mode():
        authority = uri.split("://", 1)[1].split("/", 1)[0]
        authority = authority.rsplit("@", 1)[-1]
        local_hosts = {"localhost", "127.0.0.1", "::1"}
        hosts = []
        for host_port in authority.split(","):
            host = host_port.strip().split(":", 1)[0].strip("[]")
            hosts.append(host.lower())
        if any(host in local_hosts for host in hosts):
            raise RuntimeError("Production MONGODB_URI must point to a remote MongoDB server.")


def get_mongo_client(uri: Optional[str] = None, timeout_ms: int = 5000) -> Any:
    """Retrieve or initialize a real PyMongo client, with mock support only in explicit test mode.
    
    Args:
        uri: Optional MongoDB connection string.
        timeout_ms: Server selection timeout in milliseconds.
    """
    global _mongo_client
    if uri is not None:
        target_uri = uri.strip()
    elif is_test_mode():
        target_uri = ""
    else:
        target_uri = (get_mongo_uri() or "").strip()

    if not target_uri:
        if is_test_mode():
            try:
                import mongomock
            except ImportError as exc:
                raise RuntimeError("Test mode requires mongomock or an explicit database override.") from exc
            _mongo_client = mongomock.MongoClient()
            return _mongo_client
        if allow_mock_database():
            try:
                import mongomock
            except ImportError as exc:
                raise RuntimeError("MONGODB_ALLOW_MOCK is enabled but mongomock is unavailable.") from exc
            _mongo_client = mongomock.MongoClient()
            return _mongo_client
        if is_production_mode():
            raise RuntimeError("Production startup requires MONGODB_URI.")
        raise RuntimeError("MONGODB_URI is required outside explicit test or mock mode.")

    _validate_remote_mongo_uri(target_uri)

    client_kwargs: Dict[str, Any] = {"serverSelectionTimeoutMS": timeout_ms}
    try:
        import certifi
        client_kwargs["tlsCAFile"] = certifi.where()
    except ImportError:
        logger.warning("certifi is unavailable; MongoDB TLS verification will use the system CA store.")

    try:
        _mongo_client = pymongo.MongoClient(target_uri, **client_kwargs)
    except (ConfigurationError, ValueError) as exc:
        raise RuntimeError("Invalid MONGODB_URI: the URI is malformed.") from exc
    except Exception as exc:
        raise RuntimeError("Could not create the MongoDB PyMongo client.") from exc

    return _mongo_client



def get_mongo_db(db_name: Optional[str] = None) -> Any:
    """Retrieve PyMongo Database instance for MongoDB collections."""
    global _mongo_db
    target_db_name = db_name or get_mongo_db_name()
    client = get_mongo_client()
    _mongo_db = client[target_db_name]
    return _mongo_db


def test_mongo_connection() -> Tuple[bool, str]:
    """Test actual connectivity to MongoDB Atlas / Database cluster.
    
    Returns:
        Tuple of (is_connected: bool, message: str)
    """
    try:
        db = get_mongo_db()
        db.command("ping")
        return True, "Connected successfully to the configured MongoDB database."
    except (ConnectionFailure, ServerSelectionTimeoutError, RuntimeError) as exc:
        if isinstance(exc, RuntimeError):
            return False, str(exc)
        return False, "MongoDB connection failure: the configured server is unavailable."



def init_db(db_name: Optional[str] = None):
    """Initialize MongoDB collections and indexes idempotently."""
    db = get_mongo_db(db_name)

    # 1. Machines collection index
    db["machines"].create_index([("machine_id", pymongo.ASCENDING)], unique=True)

    # 2. Telemetry Readings collection index
    db["telemetry_readings"].create_index(
        [("machine_id", pymongo.ASCENDING), ("timestamp", pymongo.ASCENDING)],
        unique=True,
    )
    db["telemetry_readings"].create_index([("reading_id", pymongo.ASCENDING)], unique=True, sparse=True)

    # 3. Prediction Records collection index
    db["prediction_records"].create_index([("machine_id", pymongo.ASCENDING)])
    db["prediction_records"].create_index([("prediction_id", pymongo.ASCENDING)], unique=True, sparse=True)

    # 4. Maintenance Events collection index
    db["maintenance_events"].create_index([("machine_id", pymongo.ASCENDING)])
    db["maintenance_events"].create_index([("event_id", pymongo.ASCENDING)], unique=True, sparse=True)


def get_db() -> Generator[Any, None, None]:
    """FastAPI Dependency generator yielding MongoDB database instance."""
    db = get_mongo_db()
    yield db
