source("methods.R")
dat <- read.csv("monthly.csv")
x <- dat$excess_ret_net*100
phi <- ar.yw(x,aic=FALSE,order.max=3)$ar
innovation <- sd(x)*sqrt(1-sum(phi*ARMAacf(ar=phi,lag.max=3)[-1]))
pair <- as.matrix(dat[,c("port_ret_net","bench_ret")])
R <- chol(cov(pair))
common <- mean(pair)
roll <- function(v) diff(c(0,cumsum(v)),lag=12)/12
comp <- function(v) exp(12*roll(log1p(v)))
stopifnot(length(x)==118,min(Mod(polyroot(c(1,-phi))))>1)
plan <- data.frame(id=21:26,model=c("AR3","IID107","MA12","MA12","MA12","Compound"),
                   n=c(118,rep(107,5)),k=c(6,6,6,12,24,6),L=c(4,4,4,11,23,4))
draw <- function(model){
  switch(model,
    AR3=as.numeric(arima.sim(list(ar=phi),n=118,sd=innovation,n.start=200)),
    IID107=rnorm(107,sd=sd(x)/sqrt(12)),
    MA12=roll(rnorm(118,sd=sd(x))),
    Compound={
      y <- matrix(rnorm(236),118,2)%*%R+common
      stopifnot(min(y)> -1)
      100*(comp(y[,1])-comp(y[,2]))
    })
}
run_one <- function(i){
  p <- plan[i,]
  seed <- 20261221L+p$id
  set.seed(seed)
  a <- replicate(2000,{
    v <- draw(p$model)
    stopifnot(length(v)==p$n)
    z <- intervals(v,999,p$k,p$L)
    cbind(cover=z[,1]<=0 & z[,2]>=0,width=z[,2]-z[,1],reject=z[,3]>0,
          power025=if(p$model=="AR3") z[,3]+.25>0 else NA_real_)
  })
  avg <- apply(a,1:2,mean)
  se <- apply(a,1:2,sd)/sqrt(2000)
  colnames(se) <- paste0(colnames(se),"_mcse")
  delta <- sweep(a[,"cover",],2,a["t","cover",],"-")
  data.frame(p[rep(1,4),],M=2000,B=999,seed=seed,method=rownames(avg),avg,se,
             cp_minus_t=rowMeans(delta),diff_mcse=apply(delta,1,sd)/sqrt(2000),
             row.names=NULL)
}
extend <- function(){
  cl <- parallel::makeCluster(min(6,parallel::detectCores()))
  on.exit(parallel::stopCluster(cl))
  parallel::clusterExport(cl,c("x","phi","innovation","R","common","roll","comp","plan","draw","run_one","intervals"))
  z <- do.call(rbind,parallel::parLapply(cl,1:6,run_one))
  z$ace <- abs(z$cover-.95)
  write.csv(z,"results/extension.csv",row.names=FALSE,na="")
  write.csv(data.frame(t(c(phi1=phi[1],phi2=phi[2],phi3=phi[3],innovation=innovation,
                 common=common,rho_pair=cor(pair)[1,2],acf_A=acf(comp(pair[,1])-comp(pair[,2]),plot=FALSE)$acf[2]))),
            "results/calibration.csv",row.names=FALSE)
}
if(sys.nframe()==0L) extend()
