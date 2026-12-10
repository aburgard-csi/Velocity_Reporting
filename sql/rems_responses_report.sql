-- REMS Reg E responses: monthly reporting view.
--
-- One row per client per month: responses, opt-ins and opt-in rate.
--
-- Why two steps: MRDB is Oracle, and responsedate arrives as text, not a
-- DATE (ORA-30076 on EXTRACT). So the remote query returns only the
-- columns the counts need, with the test record removed, and the date is
-- converted here with CONVERT(date, ...), as the original query did.
-- No names or DOBs leave MRDB.
--
-- Test record excluded: John Smith, DOB 01/01/1990.
-- Null names are kept (the original NOT(...) predicate dropped them).
-- Name match is case-insensitive (Oracle string compare is case-sensitive).
--
-- To report on specific clients, add a corporation filter inside the
-- remote SELECT, e.g. WHERE CORPORATIONID IN (3375) (3375 = Client 1632).

WITH responses AS (
    SELECT
        r.CORPORATIONID,
        r.optinid,
        CONVERT(date, r.responsedate) AS response_date,
        r.optinstatus
    FROM OPENQUERY(MRDB, '
        SELECT
            CORPORATIONID,
            optinid,
            responsedate,
            optinstatus
        FROM MIGRATION.GETOPTIN3
        WHERE NOT (
            LOWER(TRIM(COALESCE(firstname, ''''))) = ''john''
            AND LOWER(TRIM(COALESCE(lastname, ''''))) = ''smith''
            AND COALESCE(DOB, '''') = ''01/01/1990''
        )
    ') AS r
)
SELECT
    c.client_id,
    c.name AS client_name,
    YEAR(x.response_date)  AS response_year,
    MONTH(x.response_date) AS response_month,
    COUNT(x.optinid)       AS num_responses,
    SUM(CAST(x.optinstatus AS float)) AS num_opt_in,
    SUM(CAST(x.optinstatus AS float)) / NULLIF(COUNT(x.optinid), 0) AS pct_opt_in
FROM responses AS x
JOIN srdb.dbo.clients AS c
    ON c.corp_id = x.CORPORATIONID
GROUP BY
    c.client_id,
    c.name,
    YEAR(x.response_date),
    MONTH(x.response_date)
ORDER BY
    c.client_id,
    response_year,
    response_month;
