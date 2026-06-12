# Architecting an Institutional Knowledge Base for the Bloomberg API and Query Language Ecosystem

The Bloomberg Terminal and its programmatic interfaces—specifically the Bloomberg Desktop API (BLPAPI) and the Bloomberg Query Language (BQL)—constitute the foundational infrastructure for institutional quantitative finance. For quantitative developers and financial data architects, constructing a robust, fault-tolerant knowledge base requires moving significantly beyond standard reference manuals. It demands an intricate understanding of undocumented service routing schemas, advanced cloud-compute query grammar, and the highly specialized instrument symbology required to traverse global asset classes. This comprehensive inventory provides an exhaustive, highly detailed catalog of publicly available knowledge sources, code repositories, and technical documentation required to architect, optimize, and maintain institutional-grade data retrieval pipelines. 





## 1. Bloomberg Query Language (BQL): Advanced Grammar and Cloud Compute Semantics

The introduction of the Bloomberg Query Language (BQL) represents a paradigm shift in financial data engineering. Historically, developers utilized services like `BDP` (Bloomberg Data Point) or `BDH` (Bloomberg Data History) to pull massive arrays of raw data onto local machines, relying on Python, R, or C++ to perform subsequent data normalization, alignment, and statistical transformations [cite: 1, 2]. BQL inverts this architecture by shifting the computational burden to Bloomberg's internal cloud infrastructure [cite: 3, 4]. By normalizing data and allowing vectorized operations natively within the query string, BQL drastically reduces data payloads and eliminates the need for extensive client-side post-processing. The documentation detailing advanced BQL grammar is often fragmented across community forums, blog posts, and specialized library guides. 

### 1.1 Structural Execution: The `let()` and `with()` Clauses

Advanced analytical queries in BQL require an understanding of its underlying clause structure, which divides execution into five potential stages: `let()`, `get()`, `for()`, `with()`, and `preferences()` [cite: 5]. While basic queries rely solely on `get()` (to define the target data fields) and `for()` (to define the universe of securities), institutional queries rely heavily on the programmatic capabilities of `let()` and `with()`.

The `let()` clause serves as the variable declaration and pre-computation engine within the query scope [cite: 5, 6]. It permits the predefinition of variables and complex intermediate calculations, substantially reducing redundancy and execution overhead [cite: 6]. For example, when analyzing corporate fundamentals, a developer can calculate a dynamic ratio between two disparate data items over a trailing multi-year period, assign this entire computational graph to a custom variable (e.g., `#ratio`), and subsequently call this variable within the main `get()` clause [cite: 6]. This enables the creation of custom mathematical fields without requiring local DataFrame manipulation [cite: 3].

The `with()` clause operates as a parameter injection mechanism, utilized to override default field behaviors globally across the query [cite: 5]. While parameters can be passed directly within the brackets of an individual field (for example, `PX_LAST(dates=range(-1w,0w))`), the `with()` clause allows these parameters to be scoped globally (e.g., `with(dates=range(-1w,0w))`) [cite: 4, 7]. This is critical for orchestrating complex queries where multiple fields must adhere to strict date constraints, currency conversions, or missing data fill methodologies, ensuring absolute consistency across the returned payload [cite: 4, 7].

### 1.2 Time-Series Normalization: `fill`, `dropna`, and `znav` Handling

Handling missing data, non-synchronous trading days, and market holidays is a pervasive challenge in quantitative modeling, particularly when analyzing cross-asset portfolios spanning global exchanges. BQL provides native handlers to address these anomalies at the source, before the payload ever reaches the client application.

The `fill` parameter is utilized extensively to manage missing observations. The parameter assignment `fill=prev` (or string-formatted as `fill='prev'`) instructs the BQL execution engine to forward-fill the most recent available valid value for a security on dates where it did not record a trade [cite: 5, 7]. This ensures that time-series arrays returned to the client maintain uniform lengths, which is a strict prerequisite for matrix operations in machine learning and portfolio optimization algorithms.

Conversely, there are scenarios where forward-filling introduces unacceptable staleness into a model. In these cases, the `dropna()` function is utilized to purge non-trading days or missing data entirely [cite: 4]. Wrapping a target field in this function—such as `get(dropna(PX_LAST(CURRENCY=USD,dates=range(-1w,0w))))`—ensures that holidays and weekends do not produce `NaN` (Not a Number) or `#N/A` vectors in the resulting payload [cite: 4]. In fund pricing and quantitative analytics, this mechanism acts as the primary handler for Zero Net Asset Value (`znav`) anomalies [cite: 4, 5]. By chaining `dropna` with conditional filtering logic (e.g., executing a `filter(px_last > 0)` command), the engine effectively strips out anomalous zero-value prints or missing NAV reports that would otherwise corrupt return calculations [cite: 4, 5].

### 1.3 Navigating High-Dimensionality: `axes()`, `segments()`, and `group()`

BQL distinguishes itself from legacy APIs by its ability to execute and return deeply nested, high-dimensional data structures. This is particularly evident in the analysis of corporate fundamentals and fixed-income liquidity.

Fundamental equity analysis frequently requires dismantling a consolidated corporate entity into its constituent business units to analyze revenue by geographic origin or product line. The `segments()` function operates natively within the `for()` universe clause to pivot a single corporate ticker into these sub-components. A standard query shape, such as `for(segments('IBM US Equity', type=REPORTED, hierarchy='product', level=all))`, resolves the parent ticker into an array of business segments, pulling independent metrics for each [cite: 5, 6, 8]. This eliminates the need for researchers to maintain manual mapping tables of corporate sub-entities.

In fixed-income markets, discovering executable liquidity relies on aggregated axe data. The BQL `axes()` function permits the programmatic querying of live dealer inventory, traditionally viewed only via manual `QMGR AXE` or `IMGR AXE` terminal screens [cite: 6, 9]. BQL allows portfolio managers to filter axe data by market side and sector, outputting arrays of dealers holding specific inventory [cite: 9]. Code examples demonstrating the extraction of AT1 and RT1 bond axes via Python Polars frameworks highlight how this functionality can be seamlessly integrated into automated trading algorithms [cite: 6, 8].

A highly documented constraint of the BQL cloud engine is the maximum series limit imposed on returned data arrays. Querying the constituents of a broad index, such as the Russell 2000, often triggers an exception stating `BQL ERROR: Error: Response for px_last is too large` [cite: 5]. The `group()` semantics act as the primary mitigation strategy for this constraint. Wrapping the target field in the `group()` function (e.g., `get(group(px_last))`) aggregates the response server-side, drastically compressing the series limit footprint of the query and successfully bypassing the error while still retrieving the necessary metrics [cite: 5].

### 1.4 Execution Optimizations: The `mode=cached` Preference

To optimize execution speed, particularly for highly complex queries or frequently polled programmatic dashboards, BQL supports the `mode=cached` preference [cite: 5]. Embedded within the `preferences()` clause or appended as a global flag, this instruction forces the Bloomberg cloud to serve the latest pre-calculated result from distributed memory rather than initiating a live, synchronized recalculation of the entire query tree [cite: 5]. This significantly reduces latency in systems where microsecond real-time accuracy is less critical than immediate payload delivery.

## 2. BLPAPI Service Topologies and Request Architecture

Interacting directly with the underlying C++ or Java BLPAPI requires a deep understanding of service-oriented architecture. Developers must open specific "Services," construct meticulously typed Request objects based on internal schemas, and asynchronously parse event loops to extract responses [cite: 1, 10, 11].

### 2.1 Real-Time Streaming Workflows: `//blp/mktdata`

The `//blp/mktdata` service serves as the exclusive conduit for real-time market data subscriptions, standing in contrast to the historical focus of other services [cite: 11, 12]. Applications establish an asynchronous connection and instantiate a `Subscription` object containing the target ticker identifiers and the required fields [cite: 11, 12]. 

The event loop distinguishes incoming data packets via the `eventType` property, categorizing updates into specific market actions such as `TRADE`, `BID`, `ASK`, `BEST_BID`, and `BEST_ASK` [cite: 2, 12]. To prevent application bottlenecks and memory overflows during high-velocity market regimes (such as macroeconomic data releases), the service supports conflated streaming [cite: 11, 13]. Conflation allows the client application to instruct the server to aggregate updates and transmit them at fixed intervals, rather than broadcasting every microsecond tick, thereby optimizing bandwidth and client-side processing load [cite: 11, 13].

### 2.2 Server-Side Technical Analysis: `//blp/tasvc`

The Technical Analysis service (`//blp/tasvc`) offers a unique computational advantage by computing technical indicators (such as moving averages, relative strength indices, and Bollinger Bands) entirely server-side [cite: 12, 14]. This offloads significant processing from the client and guarantees mathematical consistency with the charting tools available natively on the Bloomberg Terminal.

The service schema defines two primary request structures. The `Historical End of Day study request` facilitates the retrieval of indicators calculated on daily granular data [cite: 14]. Conversely, the `Intraday Bar-type study request` allows for minute and second-level granularity calculations [cite: 12]. Due to the computational intensity of intraday calculations, the API strictly constrains Intraday study requests to a single instrument per request, necessitating precise UTC start and end timestamp parameters to execute successfully [cite: 12].

### 2.3 The Undocumented Search Grid: `//blp/exrsvc` and BSRCH

One of the most powerful, yet formally undocumented, capabilities of the Bloomberg API is the ability to programmatically execute customized terminal searches. On the terminal, users utilize the `SRCH` function to build complex screening criteria; in Excel, this is natively handled via the `=BSRCH()` formula [cite: 15]. For Python, C++, and Java developers, interfacing with these saved searches requires tapping into the `//blp/exrsvc` service [cite: 15, 16].

Interacting with `//blp/exrsvc` requires the construction of an `ExcelGetGridRequest` object [cite: 15, 16]. The payload schema is highly specific, consisting primarily of a `Domain` string and an array of `Overrides` [cite: 15, 17]. The `Domain` specifies the saved search environment to execute. Examples discovered through community reverse-engineering include `COMDTY:NGFLOW` for natural gas commodity flows, `FI:SRCHEX.@COCO` for Fixed Income AT1/CoCo bonds, and `comdty:weather` for weather forecast models [cite: 15, 16, 18]. The `Overrides` parameter accepts an array of `SingleOverride` objects, allowing the developer to dynamically pass filter parameters (such as `location=KNYC` or `model=actuals`) into the query at runtime [cite: 15].

Parsing the `GridResponse` payload from `//blp/exrsvc` requires traversing a deeply nested schema. Extracting the underlying tabular data involves iterating through `DataRecords[]` arrays to locate `DataFields[]`, and finally casting the underlying `StringValue` into usable data types [cite: 16, 17]. Advanced open-source wrappers, such as the Python libraries `pdblp` and `xbbg`, have successfully implemented this complex traversal logic natively, bridging the gap between the undocumented C++ schema and clean, usable Pandas or Arrow DataFrames [cite: 16, 17].

## 3. Quota Management and Rate Limit Mitigation Strategies

Terminal-based APIs (commonly referred to as DAPI, or Desktop API) operate under strict, albeit largely opaque, data extraction limits. These quotas are fundamentally designed by Bloomberg to prevent the mass replication or bulk warehousing of their proprietary databases [cite: 11, 19]. Exceeding these limits carries severe consequences for institutional workflows.

When a terminal exceeds its data allotment, the API ceases to return valid data, instead populating spreadsheets and DataFrames with `#N/A Limit` error codes [cite: 19]. Furthermore, the terminal enforces a punitive lockout, disabling data export capabilities for all users on that specific terminal for the remainder of the calendar month [cite: 19]. 

Through extensive community documentation and university library guidelines, a heuristic limit has been established for historical bulk downloads. The prevailing rule of thumb dictates that individual queries should be architected to never exceed 5,000 rows and 40 columns of data per batch [cite: 19]. Because limits are aggregated on a per-terminal, per-month basis, quantitative systems must implement aggressive local caching architectures to survive in production environments [cite: 13, 19, 20]. Storing historical intraday bars or daily pricing data in local Parquet files minimizes redundant network calls to the API, drastically reducing quota consumption [cite: 13, 20]. Production-grade open-source libraries, such as `xbbg`, offer built-in Parquet caching layers specifically engineered to mitigate rate-limit exhaustion [cite: 20].

It is critical for systems architects to differentiate between the Desktop API and enterprise solutions. The standard Python, C++, and Java API libraries compiled for Linux and macOS ARM environments cannot authenticate using standard Terminal DAPI credentials [cite: 21]. High-throughput, limit-free streaming architectures require institutional procurement of enterprise B-PIPE or Server API (SAPI) licenses, which operate on entirely different entitlement schemas and physical connectivity lines [cite: 21].

## 4. Complex Instrument Symbology and Ticker Construction Paradigms

A quantitative knowledge base cannot function without a deterministic engine to map external identifiers (such as ISINs or SEDOLs) into Bloomberg's proprietary symbology. Bloomberg's ticker construction rules vary significantly and abruptly across different asset classes, requiring complex, class-specific string manipulation logic to accurately query data.

### 4.1 Commodity and Financial Futures: Generics and Roll Schedules

Futures contracts are inherently finite instruments. To build continuous, multi-year time-series for backtesting algorithms, developers rely on Bloomberg's active and generic ticker constructions, which string together successive contracts based on complex expiration algorithms. The foundation of this construction is the standardized mapping of calendar months to single-character codes.

**Table 1: Bloomberg Futures Expiration Month Codes** [cite: 22]

| Month | Code | Month | Code | Month | Code | Month | Code |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| January | F | April | J | July | N | October | V |
| February | G | May | K | August | Q | November | X |
| March | H | June | M | September | U | December | Z |

When constructing historical queries, developers must choose between Most-Active and Generic contract representations [cite: 11].
*   **Most-Active Tickers (e.g., CLA)**: Tickers that terminate in an `A` (such as `CLA COMB Comdty`) are dynamic aliases. They continually represent the single specific contract that is currently designated as the most active, a designation usually determined by the prevailing open interest [cite: 11, 22].
*   **Generic Roll Tickers (e.g., CL1)**: Tickers that terminate in an integer (such as `CL1 COMB Comdty`) represent a fixed position on the futures term structure (e.g., the 1st contract month). Upon the expiration of the current front-month contract, the generic ticker systematically rolls to the next expiration, seamlessly stringing historical data together for backtesting purposes [cite: 11].

When a generic contract rolls, the inevitable price difference between the expiring contract and the new contract creates an artificial price jump, severely distorting volatility algorithms and return calculations. Bloomberg provides custom ticker suffixes to programmatically execute roll-adjustments on historical prices [cite: 22, 23].
*   **Roll Types**: These dictate *when* the roll is recognized by the API. Valid characters include `A` (With active future), `B` (Bloomberg default), `D` (At first delivery), `F` (Fixed day of month), `N` (Relative to first notice), `O` (At option expiration), and `R` (Relative to expiration) [cite: 22, 23].
*   **Adjustment Methods**: These dictate *how* the historical prices are mathematically modified to smooth the transition. Modifiers include `D` (Difference, an additive shift), `N` (None), `R` (Ratio, a multiplicative scaling), and `W` (Average) [cite: 22, 23].
*   **Construction Syntax**: A bespoke term-structure ticker requires concatenating the base ticker, the term structure position, and the roll modifier string. An example of a fully constructed, roll-adjusted commodity ticker is `C 5 A:00_0_N Comdty` [cite: 23].

### 4.2 Foreign Exchange (FX): Spot, Forwards, and NDF Formatting

Foreign Exchange pricing within the Bloomberg ecosystem relies heavily on the `Curncy` yellow market key [cite: 24]. Extracting accurate pricing requires distinct syntax depending on the settlement dynamics of the instrument.

Spot pricing utilizes the standard base pair format (e.g., `EURUSD Curncy`) [cite: 24]. However, extracting outright forward rates and Non-Deliverable Forwards (NDFs) requires appending specific tenor codes to the base currency [cite: 24]. For example, querying the 3-month outright bid for the USD/KRW NDF requires the exact construction `KWN+3M BGN Curncy` [cite: 25]. 

For institutional portfolio valuation, raw spot rates are often too noisy due to intraday volatility. Consequently, quantitative platforms utilize the Bloomberg FX Fixings (BFIX), which provide benchmark spot, forward, and NDF rates algorithmically calculated and published every 30 minutes [cite: 26, 27]. 

For exchange-traded FX futures, such as those clearing on the CME, tickers utilize a combination of specific currency prefixes and the standard month/year codes discussed previously. For example, `ECA Curncy` represents the root for EUR/USD futures [cite: 28]. Constructing a ticker for a calendar spread requires concatenating both legs; for instance, the September 2024 versus December 2024 EUR/USD spread is queried as `ECU4ECZ4 Curncy` [cite: 28].

### 4.3 Macroeconomic Indicators (ECO) and Data Revisions

Macroeconomic data is centralized within the `ECO` function suite. Tickers are constructed using a standardized country prefix followed by a proprietary alphanumeric identifier [cite: 27, 29].

**Table 2: Standardized Macroeconomic Country Prefixes** [cite: 30, 31]

| Country/Region | Prefix | Country/Region | Prefix | Country/Region | Prefix |
| :--- | :--- | :--- | :--- | :--- | :--- |
| United States | US | China | CH | Japan | JP |
| Eurozone / Europe | EC / EU | United Kingdom | UK | Germany | GR |
| Canada | CN | Australia | AU | South Africa | SJ |
| Argentina | AR | Brazil | BZ | Mexico | MM |

A critical nuance of macroeconomic modeling is handling data revisions. A single economic event generates multiple distinct data points across time: the consensus estimate prior to release, the actual reported figure on the day of the release, and subsequent revisions made months later as government agencies compile more accurate data. To isolate these specific temporal states and avoid look-ahead bias in backtesting, strict suffixes must be appended to the base indicator mnemonic [cite: 32, 33].
*   `ACTUAL_RELEASE`: This suffix forces the API to return the finalized, currently reported print of the indicator (e.g., the final revised U.S. Initial Jobless Claims figure) [cite: 33].
*   `BN_SURVEY_MEDIAN`: This suffix queries the median consensus estimate compiled by Bloomberg from institutional economists prior to the actual data release, allowing models to measure the market "surprise" factor [cite: 33].

### 4.4 Credit Derivatives: CDS, CDX, and iTraxx Structures

Credit Default Swaps (CDS) and index tranches are complex, inherently over-the-counter instruments. The symbology mandated by Bloomberg to access credit pricing requires highly specific string concatenations [cite: 11].

For single-name CDS contracts, the mandatory ticker format is `Issuer x CDS x Currency x Debt Type x Tenor x Pricing Source x Yellow Key`. A complete example is `MS CDS USD SR 5Y CBVAL Corp`, which queries the Morgan Stanley USD-denominated Senior Debt 5-Year CDS utilizing the CBVAL pricing source [cite: 11].

CDX and iTraxx indices serve as the benchmark tradable indices for North American and European corporate credit, respectively. Administered by IHS Markit, these indices require their own specific ticker format: `Type x (Currency or Grade) x CDSI x Series x Tenor x Pricing Source x Yellow Key` [cite: 34]. 
*   **iTraxx Construction**: `ITRX EUR CDSI GEN 5Y Corp` (iTraxx Europe Generic 5-year CDS Index) [cite: 11].
*   **CDX Construction**: `CDX IG CDSI S12 5Y Corp` (North American Investment Grade, Series 12, 5-Year) [cite: 11].

It is a notable quirk of the Bloomberg system that both the `Corp` and `Curncy` yellow keys are occasionally interchangeable for credit indices, depending entirely on the specific pricing source invoked by the user (for example, `ITRXEBE Curncy` serves as a functional alias for specific iTraxx queries) [cite: 11].

## 5. Exhaustive Inventory of Machine-Readable Datasets and Open-Source Repositories

Building an internal quantitative platform from scratch is inefficient. The quantitative development community maintains several highly active open-source repositories that provide meticulously curated, machine-readable datasets (CSV, JSON, Parquet) and sophisticated wrappers for the BLPAPI.

**Table 3: Master Inventory of Datasets and Code Repositories**

| Source / Repository | Primary Focus | Formats | License / Access | Citations |
| :--- | :--- | :--- | :--- | :--- |
| `bautheac/BBGsymbols` | Exhaustive symbology dictionaries (fields, futures, rolls). | R Datasets, CSV | Open Source (GitHub) | [cite: 22] |
| `alpha-xone/xbbg` | Advanced Python BLPAPI wrapper with Rust engine. | Python, PyArrow | Open Source (GitHub) | [cite: 13, 17, 20] |
| `ArturSepp/BloombergFetch` | Production-ready Python wrapper for BDP/BDH/BDS workflows. | Python, Dicts | MIT / PyPI | [cite: 1] |
| `matthewgilbert/pdblp` | Python integration for Pandas and undocumented BSRCH execution. | Python | Open Source (GitHub) | [cite: 15, 16] |
| `MarekOzana/polars-bloomberg` | High-performance data extraction directly to Polars DataFrames. | Python, Polars | Open Source (GitHub) | [cite: 6, 8, 18, 35] |
| `kieranjwood/deepm` | Macro-economic ticker maps and transaction cost matrices. | Parquet, CSV | Open Source (GitHub) | [cite: 36] |
| `RealCharlie` Global Tickers | Comprehensive lists of global stock tickers across major exchanges. | JSON, Excel, CSV | Open Source (GitHub) | [cite: 37] |
| `KoNananachan/Neuberg` | Web-based terminal with 500+ pre-mapped market data panels. | TypeScript | Custom (Non-Commercial) | [cite: 38] |
| `bloomberg-terminal-free` | Alternative CLI terminal demonstrating syntax parsing logic. | Python | Apache-2.0 | [cite: 39] |

### 5.1 Python Execution Frameworks

**`alpha-xone/xbbg`**: Widely considered the most complete, production-grade API wrapper available [cite: 13, 20]. It features a highly performant Rust-powered execution engine operating underneath the Python surface, providing support for PyArrow, Polars, and Pandas backends [cite: 13, 20]. Crucially, it fully supports complex asynchronous data streaming and advanced services including BQL, BEQS, and BSRCH [cite: 13, 17, 20]. The repository actively maintains native handlers for `ExcelGetGridRequest` overrides and provides robust, typed error handling for `securityError` responses, making it indispensable for enterprise integrations [cite: 17].

**`ArturSepp/BloombergFetch`**: This repository focuses on condensing direct BLPAPI logic into a highly readable, 400-line shim [cite: 1]. It exposes high-level functions specifically tailored for immediate quantitative workflows, such as extracting dividend histories, mapping implied volatility surfaces, and constructing active futures curves [cite: 1]. The library is unique in its provision of predefined, dictionary-based ticker renaming matrices and its automatic handling of corporate action adjustments (`CshAdjNormal`, `CapChg`) [cite: 1].

**`matthewgilbert/pdblp`**: Although older, this library remains highly stable and integrates tightly with Pandas. It is historically notable for its pioneering implementation of the undocumented `//blp/exrsvc` service, and its source code provides the definitive architectural blueprint for executing complex BSRCH grid queries in Python [cite: 15, 16].

**`MarekOzana/polars-bloomberg`**: Designed to circumvent the performance limitations of Pandas entirely, this modern library extracts data directly into lightning-fast Polars DataFrames [cite: 18, 35]. The repository serves as an exceptional knowledge base for BQL syntax, providing extensive, documented examples for multi-item BQL aggregation, Segments, and Axes queries [cite: 8, 18, 35].

### 5.2 Datasets and System Architectures

**`bautheac/BBGsymbols`**: An extremely robust R package that serves as a master dictionary for Bloomberg symbology [cite: 22]. It contains exhaustive, machine-readable lists of Bloomberg query fields (`fields`), calendar month symbols (`months`), roll adjustments (`rolls`), CFTC positioning tickers (`tickers_cftc`), and active futures contract tickers (`tickers_futures`) [cite: 22]. The data can easily be extracted to CSV for use in non-R pipelines.

**`kieranjwood/deepm`**: While primarily a deep learning repository for macro-economic forecasting, `deepm` contains exceptional, battle-tested documentation on mapping internal system asset codes to precise Bloomberg macro tickers [cite: 36]. It includes a validated 50-asset mapping matrix connecting short codes (e.g., `FB`) to macro tickers (e.g., `FB1 Comdty` for the US 5Y Note) across equities, rates, and commodities [cite: 36]. It also provides transaction cost matrices in CSV format, an essential component of backtesting infrastructure [cite: 36].

**`bloomberg-terminal-free` and `KoNananachan/Neuberg`**: These repositories attempt to recreate terminal functionality utilizing alternative, free data sources. However, their immense value to quantitative developers lies in their architectural mapping [cite: 38, 39]. `bloomberg-terminal-free` offers a masterclass in building parsers that translate institutional Bloomberg syntax (e.g., `AAPL US <EQUITY> DES`) into functional data models [cite: 39]. `Neuberg` contains over 500 pre-configured market data panels covering Equities, Fixed Income, FX, and Credit, serving as a comprehensive reference guide for structuring data visualization layers and harmonizing varied asset classes into a cohesive user interface [cite: 38].

**Sources:**
1. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFYRMDhVw2Y3n4gmGuXASgdrNHT8Q3dFhXIjc6flpsSA3PnYxgt3OEoFnzIAf5ebihWnkJSqgqYi0ZXtbz4XfluQsSYZT-oO6nVJGHMY8NMgv6SLMysWXrzoe6BVQ35_jc=)
2. [yiyangclarkzhang0201.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEYMatiL1rQcX6TBEC3-tHgLSy8fVLOavcbOM2paUa1S07oBfhM6uj-WdclP4qb3IpefZBowGHx8KNzxBjDrnyyTZGZueQwTMOOpGRw2TZEi-dwJujn1Ae9LLX3L4WZTnOG2ipLZ7t0kQrjSDok9A==)
3. [gitbook.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHJiGNI1fC4seCnYmMT8kXvQpzHAj53Z5vB96W3EZ4XMJZDhlSVCpwmrROZa51u9HRV_MXrAlWNK0JF8_MludBM2-Vm_LLN-YzL-_-wCLpAs5WyH31KMStCCnxHX8nPNtn5TpmNp3i5-Kx4BZKbbrgiwhcTcH9-COPVovFu-f0=)
4. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEPCVhbaMcoFAVHqa6RR-D8wZ-nNKhVv3dxctFBMZ65DpSjoArQUMw7i_JsfzAZUeDKbp3b3uGaqMkxZs0-1e2GY6tClbwsd2aDW6j1nToM0CIGp0Lt4hTkdAI5O8Gv0xSIy0FQa4y_D9SVRqXZ)
5. [iqmo.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGg_DnUovI2AsMQepJsiAKY65w8FEmAzq3bypVnAmtPoUhfdNblRkJxW8BxITtespzp7iIRRlnGx46mLlnKyddY_EizYLqmyi8j3zt8lfm9Lx_cvCYEw6TpLt0vJn2eFB0Z)
6. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE___fYIBVWmbTvmYPBXuLu_of8zoiCiOLXIPPDYY2Ve1uhde06N-XuzDze1Q6XmvB5RXkSv97w6vxiK38CO2CT7Iw4bBbgGu6tXmBoEJu1wBWxUxXy-MPJ0vLMGtKPKJs_L0A-Z9-C3c5p4jV9gLjH-pwj4MfQFflUGNv8rKa67Rtslomrcy5ytg==)
7. [teamdynamix.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGlvNHEN01LvaXJYusupeKUIuy_WrcFJjLHzrFWxZ0jdmyRoFAxQe7FmJxOosVbRfv_6XynReLNroM_GGAbqF9_uNMOLn8M-BMEoZq7jQTXp6oL0XKk_3a2RmmPiFt2K_UL137n_XFHjY4njE41_-zSTFVEbjh4bcTXNa1x45YQ7-sDZHLrD1bZZmd7w9ZBK2aOsfXP)
8. [github.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH7hze32aqjypW9VHcUjWpjmVTMQie1WrWaFBEtisscWxtYERhlthPkQU6smEidwWrxCQjn9a0w2kFJbsmPSWPUfbuygiqDljhvV_9rN-aCGDPT1DjR8N0_KbYD5_aRNTTKLBGok3gPpuUJ8rKi)
9. [bloomberg.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHi9VGp1XYP0Q3xEUB-4ONTSlZt-io_Kj3f8AkYb31XSbZLrpWlrmgXbBB1k8HiZJz_a8FO8mDBb3AxBKA9rG9MpKVIyKIHTutFrsYqXIpQDJ9t_ZVwDuKYPZPOgeP_dVrQAg-IAkSeJpFpVTdMUtZv_v1uAoNe1i2VO2QYsrWRY3Aigxp5gZQo9uwNI_I5VD8VYjyGgs2FGn1Puf2otF0wOdtYVa5lTpsRzfUv37eYpA==)
10. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFIWizskG0EJofCUhnEApZex8Pc6iQVOqSXjDTGlPQmXGwWIi80B9kZWVZ0EZv8vZm1UTFeXucZBon2W1XD8q5uIUvxVm00z9ovRgSeqQJrbn7XNxSjpdWDGQlugHv5ZIsJD6q0Cdyc8vgC3sC_BWrU_6fsXhDpy85bKWMCcegIog5_Rw==)
11. [bloomberglp.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEXCQpIVxfVfbSg_wS-5j5JDbM-gvKl_TSg2UFH6zlEiY9KjusU_YmVQBRG6MrKgCSzNl8o4RF79WNSR6WP0KEDWGDvjKxpq1tMOFBr8pWNvxqaiPToMaxuIB-nHHO4rJnjbSyT5XH3K1nDqDrx7FfkJUpFPEl4hrTHRuKk68ZTeNtHSgoytunjYyg=)
12. [bloomberglp.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQETbkp13Fc8G4qCEfmsEaoERooPnhj7kGaeSOzATT0QPuGjkIECnsZAWoyUew9sgNeJgzAXLbIg7YQ3ZKbhfTUzoEHJM2IzN0Rh_ISHrkov5JT6GRvPS3ndkQOZoC0tF9_69Vg3sOgVGDFA1fdNqPurCbpBJ-HQtGGuB8xZgKB6CDON5PvCruv1aE2Cz1X8xg==)
13. [pypi.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEtJkAZVUIx60Kj1ozD6yzKy45palrRsubRoWlwmamlQePyvBaE-cPNgl4ln9XBLzuMSBJdWAdDcBFXfel3Az4zBTurE_O_FrtHveabFLHCRLjM2Q==)
14. [bloomberglp.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFFsjyZA4F0dOiP-ZG7hBcuV9Fol5QMYLNYLafQ_J2cvIJZ-jcm4olql6PS9umL9U4LW2nl1CR9zOj23BPWfi_t8eCH8c7zs05I8jotR8syiqVKM9ydS1yPERVE7sNLMHnH03gl8CVio2VMtn7ftZLCTVMwaLpLCYErnX1xMVbhO_Z3MVClU70=)
15. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH5zcrOSRP8b97KNKRUtgCzMaHIetVfRyIfkauBvKH7q9Q4QS1oj-_mUJUtWvidSLTivUZv5vr6lPkcvtHik088S4u_9t-7KEPlrMN4BN00R6mqA5ZrBxbVPBSHkK_VxMpbcYLPqP8=)
16. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEd05i6X48F2q996B3fG6T9_Gig_RmOFGj8TtpIfhKspPeDgeM3aN3wAztLcQDn5LN1lmDUuAcp4FOMvNHPV5wnLq-iGC2PB8Ytb3VYIHi2LV6YJ6ydXHF63mXldWklciOkd4BNabz6Bxz6cy_OWCU4CqWZhHRZkA==)
17. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGPqfZxMbevN8j_EOYg6575PqoI4NsVaps9FOUTSdijTlS6T5-sCjz75BkxPheKIK9i1uEzy042eElXUr6GQY5u1mhHYFrv-4pDZqLgtcOvwAoNqXBzkVuNPmXPeIRWhic=)
18. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF5WTDdPAY48ApRx_UbO16e5ICFhwFr2XkH4n8IR6Hq1aZq2E3ckttiLi_elRjAP1AKTKiLrYjCYfgO86Ru6Tskeepn5rmJYXiILXNYUxTClGGNSny6KscwYtSLR3YjqIrJWqA=)
19. [emich.edu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG6cK4WtDuhTrIIT6Tn_NFkr4wyQD1sD2cg3wQekB1G8eCNVpNHW3VbiWBpAUx8rMqAFpq7SCNidAsC7QK3eH5os2MhSs-clRmNmnsfIQQaFPQkMmZMc38tpsqXknzUSU6uNiRndof7fGKIpRQNB8h5A0TJ3jhOysS49Z_zJgnF1OQEOh5ujw==)
20. [libraries.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHETNIFHN2IEcdqIPKbSxoMETcampuOKQfjHKm64OOjPHXcIm5pe3Wi1Vj6SBEok8UYzoWiME_eXO37_sakpD2MIAl-kBtoEXgTMR9Me-7A0PXt-g==)
21. [bloomberg.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGdLtnq6-9Pw7p-tUySCqE6pyXLzm0iOS75g3Q53H7JEG2bqLZdDsGG3ThInQzrwInY9zHqXIy7mW1Efqw1vatoPNVJz4nsvMS3bHj2FHHkgwffrrG8pxCt1-qHbWQZvlXzaM-bjxLSQKHxwRRdUBBQ)
22. [Link](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEHElz0nRAN7HMzwukKRwWeFh0hwzV3wstr-tNooNa-aL1ZzynAaMLzsQoN_nMPbIhYjF0TLXW7hiqbZRSBxJPo2mfpQqhBBFw6NQldwv8Zwol7mrWvg9eQ6x7S)
23. [Link](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGy1yEzn3ietzJpRRXEGvtsuobUiHTBIuFiVhfOGpqoZ-UC0Hptbt90WhSvt7p3-tmpBTWvKtqiCIR93P6G-Wcoh_oQUqgc2vWawRAdaOjzoLX5MTVsU89NxfZO8qOS3_WTPjS08BbJUBEECEw35efYDIKmAA==)
24. [reddit.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEPYSn40cV-PCL-mEHYCG1RRNpDiu7D1h2v3sHHQy_ITNWt_m1fD4BrujspLa8OV67O68PmgMrN5-jRF_AjtOfJ_BQCWn_yvtrJncKt2Wb6JLtB1AS6-XZNaRNp384drPo0-Si89wQ5bfUfQv6-nabMMcr1JALLdQcJ0Pa0pmB6UtSpN4DQdb9AoCFASb6JqGbGJ23OqSvKWmgK)
25. [stackoverflow.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFLLz-uthqhHLeKgU_nX7k9JlNu-OHD_93WsO0QoA9miIFBRIqLsvXiLfTYZFeGJMTmjCvM25zMFacwKMzA1VHflia5oAEIP8XKmVmYc5uRLci4BNr7-3kVF23ZeVoFvYrxb8Axc9tvzAHZrznTnfdn4-FG9AWc94ImDVH2qb9mbh2hgHKB--XpACpBIcf55K-LGfEW-w==)
26. [bloomberg.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHrLMTKHXy6gM3OTAAlNTz7X4WdHaL-cz_u9DofU8o9HanFKsVnAfuEh70-CIrXyfuHyiKowTtMjpcWjc50NT9u5h8d2aopa9u4MGTbF4eKhobem5G-zfpXQiS6B48SuMt0qNYPjqt_POVhbJ2F_Ph1bgF-Ym4XdZOSWOCcBDJDBih3lUYHkQMj)
27. [umanitoba.ca](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEqTBx9eh3s279mbnchIOjSGlNSrtFVQg5dtODh2I8O2f9VFdKJYXJLM2GVxNtbZVggf5GlYcETj4VPNWaQMXCBFViwDQvckfImwyg2lznS1DTiDaa89_a7s853NFOVZm0RjBtTUj8anr1szWvXzqlUXu-c9l0r6CdWrNal6V1Ulg==)
28. [cmegroup.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHyMaYRS29NPOfZ1Uphw5ajta8_HKl1vnvkvUPMycBD1-xL_4lBNNd2Ai3XyuntOA5xfPljHucRmtOPdYQ-vGA8fO49fdX2N2IaFY6j5FDNaqFDqWg5C68gXgwT08U1bpALc8J9PhdyGu6_LOEi3wKJhojYn81N7Cg3Ex1EXdOgnxj207ey7KLAXstlZgTjpFOeOTQ=)
29. [spglobal.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHPH6_wKDgN1dm7x1MAYkzHLryfHZ_wpjWUaP5v11oKRONRu6mjCqtTvCE2VqS-LB_mNL0-me7kzQu7JFIv91bx05yX-OVpwe87rHINWET6zUKpUfjIQL3d-4YpyPEZqV434XtyAHbyUZmAytY_FTPaUj2jp4FADHZyyT38yiyfNxOxzW0fdaWxCIiTX4dL4wGYUx3WKborEPU=)
30. [scribd.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH39l1HpUugIAR92qXNCsng-FcCbWZvdBJFXBrW5ee3tNdvJKqo9SQE3iEfFH93mAP-PKz4zJamWDnUahVBRRn0YI_RBtE4DXTCiM8csKBFXih_DWefR1gNUbbrjBT8lvaKZR8zuu6J0Q==)
31. [masterdatareports.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEeSs-yKHdRCda7c9TNJArg7amQSb-vcdYo4brakrsEbafQp58HFqQcGtWkSq-iiC-7bbowD1uicdziCgWev4n8IsjNMRGnhUsLo8_ezHgOMkTqldqrm9aejNXWvk8qSxSglktKpE9DkYakowK4HTV7f3kzwYDENQ==)
32. [a2gov.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF7lMR_FMYEf7LaYtI89jQ5s11iHd-mqqeD8ByEJx9oU0R5f0gQGtfXXFfh1pZs8F5InOUPebXHmbvecN7Jp5GLr7jkhh42V0_zRlRVKuclCQPLcJR-O1iCMOyg4tlO_cgvbfObCbxyHJ57pFGwY3DC3bGZr9JWhoOV85kobhGmcZyYDdFGYUme-9KPF-5uRGWzGprYqQa-ENkX3Lup8vjfLuD8_g==)
33. [citriniresearch.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGWcRlkL7z4f2HpgCLuH71GRXN_54xBEVsd3-SfTfhO0TtE2Nl-lhO7YgSlrqLdz4iR4H3nb4lYHzZbKAxO-DAbqXPWPMst-J7cR6KjcoTiRlUyjHCmfm0hDRfKH7Pr)
34. [ihsmarkit.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEtAtlIuwJnL6vFHknwhGPX9glyjGiyzxvubAyJWVij9IahHr8KetYaQwCrgvj2FeTM5e1BhoNvr_YVBP65xb2F4b84QHO0TKq_WV_SxRDWMTBzhC_P3qmU-7cOKjCTa3rsPpg-tYtxeM2JWcuVdK5t161kBaMw1ZgL)
35. [pypi.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEn6tjesgawPNmpTj69CINop3dtSNPUzrrX5aEgQNN8K85vaONEm4NoWuodfy2Gbzeund0PK_sM8TvBjtoQEIzk1mCrpfxot7qDWhVNX8s6nuf8W04BZbiDqOjOReQgPg==)
36. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFSERUkpXUfnPXVTRz9sDtG0GPKZWhOQOhW1cLyBa8VjL4B4WA-XNFZkPtQn2u1jqBE_RqycDW5zAkbUI7zSWLamfpGPdgxzkBvpY7BunfcVXUc0EMt84puPw==)
37. [medium.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG3leLrvPgU8FLjWgUEdUsHmVRBbIBQteC5qNT026KkdyZzMkEFiX5QOJUA2GJZR7Jps3yfycZS9YZsTTAgAQKT0ZdT2RSdyra-lRUbE_Ok7GEk57G3JbFDHXXLkNMcqnR2G4xmNGl4XDzitdUnc6Ool7eZsV_fYcATIfuvXfJvj0PeXHu4plAbvB6AMvYe)
38. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEptJ6cJJdr_bzMB0BchW_SV570rn4lm57nGWuK6lXMWGYZ2EYaSusDwJb_zFi7G6ee_hJgkblM_lTxsQPsGY7SWEPyrbptV5X7wvqkGR-8cVVRWbjLsW2kNPsbwQ==)
39. [github.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGZ_9Kd3KPUdF9tSOEKyFcxTAle8kTAR7QVGOXbjUtzgggRx57u6lfMt-uq12VCJQI4qv9LZzJnBLYNJ0y6VpP1SIndaUypnbwtojlAlhXt0-iPlnY8PtrD8chs2uTy2ZUUsZ8JeWB0YLcAay64QQo8Wxg=)



Sources:
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEYMatiL1rQcX6TBEC3-tHgLSy8fVLOavcbOM2paUa1S07oBfhM6uj-WdclP4qb3IpefZBowGHx8KNzxBjDrnyyTZGZueQwTMOOpGRw2TZEi-dwJujn1Ae9LLX3L4WZTnOG2ipLZ7t0kQrjSDok9A==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFYRMDhVw2Y3n4gmGuXASgdrNHT8Q3dFhXIjc6flpsSA3PnYxgt3OEoFnzIAf5ebihWnkJSqgqYi0ZXtbz4XfluQsSYZT-oO6nVJGHMY8NMgv6SLMysWXrzoe6BVQ35_jc=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEPCVhbaMcoFAVHqa6RR-D8wZ-nNKhVv3dxctFBMZ65DpSjoArQUMw7i_JsfzAZUeDKbp3b3uGaqMkxZs0-1e2GY6tClbwsd2aDW6j1nToM0CIGp0Lt4hTkdAI5O8Gv0xSIy0FQa4y_D9SVRqXZ
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHJiGNI1fC4seCnYmMT8kXvQpzHAj53Z5vB96W3EZ4XMJZDhlSVCpwmrROZa51u9HRV_MXrAlWNK0JF8_MludBM2-Vm_LLN-YzL-_-wCLpAs5WyH31KMStCCnxHX8nPNtn5TpmNp3i5-Kx4BZKbbrgiwhcTcH9-COPVovFu-f0=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGg_DnUovI2AsMQepJsiAKY65w8FEmAzq3bypVnAmtPoUhfdNblRkJxW8BxITtespzp7iIRRlnGx46mLlnKyddY_EizYLqmyi8j3zt8lfm9Lx_cvCYEw6TpLt0vJn2eFB0Z
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE___fYIBVWmbTvmYPBXuLu_of8zoiCiOLXIPPDYY2Ve1uhde06N-XuzDze1Q6XmvB5RXkSv97w6vxiK38CO2CT7Iw4bBbgGu6tXmBoEJu1wBWxUxXy-MPJ0vLMGtKPKJs_L0A-Z9-C3c5p4jV9gLjH-pwj4MfQFflUGNv8rKa67Rtslomrcy5ytg==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGlvNHEN01LvaXJYusupeKUIuy_WrcFJjLHzrFWxZ0jdmyRoFAxQe7FmJxOosVbRfv_6XynReLNroM_GGAbqF9_uNMOLn8M-BMEoZq7jQTXp6oL0XKk_3a2RmmPiFt2K_UL137n_XFHjY4njE41_-zSTFVEbjh4bcTXNa1x45YQ7-sDZHLrD1bZZmd7w9ZBK2aOsfXP
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH7hze32aqjypW9VHcUjWpjmVTMQie1WrWaFBEtisscWxtYERhlthPkQU6smEidwWrxCQjn9a0w2kFJbsmPSWPUfbuygiqDljhvV_9rN-aCGDPT1DjR8N0_KbYD5_aRNTTKLBGok3gPpuUJ8rKi
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHi9VGp1XYP0Q3xEUB-4ONTSlZt-io_Kj3f8AkYb31XSbZLrpWlrmgXbBB1k8HiZJz_a8FO8mDBb3AxBKA9rG9MpKVIyKIHTutFrsYqXIpQDJ9t_ZVwDuKYPZPOgeP_dVrQAg-IAkSeJpFpVTdMUtZv_v1uAoNe1i2VO2QYsrWRY3Aigxp5gZQo9uwNI_I5VD8VYjyGgs2FGn1Puf2otF0wOdtYVa5lTpsRzfUv37eYpA==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEXCQpIVxfVfbSg_wS-5j5JDbM-gvKl_TSg2UFH6zlEiY9KjusU_YmVQBRG6MrKgCSzNl8o4RF79WNSR6WP0KEDWGDvjKxpq1tMOFBr8pWNvxqaiPToMaxuIB-nHHO4rJnjbSyT5XH3K1nDqDrx7FfkJUpFPEl4hrTHRuKk68ZTeNtHSgoytunjYyg=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFIWizskG0EJofCUhnEApZex8Pc6iQVOqSXjDTGlPQmXGwWIi80B9kZWVZ0EZv8vZm1UTFeXucZBon2W1XD8q5uIUvxVm00z9ovRgSeqQJrbn7XNxSjpdWDGQlugHv5ZIsJD6q0Cdyc8vgC3sC_BWrU_6fsXhDpy85bKWMCcegIog5_Rw==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQETbkp13Fc8G4qCEfmsEaoERooPnhj7kGaeSOzATT0QPuGjkIECnsZAWoyUew9sgNeJgzAXLbIg7YQ3ZKbhfTUzoEHJM2IzN0Rh_ISHrkov5JT6GRvPS3ndkQOZoC0tF9_69Vg3sOgVGDFA1fdNqPurCbpBJ-HQtGGuB8xZgKB6CDON5PvCruv1aE2Cz1X8xg==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEtJkAZVUIx60Kj1ozD6yzKy45palrRsubRoWlwmamlQePyvBaE-cPNgl4ln9XBLzuMSBJdWAdDcBFXfel3Az4zBTurE_O_FrtHveabFLHCRLjM2Q==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFFsjyZA4F0dOiP-ZG7hBcuV9Fol5QMYLNYLafQ_J2cvIJZ-jcm4olql6PS9umL9U4LW2nl1CR9zOj23BPWfi_t8eCH8c7zs05I8jotR8syiqVKM9ydS1yPERVE7sNLMHnH03gl8CVio2VMtn7ftZLCTVMwaLpLCYErnX1xMVbhO_Z3MVClU70=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH5zcrOSRP8b97KNKRUtgCzMaHIetVfRyIfkauBvKH7q9Q4QS1oj-_mUJUtWvidSLTivUZv5vr6lPkcvtHik088S4u_9t-7KEPlrMN4BN00R6mqA5ZrBxbVPBSHkK_VxMpbcYLPqP8=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEd05i6X48F2q996B3fG6T9_Gig_RmOFGj8TtpIfhKspPeDgeM3aN3wAztLcQDn5LN1lmDUuAcp4FOMvNHPV5wnLq-iGC2PB8Ytb3VYIHi2LV6YJ6ydXHF63mXldWklciOkd4BNabz6Bxz6cy_OWCU4CqWZhHRZkA==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGPqfZxMbevN8j_EOYg6575PqoI4NsVaps9FOUTSdijTlS6T5-sCjz75BkxPheKIK9i1uEzy042eElXUr6GQY5u1mhHYFrv-4pDZqLgtcOvwAoNqXBzkVuNPmXPeIRWhic=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF5WTDdPAY48ApRx_UbO16e5ICFhwFr2XkH4n8IR6Hq1aZq2E3ckttiLi_elRjAP1AKTKiLrYjCYfgO86Ru6Tskeepn5rmJYXiILXNYUxTClGGNSny6KscwYtSLR3YjqIrJWqA=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG6cK4WtDuhTrIIT6Tn_NFkr4wyQD1sD2cg3wQekB1G8eCNVpNHW3VbiWBpAUx8rMqAFpq7SCNidAsC7QK3eH5os2MhSs-clRmNmnsfIQQaFPQkMmZMc38tpsqXknzUSU6uNiRndof7fGKIpRQNB8h5A0TJ3jhOysS49Z_zJgnF1OQEOh5ujw==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHETNIFHN2IEcdqIPKbSxoMETcampuOKQfjHKm64OOjPHXcIm5pe3Wi1Vj6SBEok8UYzoWiME_eXO37_sakpD2MIAl-kBtoEXgTMR9Me-7A0PXt-g==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGdLtnq6-9Pw7p-tUySCqE6pyXLzm0iOS75g3Q53H7JEG2bqLZdDsGG3ThInQzrwInY9zHqXIy7mW1Efqw1vatoPNVJz4nsvMS3bHj2FHHkgwffrrG8pxCt1-qHbWQZvlXzaM-bjxLSQKHxwRRdUBBQ
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEHElz0nRAN7HMzwukKRwWeFh0hwzV3wstr-tNooNa-aL1ZzynAaMLzsQoN_nMPbIhYjF0TLXW7hiqbZRSBxJPo2mfpQqhBBFw6NQldwv8Zwol7mrWvg9eQ6x7S
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGy1yEzn3ietzJpRRXEGvtsuobUiHTBIuFiVhfOGpqoZ-UC0Hptbt90WhSvt7p3-tmpBTWvKtqiCIR93P6G-Wcoh_oQUqgc2vWawRAdaOjzoLX5MTVsU89NxfZO8qOS3_WTPjS08BbJUBEECEw35efYDIKmAA==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEPYSn40cV-PCL-mEHYCG1RRNpDiu7D1h2v3sHHQy_ITNWt_m1fD4BrujspLa8OV67O68PmgMrN5-jRF_AjtOfJ_BQCWn_yvtrJncKt2Wb6JLtB1AS6-XZNaRNp384drPo0-Si89wQ5bfUfQv6-nabMMcr1JALLdQcJ0Pa0pmB6UtSpN4DQdb9AoCFASb6JqGbGJ23OqSvKWmgK
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFLLz-uthqhHLeKgU_nX7k9JlNu-OHD_93WsO0QoA9miIFBRIqLsvXiLfTYZFeGJMTmjCvM25zMFacwKMzA1VHflia5oAEIP8XKmVmYc5uRLci4BNr7-3kVF23ZeVoFvYrxb8Axc9tvzAHZrznTnfdn4-FG9AWc94ImDVH2qb9mbh2hgHKB--XpACpBIcf55K-LGfEW-w==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEqTBx9eh3s279mbnchIOjSGlNSrtFVQg5dtODh2I8O2f9VFdKJYXJLM2GVxNtbZVggf5GlYcETj4VPNWaQMXCBFViwDQvckfImwyg2lznS1DTiDaa89_a7s853NFOVZm0RjBtTUj8anr1szWvXzqlUXu-c9l0r6CdWrNal6V1Ulg==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHrLMTKHXy6gM3OTAAlNTz7X4WdHaL-cz_u9DofU8o9HanFKsVnAfuEh70-CIrXyfuHyiKowTtMjpcWjc50NT9u5h8d2aopa9u4MGTbF4eKhobem5G-zfpXQiS6B48SuMt0qNYPjqt_POVhbJ2F_Ph1bgF-Ym4XdZOSWOCcBDJDBih3lUYHkQMj
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHyMaYRS29NPOfZ1Uphw5ajta8_HKl1vnvkvUPMycBD1-xL_4lBNNd2Ai3XyuntOA5xfPljHucRmtOPdYQ-vGA8fO49fdX2N2IaFY6j5FDNaqFDqWg5C68gXgwT08U1bpALc8J9PhdyGu6_LOEi3wKJhojYn81N7Cg3Ex1EXdOgnxj207ey7KLAXstlZgTjpFOeOTQ=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHPH6_wKDgN1dm7x1MAYkzHLryfHZ_wpjWUaP5v11oKRONRu6mjCqtTvCE2VqS-LB_mNL0-me7kzQu7JFIv91bx05yX-OVpwe87rHINWET6zUKpUfjIQL3d-4YpyPEZqV434XtyAHbyUZmAytY_FTPaUj2jp4FADHZyyT38yiyfNxOxzW0fdaWxCIiTX4dL4wGYUx3WKborEPU=
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEeSs-yKHdRCda7c9TNJArg7amQSb-vcdYo4brakrsEbafQp58HFqQcGtWkSq-iiC-7bbowD1uicdziCgWev4n8IsjNMRGnhUsLo8_ezHgOMkTqldqrm9aejNXWvk8qSxSglktKpE9DkYakowK4HTV7f3kzwYDENQ==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH39l1HpUugIAR92qXNCsng-FcCbWZvdBJFXBrW5ee3tNdvJKqo9SQE3iEfFH93mAP-PKz4zJamWDnUahVBRRn0YI_RBtE4DXTCiM8csKBFXih_DWefR1gNUbbrjBT8lvaKZR8zuu6J0Q==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF7lMR_FMYEf7LaYtI89jQ5s11iHd-mqqeD8ByEJx9oU0R5f0gQGtfXXFfh1pZs8F5InOUPebXHmbvecN7Jp5GLr7jkhh42V0_zRlRVKuclCQPLcJR-O1iCMOyg4tlO_cgvbfObCbxyHJ57pFGwY3DC3bGZr9JWhoOV85kobhGmcZyYDdFGYUme-9KPF-5uRGWzGprYqQa-ENkX3Lup8vjfLuD8_g==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGWcRlkL7z4f2HpgCLuH71GRXN_54xBEVsd3-SfTfhO0TtE2Nl-lhO7YgSlrqLdz4iR4H3nb4lYHzZbKAxO-DAbqXPWPMst-J7cR6KjcoTiRlUyjHCmfm0hDRfKH7Pr
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEtAtlIuwJnL6vFHknwhGPX9glyjGiyzxvubAyJWVij9IahHr8KetYaQwCrgvj2FeTM5e1BhoNvr_YVBP65xb2F4b84QHO0TKq_WV_SxRDWMTBzhC_P3qmU-7cOKjCTa3rsPpg-tYtxeM2JWcuVdK5t161kBaMw1ZgL
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEn6tjesgawPNmpTj69CINop3dtSNPUzrrX5aEgQNN8K85vaONEm4NoWuodfy2Gbzeund0PK_sM8TvBjtoQEIzk1mCrpfxot7qDWhVNX8s6nuf8W04BZbiDqOjOReQgPg==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFSERUkpXUfnPXVTRz9sDtG0GPKZWhOQOhW1cLyBa8VjL4B4WA-XNFZkPtQn2u1jqBE_RqycDW5zAkbUI7zSWLamfpGPdgxzkBvpY7BunfcVXUc0EMt84puPw==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG3leLrvPgU8FLjWgUEdUsHmVRBbIBQteC5qNT026KkdyZzMkEFiX5QOJUA2GJZR7Jps3yfycZS9YZsTTAgAQKT0ZdT2RSdyra-lRUbE_Ok7GEk57G3JbFDHXXLkNMcqnR2G4xmNGl4XDzitdUnc6Ool7eZsV_fYcATIfuvXfJvj0PeXHu4plAbvB6AMvYe
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEptJ6cJJdr_bzMB0BchW_SV570rn4lm57nGWuK6lXMWGYZ2EYaSusDwJb_zFi7G6ee_hJgkblM_lTxsQPsGY7SWEPyrbptV5X7wvqkGR-8cVVRWbjLsW2kNPsbwQ==
- https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGZ_9Kd3KPUdF9tSOEKyFcxTAle8kTAR7QVGOXbjUtzgggRx57u6lfMt-uq12VCJQI4qv9LZzJnBLYNJ0y6VpP1SIndaUypnbwtojlAlhXt0-iPlnY8PtrD8chs2uTy2ZUUsZ8JeWB0YLcAay64QQo8Wxg=
