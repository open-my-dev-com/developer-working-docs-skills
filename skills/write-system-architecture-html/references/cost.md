# Cost

`costs.json`: one item for each thing that is paid for, in each environment. Labor is not
included.

```json
{ "currency": "USD",
  "local": { "currency": "JPY", "rate": 150.0, "checked": { "ref": "Bank of Japan, foreign exchange rates", "on": "2026-12-01" } },
  "items": [
    { "key": "api", "environment": "prod", "name": "Shop API tasks", "node": "api_task",
      "unit": "task-hour (0.5 vCPU, 1 GB)", "unit_price": 0.031,
      "quantity": { "launch": 1460, "year1": 1460, "peak": 2132 },
      "basis": "2 tasks x 730 h = 1,460; in the sale week 4 more x 168 h = 672, together 2,132.",
      "checked": { "ref": "https://aws.amazon.com/fargate/pricing/ (Tokyo)", "on": "2026-12-01" } },
    { "key": "pg_fee", "environment": "prod", "name": "Payment provider", "node": "pg", "unit": "month",
      "quantity": { "launch": 1, "year1": 1, "peak": 1 }, "basis": "Monthly fee.",
      "decisions": ["DEC-012"] } ] }
```

- `unit` says what one unit is; `unit_price` is the price of one, from the price page;
  `quantity` is how many units a month in each scenario. The renderer multiplies and adds
  up by environment and in total. Do not put a monthly sum where a unit price belongs: the
  reader must be able to see how the amount follows from use.
- `basis` says how the quantity follows from the usage figures, with the multiplication
  written out ("2 tasks x 730 h = 1,460"), so that the user can check the number.
- A price you could not look up: leave `unit_price` out, register a question and list its
  id under `decisions`. The
  total is then marked incomplete. That is correct; a guessed total is not.
- Cover everything that costs: compute, storage, data transfer, managed services,
  licences, outside services, domain and certificates. A node with no cost item is a
  warning; mark it `"free": true` when it truly costs nothing.
- Use one currency for the items, normally the one the provider's price list is in. When a
  provider bills in another, convert and say the rate and its date in `notes`.
- **What the customer will pay.** When the customer pays in another currency than the price
  list (a company in Japan on a price list in US dollars), add `local` so the document also
  gives the expected total in their money:

  ```json
  "local": { "currency": "JPY", "rate": 150.0,
             "checked": { "ref": "Bank of Japan, foreign exchange rates", "on": "2026-12-01" } }
  ```

  `rate` is how many of the customer's currency one unit of `currency` is, looked up on the
  day, from a central bank or the provider's own billing rate, never from memory. Ask which
  country's entity is billed if it is not clear. The document states the rate and its date
  and says the amount charged moves with it.

  When you cannot look the rate up (no web access, no source the user gives), leave `local`
  out. The document then shows the total in the price list's currency only, which is
  enough; say so in your report. Do not write a rate from memory.
- Tell the user which few items make up most of the total, and how the total moves between
  scenarios. That is what they need in order to decide.
