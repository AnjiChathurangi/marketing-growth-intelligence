# Reading the code

1. ROOT finds the project folder from the Python file. Moving the project does not break its relative data paths.
2. DictReader converts each CSV row into a dictionary. The numeric columns arrive as text, so analyze converts them to integers.
3. metrics checks the funnel before dividing. For this sample, 121 paying customers from 120 leads would indicate an error.
4. ratio uses scale 100 for percentages and 1 for dollars or multiples. A zero numerator is meaningful. A zero denominator makes the rate undefined.
5. analyze adds the counts before calculating the total. Averaging 5% and 15% gives 10%, which treats the two groups as equally large. The real combined rate is 15 / 180 = 8.33%.
6. main writes the report. The main guard prevents imports during tests from writing a file.

## Practice

Google Ads produced six customers worth $600 each. If spend and revenue per customer stay fixed, how many customers would it need to match LinkedIn's 4.5× ROAS? What lead conversion rate would that require?

Check your work after trying it. Required revenue is 4.5 × $1,200 = $5,400. That takes nine customers, or 9 / 120 = 7.5%. This is a target scenario, not an observed improvement.

## Management note

Google generated twice as many enquiries at the same cost. LinkedIn generated three more customers. Check audience mix and sales response time before assuming why. Test a revised Google follow-up process by randomly assigning eligible leads to the existing or revised process. Set sample size in advance, measure 30-day conversion and monitor sales time per lead. No experimental result is available yet.

## SQL bridge

Open https://freesql.com/ and use the Oracle worksheet for database/oracle/01_roas.sql. DECLARE defines a local function. NULLIF prevents division by zero. BEGIN starts the executable statements. Expect 3 and 4.5. The block creates no permanent tables.

The BigQuery script uses a separate public ecommerce dataset. Compare event counts with distinct IDs. A single ID can have several events. Do not merge those IDs with the fictional B2B leads.
