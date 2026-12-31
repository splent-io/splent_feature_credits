"""Alembic migration environment for splent_feature_credits."""

from splent_io.splent_feature_credits import models  # noqa
from splent_framework.migrations.feature_env import run_feature_migrations

FEATURE_NAME = "splent_feature_credits"
FEATURE_TABLES = {"credit", "credit_grant", "credit_grant_person", "credit_limit"}

run_feature_migrations(FEATURE_NAME, FEATURE_TABLES)
