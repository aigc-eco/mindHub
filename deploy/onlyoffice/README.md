# OnlyOffice overlay

Upstream `docker-compose.yml` stays clean. OO fonts / sandbox network live in
`docker-compose.onlyoffice.yml`, wired via `.env`:

```bash
COMPOSE_FILE=docker-compose.yml:docker-compose.onlyoffice.yml
```

Daily (compile **inside Docker images**, then recreate containers):

```bash
make up          # start stack (no rebuild)
make refresh     # docker build app+frontend → recreate those two
make wk-app      # docker build app only
make wk-frontend # docker build frontend only
make down
```

Or `./scripts/wk.sh …`. No host `go`/`npm` required.

Chinese fonts (**mount only, no OO image rebuild**): drop `.ttf/.otf/.ttc` into
`deploy/onlyoffice/fonts-bin/`, then recreate the `onlyoffice` container.
See `fonts/README.md`. Optional WenQuanYi rename: `./deploy/onlyoffice/fonts/prepare-sc-fonts.sh`.
