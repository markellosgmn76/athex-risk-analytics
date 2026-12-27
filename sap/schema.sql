-- SAP HANA column-store target. Run once in an EMPTY, authorized research schema.
-- No DROP, GRANT, external files, prod SAP data or client credentials.
-- Native HANA verification is pending; SQLite compatibility tests are not HANA execution.
CREATE COLUMN TABLE "Run" (
    "RunId" NVARCHAR(16) NOT NULL PRIMARY KEY,
    "GeneratedAtUtc" NVARCHAR(50) NOT NULL,
    "Status" NVARCHAR(128) NOT NULL,
    "FirstReturnDate" DATE NOT NULL,
    "LastReturnDate" DATE NOT NULL,
    "CapitalEUR" DOUBLE NOT NULL,
    "WindowObservations" INTEGER NOT NULL,
    "TrainObservations" INTEGER NOT NULL,
    "TestObservations" INTEGER NOT NULL,
    "EligibleReturnRows" INTEGER NOT NULL,
    "ExcludedCandidatePairs" INTEGER NOT NULL,
    "LargeAssetMoves" INTEGER NOT NULL,
    "Equities" INTEGER NOT NULL,
    "NativeCpp" INTEGER NOT NULL,
    "NativeOcaml" INTEGER NOT NULL
);
CREATE COLUMN TABLE "Risk" (
    "RunId" NVARCHAR(16) NOT NULL,
    "Confidence" DECIMAL(5,4) NOT NULL,
    "Model" NVARCHAR(100) NOT NULL,
    "VaRRatio" DOUBLE NOT NULL,
    "ESRatio" DOUBLE NOT NULL,
    "VaREUR" DOUBLE NOT NULL,
    "ESEUR" DOUBLE NOT NULL,
    "Forecasts" INTEGER,
    "Exceptions" INTEGER,
    "ExpectedExceptions" DOUBLE,
    "KupiecP" DOUBLE,
    "ChristoffersenIndP" DOUBLE,
    "ChristoffersenCCP" DOUBLE,
    "GapAwareIndP" DOUBLE,
    "GapAwareOmittedTransitions" INTEGER,
    PRIMARY KEY ("RunId", "Confidence", "Model"),
    FOREIGN KEY ("RunId") REFERENCES "Run"("RunId")
);
CREATE COLUMN TABLE "Stress" (
    "RunId" NVARCHAR(16) NOT NULL,
    "Scenario" NVARCHAR(100) NOT NULL,
    "PythonPnLEUR" DOUBLE NOT NULL,
    "CppPnLEUR" DOUBLE,
    PRIMARY KEY ("RunId", "Scenario"),
    FOREIGN KEY ("RunId") REFERENCES "Run"("RunId")
);
CREATE COLUMN TABLE "Portfolio" (
    "RunId" NVARCHAR(16) NOT NULL,
    "Portfolio" NVARCHAR(50) NOT NULL,
    "AnnualizedArithmeticReturn" DOUBLE NOT NULL,
    "AnnualizedVolatility" DOUBLE NOT NULL,
    PRIMARY KEY ("RunId", "Portfolio"),
    FOREIGN KEY ("RunId") REFERENCES "Run"("RunId")
);
CREATE COLUMN TABLE "Weight" (
    "RunId" NVARCHAR(16) NOT NULL,
    "Portfolio" NVARCHAR(50) NOT NULL,
    "AssetId" NVARCHAR(100) NOT NULL,
    "Symbol" NVARCHAR(60) NOT NULL,
    "Weight" DOUBLE NOT NULL,
    PRIMARY KEY ("RunId", "Portfolio", "AssetId"),
    FOREIGN KEY ("RunId") REFERENCES "Run"("RunId")
);
CREATE COLUMN TABLE "Coverage" (
    "RunId" NVARCHAR(16) NOT NULL,
    "AssetId" NVARCHAR(100) NOT NULL,
    "Name" NVARCHAR(160) NOT NULL,
    "Symbol" NVARCHAR(60),
    "Status" NVARCHAR(100) NOT NULL,
    "FirstDate" DATE,
    "LastDate" DATE,
    "ProviderRows" INTEGER,
    "KnownClosureRows" INTEGER,
    "TenYearSpan" INTEGER,
    "InResearchPanel" INTEGER NOT NULL,
    "ModelReady" INTEGER NOT NULL,
    PRIMARY KEY ("RunId", "AssetId"),
    FOREIGN KEY ("RunId") REFERENCES "Run"("RunId")
);
