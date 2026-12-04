-- 05 B1 -> B2+ roll rate (account-count and exposure-weighted, monthly)
WITH next AS (
    SELECT loan_id, snapshot_date, dpd_bucket, principal_outstanding,
           LEAD(dpd_bucket) OVER (PARTITION BY loan_id ORDER BY snapshot_date) AS next_bucket
    FROM monthly_snapshots
)
SELECT
    snapshot_date,
    SUM(CASE WHEN dpd_bucket = 'B1' THEN 1 ELSE 0 END) AS b1_opening,
    SUM(CASE WHEN dpd_bucket = 'B1' AND next_bucket IN ('B2','B3','B4') THEN 1 ELSE 0 END) AS rolled_to_b2plus,
    ROUND(SUM(CASE WHEN dpd_bucket = 'B1' AND next_bucket IN ('B2','B3','B4') THEN 1 ELSE 0 END) * 1.0
          / NULLIF(SUM(CASE WHEN dpd_bucket = 'B1' THEN 1 ELSE 0 END), 0), 4) AS b1_roll_rate_accts,
    ROUND(SUM(CASE WHEN dpd_bucket = 'B1' AND next_bucket IN ('B2','B3','B4') THEN principal_outstanding ELSE 0 END)
          / NULLIF(SUM(CASE WHEN dpd_bucket = 'B1' THEN principal_outstanding ELSE 0 END), 0), 4) AS b1_roll_rate_exposure
FROM next
WHERE next_bucket IS NOT NULL
GROUP BY snapshot_date
ORDER BY snapshot_date;
