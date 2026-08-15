# Excel schema

Read `Sheet1` with cached values. Ignore blank rows. Required columns are matched by their full header text.

| Header | Receipt field |
| --- | --- |
| `receipent name 收据人姓名` | Bill To |
| `student ID 学员ID` | Reference Number |
| `purchased date 付费日期` | DATE (`YYYY-MM-DD`) |
| `票据使用代码` | INVOICE NO. |
| `票据套餐名字` | DESCRIPTION |
| `票据套餐数量` | QUANTITY |
| `票据套餐价格` | UNIT(RM), TOTAL(RM) |
| `命名` | PDF filename stem |

Accept numeric prices and preformatted values such as `1,999.00`. Preserve internal filename spaces but remove surrounding whitespace and reject unsafe Windows filename characters.
