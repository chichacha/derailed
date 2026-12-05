# Shared approximate artistic centres for Urban Cutouts and Urban Fingerprints.
# Run from repository root. Not official neighbourhood boundaries.
tokyo_study_areas <- data.frame(
  id=c("shibuya","ginza","hiroo","kamata","yokohama","machida","fujisawa","sangenjaya","tsujido","kamiooka","unoki","niijima"),
  city=c("Tokyo","Tokyo","Tokyo","Tokyo","Kanagawa","Tokyo","Kanagawa","Tokyo","Kanagawa","Kanagawa","Tokyo","Tokyo"),
  label=c("Shibuya","Ginza","Hiroo","Kamata","Yokohama","Machida","Fujisawa","Sangenjaya","Tsujido","Kamiooka","Unoki","Niijima"),
  lon=c(139.7015,139.7652,139.7190,139.7208,139.6445,139.4460,139.4870,139.6693,139.4465,139.5961,139.6806,139.2559),
  lat=c(35.6586,35.6719,35.6515,35.5621,35.4434,35.5425,35.3363,35.6439,35.3368,35.4085,35.5753,34.3756),
  stringsAsFactors=FALSE)
