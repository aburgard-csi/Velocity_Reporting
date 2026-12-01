-- The FedFis institution profile of every ILS client, for slide "Financial institution profile" of the ILS
-- Program Analysis deck (the analysts' slide 28, "FI Demographic Information").
--
-- Run by a person with access to the analytics warehouse (Snowflake); Claude cannot reach it. Save the result
-- as CSV, with the header row, to
--     <RPE_DATA_ROOT>\Inputs\ILS FI Profile\fi_profile <YYYY-MM-DD>.csv
-- (the date the query was run). The newest file wins; older ones can stay. The deck reads only the row of the
-- client being built.
--
-- The SELECT is the analysts' own (FinancialInstitution._get_financial_institution_information in the analysis
-- folder's ILSAnalysisGenerator package) with the WHERE on one client taken off, and their two account counts
-- (_get_dda_count, _get_personal_open_active_dda_count) grouped by client. No credentials belong in this file.
--
-- Columns, in order:
--   client_id, client_name, hq_city, hq_state, total_assets (dollars), branches, primary_regulator, fed_district,
--   core_provider, core_product, institution_type, ils_go_live, contract_start, contract_end, ils_version,
--   active_dda_count, personal_open_active_dda_count
--
-- active_dda_count is the warehouse's count of accounts with ACCT_STATUS_CODE_ID > 2 that are not deleted. It is
-- NOT any count in the client's own extracts, so the deck labels it as the warehouse figure.

WITH dda AS (
    SELECT  CLIENT_ID,
            COUNT(DISTINCT ACCOUNT_ID) AS ACTIVE_DDA_COUNT,
            COUNT(DISTINCT CASE WHEN DEP_COUNT_365 > 1 AND IS_PERSONAL = 1 THEN ACCOUNT_ID END)
                                        AS PERSONAL_OPEN_ACTIVE_DDA_COUNT
    FROM    ASCENT_DEVELOP.ILS.ILS_ANALYSIS_ACCOUNT
    WHERE   ACCT_STATUS_CODE_ID > 2
      AND   DELETED IS NULL
    GROUP BY CLIENT_ID
)
SELECT  CS.Client_ID                    AS "client_id",
        CS.Client_Name                  AS "client_name",
        FF.HQ_City                      AS "hq_city",
        FF.HQ_State                     AS "hq_state",
        FF.Total_Assets * 1000          AS "total_assets",
        FF.Institution_Total_Offices    AS "branches",
        FF.Primary_Regulator            AS "primary_regulator",
        FF.FED_District                 AS "fed_district",
        CS.Core_Provider_Name           AS "core_provider",
        CS.Core_Product_Name            AS "core_product",
        CS.Institution_Type             AS "institution_type",
        D_GL.Date                       AS "ils_go_live",
        D_CS.Date                       AS "contract_start",
        D_CE.Date                       AS "contract_end",
        CASE WHEN CS.Version_Z_Acct >= CS.Version_Z_Trend THEN CS.Version_Z_Acct
             ELSE CS.Version_Z_Trend END AS "ils_version",
        dda.ACTIVE_DDA_COUNT            AS "active_dda_count",
        dda.PERSONAL_OPEN_ACTIVE_DDA_COUNT AS "personal_open_active_dda_count"
FROM    TRAILHEAD_PRODUCTION.CLIENTS.FED_FIS FF
JOIN    TRAILHEAD_PRODUCTION.CLIENTS.CLIENT_SETUP CS ON FF.Client_ID = CS.Client_ID
LEFT JOIN TRAILHEAD_PRODUCTION.DIM.DATE_DIMENSION D_GL ON CS.ILS_Go_Live_Date_ID   = D_GL.Date_ID
LEFT JOIN TRAILHEAD_PRODUCTION.DIM.DATE_DIMENSION D_CS ON CS.Contract_Start_Date_ID = D_CS.Date_ID
LEFT JOIN TRAILHEAD_PRODUCTION.DIM.DATE_DIMENSION D_CE ON CS.Contract_End_Date_ID   = D_CE.Date_ID
LEFT JOIN dda ON dda.CLIENT_ID = CS.Client_ID
ORDER BY CS.Client_ID;
