-- 03 Monthly delinquency trends (exposure-weighted PAR)
SELECT
    snapshot_date,
    ROUND(SUM(CASE WHEN dpd >= 30 THEN principal_outstanding ELSE 0 END)
          / SUM(principal_outstanding), 4) AS par30,
    ROUND(SUM(CASE WHEN dpd >= 60 THEN principal_outstanding ELSE 0 END)
          / SUM(principal_outstanding), 4) AS par60,
    ROUND(SUM(CASE WHEN dpd >= 90 THEN principal_outstanding ELSE 0 END)
          / SUM(principal_outstanding), 4) AS par90
FROM monthly_snapshots
GROUP BY snapshot_date
ORDER BY snapshot_date;
