source("methods.R")
inputs <- load_data(); d <- inputs$main; same <- inputs$same
x <- d$excess_ret_net
main <- infer(x,seed=20261221)
save_result(main,"main")
params <- expand.grid(L=c(3,6,9,12),B=c(999,1999,4999,9999))
sens <- do.call(rbind,lapply(1:nrow(params),function(i){
  p <- params[i,]
  data.frame(lag=NA,L=p$L,B=p$B,infer(x,L=p$L,B=p$B,seed=20261221)[3:4,])
}))
for(k in c(1,3,4,6,12)) sens <- rbind(sens,data.frame(lag=k,L=NA,B=NA,infer(x,lag=k,B=999,seed=25)[2,]))
save_result(sens,"sensitivity")
# Expected MBB mean includes the truncated final block.
centers <- do.call(rbind,lapply(unique(params$L),function(L){
  r <- length(x)%%L
  av <- function(k) mean(sapply(1:(length(x)-L+1),function(i)sum(x[i-1+seq_len(k)])))
  data.frame(L,expected=(floor(length(x)/L)*av(L)+av(r))/length(x),sample=mean(x))
}))
save_result(centers,"mbb_center")
case <- list(net=x,gross=d$excess_ret,same_close=same$excess_ret_net,
              first=x[1:59],second=x[60:118],
              winsor=pmax(quantile(x,.025),pmin(quantile(x,.975),x)))
rob <- do.call(rbind,lapply(names(case),function(k)data.frame(scenario=k,infer(case[[k]],seed=20261221))))
save_result(rob,"robustness")
# End of t-1 decision, t realized returns. No future input or tuning.
idx <- 61:length(x)
lb <- t(sapply(idx,function(i)infer(x[(i-60):(i-1)],seed=3800+i)$lower))
pos <- lb>0
pnl <- pos*x[idx]+d$bench_ret[idx]
colnames(pnl) <- colnames(pos) <- colnames(lb) <- labels4
save_result(data.frame(month=d$month[idx],last_input=d$month[idx-1],lower=lb,position=pos,returns=pnl),"decisions")
paths <- cbind(pnl,Value=d$port_ret_net[idx],Benchmark=d$bench_ret[idx])
nav <- apply(paths,2,function(z)cumprod(1+z))
save_result(data.frame(month=d$month[idx],nav,check.names=FALSE),"nav")
dyn <- data.frame(method=colnames(paths),months=c(colSums(pos),58,0),
 switches=c(colSums(abs(diff(pos*1))),0,0),total=nav[58,]-1,
 annual=nav[58,]^(12/58)-1,vol=apply(paths,2,sd)*sqrt(12),
 drawdown=apply(nav,2,function(z)min(z/cummax(c(1,z))[-1]-1)))
save_result(dyn,"dynamic")
print(main); print(dyn)
