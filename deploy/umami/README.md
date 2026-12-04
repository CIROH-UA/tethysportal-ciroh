# Umami analytics

[Umami](https://umami.is) counts visits to the portal apps (page views, visitors,
countries, devices) without cookies. It runs as one pod in the `cirohportal`
namespace, deployed by `deploy_apps.yml` like the apps, with its data in its own
database on the shared RDS.

## One-time setup (admin)

Run in one shell, so the generated password goes into both steps and is never
shown. The database is private, so `psql` runs in a throwaway pod in the cluster
and asks for the `tethys_super` password.

```bash
UMAMI_PW=$(openssl rand -hex 24)   # hex, so it needs no escaping in the URL
DB=ciroh-portal-db.cfmp1axs2tbt.us-east-1.rds.amazonaws.com

# 1. Its own role and database, so Umami can't read the portal's or apps' data.
#    On RDS tethys_super isn't a real superuser, so it must be a member of a
#    role before it can create a database owned by that role.
kubectl -n cirohportal run umami-db-setup --rm -it --restart=Never \
  --image=postgres:16 --env="UMAMI_PW=$UMAMI_PW" -- bash -c '
  read -rsp "tethys_super password: " PGPASSWORD; export PGPASSWORD; echo
  psql -h '"$DB"' -U tethys_super -d postgres -v ON_ERROR_STOP=1 -v pw="$UMAMI_PW" <<SQL
CREATE ROLE umami LOGIN PASSWORD :'"'"'pw'"'"';
GRANT umami TO tethys_super;
CREATE DATABASE umami OWNER umami;
SQL'

# 2. The Secret Umami reads: the connection string and the secret that signs
#    its login tokens. RDS requires SSL, and Umami's Postgres client treats
#    sslmode=require as verify-full, which fails on the RDS certificate (not in
#    the image's CAs); uselibpqcompat=true gives libpq's encrypt-only require.
kubectl -n cirohportal create secret generic umami-secrets \
  --from-literal=DATABASE_URL="postgresql://umami:${UMAMI_PW}@${DB}:5432/umami?uselibpqcompat=true&sslmode=require" \
  --from-literal=APP_SECRET="$(openssl rand -hex 32)"
unset UMAMI_PW
```

## First deploy: change the default login before it's public

On first start Umami creates the login `admin` / `umami`. Deploy it without an
ingress first, so only the cluster can reach it, and change that password:

```bash
kubectl -n cirohportal port-forward svc/umami 3000:3000
```

Open `http://localhost:3000`, sign in as `admin` / `umami`, and change the
password under Settings > Profile. Keep it in the team's password manager, and
add a login per teammate under Settings > Users.

Only then deploy `ingress.yaml`, which publishes it at
`https://umami.tethys.ciroh.org` on the shared `ciroh-apps` load balancer (the
`*.tethys.ciroh.org` record and wildcard certificate already cover it). On a
fresh setup, move `ingress.yaml` aside for the first deploy.

## Adding an app

Add a website for the app under Settings > Websites (for example
`fimeval.tethys.ciroh.org`) and copy its website id. The id is not a secret; it
only says which site a visit belongs to.
