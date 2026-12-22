source("methods.R")
extra <- scenarios[rep(2,4),]
extra$model <- c("AR_m60","AR_m20","AR_p40","AR_p80")
extra$rho <- c(-.6,-.2,.4,.8)
grid <- rbind(scenarios,extra)
grid$n <- 118L
grid$k <- 6L
grid$L <- 4L
for(size in c(60,240)) grid <- rbind(grid,transform(grid[c(2,5),],n=size))
for(block in c(3,12)) grid <- rbind(grid,transform(grid[c(2,5),],k=block,L=block))
stopifnot(all(grid$n[13:16]==c(60,60,240,240)),all(grid$k[17:20]==c(3,3,12,12)),all(grid$L[17:20]==grid$k[17:20]))
grid$id <- seq_len(nrow(grid))
grid$seed <- 20261221L+grid$id
dir.create("results",showWarnings=FALSE)
job <- function(i){
  p <- grid[i,]
  f <- sprintf("results/run%02d.csv",i)
  if(isTRUE(getOption("memberB.force",FALSE)) || !file.exists(f) || !all(read.csv(f)[1,c("n","k","L")]==p[1,c("n","k","L")])){
    z <- experiment(p[1:5],2000,999,p$n,p$k,p$L,p$seed)
    z$id <- i
    write.csv(z,f,row.names=FALSE)
  }
  z <- read.csv(f)
  stopifnot(nrow(z)==4,all(z$id==i),all(z$M==2000),all(z$B==999),all(z$seed==p$seed),
            all(z$n==p$n),all(z$k==p$k),all(z$L==p$L))
  z
}
main <- function(){
  cl <- parallel::makeCluster(min(8,parallel::detectCores()))
  on.exit(parallel::stopCluster(cl))
  parallel::clusterExport(cl,c("generate","intervals","experiment","grid","job"))
  all <- do.call(rbind,parallel::parLapplyLB(cl,grid$id,job,chunk.size=1))
  stopifnot(all(is.finite(all$width)),all(all$width>0))
  all$ace <- abs(all$cover-.95)
  write.csv(all,"results/summary.csv",row.names=FALSE)
  writeLines(capture.output(sessionInfo()),"results/session.txt")
}
main()
