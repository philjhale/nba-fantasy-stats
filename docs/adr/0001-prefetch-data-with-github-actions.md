# Pre-fetch data with GitHub Actions for a static GitHub Pages site

The site is hosted on GitHub Pages and the NBA Fantasy API sends no CORS header, so the browser cannot call it. A scheduled GitHub Action fetches the data and publishes it with the page, which means data is up to a day old. We rejected a local web app (family members need access) and a proxy server (something else to host).

## Consequences

The repo is public because Pages is used without relying on a paid plan, so team names, IDs and data are public.
