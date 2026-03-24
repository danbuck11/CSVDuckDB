# CSVDuckDB
Data Pipeline

Using a BMS Login navigate to validation/query/validation by test. search for results and download a csv once the results appear. Repeat for until all tests are downloaded.

Create input_csvs folder in the same folder as main.py and place all downloaded csvs into that folder

main.py will do the initial deduplication and pivoting of all the results.

throughput_dashboard.py will then run off the produced files and create analysis reports

**This is unfinished and needs validating and checking against other methods of obtaining the same data. excel spreadsheet analysis is stored on the BS computer**
