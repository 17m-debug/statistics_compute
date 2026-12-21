# Run from member_C with Rscript run.R
dir.create("results",showWarnings=FALSE)
source("empirical.R")
source("power.R")
source("checks.R")
rmarkdown::render("report.Rmd",clean=TRUE,quiet=TRUE)
source("make_readme.R")
