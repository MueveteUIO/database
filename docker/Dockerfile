# PostgreSQL + PostGIS for development and CI, with pgTAP to run the tests.
# Production uses the provider's PostGIS; nothing here depends on pgTAP.
FROM postgis/postgis:18-3.6
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      postgresql-18-pgtap libtap-parser-sourcehandler-pgtap-perl \
 && rm -rf /var/lib/apt/lists/*
