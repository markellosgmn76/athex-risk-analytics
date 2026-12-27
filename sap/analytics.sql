-- Read-only SQL analytics for the reporting model; no risk re-aggregation.
-- Run in the research schema. Column aliases preserve Power BI semantics.

-- One record per run, confidence and model. Missing Monte Carlo backtesting stays NULL.
SELECT r."RunId", r."Confidence", r."Model", r."VaREUR", r."ESEUR",
       r."Exceptions", r."Forecasts",
       CASE WHEN r."Forecasts" > 0
            THEN CAST(r."Exceptions" AS DOUBLE) / r."Forecasts"
            ELSE NULL END AS "ExceptionRate",
       r."ChristoffersenCCP",
       CASE WHEN r."ChristoffersenCCP" IS NULL THEN NULL
            WHEN r."ChristoffersenCCP" < 0.05 THEN 'Reject at 5%'
            ELSE 'Not rejected at 5%' END AS "CCOutcome"
FROM "Risk" r
ORDER BY r."RunId", r."Confidence", r."Model";

-- Differences vs analytic normal model in the same run and confidence.
SELECT a."RunId", a."Confidence", a."Model",
       a."VaREUR" - b."VaREUR" AS "VaRDifferenceEUR",
       a."ESEUR" - b."ESEUR" AS "ESDifferenceEUR"
FROM "Risk" a
INNER JOIN "Risk" b ON a."RunId" = b."RunId"
                    AND a."Confidence" = b."Confidence"
                    AND b."Model" = 'Parametric normal';

-- Compare native and reference P&L without summing across alternative shocks.
SELECT "RunId", "Scenario", "PythonPnLEUR", "CppPnLEUR",
       "CppPnLEUR" - "PythonPnLEUR" AS "ParityDifferenceEUR"
FROM "Stress";

-- Check each allocation totals one.
SELECT "RunId", "Portfolio", SUM("Weight") AS "TotalWeight"
FROM "Weight" GROUP BY "RunId", "Portfolio";

-- Metadata-quality summary; provider rows are NOT clean return rows.
SELECT "RunId", COUNT(*) AS "CandidateInstruments",
       SUM(CASE WHEN "Status" = 'schema_validated' THEN 1 ELSE 0 END) AS "SchemaValidated",
       SUM("InResearchPanel") AS "IncludedInResearch",
       SUM("ProviderRows") AS "ProviderRows", SUM("KnownClosureRows") AS "ClosureRows"
FROM "Coverage" GROUP BY "RunId";
