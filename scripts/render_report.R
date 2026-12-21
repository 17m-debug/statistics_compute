#!/usr/bin/env Rscript
# Run from any directory: Rscript /path/to/大作业/scripts/render_report.R
args <- commandArgs(trailingOnly = FALSE)
script_arg <- grep("^--file=", args, value = TRUE)
if (length(script_arg)) {
  script_file <- sub("^--file=", "", script_arg[1])
} else if ("-f" %in% args) {
  # This machine's Rscript wrapper delegates to exec/R with '-f path'.
  script_file <- args[match("-f", args) + 1L]
} else stop("请使用 Rscript 执行本脚本。")
script_path <- normalizePath(script_file, mustWork = TRUE)
project <- dirname(dirname(script_path))
needed <- c("rmarkdown", "knitr", "ggplot2")
missing <- needed[!vapply(needed, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) stop("缺少 R 包：", paste(missing, collapse = ", "),
                          "。请先运行 install.packages() 安装。")
if (!rmarkdown::pandoc_available()) stop("找不到 Pandoc；可使用 RStudio 自带的 Pandoc。")
report <- rmarkdown::render(
  input = file.path(project, "reports", "value_strategy_report.Rmd"),
  encoding = "UTF-8", clean = TRUE,
  envir = new.env(parent = globalenv())
)
cat("\nHTML 报告：", normalizePath(report), "\n", sep = "")
