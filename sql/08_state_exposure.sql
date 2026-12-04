-- 08 State-level exposure and delinquency (latest snapshot)
SELECT
    b.state,
    COUNT(DISTINCT s.loan_id)                            AS accounts,
    ROUND(SUM(s.principal_outstanding), 2)               AS exposure,
    ROUND(SUM(CASE WHEN s.dpd >= 30 THEN s.principal_outstanding ELSE 0 END)
          / SUM(s.principal_outstanding), 4)             AS par30,
    ROUND(SUM(CASE WHEN s.dpd >= 90 THEN s.principal_outstanding ELSE 0 END)
          / SUM(s.principal_outstanding), 4)             AS par90
FROM monthly_snapshots s
JOIN borrowers b ON s.borrower_id = b.borrower_id
WHERE s.snapshot_date = (SELECT MAX(snapshot_date) FROM monthly_snapshots)
GROUP BY b.state
ORDER BY exposure DESC;
