# A quoted newline creates a phantom record

Count logical records with a CSV reader. A line break inside a quoted label belongs to that label. In Python open the text stream with newline="" and pass it directly to csv.reader with strict=True. Do not feed the reader separately split lines. A literal double quote inside this feed is written twice.

Expect two data records even though the second label covers two physical lines. If the file ends before a closing quote, reject the batch and request a clean export. Never append a guessed quote.
