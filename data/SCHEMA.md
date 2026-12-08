# Position format

Each position is one JSON object. New ones go into a file in `raw/` (a JSON list), and `update.py` merges them into `data/positions.json`.

```json
{
  "title": "Short English title of the position",
  "type": "PhD or Postdoc",
  "institution": "Official English name",
  "department": "",
  "city": "",
  "country": "",
  "region": "Europe | North America | China | Asia-Pacific | Middle East | Other",
  "field": "Life Sciences & Medicine | Computer Science & AI | Engineering | Physics & Mathematics | Chemistry & Materials | Earth & Environment | Social Sciences & Economics | Humanities & Arts | Agriculture & Food | Multiple disciplines",
  "funding": "Salary or stipend as stated, or Not stated",
  "duration": "",
  "deadline": "YYYY-MM-DD or Rolling",
  "posted": "YYYY-MM-DD or empty",
  "summary": "2-3 sentences in our own words",
  "requirements": ["3-5 short points in our own words"],
  "official_url": "The institution's own announcement",
  "source_url": "Where we found it",
  "verified_on": "YYYY-MM-DD"
}
```

Optional: `"hidden": true` removes a listing from the site (use this for takedown requests).
Rules: never copy the ad's sentences, never guess a value, always link the official page.
