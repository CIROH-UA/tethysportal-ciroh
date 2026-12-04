# Umami analytics

[Umami](https://umami.is) counts visits to the portal apps (page views, visitors,
countries, devices) without cookies. It runs at `https://umami.tethys.ciroh.org`
as one pod in the `cirohportal` namespace, deployed by `deploy_apps.yml` like the
apps, with its data in its own database on the shared RDS.

## One-time prerequisites (admin)

1. Database: a `umami` role and database on the shared RDS, so Umami can't read
   the portal's or the apps' databases.
   ```
   psql -h ciroh-portal-db.cfmp1axs2tbt.us-east-1.rds.amazonaws.com -U tethys_super \
     -c "CREATE ROLE umami LOGIN PASSWORD '<umami_pw>';" \
     -c "CREATE DATABASE umami OWNER umami;"
   ```
2. Secret: `umami-secrets` in `cirohportal` with the connection string and a
   random app secret (it signs Umami's login tokens).
   ```
   kubectl -n cirohportal create secret generic umami-secrets \
     --from-literal=DATABASE_URL='postgresql://umami:<umami_pw>@ciroh-portal-db.cfmp1axs2tbt.us-east-1.rds.amazonaws.com:5432/umami' \
     --from-literal=APP_SECRET="$(openssl rand -hex 32)"
   ```
3. DNS/TLS: none. `umami.tethys.ciroh.org` is covered by the `*.tethys.ciroh.org`
   record and wildcard certificate on the shared `ciroh-apps` load balancer.

## After the first deploy

1. Sign in at `https://umami.tethys.ciroh.org` as `admin` / `umami` and change the
   password right away. Add a login for each teammate under Settings > Users.
2. Add a website per app under Settings > Websites (for example
   `fimeval.tethys.ciroh.org`) and copy its tracking code.
3. Put the tracking code in the app's page template, inside `<head>`:
   ```html
   <script defer src="https://umami.tethys.ciroh.org/script.js"
           data-website-id="<website id>"></script>
   ```
   The website id is not a secret; it only says which site the visits belong to.
