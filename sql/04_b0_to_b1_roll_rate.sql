-- 04 B0 -> B1+ roll rate (account-count, monthly)
WITH next AS (
    SELECT loan_id, snapshot_date, dpd_bucket,
           LEAD(dpd_bucket) OVER (PARTITION BY loan_id ORDER BY snapshot_date) AS next_bucket
    FROM monthly_snapshots
)
SELECT
    snapshot_date,
    SUM(CASE WHEN dpd_bucket = 'B0' THEN 1 ELSE 0 END) AS b0_opening,
    SUM(CASE WHEN dpd_bucket = 'B0' AND next_bucket <> 'B0' THEN 1 ELSE 0 END) AS rolled_to_b1plus,
    ROUND(SUM(CASE WHEN dpd_bucket = 'B0' AND next_bucket <> 'B0' THEN 1 ELSE 0 END) * 1.0
          / NULLIF(SUM(CASE WHEN dpd_bucket = 'B0' THEN 1 ELSE 0 END), 0), 4) AS b0_roll_rate
FROM next
WHERE next_bucket IS NOT NULL
GROUP BY snapshot_date
ORDER BY snapshot_date;
