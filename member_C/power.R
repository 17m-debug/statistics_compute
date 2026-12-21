source("methods.R")
x <- load_data()$main$excess_ret_net
phi <- ar.yw(x,aic=FALSE,order.max=3)$ar
rho <- ARMAacf(ar=phi,lag.max=3)
innovation <- sd(x)*sqrt(1-sum(phi*rho[-1]))
M <- 1000; B <- 499; mus <- c(0,.0025,.005,.0075,.01)
grid <- expand.grid(n=c(36,60,118,240,360,600),model=c("IID","AR3"),stringsAsFactors=FALSE)
trial <- function(i){
  set.seed(7100+i)
  n <- grid$n[i]; model <- grid$model[i]
  # All four limits are location equivariant: share each zero-mean draw across effects.
  lim <- replicate(M,{
    z <- if(model=="IID") rnorm(n,sd=sd(x)) else as.numeric(arima.sim(list(ar=phi),n=n,sd=innovation,n.start=200))
    infer(z,B=B)$lower
  })
  do.call(rbind,lapply(mus,function(mu){
    rate <- rowMeans(lim+mu>0)
    data.frame(model,n,mu,method=labels4,rate,mcse=sqrt(rate*(1-rate)/M),M,B)
  }))
}
ans <- do.call(rbind,parallel::mclapply(seq_len(nrow(grid)),trial,mc.cores=if(.Platform$OS.type=="windows") 1 else 3,mc.set.seed=FALSE))
stopifnot(nrow(ans)==240)
save_result(ans,"power")
hit <- do.call(rbind,lapply(split(subset(ans,mu>0),~model+method+mu),function(v){
  data.frame(v[1,c("model","method","mu")],first80=if(any(v$rate>=.8)) min(v$n[v$rate>=.8]) else NA)
}))
save_result(hit,"thresholds")
