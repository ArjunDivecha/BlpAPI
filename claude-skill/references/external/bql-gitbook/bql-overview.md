<!-- source: https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql -->
<!-- title: Bloomberg Query Language (BQL) | Bloomberg -->

For the complete documentation index, see [llms.txt](https://michael-mao.gitbook.io/bloomberg/llms.txt). This page is also available as [Markdown](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql.md).

## [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#what-is-bql)    What is BQL

API based on normalised, curated data, allowing you to perform custom calculations in the Bloomberg cloud. It can **perform data processing** in the query to partially replace the function of Excel.

- consolidate fields to make custom fields.

- reduce the number of tickers you need to use (for example, study sectors).

- functions to aggregate or group fields (such as average or sum).


## [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#why-bql)    Why BQL

In this manner, it saves query data.

## [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#how-to-use-bql)    How to use BQL

**BQL Builder ;** BQL and BQL.Query.

## [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#bql-format)    BQL Format

Compare with BDP

Multiple Ticker

Apply Function

Example

Copy

```
# Comparison: Ability to extend query points, apply formula, override data items

=BDP("AAPL US Equity", "PX_LAST")
=BDP("AAPL US Equity", "VOLUME")

=BQL("AAPL US Equity", "PX_LAST, PX_VOLUME")
=BQL("AAPL US Equity", "PX_LAST*100/PX_VOLUME")
=BQL("APPL US Equity", "PX_LAST(CURRENCY=EUR)*100/PX_VOLUME")
```

Copy

```
# A list of tickers (separated by commas)
# The results of a screening
# Entire universes, filtered down to a subset.

Universe
=BQL("members('SPX Index')", "LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))")
=BQL("filter(members('SPX Index'), LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))>2)",
     "LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))")


```

Copy

```
=BQL("IBM US Equity", "PX_LAST")

# Date range of data ; exclude non-trading datas ;
=BQL("IBM US Equity", "       PX_LAST(dates=range(-30d,0d))")
=BQL("IBM US Equity", "DROPNA(PX_LAST(dates=range(-30d,0d)))")

# Apply Aggregate function
=BQL("IBM US Equity", "        AVG(DROPNA(PX_LAST(dates=range(-30d,0d))))")
=BQL("IBM US Equity", "     ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d))))")
=BQL("IBM US Equity", "LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))")
```

Copy

```
=BQL("IBM US Equity","EBIT(FA_PERIOD_REFERENCE=RANGE(2012,2016))"

# This query will return 5 data points with (LTM) EBIT values for IBM for 2012, 2013, 2014, 2015 and 2016

=BQL("IBM US Equity","AVG(EBIT(FA_PERIOD_REFERENCE=RANGE(2010,2016)))")
#This query will return a single data point with the 5-year average EBIT value of IBM

=BQL("IBM US Equity","IS_EPS(FA_PERIOD_OFFSET=0)")
# This query will return the last 12-month (LTM) EPS actual value for IBM

=BQL("IBM US Equity","IS_EPS(FA_PERIOD_OFFSET=1,FA_ACT_EST_DATA=E,EST_SOURCE=BST)")
=BQL("IBM US Equity","IS_EPS(FA_PERIOD_OFFSET=1,FA_ACT_EST_DATA=E,EST_SOURCE=CGD)")
# Next 12-months from the latest reported fiscal period
# Estimates Data ; AE for both acutal and estimate
# Bloomberg Standard Consensus ; Company Guidance

=BQL("SIE GR Equity","EBIT(FA_PERIOD_REFERENCE=RANGE(2011,2020),FA_PERIOD_TYPE=A)")
# standing at the point 2016, we can have data from the past and in tehr future
```

## [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#bql.query)    BQL.Query

- `let`: Define some **variables** to use below (optional)

- `get`: **What** do you want to know?

- `for`: **Who** do you want to know about?


From BQL

Second Tab

Copy

```
Use BQL to show BQL.query
=BQL("filter(members('SPX Index'), LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))>2)",
     "LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))",
     "showQuery=True")

A sample of BQL.query
get( LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))
     for (
          filter(
               members('SPX Index'),
               LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d)))))>2
                )
         )


We can write in a more organized manner
let(#myvar=LAST(ZSCORE(DROPNA(PX_LAST(dates=range(-30d,0d))))) ;)
get(#myvar)
for(filter(members('SPX Index'), #myvar>2))

Call the BQL.Query
=BQL.Query("entire-query") or =BQL.Query(cell-ref)
=BQL.Query(A3)
```

## [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#data-type-example)    Data Type Example

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#single-point-data)    single-point data

Copy

```
=BQL("IBM US Equity","EBIT")
```

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#time-series-data)    time-series data

Copy

```
=BQL("IBM US Equity","EBIT(FA_PERIOD_REFERENCE=RANGE(2012,2016))"
```

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#actuals-estimates-guidance)    Actuals, Estimates, Guidance

Copy

```
# AE for both acutal and estimate

# actual: last 12-month (LTM) EPS actual value for IBM
=BQL("IBM US Equity","IS_EPS(FA_PERIOD_OFFSET=0)")

# estimates: # Next 12-months from the latest reported fiscal period ; Bloomberg Standard Consensus ;
=BQL("IBM US Equity","IS_EPS(FA_PERIOD_OFFSET=1,FA_ACT_EST_DATA=E,EST_SOURCE=BST)")

# estimates: # Next 12-months from the latest reported fiscal period ; Company Guidance
=BQL("IBM US Equity","IS_EPS(FA_PERIOD_OFFSET=1,FA_ACT_EST_DATA=E,EST_SOURCE=CGD)")

# a time series version
=BQL("SIE GR Equity","EBIT(FA_PERIOD_REFERENCE=RANGE(2011,2020),FA_PERIOD_TYPE=A)")
```

![](https://michael-mao.gitbook.io/bloomberg/~gitbook/image?url=https%3A%2F%2F2822872041-files.gitbook.io%2F%7E%2Ffiles%2Fv0%2Fb%2Fgitbook-legacy-files%2Fo%2Fassets%252F-MC4puujNFesy_jp7F37%252F-MC5P3tfzuLTRFb5Qqyu%252F-MC5YHeG_PpmR3hsUjfI%252Fimage.png%3Falt%3Dmedia%26token%3Da7c58b8a-c27b-4bce-a511-e61aade1bcb7&width=768&dpr=3&quality=100&sign=ce157372&sv=2)

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#calendarization-of-financial-reporting-calendar)    Calendarization of financial reporting calendar

Copy

```
=BQL("COST US Equity,WMT US Equity,TGT US Equity,DLTR US Equity,FIVE US Equity,BIG US Equity,DOL CN Equity",
     "IS_EPS(FA_PERIOD_REFERENCE=2016Q4,FA_PERIOD_YEAR_END=C1231)")
# FA_PERIOD_YEAR_END parameter is set to a calendar year ending on December 31: 2016-12-31 -> calendar quarter 2016-10-01 tto 2016-12-31
# the query above will return for each company the fiscal quarters (highlighted) that overlap the most with the calendar quarter 2016 Q4.

=BQL("COST US Equity,WMT US Equity,TGT US Equity,DLTR US Equity,FIVE US Equity,BIG US Equity,DOL CN Equity",
     "IS_EPS(FA_PERIOD_REFERENCE=2016Q4,FA_PERIOD_YEAR_END=F)")
# return the actual fiscal quarter for each company
```

![](https://michael-mao.gitbook.io/bloomberg/~gitbook/image?url=https%3A%2F%2F2822872041-files.gitbook.io%2F%7E%2Ffiles%2Fv0%2Fb%2Fgitbook-legacy-files%2Fo%2Fassets%252F-MC4puujNFesy_jp7F37%252F-MC5P3tfzuLTRFb5Qqyu%252F-MC5YOWTXIqV7wbPOHpx%252Fimage.png%3Falt%3Dmedia%26token%3D7d682371-505f-4fb1-bb1e-0e0c77b348f5&width=768&dpr=3&quality=100&sign=cb0d412b&sv=2)

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#blended-data)    blended data

Copy

```

=BQL("VOD LN Equity",
     "EBIT(FA_PERIOD_TYPE=BA, #  Blended Annual period
           FA_PERIOD_YEAR_END=C1231, # ending on December 31, 2015
           FA_PERIOD_REFERENCE=2015)"
    ) # time-weighted average
```

![](https://michael-mao.gitbook.io/bloomberg/~gitbook/image?url=https%3A%2F%2F2822872041-files.gitbook.io%2F%7E%2Ffiles%2Fv0%2Fb%2Fgitbook-legacy-files%2Fo%2Fassets%252F-MC4puujNFesy_jp7F37%252F-MC5P3tfzuLTRFb5Qqyu%252F-MC5YUuMH-UyyiZR-L9t%252Fimage.png%3Falt%3Dmedia%26token%3Dd78142b0-6ab0-4e4e-8e74-4d37820e0cf7&width=768&dpr=3&quality=100&sign=c6610d9b&sv=2)

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#blended-trailing)    Blended Trailing

Copy

```
# current date 2017-03-31
=BQL("VOD LN Equity",
     "EBIT(AS_OF_DATE=2017-03-22,
           FA_PERIOD_TYPE=BT,
           FA_PERIOD_OFFSET=1 )"
    )
```

![](https://michael-mao.gitbook.io/bloomberg/~gitbook/image?url=https%3A%2F%2F2822872041-files.gitbook.io%2F%7E%2Ffiles%2Fv0%2Fb%2Fgitbook-legacy-files%2Fo%2Fassets%252F-MC4puujNFesy_jp7F37%252F-MC5P3tfzuLTRFb5Qqyu%252F-MC5YanCxyMuq3LQf7fa%252Fimage.png%3Falt%3Dmedia%26token%3Dceef4d64-a630-48cb-bece-0b39c395e2e6&width=768&dpr=3&quality=100&sign=e2e25d26&sv=2)

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#latest-12-month-period-ltm-default-for-fa_period_type-parameter)    latest-12-month period (LTM): default for `FA_PERIOD_TYPE` parameter

Copy

```
=BQL("600036 CH Equity",
     "IS_EPS(FA_PERIOD_TYPE=LTM,
             FA_PERIOD_OFFSET=range(-2Q,3Q))"
    )
```

![](https://michael-mao.gitbook.io/bloomberg/~gitbook/image?url=https%3A%2F%2F2822872041-files.gitbook.io%2F%7E%2Ffiles%2Fv0%2Fb%2Fgitbook-legacy-files%2Fo%2Fassets%252F-MC4puujNFesy_jp7F37%252F-MC5P3tfzuLTRFb5Qqyu%252F-MC5YfZq8oxe6l1k6QkL%252Fimage.png%3Falt%3Dmedia%26token%3D35380cda-4261-408b-ba5a-44337348e375&width=768&dpr=3&quality=100&sign=841eb73f&sv=2)

### [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#point-in-time-data)    Point-in-time data

Copy

```
=BQL("BBDC4 BZ Equity",
     "PE_RATIO(AOD=range(2017-01-01,2017-03-22))")
```

## [Direct link to heading](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql\#get-support)    Get Support

For a detailed overview of the Bloomberg Query Language syntax run `HELP BQLX <GO>` on the Bloomberg Terminal.

For a detailed overview of the BQL Fundamentals parameters, parameter default values and available parameter inputs consult the BQL Fundamentals Technical Documentation in the Brochures section on `HELP BQLX <GO>`.

For templates in Excel powered by BQL, run `XLTP BQL <GO>`.

[PreviousConcepts](https://michael-mao.gitbook.io/bloomberg/bloomberg-terminal-basis/concepts) [NextDocumentation](https://michael-mao.gitbook.io/bloomberg/bql/documentation)

Last updated 5 years ago