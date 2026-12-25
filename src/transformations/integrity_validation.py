from pyspark.sql import functions as F


def append_error(df, condition, reason):
    """Append a validation error without losing existing errors."""

    return df.withColumn(
        "dq_errors",
        F.concat_ws(
            " | ",
            F.when(
                F.length(F.col("dq_errors")) > 0,
                F.col("dq_errors"),
            ),
            F.when(condition, F.lit(reason)),
        ),
    )


def validate_primary_key(df, primary_key):
    """Flag every row sharing a duplicate primary key."""

    duplicates = (
        df.groupBy(primary_key)
        .count()
        .filter(F.col("count") > 1)
        .select(primary_key)
        .withColumn("_duplicate_key", F.lit(True))
    )

    checked = df.join(
        duplicates,
        on=primary_key,
        how="left",
    )

    checked = append_error(
        checked,
        F.col("_duplicate_key").isNotNull(),
        "duplicate_primary_key",
    )

    return checked.drop("_duplicate_key")


def validate_foreign_key(
    df,
    parent_df,
    foreign_key,
    parent_key,
    error_reason,
):
    """Flag references missing from accepted parent records."""

    valid_keys = (
        parent_df.select(
            F.col(parent_key).alias(foreign_key)
        )
        .distinct()
        .withColumn("_parent_exists", F.lit(True))
    )

    checked = df.join(
        valid_keys,
        on=foreign_key,
        how="left",
    )

    checked = append_error(
        checked,
        F.col("_parent_exists").isNull(),
        error_reason,
    )

    return checked.drop("_parent_exists")
