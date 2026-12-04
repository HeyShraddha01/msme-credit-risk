-- 02 DPD bucket distribution (latest snapshot)
SELECT
    dpd_bucket,
    COUNT(*)                          AS accounts,
    ROUND(SUM(principal_outstanding), 2) AS exposure
FROM monthly_snapshots
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM monthly_snapshots)
GROUP BY dpd_bucket
ORDER BY dpd_bucket;
