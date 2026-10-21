import logging
from ..config import settings


def setup_observability():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    if settings.sentry_dsn:
        try:
            import sentry_sdk
            sentry_sdk.init(dsn=settings.sentry_dsn, environment=settings.app_env, traces_sample_rate=settings.sentry_traces_sample_rate, send_default_pii=False)
        except Exception:
            logging.getLogger(__name__).exception("Sentry initialization failed")
