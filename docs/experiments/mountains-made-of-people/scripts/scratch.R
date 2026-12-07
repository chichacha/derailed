# 01  meet the mysterious package

library(tidyverse)
library(sf)

input_file <- "data/raw/kontur/kontur_population_JP_20261201.gpkg"

st_layers(input_file)

# 02 | Meet the first ten hexagons ----

population_sample <- st_read(
  input_file,
  layer = "population",
  n_max = 10
)


# A plot twist! Where did the geometry go?

library(DBI)
library(RSQLite)
library(tidyverse)

con <- dbConnect(
  SQLite(),
  dbname = input_file,
  flags = SQLITE_RO
)

# What tables live inside this package?
dbListTables(con)

# What columns are in the population table?
dbListFields(con, "population")

# Meet the first ten records
population_sample <- dbGetQuery(
  con,
  "SELECT * FROM population LIMIT 10"
) %>%
  as_tibble()

glimpse(population_sample)



# 04 | Travel light: leave the geometry behind ----

population_raw <- dbGetQuery(
  con,
  "SELECT h3, population FROM population"
) %>%
  as_tibble()

glimpse(population_raw)


# Inspect the GeoPackage metadata
dbReadTable(con, "gpkg_contents")

dbReadTable(con, "gpkg_geometry_columns") %>%
  as_tibble()

dbDisconnect(con)

# FIELD NOTE 001 | The geometry that played hide-and-seek
#
# Source: kontur_population_JP_20261201.gpkg
# Records: 294,576
# Physical columns: fid, geom, h3, population
# Declared geometry type: GEOMETRY
# Source CRS: EPSG:3857
#
# sf::st_read() failed to recognize the geometry column.
# RSQLite successfully retrieved the underlying attributes.
# Exact cause of the sf error remains unconfirmed.
#
# Design decision:
# Use H3 as our spatial identifier and reconstruct
# geography rather than relying on stored geometry.
#
# Plot twist: our identifier is also our geography!