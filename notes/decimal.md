# Decimal comma changes the amount

Read fields as text first. In the example feed the amount column uses a decimal comma with exactly two fractional digits and no grouping. Validate that contract before converting only the amount column to integer cents. For 12,50 expect 1250 cents. For 1,234 stop and ask about grouping or precision. Never guess a locale from one cell.

Keep sku as text so 007 survives. Check totals against a known control sum before importing. If commas split the record into extra fields, fix the delimiter or quoting first.
