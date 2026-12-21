doc <- readLines("report.Rmd",encoding="UTF-8")
body <- doc[(which(doc=="</style>")+1):length(doc)]
intro <- c("# 118 个月的回测，能证明低市盈率策略跑赢基准吗？","",
"成员 C · [离线 HTML](report.html) · [报告源文件](report.Rmd) · [结果表](results)","",
"在仓库根目录执行以下命令。需要 R 4.2+、ggplot2、knitr、rmarkdown 和 Pandoc。直接读取已提交的月度 CSV，无需解压日线。","",
"    cd member_C","    Rscript run.R","")
knitr::knit(text=c(intro,body),output="README.md",quiet=TRUE,envir=new.env())
