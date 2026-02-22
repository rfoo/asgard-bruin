-- Uniqueness check sample
SELECT order_id, COUNT(*)
FROM mart.fct_orders
GROUP BY order_id
HAVING COUNT(*) > 1;
