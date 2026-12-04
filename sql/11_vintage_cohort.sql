-- 11 Vintage & cohort analysis
-- Disbursement-month cohort vs snapshot month, exposure-weighted PAR30.
SELECT
    substr(l.disbursement_date, 1, 7)        AS vintage_month,
    s.snapshot_date,
    COUNT(*)                                  AS accounts,
    ROUND(SUM(CASE WHEN s.dpd >= 30 THEN s.principal_outstanding ELSE 0 END)
          / NULLIF(SUM(s.principal_outstanding), 0), 4) AS par30
FROM monthly_snapshots s
JOIN loans l ON s.loan_id = l.loan_id
GROUP BY vintage_month, s.snapshot_date
ORDER BY vintage_month, s.snapshot_date;
