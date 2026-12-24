# A whole row appears in one column

Check the header and two complete records with a quote-aware reader. Try comma, semicolon and tab separately. Accept a delimiter only when the parsed header matches the expected names in order and each record has that width. If no candidate fits, stop and request the export format. A single column can be intentional.

For the sample header sku;label;amount select a semicolon. Preserve the semicolon inside "tea; green". Replacing every semicolon with a comma damages that label. Confirm that the first parsed row has three fields and sku stays 007.
