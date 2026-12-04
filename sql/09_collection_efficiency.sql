-- 09 Collection efficiency
-- Cash collected (payment_date in month) vs contractual dues falling due
-- (due_date in month). Each instalment row is a single allocation so no
-- rupee is counted twice.
SELECT
    substr(payment_date, 1, 7)                      AS month,
    ROUND(SUM(amount_paid), 2)                      AS collected,
    ROUND(SUM(due_amount), 2)                       AS contractual_due,
    ROUND(SUM(amount_paid) / NULLIF(SUM(due_amount), 0), 4) AS collection_efficiency
FROM payment_history
WHERE payment_date IS NOT NULL
GROUP BY substr(payment_date, 1, 7)
ORDER BY month;
