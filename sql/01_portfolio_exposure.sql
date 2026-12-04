-- 01 Portfolio exposure analysis
-- Gross outstanding and active accounts, monthly.
SELECT
    s.snapshot_date,
    COUNT(DISTINCT s.loan_id)                      AS active_accounts,
    ROUND(SUM(s.principal_outstanding), 2)         AS gross_principal_outstanding,
    ROUND(SUM(s.total_outstanding), 2)             AS gross_total_outstanding
FROM monthly_snapshots s
GROUP BY s.snapshot_date
ORDER BY s.snapshot_date;
