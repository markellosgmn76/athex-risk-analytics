# Power Query (M) — import the reporting model

Power BI Desktop is required to validate these queries. The repository includes reproducible CSV output, not a prebuilt PBIX. Use **Transform data → New Source → Blank Query**, then Advanced Editor. Create each query separately with exactly the name shown. Disable load for `DataFolder` and `LoadCsv`.

### DataFolder

Set this text to the absolute folder containing the exported CSV files on your own computer.

```powerquery
"C:/YOUR_PATH/athex-risk-analytics/powerbi/data/"
```

### LoadCsv

```powerquery
(file as text, types as list) as table =>
let
    Raw = Csv.Document(File.Contents(DataFolder & file),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Nulls = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(Nulls, types, "en-US")
in
    Typed
```

### Run

```powerquery
LoadCsv("Run.csv", {
  {"RunId", type text}, {"GeneratedAtUtc", type text}, {"Status", type text},
  {"FirstReturnDate", type date}, {"LastReturnDate", type date},
  {"CapitalEUR", type number}, {"WindowObservations", Int64.Type},
  {"TrainObservations", Int64.Type}, {"TestObservations", Int64.Type},
  {"EligibleReturnRows", Int64.Type}, {"ExcludedCandidatePairs", Int64.Type},
  {"LargeAssetMoves", Int64.Type}, {"Equities", Int64.Type},
  {"NativeCpp", Int64.Type}, {"NativeOcaml", Int64.Type}
})
```

### Risk

```powerquery
LoadCsv("Risk.csv", {
  {"RunId", type text}, {"Confidence", type number}, {"Model", type text},
  {"VaRRatio", type number}, {"ESRatio", type number}, {"VaREUR", type number},
  {"ESEUR", type number}, {"Forecasts", Int64.Type}, {"Exceptions", Int64.Type},
  {"ExpectedExceptions", type number}, {"KupiecP", type number},
  {"ChristoffersenIndP", type number}, {"ChristoffersenCCP", type number},
  {"GapAwareIndP", type number}, {"GapAwareOmittedTransitions", Int64.Type}
})
```

### Stress

```powerquery
LoadCsv("Stress.csv", {
  {"RunId", type text}, {"Scenario", type text}, {"PythonPnLEUR", type number},
  {"CppPnLEUR", type number}
})
```

### Portfolio

```powerquery
LoadCsv("Portfolio.csv", {
  {"RunId", type text}, {"Portfolio", type text},
  {"AnnualizedArithmeticReturn", type number}, {"AnnualizedVolatility", type number}
})
```

### Weight

```powerquery
LoadCsv("Weight.csv", {
  {"RunId", type text}, {"Portfolio", type text}, {"AssetId", type text},
  {"Symbol", type text}, {"Weight", type number}
})
```

### Coverage

```powerquery
LoadCsv("Coverage.csv", {
  {"RunId", type text}, {"AssetId", type text}, {"Name", type text}, {"Symbol", type text},
  {"Status", type text}, {"FirstDate", type date}, {"LastDate", type date},
  {"ProviderRows", Int64.Type}, {"KnownClosureRows", Int64.Type},
  {"TenYearSpan", Int64.Type}, {"InResearchPanel", Int64.Type}, {"ModelReady", Int64.Type}
})
```

Missing data must remain null. In particular Monte Carlo's absent backtests, failed coverage counts and unavailable p-values are **not zero**. ISO timestamps stay text to preserve UTC; session-label dates are typed dates. Explicit locale avoids Greek decimal-comma misinterpretation.
