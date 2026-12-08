# Daily research job (instructions for the scheduled Claude task)

Goal: add 15-30 new, currently open PhD and postdoc positions to the site every day.

1. Read `data/positions.json` to know what is already listed (compare `official_url` and title + institution). Skip anything already there.
2. Find NEW positions (posted in the last ~7 days, or still open and not yet listed). Rotate the focus by weekday so all regions and fields get coverage:
   - Mon: Europe PhD (EURAXESS, jobs.ac.uk, FindAPhD, university vacancy portals)
   - Tue: Europe postdoc (EURAXESS, Nature Careers, academicpositions.com, university portals)
   - Wed: China postdoc (boshihou.gaoxiaojob.com/gonggao, boshihoujob.com, then the university's own announcement page)
   - Thu: North America (university HR portals, Nature Careers, higheredjobs, academicjobsonline)
   - Fri: Asia-Pacific and Middle East (NUS, NTU, HKUST, KAUST, OIST, ANU, Melbourne, KAIST...)
   - Sat: China postdoc again
   - Sun: fields that are thin in the database (count by `field` first)
3. Open every vacancy page yourself. Include only if the deadline is at least 4 days away, or it is a rolling call announced in the last 3 months.
4. Write each listing in the format in `data/SCHEMA.md`. Summary and requirements in your own words, friendly and simple. Translate Chinese announcements into English. Never guess; unknown = "Not stated". Prefer the institution's own page as `official_url`.
5. Save the list as `raw/YYYY-MM-DD.json`, validate it parses, then run `python update.py && python build.py` to check for errors.
6. Commit `raw/` and `data/` and push to `main`. GitHub Actions merges, rebuilds and publishes the site.
7. Report: how many added, by region and field, and anything that failed.
