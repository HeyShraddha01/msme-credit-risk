-- 10 Promise-to-pay performance
SELECT
    substr(interaction_date, 1, 7) AS month,
    COUNT(*)                        AS ptp_interactions,
    SUM(CASE WHEN contact_success = 1 THEN 1 ELSE 0 END)          AS contacts,
    SUM(CASE WHEN promise_fulfilled = 1 THEN 1 ELSE 0 END)         AS fulfilled,
    SUM(CASE WHEN promise_fulfilled = 0 THEN 1 ELSE 0 END)         AS broken,
    ROUND(SUM(CASE WHEN promise_fulfilled = 1 THEN 1 ELSE 0 END) * 1.0
          / NULLIF(COUNT(*), 0), 4) AS fulfilment_rate
FROM collections_log
WHERE interaction_outcome = 'Contacted - Promise to Pay'
GROUP BY substr(interaction_date, 1, 7)
ORDER BY month;
